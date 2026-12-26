#!/usr/bin/env python3
"""Télécharge et agrège les feuilles de match (FDME) de l'USC et du prochain
adversaire (détecté automatiquement dans data/rencontres.json, voir adv.py)."""
import json, os, re, time, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
DD = os.path.join(HERE, 'data')
from pypdf import PdfReader

import adv

history = json.load(open(os.path.join(DD, 'history.json')))

USC_RE = adv.USC_RE
# Prochain adversaire : détection automatique (1er match de la poule sans score).
ADV_NOM = adv.next_opponent() or adv.FALLBACK_ADV
# Libellés des rencontres FFHB : pour une équipe (U15M), la variante (U15M1) du
# même club est acceptée, pas (U15M2) qui est une autre sélection du club.
ADV_RE = re.compile(adv.match_src(ADV_NOM), re.I)
# Libellé sur la feuille FDME (sans suffixe d'équipe)
ADV_FDM_RE = re.compile(adv.fdm_src(ADV_NOM), re.I)

# Joueurs qui ont quitté l'effectif USC : toutes leurs actions (buts, 2', avertissements,
# arrêts) sont retirées des statistiques de l'équipe. Comparaison en majuscules.
JOUEURS_SORTIS_USC = {'GOLASZEWSKI MARTIN'}

def matched(r):
    for k in ('equipe1Libelle', 'equipe2Libelle'):
        if USC_RE.search(r[k]):
            return 'USC'
        if ADV_RE.search(r[k]):
            return 'ADV'
    return None

sides = {}
seen = set()
for team, ms in history.items():
    for r in ms:
        key = ('c', str(r.get('ext_rencontreId') or r.get('id')), str(r.get('ext_pouleId') or r.get('pouleId')))
        if key in seen:
            continue
        seen.add(key)
        s1, s2 = r.get('equipe1Score'), r.get('equipe2Score')
        if s1 in (None, '') or s2 in (None, ''):
            continue
        if str(s1) == '0' and str(s2) == '0':
            continue
        side = matched(r)
        if not side:
            continue
        code = r.get('fdmCode')
        if code:
            sides.setdefault(code, set()).add(side)

codes = {}
for code, ss in sides.items():
    codes[code] = 'USC' if 'USC' in ss else 'ADV'

# association feuille -> équipes réelles + scores
meta = {}
for team, ms in history.items():
    for r in ms:
        c = r.get('fdmCode')
        if c and (r.get('equipe1Score') not in (None, '')):
            meta.setdefault(c, {
                'date': r.get('date'), 'poule': r.get('poule'),
                'competition': r.get('competition'),
                'e1': r['equipe1Libelle'], 'e2': r['equipe2Libelle'],
                's1': r['equipe1Score'], 's2': r['equipe2Score']})

def dl(code):
    path = os.path.join(DD, f'fdm_{code}.pdf')
    if os.path.exists(path):
        return path
    url = f'https://fdm.fdme.ffhandball.fr/{code[0]}/{code[1]}/{code[2]}/{code[3]}/{code}.pdf'
    req = urllib.request.Request(url, headers={'User-Agent': 'coach-report/1.0'})
    for attempt in range(3):
        try:
            data = urllib.request.urlopen(req, timeout=30).read()
            open(path, 'wb').write(data)
            time.sleep(0.4)
            return path
        except Exception as e:
            last = e; time.sleep(1+attempt)
    print(code, 'TELECHARGEMENT IMPOSSIBLE:', last)
    return None

ROSTER_LINE = re.compile(r'^(?:X\s+)?(\d{1,2})\s+(.+?)\s+(\d{10,13})\s+([A-Z]+)(.*)$')
ACTION = re.compile(r'^\s*(But(?:\s+7m)?|Arr[eê]t|Tir(?:\s+7m)?|2MN|Avertissement|Dis|Temps mort.*|Commotion.*)\s+(.+)$')
TIME = re.compile(r'^(\d{2}):(\d{2})\s+(\d+)\s*-\s*(\d+)\s*$')

