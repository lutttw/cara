# -*- coding: utf-8 -*-
"""修复 R3：边界规范化（确定性后处理）。五个子规则，可单独开关做消融。
  cap   Capability 去掉"系统应提供/支持/具备/实现"前缀（主语+引导动词被并入 span）
  num   Metric 纯数值短语向前扩展到所属指标短语（取所在子句最后一个"的"之后的中心语）
  tail  去掉约定位尾缀：Domain 的"任务场景"、Condition 的"条件"（原文为"在…条件下/…任务场景"）
  coord 并列拆分：Object/Metric 的"A与B""A和B""A、B"拆为两个实体
  opt   空操作（对照）
用法：python normalize_boundary.py <in.jsonl> <out.jsonl> [docs.jsonl] [--rules cap,num,tail,coord]
"""
import json, os, sys, re, argparse
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from analyze_c1 import norm

NUM = re.compile(r'^[±±]?\d+(?:\.\d+)?\s*(?:%|％|毫秒|秒|分钟|小时|天|米|公里|千米|条|次|个|GB|MB|TB|KB|℃|度|Hz|kHz|MHz|GHz|倍|张|路|架|辆|艘)$')
CAP_PREFIX = re.compile(r'^(?:本?系统|该系统|系统)?(?:应当?|还需?|还应|必须|可|能够)*(?:提供|支持|具备|实现)')
SEP = re.compile(r'[，。；、：,;:]')
TAILS = {'Domain': '任务场景', 'Condition': '条件'}
COORD = re.compile(r'(与|和|及|、)')
CMP_NUM = re.compile(r'\s*(?:不低于|不超过|不少于|不高于|不大于|至少|至多|以内|以上|以下|为|等于|达到|约)?\s*[±~]?\d+(?:\.\d+)?(?:%|％|[\u4e00-\u9fa5A-Za-z/]{1,6})')

def clause_after_de(sentence, start, value):
    """从句子 start 位置向前取到最近分隔符，取该子句最后一个"的"之后的中心语，再接回数值短语本身。"""
    seg = sentence[:start]
    last_sep = max([m.end() for m in SEP.finditer(seg)] or [0])
    clause = sentence[last_sep:start]
    return clause.split('的')[-1] + value

def normalize(e, d, rules):
    """返回替换该实体的实体列表（可能为多个）。"""
    t = norm(e['text']); ty = e['type']
    if not t:
        return [e]
    if 'cap' in rules and ty == 'Capability':
        t2 = CAP_PREFIX.sub('', t, count=1)
        if len(t2) >= 2:
            t = t2
    if 'num' in rules and ty == 'Metric':
        for s in d['sentences']:
            ns = norm(s); i = ns.find(t)
            if i < 0:
                continue
            if NUM.match(t):
                # 纯数值短语（少数）：向前扩展到所属指标短语
                cand = clause_after_de(ns, i, t)
                if 4 <= len(cand) <= 24 and cand != t:
                    t = cand
            else:
                # 指标名（多数）：向后补齐"比较词+数值+单位"
                m = CMP_NUM.match(ns, i + len(t))
                if m:
                    t = t + m.group(0)
            break
    if 'tail' in rules and ty in TAILS and t.endswith(TAILS[ty]) and len(t) - len(TAILS[ty]) >= 2:
        t = t[:-len(TAILS[ty])]
    if 'coord' in rules and ty in ('Object', 'Metric'):
        parts = [p for p in COORD.split(t) if len(p) >= 2]
        if 2 <= len(parts) <= 3:
            return [dict(e, text=p) for p in parts]
    return [dict(e, text=t)]

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('src'); ap.add_argument('dst'); ap.add_argument('docs', nargs='?', default='pilot_docs.jsonl')
    ap.add_argument('--rules', default='cap,num,tail,coord')
    a = ap.parse_args()
    rules = set(a.rules.split(',')) - {'opt'}
    rd = os.path.join(HERE, '..', 'results')
    src = a.src if os.path.isabs(a.src) or os.path.exists(a.src) else os.path.join(rd, a.src)
    dst = a.dst if os.path.isabs(a.dst) else os.path.join(rd, a.dst)
    meta = {json.loads(l)['id']: json.loads(l) for l in open(os.path.join(HERE, '..', 'data', a.docs), encoding='utf-8')}
    n_in = n_out = n_split = 0
    with open(dst, 'w', encoding='utf-8') as f:
        for l in open(src, encoding='utf-8'):
            r = json.loads(l)
            d = meta.get(r['qid'])
            if d is None or not rules:
                f.write(l); continue
            ents = []
            for e in r['entities']:
                out = normalize(e, d, rules)
                if len(out) > 1:
                    n_split += 1
                ents.extend(out)
            n_in += len(r['entities']); n_out += len(ents)
            r2 = dict(r); r2['entities'] = ents
            f.write(json.dumps(r2, ensure_ascii=False) + '\n')
    print(f'{os.path.basename(dst)} [规则 {sorted(rules)}]: 实体 {n_in}→{n_out}（并列拆分 {n_split} 处）')

if __name__ == '__main__':
    main()
