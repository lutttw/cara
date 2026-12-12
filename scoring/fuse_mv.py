# -*- coding: utf-8 -*-
"""Majority-vote fusion of the annotation team into a single delivered annotation (the
"deployable" configuration) + operand record for the fused row.

Fusion = r4_common.mv_fused: per document, an entity (or relation) is kept if at least
tau x n_annotators of the team extracted it (tau=0.3 fixed: >=2 of 4). The fused input is the
RAW output of the rand arm (no rule applied first) -- exactly the deployable row of
compute_acceptance_matrix.py and the F_r arm of the V18 confirmation run (both disclose the
rule-first variant separately).

Writes (NEW files only):
  outputs/CONCORD/civ_heldout_rand_fused.jsonl   one row per document: {qid, model:'mv', entities, relations}
  outputs/CONCORD/civ_pool_rand_fused.jsonl
  runs/CONCORD/FUSED_ROW_OPERANDS.json           the deployable row's decomposition for both
                                                 splits: before (MV on the unrevised D0 arm) and
                                                 after (MV on the rand arm), eta, guard, rho,
                                                 rel, tau sweep, disclosure variant (rule-first),
                                                 and the deviation decomposition of the fused row
                                                 under three documented pairing conventions.

用法：
  python scoring/fuse_mv.py                    # both splits, tau=0.3
  python scoring/fuse_mv.py --tau 0.3 --only heldout
"""
import os, sys, json, argparse, hashlib, collections

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOT = os.path.abspath(os.path.join(HERE, '..'))
from r4_common import (RES, RUNS, DOCS, ARMS, M4, load_batch, mv_fused, ent_stats, rel_stats,
                      dedup, num4)
from eval_v2 import match_count, _pair_ok
from analyze_c1 import norm
from detect_bench import match_pairs

SPLITS = ('heldout', 'pool')


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def load_split_meta(split):
    meta, _ = load_batch('civ_heldout_rand.jsonl', DOCS[split], M4, results_dir=RES)
    return meta


def write_fused(meta, fused, out_path):
    rows = []
    for d in meta:
        q = d['id']
        a = fused['mv'][q]
        rows.append(dict(qid=q, model='mv', entities=a['entities'], relations=a['relations']))
    with open(out_path, 'w', encoding='utf-8', newline='\n') as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')
    return len(rows)


def decomp_conventions(meta, fused):
    """Deviation decomposition of a fused annotation under three documented conventions.

    match_pairs  (released; detect_bench.match_pairs, used by r4_common.ent_stats):
        predictions are aligned one-to-one to deduplicated gold, strict pass first, then a
        loose pass; '错放'/spurious = unaligned predictions, '边界'/boundary = loose-only
        aligned predictions, omissions = unaligned gold items.
    gold_greedy   the mirror pairing: each gold item aligned to a prediction (strict-first);
        spurious = unaligned predictions, boundary = predictions aligned only loosely,
        omissions = unaligned gold.
    eval_core_set (eval_v2.eval_core counts): with ts/tl the greedy strict/loose match counts
        (gold NOT deduplicated here, exactly as eval_v2.eval_core scores it):
        spurious = |pred| - tl, boundary = tl - ts, omissions = |gold| - ts.
    """
    out = {}
    for name in ('match_pairs', 'gold_greedy', 'eval_core_set'):
        spur = bd = miss = 0
        for d in meta:
            q = d['id']
            a = fused['mv'][q]
            P = dedup([(norm(e['text']), e['type']) for e in a['entities']])
            if name == 'eval_core_set':
                G = [(norm(e['text']), e['type']) for e in d['gold_entities']]  # not deduped
                ts = match_count(P, G, 'strict')
                tl = match_count(P, G, 'loose')
                spur += len(P) - tl
                bd += tl - ts
                miss += len(G) - ts
                continue
            G = dedup([(norm(e['text']), e['type']) for e in d['gold_entities']])
            if name == 'match_pairs':
                labs, used = match_pairs(P, G)
                spur += labs.count('错放')
                bd += labs.count('边界')
                miss += len(G) - len(used)
            else:  # gold_greedy
                used_p = set()
                n_loose_aligned = 0
                for (gt, gx) in G:
                    hit_strict = hit_loose = None
                    for pi, (pt, px) in enumerate(P):
                        if pi in used_p:
                            continue
                        if _pair_ok(pt, px, gt, gx, 'strict'):
                            hit_strict = pi
                            break
                        if hit_loose is None and _pair_ok(pt, px, gt, gx, 'loose'):
                            hit_loose = pi
                    if hit_strict is not None:
                        used_p.add(hit_strict)
                    elif hit_loose is not None:
                        used_p.add(hit_loose)
                        n_loose_aligned += 1
                spur += len(P) - len(used_p)
                bd += n_loose_aligned
                miss += len(G) - len(used_p)   # gold items left unaligned by the pairing
        out[name] = dict(spur=spur, bd=bd, miss=miss, dev=spur + bd + miss)
    return out