def parse_pdf(path, code):
    rd = PdfReader(path)
    t1 = rd.pages[0].extract_text()
    labels = {}
    rosters = {'REC': set(), 'VIS': set()}
    current = None
    expecting_label = False
    for line in t1.split('\n'):
        line = line.strip()
        if line.startswith('Club recevant'):
            current = 'REC'; expecting_label = True; continue
        if line.startswith('Club visiteur'):
            current = 'VIS'; expecting_label = True; continue
        if line.startswith('Capt') or line.startswith('D\u00e9roul') or line.startswith('Officiel'):
            expecting_label = False
            continue
        if not line:
            continue
        if expecting_label and current is not None:
            labels[current] = line
            expecting_label = False
            continue
        m = ROSTER_LINE.match(line)
        if m and current:
            rosters[current].add(m.group(2).strip())
    rec, vis = labels.get('REC', '?'), labels.get('VIS', '?')
    print(f'{code}: REC={rec} VIS={vis} joueurs REC={len(rosters["REC"])} VIS={len(rosters["VIS"])}')
    actions = []
    for page in rd.pages[1:]:
        txt = page.extract_text()
        pending = None
        for line in txt.split('\n'):
            line = line.strip()
            tm = TIME.match(line)
            if tm:
                pending = [int(tm.group(1))*60+int(tm.group(2)), int(tm.group(3)), int(tm.group(4))]
                continue
            if pending:
                am = ACTION.match(line)
                if am:
                    lab = am.group(1)
                    atype = 'but7m' if lab.startswith('But 7m') else \
                            'but' if lab == 'But' else \
                            'arret' if lab.startswith('Arr') else \
                            'tir' if lab.startswith('Tir') else \
                            'excl2' if lab == '2MN' else \
                            'avert' if lab.startswith('Avert') else \
                            'excl_dis' if lab == 'Dis' else \
                            'tempsmort' if lab.startswith('Temps mort') else 'autre'
                    who = am.group(2).strip()
                    if atype == 'tempsmort':
                        # Temps mort Recevant / Visiteur : côté direct, pas un joueur
                        side = 'REC' if who.lower().startswith('rec') else \
                               'VIS' if who.lower().startswith('vis') else None
                    else:
                        side = 'REC' if who in rosters['REC'] and who not in rosters['VIS'] else \
                               'VIS' if who in rosters['VIS'] and who not in rosters['REC'] else None
                    actions.append({'t': pending[0], 's1': pending[1], 's2': pending[2],
                                    'type': atype, 'qui': who, 'cote': side})
                pending = None
    return {'code': code, 'recevant': rec, 'visiteur': vis,
            'rosters': {k: sorted(v) for k, v in rosters.items()}, 'actions': actions}

