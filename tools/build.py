#!/usr/bin/env python3
"""Génère index.html (rapport de duel USC vs prochain adversaire, format FDME)."""
import json, os, re, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
DD = os.path.join(HERE, 'data')

data = json.load(open(os.path.join(DD, 'blocks.json')))
rencontres = json.load(open(os.path.join(DD, 'rencontres.json')))
hist_json = os.path.join(DD, 'history.json')
history = json.load(open(hist_json)) if os.path.exists(hist_json) else {}

TEAM_ID = '1846931'   # USC MAISONS-LAFFITTE HB
# Competition suivie (config equipe, pas adverse) ; la poule courante est lue
# dans les donnees (voir poule_url plus bas).
COMP_URL = 'https://www.ffhandball.fr/competitions/saison-2026-2027-22/departemental/u15-masculins-32350/'
# Adversaire : détection automatique du prochain match de poule sans score
# (tools/adv.py, d'après data/rencontres.json) ; libellés dérivés automatiquement.
import adv
ADV_NOM = adv.next_opponent() or adv.FALLBACK_ADV
ADV_RE = re.compile(adv.match_src(ADV_NOM), re.I)
# libellé sur les feuilles FDME (sans suffixe d'équipe), pour venue_split
ADV_FDM_RE = re.compile(adv.fdm_src(ADV_NOM), re.I)
ADV_LABEL, ADV_T = adv.pretty(ADV_NOM)
USC_RE = adv.USC_RE
MOIS = {'1':'janvier','2':'février','3':'mars','4':'avril','5':'mai','6':'juin','7':'juillet',
        '8':'août','9':'septembre','10':'octobre','11':'novembre','12':'décembre'}
JOURS = {0:'lundi',1:'mardi',2:'mercredi',3:'jeudi',4:'vendredi',5:'samedi',6:'dimanche'}

SHORT = {
    'USC MAISONS-LAFFITTE HB': 'USML Maisons-Laffitte',
    'SUD YVELINES HB LE PERRAY RAMBOUILLET (U15M)': 'Sud Yvelines HB',
    'CA MANTES LA VILLE / HBC ROSNY (U15M)': 'CA Mantes/Rosny',
    'VERSAILLES HBC (3)': 'Versailles HBC (3)',
    'VERSAILLES HBC (2)': 'Versailles HBC (2)',
    'VERSAILLES HBC': 'Versailles HBC',
    'CO GARGENVILLE': 'CO Gargenville',
    'SQY HB TRAPPES MONTIGNY (U15M3)': 'SQY HB Trappes (3)',
    'SQY HB MONTIGNY TRAPPES (U15M2)': 'SQY HB Trappes (2)',
    'LE CHESNAY / VERSAILLES GP 78': 'Le Chesnay/Versailles',
    'LE CHESNAY / VERSAILLES GP 78 (U15M PRE REGION)': 'Le Chesnay/Versailles',
    'HB ACHERES CONFLANS (U15M PRE REGION)': 'Achères-Conflans',
    'HB ACHERES CONFLANS': 'Achères-Conflans',
    'AS HB LES MUREAUX': 'AS Les Mureaux',
    'AS POISSY HB': 'AS Poissy',
    'AS ST-CYR/FONTENAY HB 78': 'St-Cyr/Fontenay',
    'TRIEL CHANTELOUP VERNOUILLET VERNEUIL HB': 'Triel-Chanteloup-Vern.',
    'TRIEL CHANTELOUP VERNOUILLET VERNEUIL HB (2)': 'Triel-Chanteloup-Vern. (2)',
    'ELANCOURT-MAUREPAS HB': 'Élancourt-Maurepas',
    'ELANCOURT-MAUREPAS HB U15M.1': 'Élancourt-Maurepas 1',
    'PLAISIR —LES CLAYES HB': 'Plaisir-Les Clayes',
    'PLAISIR -\xa0LES CLAYES HB': 'Plaisir-Les Clayes',
    'GUYANCOURT HB': 'Guyancourt',
    'US HOUDAN HB': 'US Houdan',
    "HB BOIS-D'ARCY": 'Bois-d\'Arcy',
    'HB BOUCLE DE SEINE 78': 'Boucle de Seine 78',
    'HB BOUCLE DE SEINE 78  (2)': 'Boucle de Seine 78 (2)',
    'HBC CONFLANS (2)': 'HBC Conflans (2)',
    'LE CHESNAY 78 HB (2)': 'Le Chesnay (2)',
    'CLOC ACHERES': 'CLOC Achères',
    'CLOC ACHERES (2)': 'CLOC Achères (2)',
    'CELLOIS HB': 'Cellois HB',
    'TS VICINOIS 88 HB': 'Ts Vicinois 88',
    'REGROUPEMENT BOUGIVAL LOUVECIENNES (U15M)': 'Bougival/Louveciennes',
    'U15M CDY 16EME DE FINALE': 'Coupe des Yvelines · 16e de finale',
    'U15M DEL 3\u00b0 / 4\u00b0 DIV POULE 3': 'U15M DEL 3\u00b0/4\u00b0 DIV · Poule 3',
    'U15M DEL 3\u00b0 / 4\u00b0 DIV POULE 4': 'U15M DEL 3\u00b0/4\u00b0 DIV · Poule 4',
    'U15M DHN POULE 8': 'U15M DHN · Poule 8',
    'U15M DHN POULE E': 'U15M DHN · Poule E',
    'U15M DHN POULE 10': 'U15M DHN · Poule 10',
    'U15M DHN POULE C': 'U15M DHN · Poule C',
    'U15M DHN POULE 7': 'U15M DHN · Poule 7',
    'U15M DHN POULE F': 'U15M DHN · Poule F',
    'U15M DPR FINALITES PLACE 1/2 - V1/V2 (20/09/26)': 'Pré-région · Finalité 1/2',
}

PAREN = re.compile(r'\s*\(.*$')

def esc(s):
    return str(s).replace('&','&amp;').replace('<','&lt;').replace('>','&gt;')

def nom(s):
    return PAREN.split(str(s))[0].strip().title()

def short(t):
    if t in SHORT:
        return SHORT[t]
    m = re.search(r'U15M\s+DHN\s+POULE\s+(\S+)', t or '')
    if m:
        return f'U15M DHN \u00b7 Poule {m.group(1)}'
    m = re.search(r'U15M\s+DEL\s+(.*?)\s*DIV\s+POULE\s+(\S+)', t or '')
    if m:
        return f"U15M DEL {re.sub(r'\s*/\s*', '/', m.group(1))} \u00b7 Poule {m.group(2)}"
    return (t or '').title()

def fr(x, d=1):
    s = f'{x:.{d}f}'
    return s.replace('.', ',').replace('-0,', '0,')

def fmt_date(iso):
    d = datetime.date.fromisoformat(iso[:10])
    return f"{JOURS[d.weekday()]} {d.day} {MOIS[str(d.month)]}"

def fmt_date_long(iso):
    d = datetime.date.fromisoformat(iso[:10])
    return f"{JOURS[d.weekday()]} {d.day} {MOIS[str(d.month)]} {d.year}"

def fmt_time(iso):
    return iso[11:16].replace(':', 'h')

def tranche_lab(i):
    return f"{i*5}–{(i+1)*5}"

def played(r):
    """Match avec un score numérique : les statuts non numériques du site FFHB
    ('PE' perdant, 'FO' forfait...) comptent comme non joués."""
    s1, s2 = r.get('equipe1Score'), r.get('equipe2Score')
    if s1 in (None, '') or s2 in (None, ''):
        return False
    try:
        int(s1); int(s2)
    except (TypeError, ValueError):
        return False
    return True

def nd(r):
    return played(r) and str(r['equipe1Score']) == '0' and str(r['equipe2Score']) == '0'

# ---------------------------------------------------------------- classements
def load_classements(fname):
    p = os.path.join(DD, fname)
    if not os.path.exists(p):
        return []
    try:
        d = json.load(open(p))
    except Exception:
        return []
    return (d.get('competitions---mini-classement-or-ads') or {}).get('classements') or []

# classement du championnat en cours (blocks.json) ; s'il n'est pas encore
# publie par le FFHB (aucune equipe), repli sur la phase precedente
# (blocks_prev.json), clairement etiquete comme tel
cls_cur = sorted(load_classements('blocks.json'), key=lambda c: int(c['place']))
cls_prev = sorted(load_classements('blocks_prev.json'), key=lambda c: int(c['place']))
classement_prev = not cls_cur
classements = cls_cur if not classement_prev else cls_prev
# l'equipeId de l'USC change d'une phase a l'autre : on la repere d'abord par
# son libelle, puis, en secours, par l'ID historique
stand_usc = next((c for c in classements if USC_RE.search(c.get('equipe_libelle', ''))), None) \
    or next((c for c in classements if str(c['equipeId']) == TEAM_ID), None)
USC_ROW_ID = str(stand_usc['equipeId']) if stand_usc else TEAM_ID

adv_row = next((c for c in classements if ADV_RE.search(c.get('equipe_libelle',''))), None)
if adv_row is None:
    w = n = l = bp = bc = j = 0
    for r in sorted(history.get(ADV_NOM, []), key=lambda x: x.get('date') or '9999'):
        if not played(r) or nd(r) or not (ADV_RE.search(r['equipe1Libelle']) or ADV_RE.search(r['equipe2Libelle'])):
            continue
        dom = ADV_RE.search(r['equipe1Libelle']) is not None
        s_me = int(r.get('equipe1Score') if dom else r.get('equipe2Score'))
        s_adv = int(r.get('equipe2Score') if dom else r.get('equipe1Score'))
        j += 1; bp += s_me; bc += s_adv
        if s_me > s_adv: w += 1
        elif s_me == s_adv: n += 1
        else: l += 1
    adv_row = {'place': '—', 'point': str(2*w+n), 'joue': str(j), 'gagne': str(w),
               'nul': str(n), 'perdu': str(l), 'butPlus': str(bp), 'butMoins': str(bc)}

