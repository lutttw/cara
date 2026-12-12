# -*- coding: utf-8 -*-
"""民用复现池分析（队列 10 产物）：civ_pool 180 篇，D0 与 rand 两臂。
读数：①D0/rand(+vcap) strict+CI ②rand 与留出集读数差（预注册复现判据 ≤0.03）
输出 runs/CONCORD/CIV_POOL_CONFIRM.json
用法：python analyze_civ_pool.py
（发布副本说明：仅路径改动——标注输出取 outputs/CONCORD/，语料取 data/CONCORD/，记录写 runs/CONCORD/；
其余与作者源文件逐字节一致，见 scoring/RELEASE_NOTES_MODULES.md。）
"""
import os, sys, json
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from eval_v2 import load_batch, dedup
from analyze_c1 import norm
from label_models import M4, boot_ci, paired_boot, num
from s2_rule_matrix import prefix_verb, WL_CIV


def apply_vcap(meta, A):
    MD = {d['id']: d for d in meta}
    B = {}
    for m, v in A.items():
        B[m] = {}
        for q, a in v.items():
            ents = [e for e in a['entities']
                    if not (e['type'] == 'Capability' and not prefix_verb(MD[q], norm(e['text']), WL_CIV))]
            B[m][q] = dict(a, entities=ents)
    return B


def docf1(meta, A):
    G = {d['id']: set(dedup([(norm(e['text']), e['type']) for e in d['gold_entities']])) for d in meta}
    D = {}
    for m, v in A.items():
        for q, a in v.items():
            p = set(dedup([(norm(e['text']), e['type']) for e in a['entities']]))
            g = G[q]
            D[(m, q)] = 2 * len(p & g) / (len(p) + len(g)) if (p or g) else 1.0
    return D


def stats(name, meta, A, d_all, extra=''):
    per = {}
    for m in A:
        vals = [v for (mm, q), v in d_all.items() if mm == m]
        per[m] = sum(vals) / len(vals)
    mean = sum(per.values()) / len(per)
    ci = boot_ci(sorted(d_all.values()))
    r = {'strict': round(mean, 4), 'per_model': {k: round(v, 4) for k, v in per.items()},
         'ci': {k: num(v) for k, v in ci.items()}}
    print(f"{name}: strict={mean:.4f} [{ci['lo']:.4f},{ci['hi']:.4f}]{extra}")
    return r


def main():
    out = {}
    OUTD = os.path.join(HERE, '..', 'outputs', 'CONCORD')   # release: annotation .jsonl inputs live in outputs/CONCORD
    meta_h, A_h = load_batch('civ_heldout_rand.jsonl', os.path.join('CONCORD', 'civ_heldout.jsonl'), M4,
                             results_dir=OUTD)
    Dh = docf1(meta_h, A_h)

    meta, A = load_batch('civ_pool_d0.jsonl', os.path.join('CONCORD', 'civ_pool.jsonl'), M4, results_dir=OUTD)
    d0 = docf1(meta, A)
    out['pool_d0'] = stats('pool_d0', meta, A, d0)

    meta2, A2 = load_batch('civ_pool_rand.jsonl', os.path.join('CONCORD', 'civ_pool.jsonl'), M4, results_dir=OUTD)
    d2 = docf1(meta2, A2)
    out['pool_rand'] = stats('pool_rand', meta2, A2, d2)

    Ar = apply_vcap(meta2, A2)
    d2r = docf1(meta2, Ar)
    out['pool_rand_vcap'] = stats('pool_rand_vcap', meta2, Ar, d2r)

    # 复现差：池与留出为不相交文档集 → 双样本 bootstrap（各自重采样后求均值差）
    import random
    hv = list(Dh.values())
    rng = random.Random(20261130)
    for nm, dd in (('pool_rand', d2), ('pool_rand_vcap', d2r)):
        pv = list(dd.values())
        diffs = []
        for _ in range(1000):
            a = sum(rng.choice(hv) for _ in hv) / len(hv)
            b = sum(rng.choice(pv) for _ in pv) / len(pv)
            diffs.append(b - a)
        diffs.sort()
        r = dict(mean=sum(diffs) / len(diffs), lo=diffs[24], hi=diffs[975])
        out[nm]['replication_diff'] = {k: num(v) for k, v in r.items()}
        print(f"  {nm} − heldout_rand: {r['mean']:+.4f} [{r['lo']:+.4f},{r['hi']:+.4f}]")

    json.dump(out, open(os.path.join(HERE, '..', 'runs', 'CONCORD', 'CIV_POOL_CONFIRM.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    print('runs/CONCORD/CIV_POOL_CONFIRM.json 已出')


if __name__ == '__main__':
    main()
