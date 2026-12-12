# -*- coding: utf-8 -*-
"""S2c：民用校验规则 × 误差矩阵（在 heldout rand 臂上推导，规则不迁移旧表）。
候选规则（从金标约定 S2a/S2b + 预测误差推导）：
  vcap   删非引导动词 Capability（白名单=本语料推导 {提供,支持,具备,实现}）
  vcapO  同上但用旧军用白名单（含 拥有/包括，对照）
  num    Metric 纯名称预测向后补 数值（本语料金标约定=含数值全短语）
输出：各规则对错放/漏标/净 F1 的影响
用法：python s2_rule_matrix.py
"""
import os, sys, json, re, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from analyze_c1 import norm
from eval_v2 import load_batch, dedup, match_count, f1_of
from label_models import M4

WL_CIV = ['提供', '支持', '具备', '实现']
WL_OLD = ['提供', '支持', '具备', '实现', '拥有', '包括']
SPAN_LEAD = re.compile(r'(提供|支持|具备|实现|拥有|包括)[^，。；、：]{0,8}$')
CMP_NUM = re.compile(r'\s*(?:不低于|不超过|不少于|不高于|不大于|至少|至多|以内|以上|以下|为|等于|达到|约)?\s*[±~]?\d+(?:\.\d+)?(?:%|％|[\u4e00-\u9fa5A-Za-z/]{1,6})')


def prefix_verb(d, text, wl):
    t = norm(text)
    if SPAN_LEAD.search(t):
        return True
    for s in d['sentences']:
        ns = norm(s)
        start = 0
        while True:
            i = ns.find(t, start)
            if i < 0:
                break
            pre = re.split(r'[，。；、：]', ns[:i])[-1]
            if any(pre.endswith(v) for v in wl):
                return True
            start = i + 1
    return False


def metric_fill(d, text):
    """Metric 纯名称 → 在原文该位置向后补数值短语（金标约定含数值）。找不到返回原样。"""
    t = norm(text)
    if re.search(r'\d', t):
        return t
    for s in d['sentences']:
        ns = norm(s)
        i = ns.find(t)
        if i >= 0:
            m = CMP_NUM.match(ns, i + len(t))
            if m:
                return t + m.group(0)
    return t


def main():
    meta, A = load_batch('civ_heldout_rand.jsonl', os.path.join('CONCORD', 'civ_heldout.jsonl'), M4,
                         results_dir=os.path.join(HERE, '..', 'outputs', 'CONCORD'))
    MD = {d['id']: d for d in meta}
    G = {d['id']: set(dedup([(norm(e['text']), e['type']) for e in d['gold_entities']])) for d in meta}
    ms = [m for m in M4 if m in A]

    def apply(ents, q, rules):
        out = []
        for e in ents:
            t, ty = norm(e['text']), e['type']
            if 'vcap' in rules and ty == 'Capability' and not prefix_verb(MD[q], t, WL_CIV):
                continue
            if 'vcapO' in rules and ty == 'Capability' and not prefix_verb(MD[q], t, WL_OLD):
                continue
            if 'num' in rules and ty == 'Metric':
                t = metric_fill(MD[q], t)
            out.append((t, ty))
        return set(dedup(out))

    base_f, base_u, base_c = [], [], []
    print(f'{"配置":<22s} {"strict":>7s} {"Δ错放":>6s} {"Δ漏标":>6s}')
    rows = {}
    for name, rules in [('raw rand', set()), ('vcap(民用表)', {'vcap'}), ('vcapO(旧表)', {'vcapO'}),
                        ('num', {'num'}), ('vcap+num', {'vcap', 'num'})]:
        F = []
        spur = miss = 0
        for m in ms:
            for d in meta:
                q = d['id']
                p = apply(A[m][q]['entities'], q, rules)
                g = G[q]
                F.append(f1_of(match_count(p, g, 'strict'), len(p), len(g)))
                spur += len(p - g); miss += len(g - p)
        mu = sum(F) / len(F)
        rows[name] = round(mu, 4)
        print(f'{name:<22s} {mu:7.4f} {spur:>6d} {miss:>6d}')
    json.dump(rows, open(os.path.join(HERE, '..', 'runs', 'CONCORD', 'S2_RULE_MATRIX.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    print('S2_RULE_MATRIX.json 已出')


if __name__ == '__main__':
    main()
