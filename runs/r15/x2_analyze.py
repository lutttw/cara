# -*- coding: utf-8 -*-
"""X2 分析：从两个模型的盲判（judge）与独立抽取探针（probe）输出计算预注册的读数与判定。
只读 outputs/ 下的 JSONL 与 items.json；不调模型、不改任何输入。输出 X2_OPERANDS.json 与 X2_VERDICT.json。
用法：python x2_analyze.py [--dir 输出目录] [--models yi,minicpm] [--write]
判定规则逐字来自 X2_PREREG.md §6（主读数 = X2b 跨度层的合并备选份额）。"""
import io, json, os, sys, argparse, hashlib, datetime, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser()
ap.add_argument('--dir', default=os.path.join(HERE, 'outputs'))
ap.add_argument('--models', default='yi,minicpm')
ap.add_argument('--write', action='store_true')
ap.add_argument('--prereg-sha', default=None)
a = ap.parse_args()
items = json.load(io.open(os.path.join(HERE, 'items.json'), encoding='utf-8'))
by_id = {it['id']: it for it in items['items']}
norm = lambda s: ''.join(s.split())
models = a.models.split(',')
LO, HI = 0.40, 0.60           # 预注册 §6 的两个界


def rows(fn):
    p = os.path.join(a.dir, fn)
    if not os.path.isfile(p):
        return []
    return [json.loads(l) for l in io.open(p, encoding='utf-8') if l.strip()]


def share(num, den):
    return round(num / den, 4) if den else None


