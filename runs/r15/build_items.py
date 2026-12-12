# -*- coding: utf-8 -*-
"""X2 条目表（只读发布件，确定性构造）：56 个争议项 → 文档、类型、所在句、按发布记录的替换规则找到的同类型重叠金标。
输出 items.json 到本实验目录；输入文件的 sha256 写进输出，供预注册引用。"""
import io, json, os, sys, hashlib, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
REL = os.environ.get('CARA_RELEASE') or os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))   # 包根：环境变量，或“本脚本位于 <包根>/runs/r15/”
assert os.path.isfile(os.path.join(REL, 'data', 'CONCORD', 'civ_heldout.jsonl')), 'release root not found: set CARA_RELEASE'
OUT = os.path.dirname(os.path.abspath(__file__))
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
p_held = os.path.join(REL, 'data', 'CONCORD', 'civ_heldout.jsonl')
p_anchor = os.path.join(REL, 'outputs', 'CONCORD', 'civ_validity_anchor.jsonl')
held = {json.loads(l)['id']: json.loads(l) for l in io.open(p_held, encoding='utf-8') if l.strip()}
anchor = [json.loads(l) for l in io.open(p_anchor, encoding='utf-8') if l.strip()]
ctrl = [r for r in anchor if r['key'].startswith('ctrl:')]


def norm(t):
    return ''.join(t.split())          # 与评分约定一致的最小归一：去空白


items = []
for r in ctrl:
    body, text, typ = r['key'][5:].rsplit('|', 1)[0], None, None
    doc, text = body.rsplit(':', 1)
    typ = r['typ']
    d = held[doc]
    gold = d['gold_entities'] if isinstance(d['gold_entities'], list) else json.loads(d['gold_entities'])
    nt = norm(text)
    overl = [g for g in gold if g['type'] == typ and g['text'] != text and len(g['text']) >= 2
             and (nt in norm(g['text']) or norm(g['text']) in nt)]
    sents = [i for i, s in enumerate(d['sentences']) if text in s]
    kind = ('gold_inside_item' if any(norm(g['text']) in nt for g in overl) else
            'item_inside_gold' if any(nt in norm(g['text']) for g in overl) else 'no_overlap')
    # 声明一侧的候选：优先取与争议项同句的首现金标；否则取第一个
    same_sent = [g for g in overl if g.get('first_sent') in sents]
    decl_text = (same_sent or overl)[0]['text'] if overl else None
    items.append({'id': 'X2-%02d' % (len(items) + 1), 'doc': doc, 'domain': d['domain'], 'type': typ, 'alt_text': text,
                  'decl_text': decl_text,
                  'decl_all': [g['text'] for g in overl], 'kind': kind,
                  'stratum': 'span' if overl else 'extract',
                  'sent_idx': sents, 'sentence': d['sentences'][sents[0]] if sents else None,
                  'n_sent': len(d['sentences']), 'len_item': len(text), 'len_decl': len(decl_text) if decl_text else None})
print('items:', len(items))
print('by kind:', dict(collections.Counter(i['kind'] for i in items)))
print('by type:', dict(collections.Counter(i['type'] for i in items)))
print('distinct docs:', len({i['doc'] for i in items}))
print('sentence not found:', sum(1 for i in items if i['sentence'] is None))
print('multiple overlapping gold:', [(i['alt_text'], i['decl_all']) for i in items if len(i['decl_all']) > 1][:8])
print('no overlap:', [(i['alt_text'], i['type']) for i in items if i['kind'] == 'no_overlap'])
for i in items[:10] + items[25:30] + items[50:56]:
    print('  [%s] %-9s alt=%-14s decl=%-14s | %s' % (i['kind'][:5], i['type'], i['alt_text'], i['decl_text'], (i['sentence'] or '')[:60]))
json.dump({'inputs': {'data/CONCORD/civ_heldout.jsonl': sha(p_held), 'outputs/CONCORD/civ_validity_anchor.jsonl': sha(p_anchor)},
           'rule': 'same-type gold entity g with g != item, containment in either direction after whitespace removal, len(g) >= 2 (as R10_E6_CONVENTION_OPERANDS.json alternative_convention.rule)',
           'items': items}, io.open(os.path.join(OUT, 'items.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('written items.json')