def rang(p):
    return '1ᵉʳ' if str(p) == '1' else f'{p}ᵉ'

def poule_court(libelle):
    m1 = re.search(r'POULE\s+(\S+)\s*$', libelle or '')
    m2 = re.search(r'DEL (\S.*?) DIV', libelle or '')
    m3 = re.search(r'U15M\s+(\d+)\w*\s+DIVISION', libelle or '')
    parts = []
    if m2:
        parts.append(m2.group(1) + ' div')
    if m3:
        n = int(m3.group(1))
        parts.append(('1re' if n == 1 else f'{n}e') + ' division')
    if m1:
        parts.append('poule ' + m1.group(1))
    return ' · '.join(parts) or (libelle or '')

sel_poule_lib = (data['competitions---poule-selector'].get('selected_poule') or {}).get('libelle','')
prev_poule_lib = ''
_pp = os.path.join(DD, 'blocks_prev.json')
if os.path.exists(_pp):
    _d = json.load(open(_pp))
    prev_poule_lib = (_d.get('competitions---poule-selector') or {}).get('selected_poule', {}).get('libelle','')
poule_usc_info = (poule_court(prev_poule_lib) + ' (phase pr\u00e9c.)') if classement_prev \
    else poule_court(sel_poule_lib)
poule_adv_info = poule_usc_info  # l'adversaire joue dans la meme poule
mdiv = re.search(r'DEL (.*?)\s*DIV', sel_poule_lib or '')
mc3 = re.search(r'U15M\s+(\d+)\w*\s+DIVISION', sel_poule_lib or '')
if mdiv:
    poule_div = re.sub(r'\s*/\s*', '/', mdiv.group(1)).strip(' .')
elif mc3:
    poule_div = '1re' if int(mc3.group(1)) == 1 else f'{mc3.group(1)}e'
else:
    poule_div = '3\u00b0/4\u00b0'
poule_division = poule_div + ' division'

# ------------------------------------------------------------------- history
def matched_libelle(r):
    for k in ('equipe1Libelle', 'equipe2Libelle'):
        if USC_RE.search(r[k]):
            return r[k]
    for k in ('equipe1Libelle', 'equipe2Libelle'):
        if ADV_RE.search(r[k]):
            return r[k]
    return None

usc_hist, opp_hist, next_items = [], [], []
_seen = set()
for team, ms in history.items():
    for r in sorted(ms, key=lambda x: x.get('date') or '9999'):
        _key = ('c', str(r.get('ext_rencontreId') or r.get('id')), str(r.get('ext_pouleId') or r.get('pouleId')))
        ml = matched_libelle(r)
        e1, e2 = r['equipe1Libelle'], r['equipe2Libelle']
        if not USC_RE.search(ml or ''):
            continue
        if _key in _seen:
            continue
        _seen.add(_key)
        dom = USC_RE.search(e1) is not None
        advn = e2 if dom else e1
        dp = (dom, advn, r.get('equipe1Score') if dom else r.get('equipe2Score'),
              r.get('equipe2Score') if dom else r.get('equipe1Score'))
        try:
            dp = (dp[0], dp[1], int(dp[2]) if dp[2] not in (None,'') else None,
                  int(dp[3]) if dp[3] not in (None,'') else None)
        except (TypeError, ValueError):
            dp = (dp[0], dp[1], None, None)
        usc_hist.append({'r': r, 'dp': dp})
        if not played(r) and (r.get('date') or '9999') >= '2026-11-01':
            next_items.append((r['date'], 'COUPE' if 'COUPE' in r.get('competition','').upper() else 'CHAMPIONNAT', advn, dom, r))
for team, ms in history.items():
    for r in sorted(ms, key=lambda x: x.get('date') or '9999'):
        ml = matched_libelle(r)
        if USC_RE.search(ml or ''):
            continue
        if not ADV_RE.search(ml or ''):
            continue
        _key = ('c', str(r.get('ext_rencontreId') or r.get('id')), str(r.get('ext_pouleId') or r.get('pouleId')))
        e1, e2 = r['equipe1Libelle'], r['equipe2Libelle']
        dom = ADV_RE.search(e1) is not None
        advn = e2 if dom else e1
        if USC_RE.search(advn):
            continue
        if _key in _seen:
            continue
        _seen.add(_key)
        dp = (dom, advn, r.get('equipe1Score') if dom else r.get('equipe2Score'),
              r.get('equipe2Score') if dom else r.get('equipe1Score'))
        try:
            dp = (dp[0], dp[1], int(dp[2]) if dp[2] not in (None,'') else None,
                  int(dp[3]) if dp[3] not in (None,'') else None)
        except (TypeError, ValueError):
            dp = (dp[0], dp[1], None, None)
        opp_hist.append({'r': r, 'dp': dp})

usc_hist.sort(key=lambda it: it['r'].get('date') or '9999')
opp_hist.sort(key=lambda it: it['r'].get('date') or '9999')
usc_five = [it for it in usc_hist if played(it['r']) and not nd(it['r'])][-5:][::-1]
# la forme de l'adversaire inclut aussi les confrontations directes (comme
# celle de l'USC) : le dernier match joué doit toujours apparaître, avec la
# perspective retournée (le match est alors vu du côté de l'adversaire)
directs = [dict(r=it['r'], dp=(not it['dp'][0], it['dp'][1], it['dp'][3], it['dp'][2]))
           for it in usc_hist if ADV_RE.search(it['dp'][1] or '')]
opp_forme = sorted(opp_hist + directs, key=lambda it: it['r'].get('date') or '9999')
opp_five = [it for it in opp_forme if played(it['r']) and not nd(it['r'])][-5:][::-1]
next_items.sort(key=lambda x: x[0] or '9999')

# ----------------------------------------------------- statistiques FDME agg
fdm_path = os.path.join(DD, 'fdm_stats.json')
fdm = json.load(open(fdm_path)) if os.path.exists(fdm_path) else {}
USC_SHEETS = fdm.get('USC', [])
ADV_SHEETS = fdm.get('ADV', [])
N_USC, N_ADV = len(USC_SHEETS), len(ADV_SHEETS)

def agg_sheets(sheets):
    n = len(sheets)
    tot = {k: sum(s.get(k, 0) for s in sheets) for k in
           ('buts_marques', 'buts_encaisses', 'arrets', 'deux_reçues', 'deux_donnees',
            'buts_7m', 'buts_7m_adv', 'avertissements', 'buts_sup_num', 'buts_inf_num')}
    tm, tc = {}, {}
    for s in sheets:
        for k, v in s.get('tranches_m', {}).items():
            tm[int(k)] = tm.get(int(k), 0) + v
        for k, v in s.get('tranches_c', {}).items():
            tc[int(k)] = tc.get(int(k), 0) + v
    buteurs = {}
    for s in sheets:
        for nom_, b in s.get('buteurs', {}).items():
            buteurs[nom_] = buteurs.get(nom_, 0) + b
    return n, tot, tm, tc, buteurs

N_U, TOT_U, TM_U, TC_U, BUT_U = agg_sheets(USC_SHEETS)
N_A, TOT_A, TM_A, TC_A, BUT_A = agg_sheets(ADV_SHEETS)

def avg(tot, k, n):
    return tot[k] / n if n else 0.0

# ---- KPI
def rank_kpi(row, poule_info, nomcarte, classe):
    pts, j = int(row['point']), int(row['joue'])
    return {'classe': classe, 'nom': nomcarte, 'rang': rang(row['place']), 'pts': pts, 'j': j, 'poule': poule_info}

kpi_usc = rank_kpi(stand_usc, poule_usc_info, 'Classement USML', 'nous')
kpi_adv = rank_kpi(adv_row, poule_adv_info or '3°/4° div', f'Classement {ADV_LABEL}', 'eux')

dif_u = TOT_U['buts_marques'] - TOT_U['buts_encaisses']
dif_a = TOT_A['buts_marques'] - TOT_A['buts_encaisses']

tinfo_usc = f"{dif_u:+d} ({TOT_U['buts_marques']} – {TOT_U['buts_encaisses']}, {N_U} matchs)"
tinfo_adv = f"{dif_a:+d} ({TOT_A['buts_marques']} – {TOT_A['buts_encaisses']}, {N_A} matchs)"

# ------------------------------------------------- moyennes 5 derniers matchs FDME
usc_l5 = sorted(USC_SHEETS, key=lambda s: s.get('date') or '')[-5:]
adv_l5 = sorted(ADV_SHEETS, key=lambda s: s.get('date') or '')[-5:]

def l5_avg(sheets, k):
    n = len(sheets)
    return sum(s.get(k, 0) for s in sheets) / n if n else 0.0

# ---- forme
def res_letter(dp):
    s_me, s_adv = dp[2], dp[3]
    if s_me is None:
        return None
    return 'V' if s_me > s_adv else 'N' if s_me == s_adv else 'D'

html_form = lambda five: ''.join(
    f'<span class="form f-{res_letter(it["dp"]).lower()}">{res_letter(it["dp"])}'
    f'<small>{it["dp"][2]}-{it["dp"][3]}</small></span>' for it in five)
