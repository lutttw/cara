# -*- coding: utf-8 -*-
r"""runs/ND1 (added in revision). The duplicate check of the ND1 pools, reported per comparison
scope: against the released corpora and against the other ND1 pools (the batch manifest records
only each pool's overall maximum and where it was found). Constructions copied verbatim from
runs/ND1/nd1_pipeline.py's dedupe_report (sentence-set Jaccard; canonical key = the joined
sentences). Run from the root of a copy of the release tree:  python nd1_dedupe_by_scope.py
Writes runs/ND1/ND1_DEDUPE_BY_SCOPE.json. Self-check: each pool's overall maximum and exact-duplicate
count must equal the batch manifest's dedupe fields."""
import json, os, sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
ROOT = os.path.dirname(os.path.abspath(__file__))


def rows(p):
    return [json.loads(l) for l in open(p, encoding='utf-8') if l.strip()]


def sent_set(d):
    return {''.join(s.split()) for s in d['sentences']}


canon = lambda d: '\n'.join(d['sentences'])
released = []
for sub, f in (('CONCORD', x) for x in ('civ_induction.jsonl', 'civ_heldout.jsonl', 'civ_pool.jsonl',
                                        'civ_en_induction.jsonl', 'civ_en_heldout.jsonl')):
    released += [(sub + '/' + f, d) for d in rows(os.path.join(ROOT, 'data', sub, f))]
released += [('V18/documents.jsonl', d) for d in rows(os.path.join(ROOT, 'data', 'V18', 'documents.jsonl'))]
pools = {q: rows(os.path.join(ROOT, 'runs', 'ND1', 'batches', q, 'batch.jsonl')) for q in ('demo', 'dev', 'cert')}
MAN = json.load(open(os.path.join(ROOT, 'runs', 'ND1', 'ND1_BATCH_MANIFEST.json'), encoding='utf-8'))
rt = {canon(d) for _, d in released}


def jmax(docs, lst):
    mx = 0.0
    for d in docs:
        s = sent_set(d)
        for _, o in lst:
            j = len(s & sent_set(o)) / len(s | sent_set(o))
            if j > mx + 1e-12:
                mx = j
    return mx


out = {'record': 'ND1_DEDUPE_BY_SCOPE', 'released_documents': len(released),
       'released_sources': ['data/CONCORD/civ_induction.jsonl', 'data/CONCORD/civ_heldout.jsonl',
                            'data/CONCORD/civ_pool.jsonl', 'data/CONCORD/civ_en_induction.jsonl',
                            'data/CONCORD/civ_en_heldout.jsonl', 'data/V18/documents.jsonl'],
       'definition': 'sentence-set Jaccard, exactly as runs/ND1/nd1_pipeline.py dedupe_report; '
                     'per-scope maxima over all three pools (the batch manifest compared each pool '
                     'against the pools that existed at its generation time, so its overall maximum '
                     'can be lower than this record\'s vs-other-pools value)',
       'pools': {}}
for q, docs in pools.items():
    others = [('ND1/' + w, d) for w, v in pools.items() if w != q for d in v]
    best = {'released': (0.0, None), 'ND1': (0.0, None)}
    dup_r = sum(1 for d in docs if canon(d) in rt)
    dup_n = sum(1 for d in docs if any(canon(d) == canon(o) for _, o in others))
    for d in docs:
        s = sent_set(d)
        for cls, lst in (('released', released), ('ND1', others)):
            for tag, o in lst:
                j = len(s & sent_set(o)) / len(s | sent_set(o))
                if j > best[cls][0] + 1e-12:
                    best[cls] = (j, d['id'])
    dm = MAN['pools'][q]['dedupe']
    dup_all = dup_r + dup_n
    assert dup_all == dm['exact_duplicate_documents'] == 0, (q, dup_r, dup_n)
    # manifest consistency: the manifest's overall maximum equals the maximum over its own comparison scope
    scope = ([('released', released)] if 'released' in dm['compared_against'] else []) + \
            [(t, [(t, d) for d in pools[t.split('/')[1]]]) for t in dm['compared_against'] if t.startswith('ND1/')]
    assert abs(jmax(docs, [x for _, l in scope for x in l]) - dm['max_sentence_jaccard']) < 5e-5, (q, dm)
    out['pools'][q] = {'n': len(docs), 'exact_duplicates_vs_released': dup_r, 'exact_duplicates_vs_other_pools': dup_n,
                       'max_sentence_jaccard_vs_released': round(best['released'][0], 4),
                       'max_sentence_jaccard_vs_other_pools': round(best['ND1'][0], 4),
                       'manifest_compared_against': dm['compared_against'],
                       'manifest_overall_max': dm['max_sentence_jaccard'], 'manifest_overall_against': dm['against']}
d = os.path.join(ROOT, 'runs', 'ND1')
p = os.path.join(d, 'ND1_DEDUPE_BY_SCOPE.json')
json.dump(out, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('written', p)
for q, v in out['pools'].items():
    print('%-5s vs released %.4f | vs other ND1 pools %.4f | exact dups %d/%d' % (
        q, v['max_sentence_jaccard_vs_released'], v['max_sentence_jaccard_vs_other_pools'],
        v['exact_duplicates_vs_released'], v['exact_duplicates_vs_other_pools']))