def main():
    ap = argparse.ArgumentParser(description='Majority-vote fusion (deployable configuration) + fused-row operand record.')
    ap.add_argument('--tau', type=float, default=0.3, help='vote share threshold (default 0.3 = >=2 of 4 annotators; the value frozen in V18 and selected by the sweep in compute_acceptance_matrix.py)')
    ap.add_argument('--only', default=None, help='comma list: heldout,pool (default both)')
    a = ap.parse_args()
    tau = a.tau
    splits = a.only.split(',') if a.only else list(SPLITS)

    record = dict(script='scoring/fuse_mv.py', tau=tau,
                  fusion='r4_common.mv_fused majority vote on the RAW rand arm (rule not applied first); '
                         'rule-first variant disclosed separately',
                  note='The deployable fused row counts ONE annotation per document, so its S/B/O is not '
                       'comparable with the per-annotator rows (Table tab:abl note).',
                  splits={})
    for split in splits:
        meta = load_split_meta(split)
        ann_rand = ARMS[split][1][1]     # rand_raw
        ann_proto = ARMS[split][0][1]    # proto (D0)
        A_rand = load_batch(ann_rand, DOCS[split], M4, results_dir=RES)[1]
        A_proto = load_batch(ann_proto, DOCS[split], M4, results_dir=RES)[1]

        fused_rand, d_rand = mv_fused(meta, A_rand, tau)
        fused_d0, d_d0 = mv_fused(meta, A_proto, tau)

        s_after, _ = ent_stats(meta, fused_rand)
        s_before, _ = ent_stats(meta, fused_d0)
        s_after['rel'] = rel_stats(meta, fused_rand)['strict']
        s_before['rel'] = rel_stats(meta, fused_d0)['strict']
        # disclosure: fuse the rule-applied arm instead (requires scoring/apply_validation_rule.py to have run)
        rules_fn = os.path.join(RES, os.path.basename(ann_rand).replace('.jsonl', '_rules.jsonl'))
        s_rule_first = None
        if os.path.exists(rules_fn):
            A_rules = load_batch(os.path.basename(rules_fn), DOCS[split], M4, results_dir=RES)[1]
            fused_rules, _ = mv_fused(meta, A_rules, tau)
            s_rule_first, _ = ent_stats(meta, fused_rules)
            s_rule_first.pop('per_model', None)
        sweep = {}
        for thr in (0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8):
            _, dd = mv_fused(meta, A_rand, thr)
            sweep[str(thr)] = round(sum(dd.values()) / len(dd), 4)

        out_rel = os.path.join('outputs', 'CONCORD', f'civ_{split}_rand_fused.jsonl')
        out_path = os.path.join(ROOT, out_rel)
        assert not os.path.exists(out_path), f'refusing to overwrite existing output {out_path}'
        n_rows = write_fused(meta, fused_rand, out_path)

        entry = dict(
            split=split, n_docs=len(meta), n_annotators=len([m for m in M4 if m in A_rand]),
            tau=tau,
            output=dict(path=out_rel, sha256=sha256_file(out_path), rows=n_rows),
            inputs=dict(rand_raw=dict(path=os.path.join('outputs', 'CONCORD', ann_rand),
                                      sha256=sha256_file(os.path.join(RES, ann_rand))),
                        proto=dict(path=os.path.join('outputs', 'CONCORD', ann_proto),
                                   sha256=sha256_file(os.path.join(RES, ann_proto)))),
            before_mv_on_d0={k: v for k, v in s_before.items() if k != 'per_model'},
            after_mv_on_rand_raw={k: v for k, v in s_after.items() if k != 'per_model'},
            eta=round(s_after['dev'] / s_before['dev'], 4) if s_before['dev'] else None,
            strict_gain=round(s_after['strict'] - s_before['strict'], 4),
            tau_sweep_strict=sweep,
            fused_rule_first_disclosure=s_rule_first,
            decomposition_conventions=dict(
                printed_convention='match_pairs (detect_bench.match_pairs; strict-first one-to-one '
                                   'greedy pairing of predictions to deduplicated gold; omissions = '
                                   'unaligned gold items) — the convention behind Table tab:abl / '
                                   'CIV_ACCEPTANCE',
                **decomp_conventions(meta, fused_rand)),
        )
        record['splits'][split] = entry
        pr = entry['decomposition_conventions']
        print(f"== {split} ==  docs={len(meta)} tau={tau}")
        print(f"  before (MV on D0):        strict={s_before['strict']} dev={s_before['dev']} "
              f"(spur={s_before['spur']} bd={s_before['bd']} miss={s_before['miss']})")
        print(f"  after  (MV on rand_raw):  strict={s_after['strict']} dev={s_after['dev']} "
              f"(spur={s_after['spur']} bd={s_after['bd']} miss={s_after['miss']}) "
              f"eta={entry['eta']} guard={s_after['guard']}")
        print(f"  S/B/O of the fused row:   match_pairs={pr['match_pairs']}  gold_greedy={pr['gold_greedy']}  "
              f"eval_core_set={pr['eval_core_set']}")
        if s_rule_first:
            print(f"  disclosure rule-first:    strict={s_rule_first['strict']} dev={s_rule_first['dev']}")
        print(f"  -> {out_rel} ({n_rows} rows)")

    os.makedirs(RUNS, exist_ok=True)
    rec_path = os.path.join(RUNS, 'FUSED_ROW_OPERANDS.json')
    json.dump(record, open(rec_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'record -> runs/CONCORD/FUSED_ROW_OPERANDS.json')


if __name__ == '__main__':
    main()
