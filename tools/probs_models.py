#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Probabilités de résultat USML vs prochain adversaire : 4 modèles + moyenne.

Modèles :
  1. Poisson, équipes indépendantes
  2. Binomiale négative, équipes indépendantes (dispersion estimée des données)
  3. Loi normale sur la marge de buts (nul = marge arrondie à 0)
  4. Elo sur tous les matchs officiels connus (toutes les phases et la coupe)

Entrées : feuilles FDME (fdm_stats.json) et matchs officiels FFHB (history.json).
Importé par build.py ; exécutable seul pour afficher calculs et résultats :
    python3 tools/probs_models.py

Hypothèses affichées :
  - ordre des matchs : par date (ISO), égalité de date -> ordre d'apparition ;
  - poids : décroissance géométrique x0,85 par match d'écart (feuille la plus
    récente = 1), soit une demi-vie d'environ 4,3 matchs : les 3-4 dernières
    feuilles portent l'essentiel du poids, tout en gardant l'historique complet ;
  - force des adversaires : marge moyenne de l'adversaire sur les autres matchs
    connus (écrêtée à ±20, régularisée n/(n+1), 0 si inconnue), correction
    d'un quart de l'écart à la moyenne des adversaires de l'équipe ;
  - avantage du terrain : non estimable avec 8 matchs par équipe -> fixé à 0.
"""
import json, math, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
DD = os.path.join(HERE, 'data')

DECAY = 0.85      # poids d'une feuille plus ancienne d'un match
GAMMA = 0.25      # correction « force des adversaires » (un quart de l'écart)
K_ELO = 32.0
ELO_INIT = 1500.0
HFA = 0.0         # avantage du terrain (buts) : non estimable -> 0
FLOOR_SD = 2.0
NB_MAX = 99       # borne de la convolution binomiale négative
PO_MAX = 60       # borne de la convolution Poisson


def norm(s):
    return re.sub(r'\s+', ' ', (s or '').upper()).strip()


def _has_u15m(s):
    return bool(re.search(r'U15M', s))


def same_team(a, b):
    """Égalité de libellés d'équipes en tolérant le suffixe de sélection :
    « X HB LE PERRAY RAMBOUILLET » (feuille FDME) == « X HB LE PERRAY
    RAMBOUILLET (U15M) » (données officielles). Le suffixe n'est retiré que
    si l'autre libellé n'a aucune mention U15M ; les numéros d'équipe
    numériques (2), (3)... sont conservés (équipes distinctes)."""
    a, b = norm(a), norm(b)
    if not a or not b:
        return False
    if a == b:
        return True
    for x, y in ((a, b), (b, a)):
        if _has_u15m(x) and not _has_u15m(y):
            x2 = re.sub(r'\(\s*U15M[^)]*\)', ' ', x)
            if re.sub(r'\s+', ' ', x2).strip() == y:
                return True
    return False


def wmean(vals, ws):
    return sum(v * w for v, w in zip(vals, ws)) / sum(ws) if ws else 0.0


def wstd(vals, ws):
    if not ws:
        return 0.0
    m = wmean(vals, ws)
    return max(0.0, sum(w * (v - m) ** 2 for v, w in zip(vals, ws)) / sum(ws)) ** 0.5


def weights(n):
    return [DECAY ** (n - 1 - i) for i in range(n)]


def shrunk(vals, cap=20.0):
    """Moyenne écrêtée à ±cap et régularisée vers 0 (n/(n+1)) ; 0 si pas de donnée."""
    if not vals:
        return 0.0
    v = sum(vals) / len(vals)
    v = max(-cap, min(cap, v))
    return v * len(vals) / (len(vals) + 1)


def build_pool(history, before=None):
    """Matchs officiels connus avec score numérique.
    Retourne [(date, e1, e2, s1, s2, pouleId)] triée par date ; `before` (date ISO)
    limite aux matchs strictement antérieurs (backtest walk-forward)."""
    pool, seen = [], set()
    for team, ms in history.items():
        for r in ms:
            s1, s2 = r.get('equipe1Score'), r.get('equipe2Score')
            try:
                s1i, s2i = int(s1), int(s2)
            except (TypeError, ValueError):
                continue
            if s1i == 0 and s2i == 0:
                continue
            key = (str(r.get('ext_rencontreId') or r.get('id')),
                   str(r.get('ext_pouleId') or r.get('pouleId')))
            if key in seen:
                continue
            seen.add(key)
            d = (r.get('date') or '9999')[:10]
            if before is not None and d >= before:
                continue
            pid = str(r.get('ext_pouleId') or r.get('pouleId') or '')
            pool.append((d, r['equipe1Libelle'], r['equipe2Libelle'], s1i, s2i, pid))
    return sorted(pool)


def team_rows(pool, pred, excl_pred=None):
    """Marges / buts pour / buts contre des matchs de l'équipe `pred` (hors vs excl)."""
    marg, gf, ga = [], [], []
    for d, e1, e2, s1, s2, pid in pool:
        if pred(e1) and not (excl_pred and excl_pred(e2)):
            marg.append(s1 - s2); gf.append(s1); ga.append(s2)
        elif pred(e2) and not (excl_pred and excl_pred(e1)):
            marg.append(s2 - s1); gf.append(s2); ga.append(s1)
    return marg, gf, ga


