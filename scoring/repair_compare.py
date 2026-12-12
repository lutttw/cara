# -*- coding: utf-8 -*-
"""修复方法对比 / 基线 / 消融总表（内存后处理链，统一口径）。
链组件（可任意组合，作用于"模型→文档→记录"的标注 dict）：
  v2c   方向规则：Capability 须紧贴引入动词（否则删除）
  r3    边界规范化：--r3 cap,num,tail,coord 的任意子集（子规则消融）
  vote  多数投票聚合：≥3/4 标注者共同抽取的项（朴素补救基线，生成虚拟标注者 "vote≥3"）
臂 = 标注文件 + 链。
用法：
  python repair_compare.py --docs pilot_docs.jsonl --models a,b,c,d D0c=rep_b0.jsonl B1=rep_b1.jsonl ...
  （对某臂追加链用 "文件|v2c|r3:cap,num,tail,coord"）
  python repair_compare.py --prereg heldout   # held-out 预注册判定（PREREG_REPAIR_CONFIRM.md）
"""
import sys, os, collections, argparse
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from analyze_c1 import norm
from eval_v2 import load_batch, eval_core
from rule_v2_eval import is_capability_by_rule
from normalize_boundary import normalize

M4 = ['qwen2.5-7b', 'qwen3-8b', 'llama3.1-8b', 'falcon3-7b']
RES = os.path.join(HERE, '..', 'results')

def chain_v2c(meta, A):
    MD = {d['id']: d for d in meta}
    B = {}
    for m, v in A.items():
        B[m] = {}
        for q, a in v.items():
            ents = [e for e in a['entities']
                    if not (e['type'] == 'Capability' and not is_capability_by_rule(MD[q], norm(e['text'])))]
            B[m][q] = dict(a, entities=ents)
    return B

def chain_r3(meta, A, rules):
    rules = set(rules) - {'opt'}
    MD = {d['id']: d for d in meta}
    B = {}
    for m, v in A.items():
        B[m] = {}
        for q, a in v.items():
            ents = []
            for e in a['entities']:
                ents.extend(normalize(e, MD[q], rules) if rules else [e])
            B[m][q] = dict(a, entities=ents)
    return B

def chain_vote(meta, A, k=3):
    """多数投票：每篇文档取被 ≥k 个标注者抽取的 (文本,类型) 项（文本取最短形式，降低边界差异造成的分裂）。"""
    V = {}
    for d in meta:
        cnt = collections.defaultdict(set); forms = collections.defaultdict(list)
        for m, v in A.items():
            a = v.get(d['id'])
            if not a:
                continue
            seen = set()
            for e in a['entities']:
                key = (norm(e['text']), e['type'])
                if key in seen:
                    continue
                seen.add(key); cnt[key].add(m); forms[key].append(e['text'])
        ents = [{'text': min(forms[key], key=len), 'type': key[1]} for key, ms in cnt.items() if len(ms) >= k]
        V[d['id']] = {'qid': d['id'], 'model': f'vote≥{k}', 'entities': ents, 'relations': []}
    return {f'vote≥{k}': V}

def summarize(tag, meta, A):
    r = eval_core(meta, A, name=tag)
    c = list(r['comp'].values())
    cap_pred = sum(v['cap_pred'] for v in c)
    s = dict(tag=tag, strict=r['acc_mean']['strict'], loose=r['acc_mean']['loose'],
             spur=sum(v['spur_all'] for v in c), bd=sum(v['boundary_all'] for v in c),
             miss=sum(v['miss_all'] - v['boundary_all'] for v in c),
             cap_spur=sum(v['cap_spur'] for v in c), cap_bd=sum(v['cap_boundary'] for v in c),
             cap_miss=sum(v['cap_miss'] - v['cap_boundary'] for v in c),
             cap_prec=(cap_pred - sum(v['cap_spur'] for v in c)) / cap_pred if cap_pred else 0.0,
             cut=sum(v['cut'] for v in c), n=sum(v['n'] for v in c),
             cons=r['cons']['strict']['max'], cons_mean=r['cons']['strict']['mean'],
             hci=r['cons']['strict'].get('hci', float('nan')))
    s['dev'] = s['spur'] + s['bd'] + s['miss']
    return s

