# -*- coding: utf-8 -*-
"""规则 v2（引导动词白名单）修复的零成本评估：对任意已有输出文件，比较规则过滤前后的去重口径指标。
规则：Capability 实体在原文首次出现处，其前缀（最近一个逗号/句号/分号之后）必须以 提供|支持|具备|实现|拥有|包括 结尾。
用法：python rule_v2_eval.py <ann.jsonl> [docs.jsonl] [--models a,b]
"""
import json, os, sys, re, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from analyze_c1 import norm, match_set

WL = re.compile(r'(提供|支持|具备|实现|拥有|包括)$')

SPAN_LEAD = re.compile(r'(提供|支持|具备|实现|拥有|包括)[^，。；、：]{0,8}$')

def is_capability_by_rule(d, text):
    """v2c：①文中任一出现处紧贴引入动词；或 ②span 自身以引入动词引导（模型把动宾短语整体当 span 的边界过宽情形）。
    两者皆否 → 判为非能力。"""
    t = norm(text)
    if SPAN_LEAD.search(t):
        return True
    if not t:
        return False
    for s in d['sentences']:
        ns = norm(s)
        start = 0
        while True:
            i = ns.find(t, start)
            if i < 0:
                break
            if WL.search(re.split(r'[，。；、：]', ns[:i])[-1]):
                return True
            start = i + 1
    return False

def evaluate(docs_path, ann_path, models=None):
    meta = [json.loads(l) for l in open(os.path.join(HERE, '..', 'data', docs_path), encoding='utf-8')]
    ids = {d['id'] for d in meta}
    A = collections.defaultdict(dict)
    for l in open(ann_path, encoding='utf-8'):
        r = json.loads(l)
        if r['qid'] in ids and (not models or r['model'] in models):
            A[r['model']][r['qid']] = r
    b = a = mb = ma = rg = rb = 0
    fb = fa = 0.0
    n = 0
    for m in sorted(A):
        for d in meta:
            x = A[m].get(d['id'])
            if not x:
                continue
            raw = list(dict.fromkeys((norm(e['text']), e['type']) for e in x['entities']))
            g_all = [(norm(e['text']), e['type']) for e in d['gold_entities']]
            ug, up = match_set(raw, g_all)
            for pi, p in enumerate(raw):
                if p[1] == 'Capability' and not is_capability_by_rule(d, p[0]):
                    if pi in up:
                        rg += 1
                    else:
                        rb += 1
            keep = [p for p in raw if not (p[1] == 'Capability' and not is_capability_by_rule(d, p[0]))]
            for pred, k in ((raw, 'b'), (keep, 'a')):
                u2, p2 = match_set(pred, g_all)
                sp = sum(1 for pi, q in enumerate(pred) if pi not in p2 and q[1] == 'Capability')
                ms = sum(1 for gi, g in enumerate(g_all) if gi not in u2 and g[1] == 'Capability')
                tp = len(u2)
                P = tp / len(pred) if pred else 0
                R = tp / len(g_all) if g_all else 0
                f = 2 * P * R / (P + R) if P + R else 0
                if k == 'b':
                    b += sp; mb += ms; fb += f
                else:
                    a += sp; ma += ms; fa += f
            n += 1
    print(f'{os.path.basename(ann_path)} [{docs_path}] 规则v2: 前 错放{b} 漏标{mb} 占比{100*b/(b+mb):.1f}% F1{fb/n:.3f}'
          f' | 后 错放{a} 漏标{ma} 占比{100*a/(a+ma) if a+ma else 0:.1f}% F1{fa/n:.3f}'
          f' | 残留率{100*a/b if b else 0:.0f}% | 删错放{rb} 误删正确{rg} | n={n}')
    return b, a, mb, ma

if __name__ == '__main__':
    args = [x for x in sys.argv[1:] if not x.startswith('--')]
    docs = args[1] if len(args) > 1 else 'pilot_docs.jsonl'
    models = None
    if '--models' in sys.argv:
        models = sys.argv[sys.argv.index('--models') + 1].split(',')
    p = args[0]
    if not os.path.exists(p):
        p = os.path.join(HERE, '..', 'results', p)
    evaluate(docs, p, models)