form_usc = html_form(usc_five)
form_adv = html_form(opp_five)

# ---- gardiens
def gk_rows(sheets, gk_key, be_key, team_name, team_cls):
    acc = {}
    for s in sheets:
        tk = s.get(gk_key, {})
        tot = sum(tk.values())
        be = s.get(be_key, 0)
        for nmn, k in tk.items():
            e = acc.setdefault(nmn, [0, 0.0, 0])
            e[0] += k; e[2] += 1
            if tot:
                e[1] += be * k / tot
    rows = ''
    top = sorted(acc.items(), key=lambda kv: (-kv[1][2], -kv[1][0]))[:2]
    for nmn, (a_, be_, s_) in top:
        taux = a_ / (a_ + be_) * 100 if (a_ + be_) else None
        nmn_disp = esc(nom(nmn))
        cell_taux = '—' if taux is None else f'{fr(taux, 0)} %'
        rows += (f'<tr><td class="team {team_cls}">{team_name}</td><td class="team">{nmn_disp}</td>'
                 f'<td>{a_}</td><td class="hm">{fr(a_/s_)}</td><td>{cell_taux}</td></tr>')
    return rows

gk_rows_all = gk_rows(USC_SHEETS, 'gk_our', 'buts_encaisses', 'USML', '') + \
              gk_rows(ADV_SHEETS, 'gk_our', 'buts_encaisses', ADV_T, 'tag-eux')

# ---- discipline
def sfp(v):
    s = f'{v:+.1f}'.replace('.', ',')
    return '0,0' if s in ('+0,0', '-0,0') else s

def drow(label, vu, va):
    return f'<tr><td class="team">{esc(label)}</td><td><b>{vu}</b></td><td><b>{va}</b></td></tr>'

def par_excl(tot_num, tot_excl):
    return tot_num / tot_excl if tot_excl else 0.0

sup_u = par_excl(TOT_U['buts_sup_num'], TOT_U['deux_donnees'])
sup_a = par_excl(TOT_A['buts_sup_num'], TOT_A['deux_donnees'])
inf_u = par_excl(TOT_U['buts_inf_num'], TOT_U['deux_reçues'])
inf_a = par_excl(TOT_A['buts_inf_num'], TOT_A['deux_reçues'])
disc_rows = (drow("2' reçues", fr(avg(TOT_U, 'deux_reçues', N_U)), fr(avg(TOT_A, 'deux_reçues', N_A)))
             + drow("2' données", fr(avg(TOT_U, 'deux_donnees', N_U)), fr(avg(TOT_A, 'deux_donnees', N_A)))
             + drow('7m marqués', fr(avg(TOT_U, 'buts_7m', N_U)), fr(avg(TOT_A, 'buts_7m', N_A)))
             + drow('7m subis', fr(avg(TOT_U, 'buts_7m_adv', N_U)), fr(avg(TOT_A, 'buts_7m_adv', N_A)))
             + drow('Écart (sup.)', sfp(sup_u), sfp(sup_a))
             + drow('Écart (inf.)', sfp(inf_u), sfp(inf_a)))

u2, a2 = avg(TOT_U, 'deux_reçues', N_U), avg(TOT_A, 'deux_reçues', N_A)
p2_u = "L'USML se pénalise plus que son adversaire" if u2 > a2 else "L'USML est plus disciplinée que son adversaire"
disc_note = (f"{p2_u} ({fr(u2)} contre {fr(a2)} sanctions de 2' reçues par match). "
             "Écart net = différence de buts de l'équipe pendant les 2 minutes qui suivent une exclusion, "
             "en moyenne par exclusion (sans franchir la mi-temps).")

# ---- buteurs (part des buts de l'équipe)
def but_rows(buters, n, total):
    if not total:
        return ''
    top = sorted(buters.items(), key=lambda kv: (-kv[1], kv[0]))[:5]
    return ''.join(
        f'<li><span class="rank">{i}</span><span class="nm">{esc(nom(nmn))}'
        f'<span class="share"><span class="track"><i style="width:{b/total*100:.1f}%"></i></span>'
        f'<em>{fr(b/total*100, 0)} %</em></span></span>'
        f'<span class="pts">{b} but{"s" if b > 1 else ""} <small>· {fr(b/n)}/match</small></span></li>'
        for i, (nmn, b) in enumerate(top, 1))

but_usc = but_rows(BUT_U, N_U, TOT_U['buts_marques'])
but_adv = but_rows(BUT_A, N_A, TOT_A['buts_marques'])
but_note = (f"Total, moyenne par match et part des buts de l'équipe ({N_U} matchs)."
            if N_U == N_A else
            f"Total, moyenne par match et part des buts de l'équipe ({N_U} matchs pour l'USML, {N_A} pour {ADV_LABEL}).")

bp_u, bc_u = int(stand_usc.get('butPlus', 0) or 0), int(stand_usc.get('butMoins', 0) or 0)
j_u = int(stand_usc.get('joue', 0) or 0)
bp_a, bc_a = int(adv_row.get('butPlus', 0) or 0), int(adv_row.get('butMoins', 0) or 0)
j_a = int(adv_row.get('joue', 0) or 0)

# ---- confrontations directes et adversaires communs
def ec_txt(v):
    return '0' if v == 0 else f'{v:+d}'

def comp_kw(sheets):
    kws = []
    for s in sheets:
        t = ((s.get('poule', '') or '') + ' ' + (s.get('competition', '') or '')).upper()
        if 'DHN' in t:
            kw = 'DHN'
        elif 'COUPE' in t or 'CDY' in t:
            kw = 'coupe'
        elif 'DPR' in t or 'PRE REGION' in t:
            kw = 'pré-région'
        else:
            kw = 'poule'
        if kw not in kws:
            kws.append(kw)
    if not kws:
        return 'poule'
    if len(kws) == 1:
        return kws[0]
    return ', '.join(kws[:-1]) + ' et ' + kws[-1]

INV = {'V': 'D', 'N': 'N', 'D': 'V'}
RES_COLOR = {'V': 'var(--win)', 'N': 'var(--draw)', 'D': 'var(--loss)'}

def resline(res, s_me, s_adv, name, name_cls, lieu, meta, ecart):
    return (f'<div class="resline"><span class="badge badge-{res.lower()}">{res}</span>'
            f'<span class="scoreline"><strong>{s_me}</strong> \u2013 <strong>{s_adv}</strong></span>'
            f'<span class="vs2" style="flex:1"><b style="color:{name_cls}">{name}</b> \u00b7 {lieu}'
            f'<em class="meta">{meta}</em></span>'
            f'<b style="color:{RES_COLOR[res]}">{ecart}</b></div>')

h2h_list = [it for it in usc_hist if it['dp'][2] is not None and it['dp'][3] is not None
            and not nd(it['r']) and ADV_RE.search(it['dp'][1] or '')]

# --- Probabilités de résultat : ensemble de 4 modèles ---------------------------
# 1. Poisson (équipes indépendantes) ; 2. binomiale négative (dispersion estimée
# dans les données) ; 3. loi normale sur la marge de buts ; 4. Elo sur les matchs
# officiels de la poule. Les 4 prédictions sont moyennées. Un backtest
# walk-forward (Brier / log loss) compare les modèles ; voir probs_models.py.
import probs_models
P = probs_models.compute(USC_SHEETS, ADV_SHEETS, history,
                         lambda e: bool(USC_RE.search(e or '')),
                         lambda e: bool(ADV_RE.search(e or '')),
                         adv_label=ADV_LABEL, adv_t=ADV_T, adv_name=ADV_NOM)
_pa = P['params']
p_v = round(100 * P['avg'][0])
p_n = round(100 * P['avg'][1])
p_d = 100 - p_v - p_n

def prob_seg(p, cls):
    lab = f'{p} %' if p >= 12 else ''
    return f'<span class="pb3 {cls}" style="width:{p}%">{lab}</span>'

probs = ('<div class="probbar3">' + prob_seg(p_v, 'pb3-v') + prob_seg(p_n, 'pb3-n')
         + prob_seg(p_d, 'pb3-d') + '</div>\n    <p class="problegend">'
         + '<span><i style="background:var(--win)"></i>Victoire <b>%d %%</b></span>' % p_v
         + '<span><i style="background:var(--draw)"></i>Nul <b>%d %%</b></span>' % p_n
         + '<span><i style="background:var(--loss)"></i>Défaite <b>%d %%</b></span></p>' % p_d)

# ----- dot plot : probabilité de victoire, modèle par modèle (Default_Display)
import math
mv = [100 * v for _, (v, n, d) in P['models']]
mavg = 100 * P['avg'][0]
amin = math.floor(min(mv) / 5) * 5
amax = math.ceil(max(max(mv), mavg) / 5) * 5
if amax <= amin:
    amax = amin + 5

def _pc(x):
    return ('%.1f' % (100 * x)).replace('.', ',') + '\u00a0%'

def _pos(x):
    return (x - amin) / (amax - amin) * 100

band_l, band_r = _pos(min(mv)), _pos(max(mv))
band = f'<i class="mdband" style="left:{band_l:.1f}%;width:{band_r - band_l:.1f}%"></i>'
half = f'<i class="mdhalf" style="left:{_pos(50):.1f}%"></i>'