# ---------------------------------------------------------------- modèles
def probs_poisson(lu, la):
    pu = [math.exp(-lu + k * math.log(lu) - math.lgamma(k + 1)) for k in range(PO_MAX + 1)]
    pa = [math.exp(-la + k * math.log(la) - math.lgamma(k + 1)) for k in range(PO_MAX + 1)]
    v = n = d = 0.0
    for i, pi in enumerate(pu):
        for j, pj in enumerate(pa):
            p = pi * pj
            if i > j: v += p
            elif i == j: n += p
            else: d += p
    return v, n, d


def nb_pmf(k, mu, r):
    # mu>0, r>0 (r non entier autorisé) ; si r is None -> Poisson
    if r is None:
        return math.exp(-mu + k * math.log(mu) - math.lgamma(k + 1))
    return math.exp(math.lgamma(k + r) - math.lgamma(r) - math.lgamma(k + 1)
                    + r * math.log(r / (mu + r)) + k * math.log(mu / (mu + r)))


def probs_nb(lu, la, r):
    pu = [nb_pmf(k, lu, r) for k in range(NB_MAX + 1)]
    pa = [nb_pmf(k, la, r) for k in range(NB_MAX + 1)]
    v = n = d = 0.0
    for i, pi in enumerate(pu):
        for j, pj in enumerate(pa):
            p = pi * pj
            if i > j: v += p
            elif i == j: n += p
            else: d += p
    return v, n, d


def phi(x):
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def probs_normal(D, sig):
    p_v = 1.0 - phi((0.5 - D) / sig)
    p_n = phi((0.5 - D) / sig) - phi((-0.5 - D) / sig)
    p_l = phi((-0.5 - D) / sig)
    return p_v, p_n, p_l


def elo_run(matches):
    """Ratings Elo (K=32, départ 1500, terrain 0) sur des matchs chronologiques."""
    R = {}
    path = []
    for d, e1, e2, s1, s2, pid in matches:
        R.setdefault(e1, ELO_INIT); R.setdefault(e2, ELO_INIT)
        E1 = 1.0 / (1.0 + 10 ** (-((R[e1] - R[e2] + HFA) / 400.0)))
        S1 = 1.0 if s1 > s2 else (0.5 if s1 == s2 else 0.0)
        path.append((d, R[e1], R[e2]))
        R[e1] += K_ELO * (S1 - E1)
        R[e2] += K_ELO * ((1.0 - S1) - (1.0 - E1))
    return R, path


# ------------------------------------------------------- feuilles -> forces
def sheet_quals(sheets, history, team_pred):
    """Qualité (marge moyenne) de l'adversaire de chaque feuille, sur les matchs
    officiels STRICTEMENT antérieurs à la feuille (hors matchs contre l'équipe)."""
    quals = []
    for s in sheets:
        d = (s.get('date') or '9999')[:10]
        opp = norm(s.get('adversaire'))
        pool = build_pool(history, before=d)
        marg, _, _ = team_rows(pool, lambda e: same_team(e, opp), excl_pred=team_pred)
        quals.append(shrunk(marg))
    return quals


def team_forces(sheets, history, team_pred, opp_pred_next):
    """λ attaque/défense de l'équipe face au prochain adversaire + séries ajustées."""
    quals = sheet_quals(sheets, history, team_pred)
    qbar = sum(quals) / len(quals) if quals else 0.0
    ws = weights(len(sheets))
    att = [s['buts_marques'] + GAMMA * (q - qbar) for s, q in zip(sheets, quals)]
    dfn = [s['buts_encaisses'] - GAMMA * (q - qbar) for s, q in zip(sheets, quals)]
    pool_all = build_pool(history)
    marg_next, _, _ = team_rows(pool_all, opp_pred_next, excl_pred=team_pred)
    q_next = shrunk(marg_next)
    lam_att = wmean(att, ws) - GAMMA * (q_next - qbar)
    lam_def = wmean(dfn, ws) + GAMMA * (q_next - qbar)
    marge_adj = [a - d for a, d in zip(att, dfn)]
    return {'lam_att': lam_att, 'lam_def': lam_def, 'att': att, 'dfn': dfn,
            'ws': ws, 'quals': quals, 'qbar': qbar, 'q_next': q_next,
            'marge_adj': marge_adj, 'sd': wstd(marge_adj, ws)}


