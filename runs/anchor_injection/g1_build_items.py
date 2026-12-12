# -*- coding: utf-8 -*-
"""G1 建条目（不调用任何模型）：从发布包只读副本解析原锚定的 176 个条目，并为其中 120 条金标各机械构造一个注入缺陷
（D1 类型替换 / D2 边界扰动 / D3 虚构跨度，各 40 条），全部条目按固定种子混洗后写 g1_items.jsonl 与 G1_ITEMS_SPEC.json。
输入只读：outputs/CONCORD/civ_validity_anchor.jsonl、data/CONCORD/civ_heldout.jsonl。
用法：python g1_build_items.py"""
import io, os, re, sys, json, random, hashlib, datetime, unicodedata, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import g1_prompts as P

ROOT = os.path.dirname(os.path.dirname(HERE))          # repository root (this file sits two levels below it)
REL = ROOT
SRC_ANCHOR = os.path.join(REL, 'outputs', 'CONCORD', 'civ_validity_anchor.jsonl')
SRC_DOCS = os.path.join(REL, 'data', 'CONCORD', 'civ_heldout.jsonl')
SEED = 20261209                 # 只管缺陷构造的抽样与条目顺序，不涉及任何语料生成
N_PER = 40


def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()


def log(msg):
    with open(os.path.join(HERE, 'G1_ACCESS_LOG.txt'), 'a', encoding='utf-8', newline='\n') as f:
        f.write('%s %s\n' % (datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'), msg))


def is_word(ch):
    return unicodedata.category(ch)[0] in ('L', 'N')


rows = [json.loads(l) for l in io.open(SRC_ANCHOR, encoding='utf-8')]
assert len(rows) == 176, len(rows)
docs = {}
for l in io.open(SRC_DOCS, encoding='utf-8'):
    d = json.loads(l)
    docs[d['id']] = d
items = []
for r in rows:
    grp, rest = r['key'].split(':', 1)
    qid, rest = rest.split(':', 1)
    text, typ = rest.rsplit('|', 1)
    assert qid in docs, qid
    items.append({'item_id': 'G1-%s-%03d' % (grp.upper(), sum(1 for x in items if x['arm'] == grp) + 1), 'arm': grp,
                  'defect': None, 'rule': 'intact', 'qid': qid, 'text': text, 'typ': typ,
                  'orig_ds': r['ds'], 'orig_glm': r['glm']})
A = [x for x in items if x['arm'] == 'gold']
B = [x for x in items if x['arm'] == 'ctrl']
assert len(A) == 120 and len(B) == 56, (len(A), len(B))
rng = random.Random(SEED)
order = list(A)
rng.shuffle(order)


def gold_texts(d):
    return [g['text'] for g in d['gold_entities']]


def stripped_sentences(d):
    return [''.join(s.split()) for s in d['sentences']]


ACTION_TYPES = ['Capability', 'Metric']                                   # 动作类
THING_TYPES = ['Object', 'Condition', 'Domain', 'System', 'Platform']     # 事物类


def make_type_swap(base, d):
    """跨类替换：动作类（Capability / Metric）换成事物类之一，事物类换成动作类之一；跨度不变。"""
    typ = base['typ']
    pool = THING_TYPES if typ in ACTION_TYPES else ACTION_TYPES
    new_typ = rng.choice(pool)
    return base['text'], new_typ, 'type_swap'


def make_boundary_shift(base, d):
    """向外扩一个字符（或退化为删一个字符）。合法性：边界字符是字母/数字；新串不等于、也不完整包含本文档的任何其他金标。"""
    text, typ = base['text'], base['typ']
    others = [g for g in gold_texts(d) if g != text and len(g) >= 2]
    ss = stripped_sentences(d)
    hit = next((i for i, s in enumerate(ss) if text in s), None)
    if hit is None:
        return None, None, 'unresolved'
    s = ss[hit]
    pos = s.find(text)
    n = len(text)
    sides = ['right', 'left'] if rng.random() < 0.5 else ['left', 'right']

    def ok(new):
        return not any(g == new or (g in new and len(new) - len(g) <= 2) for g in others)

    for side in sides:
        if side == 'right' and pos + n < len(s) and is_word(s[pos + n]):
            new = s[pos:pos + n + 1]
            if ok(new):
                return new, typ, 'extend_right'
        if side == 'left' and pos > 0 and is_word(s[pos - 1]):
            new = s[pos - 1:pos + n]
            if ok(new):
                return new, typ, 'extend_left'
    for side in sides:                                   # 退化：删一端的字符
        if side == 'right' and n >= 3 and is_word(s[pos + n - 1]):
            new = s[pos:pos + n - 1]
            if len(new) >= 2 and not any(g == new for g in others):
                return new, typ, 'truncate_right'
        if side == 'left' and n >= 3 and is_word(s[pos]):
            new = s[pos + 1:pos + n]
            if len(new) >= 2 and not any(g == new for g in others):
                return new, typ, 'truncate_left'
    return None, None, 'unresolved'


def make_spurious_span(base, d):
    """同文档中 2–6 字的连续子串，全为字母/数字，与任一金标跨度的任何出现无字符重叠，也不是金标的子串或超串。"""
    typ = base['typ']
    golds = gold_texts(d)
    ss = stripped_sentences(d)
    for _ in range(400):
        i = rng.randrange(len(ss))
        s = ss[i]
        if len(s) < 3:
            continue
        occ = []
        for g in golds:
            st = 0
            while True:
                k = s.find(g, st)
                if k < 0:
                    break
                occ.append((k, k + len(g)))
                st = k + 1
        L = rng.randint(2, min(6, len(s)))
        st = rng.randrange(0, len(s) - L + 1)
        sub = s[st:st + L]
        if not all(is_word(c) for c in sub):
            continue
        if any(st < b and a < st + L for a, b in occ):
            continue
        if any(g in sub or (sub in g and sub != g) for g in golds):
            continue
        return sub, typ, 'spurious_span'
    return None, None, 'unresolved'


MAKERS = [('D1', make_type_swap), ('D2', make_boundary_shift), ('D3', make_spurious_span)]
new_items = []
rule_counts = collections.Counter()
for k, base in enumerate(order):
    code, maker = MAKERS[k // N_PER]
    assert code == MAKERS[min(k // N_PER, 2)][0]
    text, typ, rule = maker(base, d=docs[base['qid']])
    rule_counts[(code, rule)] += 1
    if rule == 'unresolved':
        continue
    new_items.append({'item_id': 'G1-C%03d' % (len(new_items) + 1), 'arm': 'inj', 'defect': code, 'rule': rule,
                      'qid': base['qid'], 'text': text, 'typ': typ, 'orig_ds': None, 'orig_glm': None,
                      'base_item': base['item_id']})
allitems = items + new_items
rng.shuffle(allitems)
for k, x in enumerate(allitems):
    x['order'] = k
with open(os.path.join(HERE, 'g1_items.jsonl'), 'w', encoding='utf-8', newline='\n') as f:
    for x in allitems:
        f.write(json.dumps(x, ensure_ascii=False) + '\n')

spec = {
    'experiment': 'G1_anchor_injection', 'built_at': datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
    'seed': SEED, 'n_items': len(allitems),
    'arms': {'A_intact_gold': len(A), 'B_control': len(B),
             'C_injected': dict(collections.Counter(x['defect'] for x in new_items))},
    'rules_by_defect': {'%s/%s' % k: v for k, v in sorted(rule_counts.items())},
    'D1_swaps': dict(collections.Counter('%s->%s' % (next(y for y in A if y['item_id'] == x['base_item'])['typ'], x['typ'])
                                          for x in new_items if x['defect'] == 'D1')),
    'D2_shift_chars': {'extend_left': sum(1 for x in new_items if x['rule'] == 'extend_left'),
                       'extend_right': sum(1 for x in new_items if x['rule'] == 'extend_right'),
                       'truncate_left': sum(1 for x in new_items if x['rule'] == 'truncate_left'),
                       'truncate_right': sum(1 for x in new_items if x['rule'] == 'truncate_right')},
    'D3_lengths': dict(collections.Counter(len(x['text']) for x in new_items if x['defect'] == 'D3')),
    'documents': {'A': len({x['qid'] for x in A}), 'B': len({x['qid'] for x in B}), 'C': len({x['qid'] for x in new_items})},
    'prompt_sha256': {'SYS_TMPL': hashlib.sha256(P.SYS_TMPL.encode('utf-8')).hexdigest()},
    'source_sha256': {'civ_validity_anchor.jsonl': sha(SRC_ANCHOR), 'civ_heldout.jsonl': sha(SRC_DOCS)},
    'script_sha256': {'g1_build_items.py': sha(os.path.abspath(__file__)), 'g1_prompts.py': sha(os.path.join(HERE, 'g1_prompts.py'))},
    'notes': 'D1/D2/D3 各由 40 条金标条目派生（120 条金标按种子置换后均分）；未解析出的条目不计入分母（见 rules_by_defect 的 unresolved）。',
}
json.dump(spec, io.open(os.path.join(HERE, 'G1_ITEMS_SPEC.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
log('build_items: %d items (A %d / B %d / C %d); rules %s; items sha256 %s' % (
    len(allitems), len(A), len(B), len(new_items), json.dumps(spec['rules_by_defect'], ensure_ascii=False),
    sha(os.path.join(HERE, 'g1_items.jsonl'))[:16]))
print(json.dumps({k: spec[k] for k in ('n_items', 'arms', 'rules_by_defect', 'documents')}, ensure_ascii=False, indent=1))
for code in ('D1', 'D2', 'D3'):
    ex = [x for x in new_items if x['defect'] == code][:4]
    for x in ex:
        b = next(y for y in A if y['item_id'] == x['base_item'])
        print(code, x['rule'], '|', b['text'], b['typ'], '->', x['text'], x['typ'])