def compute(stats, our_label):
    """our_label: libellé exact de notre équipe (recevant ou visiteur de la feuille)."""
    our = 'REC' if stats['recevant'] == our_label else 'VIS'
    opp = 'VIS' if our == 'REC' else 'REC'
    a = stats['actions']
    a = [x for x in a
         if not (x['cote'] == our and str(x.get('qui') or '').upper() in JOUEURS_SORTIS_USC)]
    nexcl = len(stats['actions']) - len(a)
    def our_is(cote):
        return cote == our
    def cnt(t_, side):
        return sum(1 for x in a if x['type'] == t_ and x['cote'] == side)
    m = {
        'buts_marques': sum(1 for x in a if x['type'] in ('but', 'but7m') and x['cote'] == our),
        'buts_encaisses': sum(1 for x in a if x['type'] in ('but', 'but7m') and x['cote'] == opp),
        'arrets': cnt('arret', our),
        'deux_reçues': cnt('excl2', our),
        'deux_donnees': cnt('excl2', opp),
        'buts_7m': cnt('but7m', our),
        'buts_7m_adv': cnt('but7m', opp),
        'avertissements': cnt('avert', our),
        'avertissements_donnees': cnt('avert', opp),
        'tranches': {i: 0 for i in range(13)},
        'tranches_m': {i: 0 for i in range(13)},
        'tranches_c': {i: 0 for i in range(13)},
        '_actions_exclues': nexcl,
    }
    for x in a:
        if x['type'] in ('but', 'but7m') and x['cote'] in (our, opp):
            minute = x['t'] // 60
            tr = min(int(minute // 5), 12)
            m['tranches'][tr] += 1 if x['cote'] == our else -1
            (m['tranches_m'] if x['cote'] == our else m['tranches_c'])[tr] += 1
    gk = {our: {}, opp: {}}
    for x in a:
        if x['type'] == 'arret' and x['cote'] in gk:
            gk[x['cote']][x['qui']] = gk[x['cote']].get(x['qui'], 0) + 1
    m['gk_our'] = gk[our]
    m['gk_opp'] = gk[opp]
    # exclusions de 2' par joueur (pour « Sanctions de 2' par joueur »)
    excl = {our: {}, opp: {}}
    for x in a:
        if x['type'] == 'excl2' and x['cote'] in excl:
            excl[x['cote']][x['qui']] = excl[x['cote']].get(x['qui'], 0) + 1
    m['excl_our'] = excl[our]
    m['excl_opp'] = excl[opp]
    # supériorité / infériorité : écart net de buts pendant chaque exclusion de 2'
    # (fenêtre tronquée à la mi-temps), sommé sur la feuille ; build.py divise par
    # le nombre d'exclusions pour obtenir l'écart net « par exclusion ».
    tmax = max((x['t'] for x in a), default=0)
    half_s = (15 if tmax <= 35 * 60 else 25) * 60
    m['half_min'] = half_s // 60
    m['notre_cote'] = our
    def half_of(t):
        return 0 if t < half_s else 1
    sup = inf = 0
    for x in a:
        if x['type'] != 'excl2':
            continue
        t0, h0 = x['t'], half_of(x['t'])
        t1 = min(t0 + 120, half_s) if h0 == 0 else t0 + 120
        net = 0
        for g in a:
            if g['type'] in ('but', 'but7m') and t0 <= g['t'] < t1 and half_of(g['t']) == h0:
                net += 1 if g['cote'] == our else -1
        if x['cote'] == opp:
            sup += net
        else:
            inf += net
    m['buts_sup_num'] = sup
    m['buts_inf_num'] = inf
    m['actions'] = a
    buteurs = {}
    for x in a:
        if x['type'] in ('but', 'but7m') and x['cote'] == our:
            buteurs[x['qui']] = buteurs.get(x['qui'], 0) + 1
    m['buteurs'] = buteurs
    return m

result = {'USC': [], 'ADV': []}
for code, side in sorted(codes.items()):
    path = dl(code)
    if not path:
        continue
    try:
        st = parse_pdf(path, code)
    except Exception as e:
        print(code, 'PARSE FAIL', e)
        continue
    mm = meta.get(code, {})
    both = [st['recevant'], st['visiteur']]
    label = next((c for c in both if USC_RE.search(c)), None)
    if label is not None:
        side = 'USC'
    elif side == 'ADV':
        cands = [c for c in both if ADV_FDM_RE.search(c)]
        label = next((c for c in cands if ADV_FDM_RE.search(c)), cands[0] if cands else None)
    if label not in both:
        print(code, 'équipe non trouvée sur la feuille:', both); continue
    # une confrontation directe USC vs adversaire courant alimente les deux
    # équipes : c'est un match de l'USC autant qu'un match de l'adversaire
    cibles = [(side, label)]
    if USC_RE.search(label or ''):
        other = next((c for c in both if c != label), None)
        if other and ADV_FDM_RE.search(other):
            cibles.append(('ADV', other))
    for sd, lab in cibles:
        stats = compute(st, lab)
        assert sum(stats['buteurs'].values()) == stats['buts_marques'], \
            f'{code}: buteurs {sum(stats["buteurs"].values())} != buts {stats["buts_marques"]}'
        stats.update({'code': code, 'date': mm.get('date'), 'poule': mm.get('poule'),
                      'competition': mm.get('competition'),
                      'adversaire': st['visiteur'] if st['recevant'] == lab else st['recevant'],
                      'score': [st['recevant'], st['visiteur']]})
        result[sd].append(stats)
        print(code, sd, stats['buts_marques'], stats['buts_encaisses'],
              'arrêts', stats['arrets'], '2\'', stats['deux_reçues'], '/', stats['deux_donnees'],
              'sup', stats['buts_sup_num'], 'inf', stats['buts_inf_num'])

json.dump(result, open(os.path.join(DD, 'fdm_stats.json'), 'w'), ensure_ascii=False, indent=1)
print('feuilles USC:', len(result['USC']), '/', adv.pretty(ADV_NOM)[0] + ':', len(result['ADV']))