COLS = [('strict', '严格正确率', '{:.3f}', 'diff'), ('loose', '宽松正确率', '{:.3f}', 'diff'),
        ('dev', '偏离合计', '{:d}', 'count'), ('spur', '错放', '{:d}', 'count'), ('bd', '边界偏移', '{:d}', 'count'),
        ('miss', '漏标', '{:d}', 'count'), ('cap_spur', 'Cap错放', '{:d}', 'count'), ('cap_bd', 'Cap边界', '{:d}', 'count'),
        ('cap_miss', 'Cap漏标', '{:d}', 'count'), ('cap_prec', 'Cap精确率', '{:.1%}', 'diff'),
        ('cut', '截断', '{:d}', 'count'), ('cons', '一致性', '{:.3f}', 'diff'), ('hci', '假一致指数', '{:+.3f}', 'diff')]

def show(rows):
    print('   ' + f'{"臂":<22s}' + ''.join(f'{nm:>9s}' for _, nm, _, _ in COLS))
    for r in rows:
        print('   ' + f'{r["tag"]:<22s}' + ''.join(f'{fmt.format(r[k]):>9s}' for k, _, fmt, _ in COLS))
    b = rows[0]
    for r in rows[1:]:
        cells = [(f'{r[k] / b[k] - 1:+.0%}' if b[k] else '—') if kind == 'count' else f'{r[k] - b[k]:+.3f}' for k, _, _, kind in COLS]
        print('   ' + f'{"  vs " + b["tag"]:<22s}' + ''.join(x[:9].rjust(9) for x in cells))

def load_arm(spec, docs, models):
    """spec = '文件' 或 '文件|v2c|r3:cap,num' 或 '文件|vote'。"""
    parts = spec.split('|')
    meta, A = load_batch(parts[0], docs, models)
    for step in parts[1:]:
        if step == 'v2c':
            A = chain_v2c(meta, A)
        elif step.startswith('r3'):
            A = chain_r3(meta, A, step[3:].split(',') if ':' in step else ['cap', 'num', 'tail', 'coord'])
        elif step.startswith('vote'):
            A = chain_vote(meta, A, int(step[4:].lstrip(':') or 3))
    return meta, A

def prereg(tag, docs, base_file):
    """预注册门判定：基线 → v2c + R3 全部。"""
    meta, A = load_batch(base_file, docs, M4)
    b = summarize(f'{tag} 基线 D0c', meta, A)
    meta2, A2 = load_batch(base_file, docs, M4)
    r = summarize(f'{tag} +v2c+R3', meta2, chain_r3(meta2, chain_v2c(meta2, A2), ['cap', 'num', 'tail', 'coord']))
    h1 = r['cap_spur'] / b['cap_spur'] if b['cap_spur'] else 0
    h2 = r['bd'] / b['bd'] if b['bd'] else 0
    h3a = r['strict'] - b['strict']; h3b = r['loose'] - b['loose']
    h4 = r['miss'] / b['miss'] - 1 if b['miss'] else 0
    show([b, r])
    print(f'   H1 方向修复  Cap错放残留率 {h1:.1%}  (门 ≤15%)  → {"PASS" if h1 <= 0.15 else "FAIL"}')
    print(f'   H2 边界修复  边界偏移残留率 {h2:.1%}  (门 ≤35%)  → {"PASS" if h2 <= 0.35 else "FAIL"}')
    print(f'   H3 净效应    Δ严格 {h3a:+.3f} (门 ≥+0.10)  Δ宽松 {h3b:+.3f} (门 ≥−0.02) → {"PASS" if (h3a >= 0.10 and h3b >= -0.02) else "FAIL"}')
    print(f'   H4 不引入新错 漏标变化 {h4:+.1%}  (门 ≤+15%) → {"PASS" if h4 <= 0.15 else "FAIL"}')
    return dict(h1=h1, h2=h2, h3a=h3a, h3b=h3b, h4=h4)

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--docs', default='pilot_docs.jsonl'); ap.add_argument('--models', default=','.join(M4))
    ap.add_argument('--prereg', default=None); ap.add_argument('arms', nargs='*')
    a = ap.parse_args()
    if a.prereg:
        if a.prereg == 'heldout':
            prereg('held-out', 'heldout_docs.jsonl', 'rep_ho_b0.jsonl')
        elif a.prereg == 'domain2':
            prereg('第二域', 'pilot_docs_domain2.jsonl', 'rep_dom2_b0.jsonl')
        sys.exit(0)
    ms = a.models.split(',')
    rows = []
    for spec in a.arms:
        tag, f = spec.split('=', 1)
        meta, A = load_arm(f, a.docs, ms)
        rows.append(summarize(tag, meta, A))
    show(rows)
