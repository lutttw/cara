# -*- coding: utf-8 -*-
"""Apply the validation rule (the "direction rule") to raw annotation outputs and write NEW files.

The rule is the vcap layer of the paper's three-layer repair: delete every Capability entity
whose normalized text is not led, at its occurrence in the document, by one of the whitelist
verbs WL_CIV = ['提供', '支持', '具备', '实现'] (and is not itself verb-led as a span).
Implementation is imported unchanged from the scoring package:
  s2_rule_matrix.prefix_verb / WL_CIV  (via analyze_c1.norm)
and every written file is verified pair-by-pair against `r4_common.vcap` applied to the same
input, so this script produces exactly the scoring-time rule that `compute_acceptance_matrix.py`
and `final_eval_civ.py` apply when they score a `*_rules` arm.

Outputs are NEW derived files (`*_rules.jsonl`); the script refuses to overwrite an existing
file. Row order, row fields and JSON encoding of the input are preserved; only the `entities`
list is filtered. SHA-256 of each input and output is recorded in
runs/CONCORD/APPLY_VALIDATION_RULE_RECORD.json.

Release defaults (repo-relative):
  outputs/CONCORD/civ_heldout_rand.jsonl  -> outputs/CONCORD/civ_heldout_rand_rules.jsonl   (docs data/CONCORD/civ_heldout.jsonl)
  outputs/CONCORD/civ_pool_rand.jsonl     -> outputs/CONCORD/civ_pool_rand_rules.jsonl      (docs data/CONCORD/civ_pool.jsonl)
  outputs/V18/v18_A_R.jsonl               -> outputs/V18/v18_A_R_rules.jsonl                (docs data/V18/v18_docs_all_280.jsonl restricted to batch A of runs/V18/V18_BATCH_MANIFEST.json)
  outputs/V18/v18_B_R.jsonl               -> outputs/V18/v18_B_R_rules.jsonl                (batch B)

用法：
  python scoring/apply_validation_rule.py                 # the four release defaults
  python scoring/apply_validation_rule.py --only heldout  # a single default job
  python scoring/apply_validation_rule.py --in F --docs D --out O [--models m1,m2]
                                                          # custom file (docs path is data/-relative)
"""
import os, sys, json, argparse, hashlib, collections

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOT = os.path.abspath(os.path.join(HERE, '..'))
from analyze_c1 import norm
from r4_common import vcap, WL_CIV
from s2_rule_matrix import prefix_verb

JOBS = {
    'heldout': dict(rel_in=os.path.join('outputs', 'CONCORD', 'civ_heldout_rand.jsonl'),
                    rel_docs=os.path.join('CONCORD', 'civ_heldout.jsonl'),
                    rel_out=os.path.join('outputs', 'CONCORD', 'civ_heldout_rand_rules.jsonl'),
                    batch=None),
    'pool': dict(rel_in=os.path.join('outputs', 'CONCORD', 'civ_pool_rand.jsonl'),
                 rel_docs=os.path.join('CONCORD', 'civ_pool.jsonl'),
                 rel_out=os.path.join('outputs', 'CONCORD', 'civ_pool_rand_rules.jsonl'),
                 batch=None),
    'v18_A': dict(rel_in=os.path.join('outputs', 'V18', 'v18_A_R.jsonl'),
                  rel_docs=os.path.join('V18', 'v18_docs_all_280.jsonl'),
                  rel_out=os.path.join('outputs', 'V18', 'v18_A_R_rules.jsonl'),
                  batch='A'),
    'v18_B': dict(rel_in=os.path.join('outputs', 'V18', 'v18_B_R.jsonl'),
                  rel_docs=os.path.join('V18', 'v18_docs_all_280.jsonl'),
                  rel_out=os.path.join('outputs', 'V18', 'v18_B_R_rules.jsonl'),
                  batch='B'),
}


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def read_meta(rel_docs, batch):
    """Docs meta (id, sentences, gold) from data/<rel_docs>; batch restricts to a V18 batch."""
    p = os.path.join(ROOT, 'data', rel_docs)
    meta = [json.loads(l) for l in open(p, encoding='utf-8')]
    if batch:
        man = json.load(open(os.path.join(ROOT, 'runs', 'V18', 'V18_BATCH_MANIFEST.json'), encoding='utf-8'))
        ids = set(man['batches'][batch]['ids'])
        meta = [d for d in meta if d['id'] in ids]
        assert len(meta) == 50, f'batch {batch}: expected 50 docs, got {len(meta)}'
    return meta


def read_ann(path, ids, models):
    """Annotation dict {model: {qid: row}}; same semantics as eval_v2.load_batch's loader."""
    A = collections.defaultdict(dict)
    for l in open(path, encoding='utf-8'):
        r = json.loads(l)
        if r['qid'] in ids and (not models or r['model'] in models):
            A[r['model']][r['qid']] = r
    return {m: dict(v) for m, v in A.items()}