def _dot(name, x, avg=False):
    return (f'<div class="mdrow{" mdavg" if avg else ""}"><span class="mdn">{esc(name)}</span>'
            f'<span class="mdt">{band}{half}<b class="mdd" style="left:{_pos(x):.1f}%" '
            f'title="{esc(name)} : {_pc(x / 100)}"></b></span>'
            f'<span class="mdv">{_pc(x / 100)}</span></div>')

dots = ''.join(_dot(name, 100 * v) for name, (v, n, d) in P['models']) + _dot('Moyenne', mavg, avg=True)
ticks = ''.join('<em style="left:%d%%">%d\u00a0%%</em>' % (i * 20, amin + (amax - amin) * i // 5)
                for i in range(6))
aria = ('Probabilit\u00e9 de victoire de l\'USML : '
        + ', '.join(f'{name} {_pc(v)}' for name, (v, n, d) in P['models'])
        + f', moyenne {_pc(P["avg"][0])}.')
mdots = ('<details class="mdots" open><summary class="mlabel">Probabilit\u00e9 de victoire USML, '
         'mod\u00e8le par mod\u00e8le</summary>\n'
         f'      <div role="img" aria-label="{esc(aria)}">\n      {dots}\n'
         f'      <div class="mdrow mdax"><span></span><span class="mdt">{ticks}</span><span></span></div>\n'
         '      </div>\n    </details>')

(v1, v2), (n1, n2), (d1, d2) = P['range']
n1p, n2p = round(100 * n1), round(100 * n2)
nul_top = max(P['models'], key=lambda kv: kv[1][1])[0]
if n2p > n1p:
    nul_small = f' <small>({n1p}\u00a0\u00e0 {n2p}\u00a0% selon le mod\u00e8le, {esc(nul_top)} est le plus haut)</small>'
else:
    nul_small = ' <small>(identique pour les 4 mod\u00e8les)</small>'

def prob_seg(p, cls):
    lab = f'{p} %' if p >= 12 else ''
    return f'<span class="pb3 {cls}" style="width:{p}%">{lab}</span>'

probs = ('<div class="probbar3">' + prob_seg(p_v, 'pb3-v')
         + f'<span class="pb3 pb3-n" style="width:{p_n}%" title="Nul : {p_n} % en moyenne '
           f'({n1p}\u00a0\u00e0 {n2p}\u00a0% selon le mod\u00e8le)"></span>'
         + prob_seg(p_d, 'pb3-d') + '</div>\n'
         '    <p class="problegend">'
         + '<span><i style="background:var(--win)"></i>Victoire <b>%d %%</b></span>' % p_v
         + '<span><i style="background:var(--draw)"></i>Nul <b>%d %%</b>%s</span>' % (p_n, nul_small)
         + '<span><i style="background:var(--loss)"></i>D\u00e9faite <b>%d %%</b></span></p>' % p_d
         + '\n    ' + mdots)

score_trline = ('<p class="trline"><b>M\u00e9thode :</b> moyenne de 4 mod\u00e8les (Poisson, binomiale n\u00e9gative, '
                'loi normale sur la marge de buts, Elo) appliqu\u00e9s aux '
                f'{N_A} feuilles de {esc(ADV_T)}, aux {N_USC} feuilles de l\'USML et aux '
                f'{_pa["n_off"]} matchs officiels (toutes les phases et la coupe), avec pond\u00e9ration par la r\u00e9cence et '
                'correction de la force des adversaires.</p>')
score_note = ('<p class="note">Probabilit\u00e9s statistiques, pas une pr\u00e9vision : \u00e9chantillon r\u00e9duit '
              f'({N_A} matches pour {esc(ADV_T)}, {N_USC} pour l\'USML, {_pa["n_off"]} matchs officiels), '
              'avantage du terrain non estimable, feuilles m\u00ealant '
              f'{comp_kw(USC_SHEETS + ADV_SHEETS)}.</p>')
lam_u, lam_a, sig = _pa['lam_u'], _pa['lam_a'], _pa['sig']
print(f'Probabilites V {p_v}% / N {p_n}% / D {p_d}%  (lambda {lam_u:.1f} - {lam_a:.1f}) '
      + ' | '.join(f'{name} {round(100 * v)}' for name, (v, n, d) in P['models']))

if h2h_list:
    parts = [f'<details style="margin-top:16px"><summary class="mlabel">Confrontation directe ({len(h2h_list)})</summary>']
    for it in h2h_list[-5:]:
        dom, advn, s_me, s_adv = it['dp']
        r = it['r']
        meta = f"{esc(short(r.get('poule', '')))} \u00b7 {fmt_date_long(r['date'])}"
        res_u = res_letter(it['dp'])
        parts.append(resline(res_u, s_me, s_adv, 'USML', 'var(--nous)',
                             'Domicile' if dom else 'Extérieur', meta, ec_txt(s_me - s_adv)))
        parts.append(resline(INV[res_u], s_adv, s_me, esc(ADV_T), 'var(--eux)',
                             'Extérieur' if dom else 'Domicile', meta, ec_txt(s_adv - s_me)))
    parts.append('    </details>')
    h2h_details = '\n      '.join(parts)
else:
    h2h_details = ('<details style="margin-top:16px"><summary class="mlabel">Confrontation directe (0)</summary>\n'
                   '      <p class="note">Aucune confrontation directe trouvée dans les données (poule, DHN, coupe).</p>\n'
                   '    </details>')

def by_opp(hist):
    d = {}
    for it in hist:
        dom, advn, s_me, s_adv = it['dp']
        if s_me is None or (s_me == 0 and s_adv == 0) or USC_RE.search(advn or ''):
            continue
        d[advn] = it
    return d

usc_by_opp, adv_by_opp = by_opp(usc_hist), by_opp(opp_hist)
communs = sorted(set(usc_by_opp) & set(adv_by_opp))
if communs:
    parts = [f'<details style="margin-top:16px"><summary class="mlabel">Adversaires communs ({len(communs)})</summary>']
    for k, opp in enumerate(communs):
        st = 'margin-top:10px' if k == 0 else 'margin-top:12px;border-top:2px dashed var(--line);padding-top:10px'
        parts.append(f'\n      <div class="mlabel" style="{st}">{esc(short(opp))}</div>')
        for it, side in ((usc_by_opp[opp], 'us'), (adv_by_opp[opp], 'them')):
            dom, advn, s_me, s_adv = it['dp']
            r = it['r']
            meta = f"{esc(short(r.get('poule', '')))} \u00b7 {fmt_date_long(r['date'])}"
            if side == 'us':
                parts.append(resline(res_letter(it['dp']), s_me, s_adv, 'USML', 'var(--nous)',
                                     'Domicile' if dom else 'Extérieur', meta, ec_txt(s_me - s_adv)))
            else:
                # dp est ici du point de vue de l'adversaire : son résultat, son score en premier
                parts.append(resline(res_letter(it['dp']), s_me, s_adv, esc(ADV_T), 'var(--eux)',
                                     'Domicile' if dom else 'Extérieur', meta, ec_txt(s_me - s_adv)))
    parts.append('\n      <p class="note">Très peu de matchs : à nuancer, et les lieux diffèrent selon les équipes.</p>\n    </details>')
    communs_details = ''.join(parts)
else:
    communs_details = ('<details style="margin-top:16px"><summary class="mlabel">Adversaires communs (0)</summary>\n'
                       '      <p class="note">Aucun adversaire commun trouvé dans les données.</p>\n'
                       '    </details>')

# ---- tendances de l'adversaire : données tirées du déroulé des feuilles FDME
TIR_A, B7M_A = {}, {}
for _s in ADV_SHEETS:
    _cn = _s.get('notre_cote')
    for _x in _s.get('actions', []):
        if _x.get('cote') != _cn:
            continue
        if _x['type'] == 'tir':
            TIR_A[_x['qui']] = TIR_A.get(_x['qui'], 0) + 1
        elif _x['type'] == 'but7m':
            B7M_A[_x['qui']] = B7M_A.get(_x['qui'], 0) + 1

def tir_stats(nmn):
    """(réussite %, tirs) d'un buteur ADV ; tirs = buts + tirs ratés ou arrêtés."""
    b = BUT_A.get(nmn, 0)
    t = b + TIR_A.get(nmn, 0)
    return (round(b / t * 100) if t else None), t

def _num(v):
    try:
        return int(v)
    except (TypeError, ValueError):
        return None

def opp_court(lbl):
    p = adv.pretty(lbl)[0]
    if p:
        return p
    t = re.sub(r'\s*\(.*$', '', lbl or '').strip()
    tk = t.split()
    if len(tk) > 1 and tk[0].upper() in ('AS', 'US', 'CO', 'CA', 'ES', 'ENT', 'USC'):
        tk = tk[1:]
    t = ' '.join(tk)
    t = re.sub(r'\s+(HB|HBC)$', '', t, flags=re.I).strip()
    return t.title()

def _mt_stats():
    """W-N-L de l'adversaire selon le score à la pause + écart moyen gagné en 2e MT."""
    led = led_w = led_n = trail = trail_w = 0
    diffs = []
    trail_opps = {}
    seen = set()
    for team, ms in history.items():
        for r in ms:
            key = (str(r.get('ext_rencontreId') or r.get('id')),
                   str(r.get('ext_pouleId') or r.get('pouleId')))
            if key in seen:
                continue
            seen.add(key)
            s1, s2 = _num(r.get('equipe1Score')), _num(r.get('equipe2Score'))
            m1, m2 = _num(r.get('equipe1ScoreMT')), _num(r.get('equipe2ScoreMT'))
            if s1 is None or s2 is None or (s1 == 0 and s2 == 0) or m1 is None or m2 is None:
                continue
            e1, e2 = r['equipe1Libelle'], r['equipe2Libelle']
            if ADV_RE.search(e1):
                dom = True
            elif ADV_RE.search(e2):
                dom = False
            else:
                continue
            if USC_RE.search(e1) or USC_RE.search(e2):
                continue
            me_mt, ad_mt = (m1, m2) if dom else (m2, m1)
            me, ad = (s1, s2) if dom else (s2, s1)
            diffs.append((me - me_mt) - (ad - ad_mt))
            if me_mt > ad_mt:
                led += 1
                if me > ad:
                    led_w += 1
                elif me == ad:
                    led_n += 1
            elif me_mt < ad_mt:
                trail += 1
                if me > ad:
                    trail_w += 1
                oppn = opp_court(e2 if dom else e1)
                trail_opps[oppn] = trail_opps.get(oppn, 0) + 1
    return {'led': led, 'led_w': led_w, 'led_n': led_n, 'trail': trail, 'trail_w': trail_w,
            'sec': sum(diffs) / len(diffs) if diffs else 0.0, 'trail_opps': trail_opps}

MT = _mt_stats()

def _sheet_series(s):
    """plus longue série pour/contre + séries >= 5 par mi-temps (une feuille)."""
    cn = s.get('notre_cote')
    half = (s.get('half_min') or 25) * 60
    goals = sorted((x for x in s.get('actions', []) if x['type'] in ('but', 'but7m')),
                   key=lambda x: x['t'])
    runs = []
    for g in goals:
        h = 0 if g['t'] < half else 1
        if runs and runs[-1][0] == g['cote'] and runs[-1][2] == h:
            runs[-1][1] += 1
        else:
            runs.append([g['cote'], 1, h])
    bf = max((r[1] for r in runs if r[0] == cn), default=0)
    ba = max((r[1] for r in runs if r[0] != cn), default=0)
    n5f = [sum(1 for r in runs if r[1] >= 5 and r[0] == cn and r[2] == h) for h in (0, 1)]
    n5a = [sum(1 for r in runs if r[1] >= 5 and r[0] != cn and r[2] == h) for h in (0, 1)]
    return bf, ba, n5f, n5a

def _sheet_timeouts(s):
    """temps morts d'une feuille : côté adversaire (n, minute, marge, delta 5 min)."""
    cn = s.get('notre_cote')
    opp = 'VIS' if cn == 'REC' else 'REC'
    goals = [x for x in s.get('actions', []) if x['type'] in ('but', 'but7m')]
    def margin(x):
        return (x['s1'] - x['s2']) if cn == 'REC' else (x['s2'] - x['s1'])
    def after(t0):
        return sum(1 if g['cote'] == cn else -1 for g in goals if t0 <= g['t'] < t0 + 300)
    res = {'nous': [], 'eux': []}
    for x in s.get('actions', []):
        if x['type'] == 'tempsmort' and x.get('cote') in (cn, opp):
            res['nous' if x['cote'] == cn else 'eux'].append(
                (x['t'] / 60, margin(x), after(x['t'])))
    return res

SER_BF = SER_BA = 0
N5F = [0, 0]
N5A = [0, 0]
TM_N = TM_MIN = 0
TM_MARGES = []
TM_AFTER = []
OP_N = 0
OP_MARGES = []
OP_AFTER = []
for _s in ADV_SHEETS:
    bf, ba, n5f, n5a = _sheet_series(_s)
    SER_BF += bf
    SER_BA += ba
    N5F[0] += n5f[0]
    N5F[1] += n5f[1]
    N5A[0] += n5a[0]
    N5A[1] += n5a[1]
    _tm = _sheet_timeouts(_s)
    for _mn, _mg, _af in _tm['nous']:
        TM_N += 1
        TM_MIN += _mn
        TM_MARGES.append(_mg)
        TM_AFTER.append(_af)
    for _mn, _mg, _af in _tm['eux']:
        OP_N += 1
        OP_MARGES.append(_mg)
        OP_AFTER.append(_af)
SER_BF = SER_BF / N_A if N_A else 0.0
SER_BA = SER_BA / N_A if N_A else 0.0
TM_MIN = TM_MIN / TM_N if TM_N else 0.0
TM_MARGE = sum(TM_MARGES) / len(TM_MARGES) if TM_MARGES else 0.0
TM_AFTER = sum(TM_AFTER) / len(TM_AFTER) if TM_AFTER else 0.0
OP_MARGE = sum(OP_MARGES) / len(OP_MARGES) if OP_MARGES else 0.0
OP_AFTER = sum(OP_AFTER) / len(OP_AFTER) if OP_AFTER else 0.0

# ---- briefing avant match
briefing_parts = []
brief_note = ''
dep_usc = dep_adv = ''
if N_U and N_A:
    iu = max((i for i in TM_U if i < 10), key=lambda i: (TM_U.get(i, 0) - TC_U.get(i, 0)) / N_U)
    ia = max((i for i in TM_A if i < 10), key=lambda i: (TM_A.get(i, 0) - TC_A.get(i, 0)) / N_A)
    vu_e = (TM_U.get(iu, 0) - TC_U.get(iu, 0)) / N_U
    va_e = (TM_A.get(ia, 0) - TC_A.get(ia, 0)) / N_A
    u0 = (TM_U.get(0, 0) - TC_U.get(0, 0)) / N_U
    qual0 = 'neutre' if abs(u0) < 0.5 else ('solide' if u0 > 0 else 'difficile')
    bonus = ' Pas de cadeau dans les cinq premières minutes.' if ia == 0 else ''
    briefing_parts.append(
        f'<li><b class="n" style="color:var(--nous)">Bien démarrer et tenir le début :</b> '
        f'{esc(ADV_T)} est à son meilleur entre {ia * 5} et {(ia + 1) * 5}\u2032 ({sfp(va_e)}), '
        f'alors que notre début est {qual0} ({sfp(u0)}). Notre meilleure tranche est '
        f'{tranche_lab(iu)}\u2032 ({sfp(vu_e)}).{bonus}</li>')
    if MT['led'] or MT['trail']:
        mt_txt = f"{esc(ADV_T)} a gagné {MT['led_w']} matchs sur {MT['led']} en menant à la pause"
        if MT['trail']:
            mt_txt += f", et {MT['trail_w']} sur {MT['trail']} en étant mené"
        _sec = MT['sec']
        _unit = 'but' if abs(_sec) < 2 else 'buts'
        if _sec >= 0:
            mt_txt += f". Il gagne en moyenne {fr(_sec)} {_unit} de plus en 2e mi-temps"
        else:
            mt_txt += f". Il concède en moyenne {fr(-_sec)} {_unit} de plus en 2e mi-temps"
        mt_txt += " : ne pas leur laisser l'avance au repos."
        briefing_parts.append(
            f'<li><b style="color:var(--nous)">Être devant à la pause :</b> {mt_txt}</li>')
    fin_disc = (" Chaque exclusion nous coûte plus cher qu'à eux." if u2 > a2 else
                (" Chaque exclusion leur coûte plus cher qu'à nous." if u2 < a2 else ''))
    exu = {}
    for s in USC_SHEETS:
        for nmn, k in s.get('excl_our', {}).items():
            exu[nmn] = exu.get(nmn, 0) + k
    top2 = sorted(exu.items(), key=lambda kv: (-kv[1], kv[0]))[:2]
    extra2 = ''
    tot2 = TOT_U['deux_reçues']
    if len(top2) == 2 and tot2:
        p12 = round((top2[0][1] + top2[1][1]) / tot2 * 100)
        extra2 = (f" {esc(nom(top2[0][0]))} ({top2[0][1]}) et {esc(nom(top2[1][0]))} "
                  f"({top2[1][1]}) en concentrent {p12} %.")
    briefing_parts.append(
        f'<li><b style="color:var(--nous)">Rester calmes :</b> {fr(u2)} sanctions de 2\u2032 par match '
        f'pour nous, {fr(a2)} pour eux.{extra2}{fin_disc}</li>')
    scorers_a = sorted(BUT_A.items(), key=lambda kv: (-kv[1], kv[0]))
    if scorers_a:
        nma, bma = scorers_a[0]
        ma = round(bma / TOT_A['buts_marques'] * 100)
        eff1, tirs1 = tir_stats(nma)
        s2 = ''
        if len(scorers_a) > 1:
            nm2, bm2 = scorers_a[1]
            m2 = round(bm2 / TOT_A['buts_marques'] * 100)
            eff2, tirs2 = tir_stats(nm2)
            if eff1 is not None and eff2 is not None and eff1 >= eff2:
                s2 = (f" Le suivant, {esc(nom(nm2))}, n'en fait que {m2} % et réussit {eff2} % de ses "
                      f"tirs, contre {eff1} % pour {esc(nom(nma))} ({tirs1} tirs) : si l'aide défensive "
                      f"doit aller quelque part, c'est sur {esc(nom(nma))}, et on peut laisser tirer "
                      f"{esc(nom(nm2))}.")
            elif eff1 is not None and eff2 is not None:
                s2 = (f" Le suivant, {esc(nom(nm2))}, n'en fait que {m2} % mais réussit {eff2} % de ses "
                      f"tirs, comme {esc(nom(nma))} ({eff1} %, {tirs1} tirs) : les deux se montrent "
                      f"efficaces.")
            else:
                s2 = f" Le suivant, {esc(nom(nm2))}, n'en fait que {m2} %."
        briefing_parts.append(
            f'<li><b style="color:var(--eux)">Stopper {esc(nom(nma))} :</b> {ma} % des buts de '
            f'{esc(ADV_T)}, {fr(bma / N_A)} par match.{s2}</li>')
    gku = {}
    for s in USC_SHEETS:
        for k, v in s.get('gk_our', {}).items():
            gku[k] = gku.get(k, 0) + v
    if gku:
        gku_nom = max(gku.items(), key=lambda kv: (kv[1], kv[0]))[0]
        gku_aff = nom(gku_nom)
        if len(gku_aff.split(' ')) == 2:
            gku_aff = ' '.join(reversed(gku_aff.split(' ')))
        gar_u, gar_a = avg(TOT_U, 'arrets', N_U), avg(TOT_A, 'arrets', N_A)
        _tu = TOT_U['arrets'] + TOT_U['buts_encaisses']
        _ta = TOT_A['arrets'] + TOT_A['buts_encaisses']
        taux_u = TOT_U['arrets'] / _tu * 100 if _tu else None
        taux_a = TOT_A['arrets'] / _ta * 100 if _ta else None
        fin_gk = (" c'est notre plus gros avantage." if gar_u >= gar_a
                  else ' nos gardiens seront décisifs.')
        t_txt = ''
        if taux_u is not None and taux_a is not None:
            t_txt = f" ({fr(taux_u, 0)} % d'arrêt contre {fr(taux_a, 0)} %)"
        briefing_parts.append(
            f"<li><b style=\"color:var(--nous)\">S'appuyer sur {esc(gku_aff)} :</b> {fr(gar_u)} arrêts "
            f"par match contre {fr(gar_a)} pour leurs gardiens{t_txt},{fin_gk}</li>")
    nv_u = sum(1 for s in usc_l5 if s['buts_marques'] > s['buts_encaisses'])
    nd_a = sum(1 for s in adv_l5 if s['buts_marques'] < s['buts_encaisses'])
    defs_u = [s for s in usc_l5 if s['buts_marques'] < s['buts_encaisses']]
    def def_txt(s):
        d = (s.get('date') or '')[:10]
        return (f"{s['buts_marques']}-{s['buts_encaisses']} contre {opp_court(s['adversaire'])} "
                f"le {d[8:10]}/{d[5:7]}")
    if len(defs_u) == 1:
        defs_txt = f" (seule défaite : {def_txt(defs_u[0])})"
    elif defs_u:
        defs_txt = " (défaites : " + ", ".join(def_txt(s) for s in defs_u) + ")"
    else:
        defs_txt = " (aucune défaite)"
    attu = TOT_U['buts_marques'] / N_U
    atta = TOT_A['buts_marques'] / N_A
    us_form = (f"nous restons sur 5 victoires{defs_txt}" if nv_u == 5
               else f"nous avons gagné {nv_u} de nos 5 derniers matchs{defs_txt}")
    adv_form = (f'{esc(ADV_T)} a perdu {nd_a} de ses 5 derniers matchs' if nd_a
                else f"{esc(ADV_T)} n'a perdu aucun de ses 5 derniers matchs")
    fin_conf = (' Ils sont battables.' if nd_a
                else (' Continuons sur cette lancée.' if nv_u >= 3 else ' Chaque point comptera.'))
    briefing_parts.append(f'<li><b>Garder confiance :</b> nous marquons {fr(attu)} buts par match '
                          f'contre {fr(atta)} pour eux, et {us_form}. {adv_form}.{fin_conf}</li>')
    if N_A:
        if TM_AFTER < 0:
            relance = (f"leurs temps morts ne les relancent pas ({sfp(TM_AFTER)} but dans les 5 minutes "
                       "qui suivent)")
        else:
            relance = (f"leurs temps morts les relancent un peu ({sfp(TM_AFTER)} but dans les 5 minutes "
                       "qui suivent)")
        court = (" Leurs séries restent courtes : pas besoin de changer de plan à la première série."
                 if SER_BF < 5 else " Attention aux grosses séries adverses.")
        briefing_parts.append(
            f'<li><b>Ne pas paniquer si ça tourne :</b> leur plus longue série moyenne par match est '
            f'de {fr(SER_BF)} buts, et {relance}.{court}</li>')
    brief_note = (f"Éléments tirés de « Tendances de {esc(ADV_T)} » ({N_A} feuilles). Petits "
                  f"échantillons : {MT['trail']} matchs menés à la pause, {TM_N} temps morts de "
                  f"{esc(ADV_T)}. Ce sont des tendances, pas des règles.")
    briefing = '      ' + '\n      '.join(briefing_parts)

def dep_side(buters, tot, n, team_lbl, cls):
    if not buters or not tot.get('buts_marques') or not n:
        return ''
    nmn, b = max(buters.items(), key=lambda kv: (kv[1], kv[0]))
    pct = round(b / tot['buts_marques'] * 100)
    sans = (tot['buts_marques'] - b) / n
    avec = tot['buts_marques'] / n
    return (f'<div class="mlabel" style="color:{cls}">{team_lbl} sans {esc(nom(nmn))} ({pct} % des buts)</div>'
            f'<div class="big" style="color:{cls}">{fr(sans)} '
            f'<small style="font-size:.8rem;font-weight:400;color:var(--ink-soft)">buts / match au lieu de {fr(avec)}</small></div>')

dep_usc = dep_side(BUT_U, TOT_U, N_U, 'USML', 'var(--nous)')
dep_adv = dep_side(BUT_A, TOT_A, N_A, esc(ADV_T), 'var(--eux)')

# ---- tendances de l'adversaire : HTML (section repliable)
tirs_rows = '<tr><td class="team" colspan="5">n.d.</td></tr>'
tm_trline = ''
series_trline = ''
mt_trline = ''
tend_note = ''
if N_A:
    top6 = sorted(BUT_A.items(), key=lambda kv: (-kv[1], kv[0]))[:6]
    if top6:
        rows7 = []
        for nmn, b in top6:
            t = b + TIR_A.get(nmn, 0)
            eff = f'<b>{fr(b / t * 100, 0)} %</b>' if t else '\u2014'
            rows7.append(f'<tr><td class="team">{esc(nom(nmn))}</td><td>{b}</td><td>{t}</td>'
                         f'<td>{eff}</td><td>{B7M_A.get(nmn, 0)}</td></tr>')
        tirs_rows = '\n        '.join(rows7)
    if TM_N:
        _sens = "ne s'améliore pas" if TM_AFTER <= 0 else "s'améliore"
        t = (f'<b>Temps morts :</b> {esc(ADV_T)} en prend {fr(TM_N / N_A)} par match, vers la '
             f'{round(TM_MIN)}e minute, avec une marge moyenne de {sfp(TM_MARGE)}. Leur écart '
             f'{_sens} ensuite ({sfp(TM_AFTER)} but sur les 5 minutes suivantes).')
        if OP_N:
            if OP_MARGE > 0.5:
                sit = f"quand ils sont menés de {fr(OP_MARGE)} buts"
            elif OP_MARGE < -0.5:
                sit = f"quand ils dominent de {fr(-OP_MARGE)} buts"
            else:
                sit = 'à égalité'
            t += (f' Leurs adversaires en prennent {fr(OP_N / N_A)} par match, en général {sit}, '
                  f"et l'écart bouge peu après ({sfp(OP_AFTER)} pour {esc(ADV_T)}).")
        tm_trline = t
    if N5F[0] + N5F[1] + N5A[0] + N5A[1] or SER_BF:
        series_trline = (
            f"<b>Séries de buts d'affilée :</b> la plus longue série par match est de {fr(SER_BF)} buts "
            f"pour {esc(ADV_T)} et de {fr(SER_BA)} contre eux. Séries de 5 buts ou plus : "
            f"{N5F[0] + N5F[1]} marquées ({N5F[0]} en 1re mi-temps, {N5F[1]} en 2e) et "
            f"{N5A[0] + N5A[1]} encaissées ({N5A[0]} et {N5A[1]}). "
            + ("Pas de profil de grosses séries." if max(SER_BF, SER_BA) < 5
               else "Quelques grosses séries : surveiller les lancers."))
    if MT['led'] or MT['trail']:
        _parts = []
        if MT['led']:
            _res = (f"a gagné ses {MT['led']} matchs" if MT['led_w'] == MT['led']
                    else f"a gagné {MT['led_w']} matchs sur {MT['led']}")
            _parts.append(f"menant à la pause, {esc(ADV_T)} {_res}")
        if MT['trail']:
            if MT['trail_opps']:
                _opl = ' et '.join(
                    (f"{k} deux fois" if v == 2 else f"{k} trois fois" if v == 3 else k)
                    for k, v in sorted(MT['trail_opps'].items(), key=lambda kv: -kv[1]))
                _opl = f' ({_opl})'
            else:
                _opl = ''
            if MT['trail_w'] == 0:
                _res = f"il n'en a gagné aucun sur {MT['trail']}"
            else:
                _res = f"il en a gagné {MT['trail_w']} sur {MT['trail']}"
            _parts.append(f"mené à la pause, {_res}{_opl}")
        _parts.append(f"écart moyen gagné en 2e mi-temps : {sfp(MT['sec'])} but")
        mt_trline = ('<b>Mi-temps :</b> ' + '. '.join(
            p[0].upper() + p[1:] if k else p for k, p in enumerate(_parts)) + '.')
    n15 = [s for s in ADV_SHEETS if s.get('half_min') == 15]
    dur = ''
    if n15 and len(n15) < N_A:
        def _d15(s):
            d = (s.get('date') or '')[:10]
            return f"{opp_court(s['adversaire'])} {d[8:10]}/{d[5:7]}"
        lst = ', '.join(_d15(s) for s in n15)
        cnt = 'Un match' if len(n15) == 1 else f'{len(n15)} matchs'
        vb = 'se jouait' if len(n15) == 1 else 'se jouaient'
        dur = f" {cnt} ({lst}) {vb} en 2 x 15 min, les autres en 2 x 25 min."
    tend_note = (f"Calculé sur les {N_A} feuilles de la 1re équipe, à partir du déroulé minute par "
                 f"minute. Tirs = buts + tirs ratés ou arrêtés.{dur}")
    echant = []
    if TM_N + OP_N and TM_N + OP_N < 20:
        echant.append(f"les temps morts sont peu nombreux ({TM_N} et {OP_N})")
    if MT['led'] + MT['trail'] < 10:
        if echant:
            echant.append(f"les matchs avec score à la pause aussi ({MT['led'] + MT['trail']})")
        else:
            echant.append(f"les matchs avec score à la pause sont peu nombreux "
                          f"({MT['led'] + MT['trail']})")
    if echant:
        msg = ' et '.join(echant)
        tend_note += ' ' + msg[0].upper() + msg[1:] + ' : ce sont des tendances, pas des règles.'

# ---- face à face (tableau d'égalité)
def sbrow(label, vu, va, better):
    if vu == va:
        cl = cr = ''
    elif (vu > va) == (better == 'high'):
        cl, cr = ' edge', ''
    else:
        cl, cr = '', ' edge'
    return (f'<div class="sbrow"><span class="sbv l{cl}">{vu}</span>'
            f'<span class="sbl">{label}</span><span class="sbv r{cr}">{va}</span></div>')

att_u, att_a = avg(TOT_U, 'buts_marques', N_U), avg(TOT_A, 'buts_marques', N_A)
def_u, def_a = avg(TOT_U, 'buts_encaisses', N_U), avg(TOT_A, 'buts_encaisses', N_A)
gar_u, gar_a = avg(TOT_U, 'arrets', N_U), avg(TOT_A, 'arrets', N_A)
faceafacesb = ('<div class="sbhead"><span style="color:var(--nous)">USML</span><span></span>'
               f'<span style="color:var(--eux)">{esc(ADV_T)}</span></div>'
               + sbrow('Attaque (buts / match)', fr(att_u), fr(att_a), 'high')
               + sbrow('Défense (encaissés / match)', fr(def_u), fr(def_a), 'low')
               + sbrow('Gardien (arrêts / match)', fr(gar_u), fr(gar_a), 'high')
               + sbrow("Discipline (2' reçues / match)", fr(u2), fr(a2), 'low'))
if h2h_list:
    it = h2h_list[-1]
    dom, advn, s_me, s_adv = it['dp']
    d = datetime.date.fromisoformat(it['r']['date'][:10])
    lbl = f"Dernière confrontation \u00b7 {d.day} {MOIS[str(d.month)][:3]}."
    faceafacesb += sbrow(lbl, s_me, s_adv, 'high')
faceafacesb += ('<div class="sbrow sbf"><div><span class="formseries">' + form_usc + '</span></div>'
                '<span class="sbl">Forme récente (5 derniers)</span>'
                '<div><span class="formseries">' + form_adv + '</span></div></div>')

# ---- heatmap écart par tranche de 5'
def heat_cell(v, var):
    if v > 0:
        bg = f'rgba(26,158,92,{min(0.85, round(0.08 + 0.187 * v, 2)):.2f})'
    elif v < 0:
        bg = f'rgba(210,60,60,{min(0.85, round(0.08 + 0.187 * abs(v), 2)):.2f})'
    else:
        bg = 'var(--line)'
    return f'<span style="background:{bg};border-top:3px solid {var}"><b>{sfp(round(v, 1))}</b></span>'

heatmap = ('<div class="hlegend"><span><i class="dot" style="background:var(--nous)"></i>USML (ligne du haut)</span>'
           f'<span><i class="dot" style="background:var(--eux)"></i>{esc(ADV_T)} (ligne du bas)</span></div>')
for demi, lo in (('1re mi-temps', 0), ('2e mi-temps', 5)):
    cells = ''
    for i in range(lo, lo + 5):
        du = (TM_U.get(i, 0) - TC_U.get(i, 0)) / N_U if N_U else 0
        da = (TM_A.get(i, 0) - TC_A.get(i, 0)) / N_A if N_A else 0
        cells += (f'<div class="hc"><small>{tranche_lab(i)}\'</small>'
                  f'{heat_cell(du, "var(--nous)")}{heat_cell(da, "var(--eux)")}</div>')
    heatmap += f'<div class="hsl">{demi}</div><div class="hs">{cells}</div>'

# ---- sanctions de 2' par joueur
def excl_rows(sheets, key, n, total):
    tot = {}
    for s in sheets:
        for nmn, k in s.get(key, {}).items():
            tot[nmn] = tot.get(nmn, 0) + k
    top = sorted(tot.items(), key=lambda kv: (-kv[1], kv[0]))[:3]
    if not total:
        return ''
    return ''.join(
        f'<li><span class="rank">{i}</span><span class="nm">{esc(nom(nmn))}'
        f'<span class="share"><span class="track"><i style="width:{b/total*100:.0f}%"></i></span>'
        f'<em>{fr(b/total*100, 0)} %</em></span></span>'
        f'<span class="pts">{b} <small>\u00b7 {fr(b/n)}/match</small></span></li>'
        for i, (nmn, b) in enumerate(top, 1))

sanctions_usc = excl_rows(USC_SHEETS, 'excl_our', N_U, TOT_U['deux_re\u00e7ues'])
sanctions_adv = excl_rows(ADV_SHEETS, 'excl_our', N_A, TOT_A['deux_re\u00e7ues'])
if N_U == N_A:
    sanctions_note = f"Part = part des sanctions de 2' de l'équipe sur {N_U} matchs."
else:
    sanctions_note = (f"Part = part des sanctions de 2' de l'équipe ({N_U} matchs pour l'USML, "
                      f"{N_A} pour {ADV_LABEL}).")

# ---- domicile vs extérieur (5 derniers matchs)
def venue_split(sheets):
    dom, ext = [], []
    for s in sheets:
        rec = (s.get('score') or [' ', ' '])[0]
        (dom if (USC_RE.search(rec) or ADV_FDM_RE.search(rec)) else ext).append(s)
    return dom, ext

def side_avg(sheets, k):
    return sum(s.get(k, 0) for s in sheets) / len(sheets) if sheets else 0.0

def dom_metric(label, vu, va, signed=False):
    mx = max(abs(vu), abs(va)) * 1.15 or 1
    fu = sfp(vu) if signed else fr(vu)
    fa = sfp(va) if signed else fr(va)
    return (f'<div class="metric"><div class="mlabel">{label}</div><div class="comp">'
            f'<div class="side l"><span class="val">{fu}</span>'
            f'<span class="track"><i style="width:{abs(vu)/mx*100:.0f}%"></i></span></div>'
            f'<div class="side r"><span class="track"><i style="width:{abs(va)/mx*100:.0f}%"></i></span>'
            f'<span class="val">{fa}</span></div></div></div>')

usc_dom, usc_ext = venue_split(usc_l5)
adv_dom, adv_ext = venue_split(adv_l5)
next_home = next_items[0][3] if next_items else True
u_l, u_r = (usc_dom, usc_ext) if next_home else (usc_ext, usc_dom)
a_r, a_l = (adv_ext, adv_dom) if next_home else (adv_dom, adv_ext)
u_ec = side_avg(u_l, 'buts_marques') - side_avg(u_l, 'buts_encaisses')
a_ec = side_avg(a_r, 'buts_marques') - side_avg(a_r, 'buts_encaisses')
lab_u = 'USML à domicile' if next_home else "USML à l'extérieur"
lab_a = f"{esc(ADV_T)} à l'extérieur" if next_home else f"{esc(ADV_T)} à domicile"
domext = (f'<div class="comp" style="margin-bottom:6px"><div class="side l"><span class="name">{lab_u}</span></div>'
          f'<div class="side r" style="justify-content:flex-end"><span class="name">{lab_a}</span></div></div>'
          + dom_metric('Buts marqués', side_avg(u_l, 'buts_marques'), side_avg(a_r, 'buts_marques'))
          + dom_metric('Buts encaissés', side_avg(u_l, 'buts_encaisses'), side_avg(a_r, 'buts_encaisses'))
          + dom_metric('Écart de buts', u_ec, a_ec, signed=True))
uc_m, uc_c = side_avg(u_r, 'buts_marques'), side_avg(u_r, 'buts_encaisses')
ac_m, ac_c = side_avg(a_l, 'buts_marques'), side_avg(a_l, 'buts_encaisses')
lieu_u = "à l'extérieur" if next_home else 'à domicile'
lieu_a = 'à domicile' if next_home else "à l'extérieur"
domext += (f'<p class="trline">Pour comparaison : USML {lieu_u} <b>{fr(uc_m)} \u2013 {fr(uc_c)} ({sfp(uc_m-uc_c)})</b>'
           f" \u00b7 {esc(ADV_T)} {lieu_a} <b>{fr(ac_m)} \u2013 {fr(ac_c)} ({sfp(ac_m-ac_c)})</b></p>")
poule_note = ''
if j_u and j_a:
    if j_u == j_a:
        nj = f'({j_u} matchs chacun)'
    else:
        nj = f'({j_u} pour l\'USML, {j_a} pour {ADV_LABEL})'
    poule_note = (f' En poule {esc(poule_div)} div. seulement {nj} : USML {sfp((bp_u-bc_u)/j_u)}, '
                  f'{esc(ADV_T)} {sfp((bp_a-bc_a)/j_a)}.')
domext += (f"<p class=\"note\">Moyennes par match sur les 5 derniers matchs : USML {len(usc_dom)} à domicile et "
           f"{len(usc_ext)} à l'extérieur, {esc(ADV_T)} {len(adv_dom)} à domicile et {len(adv_ext)} à l'extérieur. "
           f"Échantillon très réduit.{poule_note}</p>")

def best_worst(tm, tc, n):
    if not n:
        return ''
    def diff(i):
        return (tm.get(i, 0) - tc.get(i, 0)) / n
    bi = max((i for i in tm if i < 10), key=lambda i: diff(i))
    wi = min((i for i in tm if i < 10), key=lambda i: diff(i))
    def txt(i):
        return (f"{tranche_lab(i)}′ ({fr(tm.get(i,0)/n)} marqués / {fr(tc.get(i,0)/n)} encaissés)")
    return f"Meilleure tranche : <b>{txt(bi)}</b>", f"Pire tranche : <b>{txt(wi)}</b>"

bu, wu = best_worst(TM_U, TC_U, N_U)
ba, wa = best_worst(TM_A, TC_A, N_A)
tr_usc = f"USML — {bu} · {wu}"
tr_adv = f"{ADV_LABEL} — {ba} · {wa}"

# ------------------------------------------------------------- classement/calendrier
stand_rows = ''
for c in classements:
    nous = str(c['equipeId']) == USC_ROW_ID
    adv = bool(ADV_RE.search(c.get('equipe_libelle', '')))
    nnm = 'USML Maisons-Laffitte' if nous else esc(short(c['equipe_libelle']))
    cls = ' class="nous"' if nous else (' class="eux"' if adv else '')
    d = int(c.get('diff') or 0)
    stand_rows += (f'<tr{cls}><td>{c["place"]}</td><td class="team {"" if nous else ""}">{nnm}</td>'
                   f'<td>{c["point"]}</td><td>{c["joue"]}</td><td>{c["gagne"]}</td><td>{c["nul"]}</td>'
                   f'<td>{c["perdu"]}</td><td class="hm">{c.get("butPlus") or 0}</td>'
                   f'<td class="hm">{c.get("butMoins") or 0}</td><td>{d:+d}</td></tr>')

# titre et note du classement : on precise quand le classement affiche est
# celui de la phase precedente (celui du championnat en cours pas encore publie)
if classement_prev:
    class_titre = f'Classement de la phase pr\u00e9c\u00e9dente ({poule_court(prev_poule_lib)})'
    class_note = ('<p class="note">Classement de la ' + esc(poule_court(sel_poule_lib)) +
                  ' pas encore publi\u00e9 par le FFHB \u2014 celui de la phase pr\u00e9c\u00e9dente est '
                  'affich\u00e9 en attendant.</p>')
else:
    class_titre = f'Classement de la {poule_court(sel_poule_lib)}'
    class_note = ''
# URL source : competition suivie + poule courante lue dans les donnees
# (repli : poule de la phase precedente, sinon la competition sans poule).
_poule_id = (data['competitions---poule-selector'].get('selected_poule') or {}).get('ext_pouleId')
if not _poule_id:
    _ppu = os.path.join(DD, 'blocks_prev.json')
    if os.path.exists(_ppu):
        try:
            _poule_id = ((json.load(open(_ppu)).get('competitions---poule-selector') or {}).get('selected_poule') or {}).get('ext_pouleId')
        except Exception:
            pass
poule_url = COMP_URL + (f'poule-{_poule_id}/' if _poule_id else '')

# ------------------------------------------------------------------- prochain match
if next_items:
    dt, tag, advn, dom, r = next_items[0]
    if tag == 'COUPE':
        match_line1, match_line2 = 'Coupe des Yvelines', '16e de finale'
    elif r.get('journeeNumero'):
        match_line1, match_line2 = 'Championnat', f'Journée {r["journeeNumero"]}'
    else:
        match_line1, match_line2 = 'Championnat', 'À venir'
    match_meta = f'{fmt_date_long(dt)} · {fmt_time(dt)} · {"Domicile" if dom else "Extérieur"}'
else:
    # Calendrier à venir non publié : affichage du dernier match USC joué.
    last = [it for it in usc_hist if played(it['r']) and not nd(it['r'])]
    if last:
        r0, dp0 = last[-1]['r'], last[-1]['dp']
        d0 = r0.get('date')
        match_line1 = 'Coupe des Yvelines' if 'COUPE' in (r0.get('competition') or '').upper() else 'Championnat'
        match_line2 = f'Journée {r0["journeeNumero"]}' if r0.get('journeeNumero') else 'Dernier match joué'
        res0 = 'Victoire' if dp0[2] > dp0[3] else ('Nul' if dp0[2] == dp0[3] else 'Défaite')
        match_meta = (f'{fmt_date_long(d0)} · {fmt_time(d0)} · '
                      f'{"Domicile" if dp0[0] else "Extérieur"} · {res0} {dp0[2]}-{dp0[3]}')
    else:
        match_line1, match_line2 = 'Championnat', 'À venir'
        match_meta = 'Aucun match programmé dans les données'


LOGO_BASE = 'https://media-logos-clubs.ffhandball.fr/128/'

def logo_img(src, alt):
    if not src:
        return ''
    return f'<img class="logo" src="{LOGO_BASE}{src.rsplit(".", 1)[0]}.webp" alt="{esc(alt)}" loading="lazy">'

def logo_url(src):
    if not src:
        return ''
    return f'{LOGO_BASE}{src.rsplit(".", 1)[0]}.webp'

logo_usc = logo_img(stand_usc.get('structure_logo'), 'USC Maisons-Laffitte HB')
logo_usc_url = logo_url(stand_usc.get('structure_logo'))
logo_adv = logo_img(adv_row.get('structure_logo') if adv_row else '', ADV_LABEL)

gen = datetime.date.today().strftime('%d/%m/%Y')

html = open(os.path.join(HERE, 'template.html')).read()
html = (html
  .replace('__KPI_USC_RANK__', f"{rang(stand_usc['place'])} \u00b7 {stand_usc['point']} pts \u00b7 {esc(poule_usc_info)}")
  .replace('__CLASS_TITRE__', esc(class_titre))
  .replace('__CLASS_NOTE__', class_note)
  .replace('__POULE_URL__', esc(poule_url))
  .replace('__KPI_ADV_RANK__', f"{rang(adv_row['place'])} \u00b7 {adv_row['point']} pts \u00b7 {esc(poule_adv_info or '3\u00b0/4\u00b0 div')}")
  .replace('__LOGO_USC__', logo_usc)
  .replace('__LOGO_ADV__', logo_adv)
  .replace('__LOGO_USC_URL__', esc(logo_usc_url))
  .replace('__ADV_NAME__', esc(ADV_LABEL))
  .replace('__ADV_T_NAME__', esc(ADV_T))
  .replace('__MATCH_LINE1__', esc(match_line1))
  .replace('__MATCH_LINE2__', esc(match_line2))
  .replace('__MATCH_META__', esc(match_meta))
  .replace('__TINFO_USC_DIFF__', esc(tinfo_usc))
  .replace('__TINFO_ADV_DIFF__', esc(tinfo_adv))
  .replace('__FACEAFACE__', faceafacesb)
  .replace('__BRIEFING__', briefing)
  .replace('__BRIEF_NOTE__', esc(brief_note))
  .replace('__DEP_USC__', dep_usc)
  .replace('__DEP_ADV__', dep_adv)
  .replace('__TIRS_ROWS__', tirs_rows)
  .replace('__TM_TRLINE__', tm_trline)
  .replace('__SERIES_TRLINE__', series_trline)
  .replace('__MT_TRLINE__', mt_trline)
  .replace('__TEND_NOTE__', esc(tend_note))
  .replace('__PROBS__', probs)
  .replace('__SCORE_TRLINE__', score_trline)
  .replace('__SCORE_NOTE__', score_note)
  .replace('__H2H_DETAILS__', h2h_details)
  .replace('__COMMUNS_DETAILS__', communs_details)
  .replace('__BUT_USC__', but_usc)
  .replace('__BUT_ADV__', but_adv)
  .replace('__BUT_NOTE__', esc(but_note))
  .replace('__GK_ROWS__', gk_rows_all)
  .replace('__DISC_ROWS__', disc_rows)
  .replace('__DISC_NOTE__', esc(disc_note))
  .replace('__HEATMAP__', heatmap)
  .replace('__TR_USC__', tr_usc)
  .replace('__TR_ADV__', tr_adv)
  .replace('__SANCTIONS_USC__', sanctions_usc)
  .replace('__SANCTIONS_ADV__', sanctions_adv)
  .replace('__SANCTIONS_NOTE__', esc(sanctions_note))
  .replace('__DOMEXT__', domext)
  .replace('__STAND_ROWS__', stand_rows)
  .replace('__GEN__', gen)
)

out_path = os.path.join(os.path.dirname(HERE), 'index.html')
open(out_path, 'w').write(html)
print('index.html g\u00e9n\u00e9r\u00e9,', len(html), 'octets')