def dispersion_r(series):
    """r de la binomiale négative par méthode des moments sur les séries ajustées.
    r série = mu²/(var-mu) si var>mu ; r global = 1/moyenne des 1/r ; None si
    sous-dispersion globale (on retombe alors sur Poisson)."""
    inv = 0.0
    used = 0
    for vals, ws in series:
        m = wmean(vals, ws)
        v = wstd(vals, ws) ** 2
        if m > 0 and v > m:
            inv += (v - m) / (m * m)
            used += 1
    if used == 0 or inv <= 0:
        return None
    return used / inv


# ---------------------------------------------------------------- backtest
def backtest(usc_sheets, adv_sheets, history, usc_pred, adv_pred, teams_meta):
    """Walk-forward : chaque match prédit avec les seules données antérieures.
    Les 3 premières feuilles de chaque équipe servent d'amorçage (exclues).
    Retourne {modèle: {'brier':, 'logloss':, 'n':, 'skip':}}."""
    COLD = 3
    out = {m: {'b': 0.0, 'll': 0.0, 'n': 0, 'skip': 0} for m in
           ('Poisson', 'Binomiale négative', 'Marge normale', 'Elo', 'Moyenne')}
    pool_full = build_pool(history)
    tested = set()
    for team_name, sheets, team_pred, opp_pred in teams_meta:
        for i in range(COLD, len(sheets)):
            s = sheets[i]
            # une feuille de confrontation directe existe des deux côtés :
            # elle n'est testée qu'une seule fois (code de feuille unique)
            code = s.get('code')
            if code:
                if code in tested:
                    continue
                tested.add(code)
            d = (s.get('date') or '9999')[:10]
            pool_b = build_pool(history, before=d)
            if not pool_b:
                continue
            opp_lbl = norm(s.get('adversaire'))
            marg_O, gf_O, ga_O = team_rows(pool_b, lambda e: same_team(e, opp_lbl),
                                           excl_pred=team_pred)
            ligue = sum((t[3] + t[4]) / 2.0 for t in pool_b) / len(pool_b)
            n_O = len(gf_O)
            att_O = (sum(gf_O) + ligue) / (n_O + 1) if n_O else ligue
            def_O = (sum(ga_O) + ligue) / (n_O + 1) if n_O else ligue
            q_O = shrunk(marg_O)
            # forces de l'équipe sur ses feuilles antérieures uniquement
            prior = sheets[:i]
            quals = []
            for sp in prior:
                dd = (sp.get('date') or '9999')[:10]
                pool_sp = build_pool(history, before=dd)
                o = norm(sp.get('adversaire'))
                mg, _, _ = team_rows(pool_sp, lambda e: same_team(e, o), excl_pred=team_pred)
                quals.append(shrunk(mg))
            qbar = sum(quals) / len(quals) if quals else 0.0
            ws = weights(len(prior))
            att = [sp['buts_marques'] + GAMMA * (q - qbar) for sp, q in zip(prior, quals)]
            dfn = [sp['buts_encaisses'] - GAMMA * (q - qbar) for sp, q in zip(prior, quals)]
            lam_att_T = wmean(att, ws) - GAMMA * (q_O - qbar)
            lam_def_T = wmean(dfn, ws) + GAMMA * (q_O - qbar)
            lam_T = (lam_att_T + def_O) / 2.0
            lam_O = (att_O + lam_def_T) / 2.0
            marge_adj = [a - df for a, df in zip(att, dfn)]
            sig = max(FLOOR_SD, math.hypot(wstd(marge_adj, ws), wstd(marge_adj, ws)))
            r = dispersion_r([(att, ws), (dfn, ws)])
            preds = {
                'Poisson': probs_poisson(lam_T, lam_O),
                'Binomiale négative': probs_nb(lam_T, lam_O, r),
                'Marge normale': probs_normal(lam_T - lam_O, sig),
            }
            # Elo : uniquement si le match testé est un match officiel connu
            m_test = next((t for t in pool_full
                           if t[0] == d and
                           ((team_pred(t[1]) and same_team(t[2], opp_lbl)) or
                            (team_pred(t[2]) and same_team(t[1], opp_lbl)))), None)
            if m_test is not None:
                if pool_b:
                    R, _ = elo_run(pool_b)
                    Rt = next((R[k] for k in R if team_pred(k)), ELO_INIT)
                    Ro = next((R[k] for k in R if norm(k) == opp_lbl), None)
                    if Ro is not None:
                        draws = sum(1 for t in pool_b if t[3] == t[4])
                        delta = draws / len(pool_b)
                        hfa = HFA if team_pred(m_test[1]) else -HFA
                        E = 1.0 / (1.0 + 10 ** (-((Rt - Ro + hfa) / 400.0)))
                        preds['Elo'] = (E * (1 - delta), delta, (1 - E) * (1 - delta))
            if 'Elo' not in preds:
                out['Elo']['skip'] += 1
            preds['Moyenne'] = tuple(sum(p[k] for p in preds.values()) / len(preds)
                                     for k in range(3))
            y = 0 if s['buts_marques'] > s['buts_encaisses'] else \
                1 if s['buts_marques'] == s['buts_encaisses'] else 2
            for m, p in preds.items():
                out[m]['b'] += sum((p[k] - (1.0 if k == y else 0.0)) ** 2 for k in range(3))
                out[m]['ll'] += -math.log(max(1e-12, p[y]))
                out[m]['n'] += 1
    for m, v in out.items():
        if v['n']:
            v['brier'] = v['b'] / v['n']
            v['logloss'] = v['ll'] / v['n']
        else:
            v['brier'] = v['logloss'] = None
    return out