ops = {'generated_at': datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'), 'models': models, 'judge': {}, 'probe': {}, 'inputs': {}}
for m in models:
    J = rows('x2_judge_%s.jsonl' % m)
    ops['inputs']['x2_judge_%s.jsonl' % m] = hashlib.sha256(io.open(os.path.join(a.dir, 'x2_judge_%s.jsonl' % m), 'rb').read()).hexdigest() if J else None
    # ---------- X2b ----------
    seen, dedup = set(), []
    for r in J:
        if r['key'] in seen:
            continue
        seen.add(r['key']); dedup.append(r)
    b = {'n_rows': len(dedup), 'expected': 2 * len(items['items'])}
    for stratum in ('span', 'extract'):
        S = [r for r in dedup if r['stratum'] == stratum]
        valid = [r for r in S if r['choice'] in ('alt', 'decl')]
        n_alt = sum(1 for r in valid if r['choice'] == 'alt')
        d = {'n_judgements': len(S), 'n_valid': len(valid), 'n_invalid': len(S) - len(valid),
             'n_alt': n_alt, 'n_decl': len(valid) - n_alt, 'share_alt': share(n_alt, len(valid))}
        for order in ('alt_first', 'decl_first'):
            So = [r for r in valid if r['order'] == order]
            na = sum(1 for r in So if r['choice'] == 'alt')
            d['share_alt_' + order] = share(na, len(So))
            d['n_valid_' + order] = len(So)
        first = sum(1 for r in valid if r['first'] == 'first')
        d['share_first_position'] = share(first, len(valid))
        cons = collections.Counter()
        per_item = collections.defaultdict(dict)
        for r in valid:
            per_item[r['item']][r['order']] = r['choice']
        for it, o in per_item.items():
            if len(o) == 2:
                cons['both_alt' if set(o.values()) == {'alt'} else 'both_decl' if set(o.values()) == {'decl'} else 'inconsistent'] += 1
        d['item_level'] = dict(cons)
        d['by_type'] = {t: {'n_valid': sum(1 for r in valid if by_id[r['item']]['type'] == t),
                            'share_alt': share(sum(1 for r in valid if by_id[r['item']]['type'] == t and r['choice'] == 'alt'), sum(1 for r in valid if by_id[r['item']]['type'] == t))}
                        for t in sorted({by_id[r['item']]['type'] for r in valid})}
        multi = {'X2-01', 'X2-11', 'X2-20', 'X2-44'}
        if stratum == 'span':
            Sm = [r for r in valid if r['item'] not in multi]
            d['share_alt_excluding_multi_gold_items'] = share(sum(1 for r in Sm if r['choice'] == 'alt'), len(Sm))
            d['n_valid_excluding_multi_gold_items'] = len(Sm)
        b[stratum] = d
    # ---------- X2a ----------
    P = {r['doc']: r for r in rows('x2_probe_%s.jsonl' % m)}
    pj = os.path.join(a.dir, 'x2_probe_%s.jsonl' % m)
    ops['inputs']['x2_probe_%s.jsonl' % m] = hashlib.sha256(io.open(pj, 'rb').read()).hexdigest() if P else None
    probe = {'n_docs': len(P), 'expected_docs': len({it['doc'] for it in items['items']}),
             'n_docs_truncated': sum(1 for r in P.values() if r.get('truncated')),
             'n_docs_empty': sum(1 for r in P.values() if not r['parsed']),
             'entities_per_doc_mean': round(sum(len(r['parsed']) for r in P.values()) / max(1, len(P)), 2),
             'share_in_doc': share(sum(sum(e['in_doc'] for e in r['parsed']) for r in P.values()), max(1, sum(len(r['parsed']) for r in P.values())))}
    for label, same_type in (('same_type', True), ('any_type', False)):
        c = collections.Counter()
        for it in items['items']:
            r = P.get(it['doc'])
            outs = [] if r is None else [e for e in r['parsed'] if (not same_type or e['type'] == it['type'])]
            texts = {norm(e['text']) for e in outs}
            if it['stratum'] == 'span':
                has_a, has_d = norm(it['alt_text']) in texts, norm(it['decl_text']) in texts
                c['alt_only' if has_a and not has_d else 'decl_only' if has_d and not has_a else 'both' if has_a and has_d else 'neither'] += 1
            else:
                c['extracted' if norm(it['alt_text']) in texts else 'not_extracted'] += 1
        n_span = sum(c[k] for k in ('alt_only', 'decl_only', 'both', 'neither'))
        probe[label] = {'span_items': {k: c[k] for k in ('alt_only', 'decl_only', 'both', 'neither')},
                        'share_alt_among_decisive_span_items': share(c['alt_only'], c['alt_only'] + c['decl_only']),
                        'share_any_alt_span_items': share(c['alt_only'] + c['both'], n_span),
                        'extract_items': {'extracted': c['extracted'], 'not_extracted': c['not_extracted']}}
    ops['judge'][m] = b
    ops['probe'][m] = P and probe

# ---------- 判定（预注册 §6）：X2b 跨度层、合并（两种顺序合在一起）的备选份额 ----------
ver = {'rule': 'per model s = share_alt of X2b span stratum, pooled over both orders; both models >= 0.60 -> supported; both <= 0.40 -> not_supported; otherwise undetermined; an order on the other side of 0.50 makes that model undetermined; more than 10% invalid judgements make a model unusable', 'per_model': {}, 'outcome': None}
states = []
for m in models:
    b = ops['judge'][m]
    s = b.get('span', {}).get('share_alt')
    st = {'share_alt_pooled': s, 'share_alt_alt_first': b.get('span', {}).get('share_alt_alt_first'), 'share_alt_decl_first': b.get('span', {}).get('share_alt_decl_first'),
          'n_valid': b.get('span', {}).get('n_valid'), 'n_expected': b.get('expected'), 'complete': b.get('n_rows') == b.get('expected')}
    sp = b.get('span', {})
    if not s or sp['n_valid'] == 0 or sp['n_invalid'] > 0.10 * sp['n_judgements'] or not st['complete']:
        st['state'] = 'unusable'
    else:
        orders = [sp['share_alt_alt_first'], sp['share_alt_decl_first']]
        if (s >= HI) and all(o is not None and o > 0.5 for o in orders):
            st['state'] = 'supported'
        elif (s <= LO) and all(o is not None and o < 0.5 for o in orders):
            st['state'] = 'not_supported'
        else:
            st['state'] = 'undetermined'
    ver['per_model'][m] = st
    states.append(st['state'])
if len(states) == 2 and states[0] == states[1] and states[0] in ('supported', 'not_supported'):
    ver['outcome'] = states[0]
else:
    ver['outcome'] = 'undetermined'
ver['consequence'] = {'supported': 'the alternative convention keeps its co-primary standing; the text states that two independent models preferred the team spans on a majority of the span items',
                      'not_supported': 'the alternative convention is reported as a sensitivity reading (Table S28 caption and notes, Section 5.2)',
                      'undetermined': 'equal standing kept; the split is reported'}[ver['outcome']]
ops['verdict_inputs'] = {'lo': LO, 'hi': HI}
out_o, out_v = os.path.join(HERE, 'X2_OPERANDS.json'), os.path.join(HERE, 'X2_VERDICT.json')
if a.write:
    json.dump(ops, io.open(out_o, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    json.dump(ver, io.open(out_v, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(json.dumps({'judge': {m: {k: v for k, v in ops['judge'][m].items() if k in ('n_rows', 'span', 'extract')} for m in models},
                  'probe': ops['probe'], 'verdict': ver}, ensure_ascii=False, indent=1)[:6000])
print('written' if a.write else 'dry run (no files written)')
