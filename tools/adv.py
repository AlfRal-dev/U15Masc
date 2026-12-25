#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Détection automatique du prochain adversaire de l'USC et libellés dérivés.

`next_opponent()` lit data/rencontres.json (produit par fetch_matches.py) :
le prochain adversaire est l'équipe opposée à l'USC dans le premier match de
la poule dont le score n'est pas encore connu. Si le calendrier des matchs à
venir n'est pas encore publié (aucun match sans score), elle retourne
l'adversaire du dernier match USC déjà joué : le rapport reste cohérent en
devenant un bilan du dernier adversaire, et basculera tout seul sur le
prochain adversaire dès sa publication. Si le fichier est absent ou illisible,
elle retourne None et les scripts retombent sur FALLBACK_ADV.

Utilisé par fetch_fdms.py, fetch_history.py, build.py et probs_models.py :
plus aucune constante « adversaire » à modifier à la main.
"""
import json, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
DD = os.path.join(HERE, 'data')

USC_RE = re.compile(r'USC MAISONS', re.I)
FALLBACK_ADV = 'SUD YVELINES HB LE PERRAY RAMBOUILLET (U15M)'

# Libellés affichés figés (sinon construction automatique par pretty()).
OVERRIDES = {
    'SUD YVELINES HB LE PERRAY RAMBOUILLET (U15M)': ('Sud Yvelines HB', 'Sud Yvelines'),
    'USC MAISONS-LAFFITTE HB': ('USML Maisons-Laffitte', 'USML'),
    'SQY HB TRAPPES MONTIGNY (U15M3)': ('SQY HB Trappes (3)', 'Trappes (3)'),
}

def _scored(s_me, s_opp):
    """True si les deux scores sont numériques (int convertissables) et non 0-0.
    Les statuts non numériques du site FFHB ('PE' perdant, 'FO' forfait...)
    sont traités comme non joués."""
    if s_me in (None, '') or s_opp in (None, ''):
        return False
    try:
        return not (int(s_me) == 0 and int(s_opp) == 0)
    except (TypeError, ValueError):
        return False

def _cand_add(cands, r):
    """Ajoute la rencontre `r` à `cands` si elle concerne l'USC (dédupliquée
    par identifiant de rencontre + poule)."""
    e1 = (r.get('equipe1Libelle') or '').strip()
    e2 = (r.get('equipe2Libelle') or '').strip()
    if USC_RE.search(e1) and not USC_RE.search(e2):
        opp, s_me, s_opp = e2, r.get('equipe1Score'), r.get('equipe2Score')
    elif USC_RE.search(e2) and not USC_RE.search(e1):
        opp, s_me, s_opp = e1, r.get('equipe2Score'), r.get('equipe1Score')
    else:
        return
    if not opp:
        return
    key = (str(r.get('ext_rencontreId') or r.get('id') or ''),
           str(r.get('ext_pouleId') or r.get('pouleId') or ''))
    cands.setdefault(key, {'opp': opp, 's_me': s_me, 's_opp': s_opp,
                           'date': r.get('date') or '9999'})

def next_opponent(dd=None):
    """Libellé exact du prochain adversaire de l'USC (1er match sans score,
    par date croissante). Sources fusionnées : rencontres.json (poules suivies)
    ET history.json (toutes les phases et la coupe, y compris les nouvelles
    poules publiées après coup) — pour ne rater aucun match à venir.
    À défaut de match à venir publié, adversaire du dernier match USC joué
    (par date décroissante). None si indéterminable."""
    dd = dd or DD
    cands = {}
    path = os.path.join(dd, 'rencontres.json')
    if os.path.exists(path):
        try:
            for r in json.load(open(path)):
                _cand_add(cands, r)
        except Exception:
            pass
    path = os.path.join(dd, 'history.json')
    if os.path.exists(path):
        try:
            for ms in json.load(open(path)).values():
                for r in ms:
                    _cand_add(cands, r)
        except Exception:
            pass
    future, played = [], []
    for c in cands.values():
        s_me, s_opp = c['s_me'], c['s_opp']
        if _scored(s_me, s_opp):
            played.append((c['date'], c['opp']))
        elif s_me in (None, '') or s_opp in (None, '') \
                or (str(s_me) == '0' and str(s_opp) == '0'):
            # pas de score connu : match à venir (les statuts PE/FO sont
            # considérés comme joués)
            future.append((c['date'], c['opp']))
        else:
            played.append((c['date'], c['opp']))
    if future:
        return sorted(future)[0][1]
    dated = [p for p in played if p[0] != '9999'] or played
    return max(dated)[1] if dated else None


def split_suffix(label):
    """-> (base, suffixe) ; suffixe = '(U15M...)' final ou ''."""
    m = re.search(r'\s*\(\s*U15M[^)]*\)\s*$', (label or '').strip())
    if m:
        return (label or '').strip()[:m.start()].strip(), m.group(0).strip()
    return (label or '').strip(), ''


def flex(base):
    """Morceau de regex : mots du libellé séparés par des espaces souples."""
    return r'\s+'.join(re.escape(w) for w in base.split())


def match_src(label):
    """Regex des libellés de rencontres FFHB pour cette équipe : libellé exact ;
    pour une équipe (U15M), la variante (U15M1) du même club est aussi acceptée
    (mais jamais (U15M2), (U15M3)... qui sont d'autres sélections)."""
    base, suf = split_suffix(label)
    src = flex(base)
    if suf:
        s = suf.strip('()')
        alts = [s] + (['U15M1'] if s == 'U15M' else [])
        src += r'\s*\(\s*(?:' + '|'.join(re.escape(a) for a in alts) + r')\s*\)'
    return src


def fdm_src(label):
    """Regex des libellés sur les feuilles FDME (sans le suffixe d'équipe) :
    début du nom du club, prolongé jusqu'à HB/HBC s'il arrive dans les
    4 premiers mots, sinon limité aux 2 premiers mots."""
    base, _ = split_suffix(label)
    toks = base.split()
    cut = min(2, len(toks))
    for i, w in enumerate(toks[:4]):
        if re.fullmatch(r'HB\.?C?|HANDBALL', w, re.I):
            cut = i + 1
            break
    return flex(' '.join(toks[:cut])) + r'(?![A-Z0-9])'


# ---------------------------------------------------------------- affichage
_VOWELS = set('AEIOUÀÂÄÉÈÊËÎÏÔÖÙÛÜÆŒ')
_KEEP_UPPER = {'US', 'AS', 'TS', 'OS', 'ES', 'CO', 'CA', 'AC', 'FC', 'CS', 'SC',
               'HB', 'HBC', 'SQY', 'EV', 'CTC', 'USM', 'AST'}

def _case(seg):
    if re.fullmatch(r'\d+', seg):
        return seg
    if len(seg) <= 4 and not (set(seg.upper()) & _VOWELS) or seg.upper() in _KEEP_UPPER:
        return seg.upper()
    return seg[0].upper() + seg[1:].lower()

def _title(word):
    return re.sub(r"[A-Za-zÀ-ÿ’']+", lambda m: _case(m.group(0)), word)

def pretty(label):
    """-> (nom affiché, nom court). Utilise OVERRIDES, sinon construction
    automatique : nom jusqu'à HB/HBC inclus (s'il arrive dans les 4 premiers
    mots) ; nom court = sans ce HB/HBC final."""
    key = re.sub(r'\s+', ' ', (label or '').upper()).strip()
    if key in OVERRIDES:
        return OVERRIDES[key]
    base, _ = split_suffix(label or '')
    paren = ''
    m = re.search(r'\s*\((\d+)\)\s*$', base)
    if m:
        paren = ' (' + m.group(1) + ')'
        base = base[:m.start()].rstrip()
    toks = base.split()
    cut = None
    for i, w in enumerate(toks[:4]):
        if re.fullmatch(r'HB\.?C?', w, re.I):
            cut = i + 1
            break
    if cut and cut > 1:
        lbl = ' '.join(_title(w) for w in toks[:cut])
        short = ' '.join(_title(w) for w in toks[:cut - 1])
    else:
        lbl = ' '.join(_title(w) for w in toks)
        short = lbl
    return (lbl + paren).strip(), (short + paren).strip()