# ------------------------------------------------------------------ ensemble
def compute(usc_sheets, adv_sheets, history, usc_pred, adv_pred,
            usc_name='USC MAISONS-LAFFITTE HB', adv_label='ADV', adv_t='ADV',
            adv_name='ADV'):
    # l'ordre des feuilles détermine les poids de récence : tri par date
    usc_sheets = sorted(usc_sheets, key=lambda s: s.get('date') or '')
    adv_sheets = sorted(adv_sheets, key=lambda s: s.get('date') or '')
    pool_all = build_pool(history)

    Fu = team_forces(usc_sheets, history, usc_pred, adv_pred)
    Fa = team_forces(adv_sheets, history, adv_pred, usc_pred)
    lam_u = (Fu['lam_att'] + Fa['lam_def']) / 2.0
    lam_a = (Fa['lam_att'] + Fu['lam_def']) / 2.0
    sig = max(FLOOR_SD, math.hypot(Fu['sd'], Fa['sd']))
    r_nb = dispersion_r([(Fu['att'], Fu['ws']), (Fu['dfn'], Fu['ws']),
                         (Fa['att'], Fa['ws']), (Fa['dfn'], Fa['ws'])])

    m1 = probs_poisson(lam_u, lam_a)
    m2 = probs_nb(lam_u, lam_a, r_nb)
    m3 = probs_normal(lam_u - lam_a, sig)

    # Elo : tous les matchs officiels connus (toutes phases + coupe),
    # delta = taux de nul observé sur cet ensemble
    officiels = sorted(pool_all)
    R, _ = elo_run(officiels)
    draws = sum(1 for t in officiels if t[3] == t[4])
    delta = draws / len(officiels) if officiels else 0.0
    Ru = next((R[k] for k in R if usc_pred(k)), None)
    Ra = next((R[k] for k in R if adv_pred(k) and '(u15m1)' not in k.lower()), ELO_INIT)
    E_usml = 1.0 / (1.0 + 10 ** (-((Ru - Ra - HFA) / 400.0)))  # USML à l'extérieur
    m4 = (E_usml * (1 - delta), delta, (1 - E_usml) * (1 - delta))

    models = [('Poisson', m1), ('Binomiale négative', m2), ('Marge normale', m3), ('Elo', m4)]
    avg = tuple(sum(m[k] for _, m in models) / len(models) for k in range(3))
    rng = [(min(m[k] for _, m in models), max(m[k] for _, m in models)) for k in range(3)]

    bt = backtest(usc_sheets, adv_sheets, history, usc_pred, adv_pred,
                  [(usc_name, usc_sheets, usc_pred, adv_pred),
                   (norm(adv_name), adv_sheets, adv_pred, usc_pred)])

    return {'models': models, 'avg': avg, 'range': rng, 'backtest': bt,
            'params': {'lam_u': lam_u, 'lam_a': lam_a, 'sig': sig, 'r_nb': r_nb,
                       'ratings': R, 'delta': delta, 'E_usml': E_usml,
                       'n_off': len(officiels), 'Fu': Fu, 'Fa': Fa,
                       'pool': pool_all, 'officiels': officiels}}


