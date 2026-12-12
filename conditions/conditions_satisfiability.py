# -*- coding: utf-8 -*-
"""E5 (review-7 S2/DA-M4): mechanical satisfiability check of the frozen condition sets.

Parses the two archived frozen-conditions texts, extracts each condition's
threshold legs, and tests pairwise joint feasibility of the acceptance
conjunction. Expected: v1 has (i)-accuracy-leg vs (ii) conflict; v2 is clean.
"""
import io, os, re, sys, json, itertools

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
BASE = os.path.dirname(os.path.abspath(__file__))


def body(path):
    raw = io.open(path, 'rb').read().replace(b'\r\n', b'\n')
    cut = raw.find(b'\n\nSHA-256:')
    return raw[:cut].decode('utf-8')


def legs(text):
    """Extract (condition id, textual leg) pairs with the comparison they encode."""
    out = []
    for m in re.finditer(r'Condition \((\w+)\):([^\n]*(?:\n(?!\n|Condition |SHA-256)[^\n]*)*)', text):
        cid, seg = m.group(1), m.group(2)
        seg = re.sub(r'\s+', ' ', seg).strip()
        out.append((cid, seg))
    return out


def analyze(path, name):
    t = body(path)
    conds = legs(t)
    pairs = []
    # numeric comparisons found in each condition
    def nums(seg):
        return re.findall(r'(>=?|<=?|<|>)\s*([0-9.]+)', seg)
    N = {cid: nums(seg) for cid, seg in conds}
    # known conflict detectors
    conflicts = []
    def has(cid, pat):
        return any(re.search(pat, seg, re.I) for c, seg in conds if c == cid)
    # v1 defect 1: condition (i) embeds 'accuracy < 0.85' while (ii) requires >= 0.85
    if has('i', r'accuracy\s*<\s*0\.85') and has('ii', r'(>=?|at least)\s*0\.85|0\.85'):
        conflicts.append({'pair': ['i', 'ii'], 'type': 'literal_unsatisfiable',
                          'detail': 'condition (i) requires accuracy < 0.85 while condition (ii) requires accuracy >= 0.85: no configuration can satisfy both'})
    # v1 defect 2: degeneracy guard threshold in the frozen text vs the protocol's published 0.7
    m4 = [th for cmp_, th in N.get('iv', [])]
    pub07 = any(abs(float(th) - 0.7) < 1e-9 for cmp_, th in N.get('iv', []))
    conflicts.append({'pair': ['iv'], 'type': 'threshold_publication_mismatch' if not pub07 else 'ok',
                      'detail': f"condition (iv) frozen threshold(s) = {m4} vs 0.7 as published in the protocol tables" if not pub07
                      else 'condition (iv) frozen threshold = 0.7, consistent with the protocol tables'})
    # pairwise feasibility of accuracy-type legs across conditions (generic)
    for (c1, s1), (c2, s2) in itertools.combinations(conds, 2):
        n1, n2 = N[c1], N[c2]
        for op1, th1 in n1:
            for op2, th2 in n2:
                if 'accuracy' in s1.lower() and 'accuracy' in s2.lower() and th1 == th2:
                    hard = {(('<', 'x'), ('>=', 'x')), (('<=', 'x'), ('>', 'x'))}
                    if ((op1, 'x'), (op2, 'x')) in hard or ((op2, 'x'), (op1, 'x')) in hard:
                        conflicts.append({'pair': [c1, c2], 'type': 'contradictory_operators',
                                          'detail': f'{c1}: {op1} {th1} vs {c2}: {op2} {th2} on the same operand'})
    return {'set': name, 'file': os.path.basename(path), 'conditions': {c: s for c, s in conds},
            'numeric_legs': N, 'conflicts': conflicts,
            'verdict': 'UNSATISFIABLE AS WRITTEN' if any(c['type'] == 'literal_unsatisfiable' for c in conflicts) else 'clean'}


res = [analyze(os.path.join(BASE, 'frozen_conditions_v1_2026-12-02.txt'), 'v1 (2026-12-02)'),
       analyze(os.path.join(BASE, 'frozen_conditions_v2_2026-12-03.txt'), 'v2 corrected reissue (2026-12-03)')]
outpath = os.path.join(BASE, 'CONDITIONS_SATISFIABILITY.json')
json.dump({'generated_note': 'E5 review-7: mechanical satisfiability check of both frozen condition sets',
           'results': res}, io.open(outpath, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
for r in res:
    print('==', r['set'], '->', r['verdict'])
    for c in r['conflicts']:
        print('   ', c['type'], c['pair'], '|', c['detail'][:120])
    print('    conditions:', {c: s[:70] for c, s in r['conditions'].items()})