def rule_one(meta, in_path, out_path, models):
    """Write the rule-applied copy of in_path to out_path; return a stats dict."""
    MD = {d['id']: d for d in meta}
    ids = {d['id'] for d in meta}
    ref = vcap(meta, read_ann(in_path, ids, models))   # reference application of the same rule

    n_rows = n_del = n_before = n_after = 0
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, 'w', encoding='utf-8', newline='\n') as fout:
        for l in open(in_path, encoding='utf-8'):
            r = json.loads(l)
            d = MD.get(r['qid'])
            assert d is not None, f"row qid {r['qid']!r} not in docs meta"
            ents = [e for e in r['entities']
                    if not (e['type'] == 'Capability' and not prefix_verb(d, norm(e['text']), WL_CIV))]
            n_before += len(r['entities'])
            n_del += len(r['entities']) - len(ents)
            n_after += len(ents)
            n_rows += 1
            r2 = dict(r)
            r2['entities'] = ents
            fout.write(json.dumps(r2, ensure_ascii=False) + '\n')
    # equivalence check against r4_common.vcap on the same input
    got = read_ann(out_path, ids, models)
    n_cmp = 0
    for m, v in ref.items():
        for q, a in v.items():
            assert q in got.get(m, {}), f'missing (model,qid) after rewrite: {m},{q}'
            assert got[m][q]['entities'] == a['entities'], f'rule mismatch vs r4_common.vcap at {m},{q}'
            n_cmp += 1
    return dict(rows=n_rows, entities_before=n_before, entities_deleted=n_del,
                entities_after=n_after, pairs_checked_vs_vcap=n_cmp)


def main():
    ap = argparse.ArgumentParser(description='Apply the validation rule (vcap) to raw annotation outputs; writes NEW files only.')
    ap.add_argument('--only', default=None, help='comma list of default jobs: heldout,pool,v18_A,v18_B')
    ap.add_argument('--in', dest='fin', default=None, help='custom input .jsonl (repo-relative or absolute)')
    ap.add_argument('--docs', dest='fdocs', default=None, help='docs .jsonl under data/ (e.g. CONCORD/civ_heldout.jsonl)')
    ap.add_argument('--out', dest='fout', default=None, help='custom output .jsonl (must not exist)')
    ap.add_argument('--models', default=None, help='comma list; default keeps every model in the input')
    a = ap.parse_args()
    models = a.models.split(',') if a.models else None

    if a.fin or a.fout:
        assert a.fin and a.fout and a.fdocs, '--in/--docs/--out go together'
        jobs = [dict(rel_in=a.fin, rel_docs=a.fdocs, rel_out=a.fout, batch=None)]
    else:
        only = a.only.split(',') if a.only else list(JOBS)
        jobs = [JOBS[k] for k in only]

    record = dict(script='scoring/apply_validation_rule.py',
                  rule='vcap: delete Capability entities not led by a WL_CIV verb (s2_rule_matrix.prefix_verb)',
                  wl_civ=WL_CIV, jobs=[])
    for j in jobs:
        in_path = j['rel_in'] if os.path.isabs(j['rel_in']) else os.path.join(ROOT, j['rel_in'])
        out_path = j['rel_out'] if os.path.isabs(j['rel_out']) else os.path.join(ROOT, j['rel_out'])
        assert os.path.exists(in_path), f'missing input {in_path}'
        assert not os.path.exists(out_path), f'refusing to overwrite existing output {out_path}'
        meta = read_meta(j['rel_docs'], j.get('batch'))
        print(f"[{os.path.basename(in_path)}] docs={len(meta)} rule=vcap WL_CIV={WL_CIV}")
        stats = rule_one(meta, in_path, out_path, models)
        entry = dict(input=j['rel_in'], input_sha256=sha256_file(in_path),
                     output=j['rel_out'], output_sha256=sha256_file(out_path),
                     docs_meta=j['rel_docs'], v18_batch=j.get('batch'), **stats)
        record['jobs'].append(entry)
        print(f"  rows={stats['rows']} entities {stats['entities_before']} -> {stats['entities_after']} "
              f"(deleted {stats['entities_deleted']}: Capability without leading verb)")
        print(f"  -> {j['rel_out']} sha256={entry['output_sha256'][:16]}... "
              f"(equivalence vs r4_common.vcap checked on {stats['pairs_checked_vs_vcap']} (model,doc) pairs)")
    rec_path = os.path.join(ROOT, 'runs', 'CONCORD', 'APPLY_VALIDATION_RULE_RECORD.json')
    os.makedirs(os.path.dirname(rec_path), exist_ok=True)
    json.dump(record, open(rec_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'record -> {os.path.relpath(rec_path, ROOT)}')


if __name__ == '__main__':
    main()