# --------------------------------------------------------------------- main
def main():
    st = json.load(open(os.path.join(DD, 'fdm_stats.json')))
    history = json.load(open(os.path.join(DD, 'history.json')))
    usc_sheets = sorted(st['USC'], key=lambda s: s.get('date') or '')
    adv_sheets = sorted(st['ADV'], key=lambda s: s.get('date') or '')
    import adv
    adv_nom = adv.next_opponent() or adv.FALLBACK_ADV
    usc_pred = lambda e: bool(adv.USC_RE.search(e or ''))
    adv_pred = lambda e: bool(re.search(adv.match_src(adv_nom), e or '', re.I))
    adv_label, adv_t = adv.pretty(adv_nom)
    P = compute(usc_sheets, adv_sheets, history, usc_pred, adv_pred,
                adv_label=adv_label, adv_t=adv_t, adv_name=adv_nom)

    pa = P['params']
    print('=== ENTRÉES ===')
    print(f"feuilles USC : {len(usc_sheets)}  feuilles {adv_t} : {len(adv_sheets)}")
    print('USC  (date, adversaire, buts-encaissés, qualité adv) :')
    for s, q, w in zip(usc_sheets, pa['Fu']['quals'], pa['Fu']['ws']):
        print(f"  {s['date'][:10]} {s['adversaire'][:38]:38s} {s['buts_marques']:2d}-{s['buts_encaisses']:2d}"
              f"  w={w:.2f} q_adv={q:+.1f}")
    print(f"{adv_t}   (date, adversaire, buts-encaissés, qualité adv) :")
    for s, q, w in zip(adv_sheets, pa['Fa']['quals'], pa['Fa']['ws']):
        print(f"  {s['date'][:10]} {s['adversaire'][:38]:38s} {s['buts_marques']:2d}-{s['buts_encaisses']:2d}"
              f"  w={w:.2f} q_adv={q:+.1f}")
    print(f"\npool de matchs officiels connus : {len(pa['pool'])}")
    print(f"matchs officiels (Elo) : {pa['n_off']}  (nuls observés -> delta = {pa['delta']:.3f})")
    print('\n=== PARAMÈTRES ===')
    print(f"lambda USML = {pa['lam_u']:.2f} buts   [moy. att USML {pa['Fu']['lam_att']:.2f} / déf {adv_t} {pa['Fa']['lam_def']:.2f}]")
    print(f"lambda {adv_t} = {pa['lam_a']:.2f} buts   [moy. att {adv_t} {pa['Fa']['lam_att']:.2f} / déf USML {pa['Fu']['lam_def']:.2f}]")
    print(f"marge attendue D = {pa['lam_u']-pa['lam_a']:+.2f}   sigma = {pa['sig']:.2f}")
    print(f"dispersion r (binomiale négative) = {pa['r_nb']}")
    print(f"q_next ({adv_t} vu depuis les feuilles USML) = {pa['Fu']['q_next']:+.1f}   q_next (USML vu depuis les feuilles {adv_t}) = {pa['Fa']['q_next']:+.1f}")
    print('ratings Elo (matchs officiels, K=32, départ 1500, terrain 0) :')
    for k, v in sorted(pa['ratings'].items(), key=lambda kv: -kv[1]):
        print(f"  {v:7.1f}  {k}")
    print(f"E_usml (Elo, attendu) = {pa['E_usml']:.3f}")

    print('\n=== PROBABILITÉS PAR MODÈLE (V / N / D) ===')
    for name, (v, n, d) in P['models']:
        print(f"  {name:20s} {100*v:5.1f} % {100*n:5.1f} % {100*d:5.1f} %   (somme {100*(v+n+d):.1f})")
    v, n, d = P['avg']
    print(f"  {'MOYENNE':20s} {100*v:5.1f} % {100*n:5.1f} % {100*d:5.1f} %")
    (v1, v2), (n1, n2), (d1, d2) = P['range']
    print(f"  fourchette inter-modèles : V {100*v1:.0f}-{100*v2:.0f} % / "
          f"N {100*n1:.0f}-{100*n2:.0f} % / D {100*d1:.0f}-{100*d2:.0f} %")

    print('\n=== BACKTEST WALK-FORWARD (3 feuilles d"amorçage exclues par équipe) ===')
    print(f"{'modèle':22s} {'n':>3s} {'Brier':>7s} {'log loss':>9s}  skip")
    for m, res in P['backtest'].items():
        if res['brier'] is None:
            print(f"  {m:20s}   0      -         -")
        else:
            print(f"  {m:20s} {res['n']:3d} {res['brier']:7.3f} {res['logloss']:9.3f}  {res['skip']}")


if __name__ == '__main__':
    main()
