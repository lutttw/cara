# -*- coding: utf-8 -*-
r"""ND1 新域"仪器先行"证书运行管线（第二十四轮实验方案 B1 项；预注册 ND1_PREREG.md，冻结执行）。

子命令（都带全局选项 --scope formal|sandbox，默认 formal；sandbox 一切读写都落在 sandbox/ 子目录，用草稿域词表，其任何读数都不进记录）：
  gate              CPU。G1（评分器）/ G2（验收操作数）对发布镜像的存档读数逐项复现（函数逐字拷贝自 V18 管线）。
  selfcheck         CPU。示范段渲染器能把发布包 g_civ_rand.md 的第 6 节由两篇源文档逐字重建。
  prepare --pool P  CPU。用生成器拷贝生成池 P ∈ {demo, dev, cert}（词表、种子、篇数、id 前缀见 POOLS），合并金标成 batch.jsonl，
                    去重核对（ND1 各池之间、与已发布语料之间：完全重复数与句级 Jaccard 最大值）。formal 下 demo / dev 须预注册已钉哈希，
                    cert 须冻结规格已写。
  build-guideline   CPU。G_A1 = g_b0.md + 两篇示范（从示范池按固定种子抽），写 ND1_GUIDELINE_BUILD.json。
  derive-rules      CPU。从开发批构造金标导出引导词表（验证规则），保留率一并记录。
  sandbox           GPU。草稿域 3 篇 × 1 模型 × 2 份指南，走通生成 → 指南 → 规则 → 标注 → 评分 → 条件 → 阈值 → 记录。
  run               GPU。--arm A0|A1 --batch dev|cert（推理循环是 V18 管线的逐字拷贝）。
  anchor            --stage build|judge|read。步骤零：金标条目 / 对照条目 / 注入缺陷 → 两个裁判模型 → 读数。
  derive            CPU。开发批读数、条件、阈值导出（S8.7 规则）、配置选择。--dry 用确定性假标注（仅 sandbox）。
  freeze            CPU。写 ND1_FROZEN_SPEC.json（须有数据所有者签署的惯例声明）。
  score             CPU。证书批读数、六条件、判决与证书记录。--dry 用确定性假标注（仅 sandbox）。

纪律：除本目录外一切只读；绝不执行项目内既有脚本（函数逐字拷贝于本文件）；GPU 子命令启动前须 gate 全过且显存占用 < 4000 MiB；
提示词不含金标；金标只在评分与条目构建时读取并记入访问日志；密钥只从环境变量读入。
用法：<pytorch 环境 python> -I nd1_pipeline.py [--scope formal|sandbox] <子命令> …"""
import argparse, ast, collections, gc, hashlib, itertools, json, math, os, random, re, subprocess, sys, time, threading, unicodedata
from datetime import datetime, timezone, timedelta

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

import urllib.request
from concurrent.futures import ThreadPoolExecutor

# ================= ND1 常量 =================
M4 = ['qwen2.5-7b', 'qwen3-8b', 'llama3.1-8b', 'falcon3-7b']          # label_models.M4
MODELS = [                                                            # run_repair.MODELS
    ('qwen2.5-7b',  'Qwen/Qwen2.5-7B-Instruct', {}),
    ('qwen3-8b',    'Qwen/Qwen3-8B',            {'enable_thinking': False}),
    ('llama3.1-8b', 'NousResearch/Meta-Llama-3.1-8B-Instruct', {}),
    ('falcon3-7b',  'tiiuae/Falcon3-7B-Instruct', {}),
]
MAX_NEW = 900            # max_new 上限（与 V18 冻结规格相同）
MAX_LENGTH = 4096
TAU = 0.3                # 融合阈值（披露项用；不扫描）
ETA_MAX, STRICT_MIN, RHO_MAX, GUARD_MIN = 0.5, 0.85, 0.30, 0.7   # compute_acceptance_matrix；(i) 的 0.5 与 (iv) 的 0.7 沿用稿件值
SEED_BOOT_ARM = (1000, 2026)
GPU_MAX_USED_MIB = 4000

N1 = os.path.dirname(os.path.abspath(__file__))
# ---- 只读输入（发布镜像）----
REL = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))  # release: repository root
GEN_SRC = os.path.join(REL, 'generator', 'gen_documents_civilian.py')
GUIDE_U = os.path.join(REL, 'guidelines', 'g_b0.md')              # A0：仅定义指南
GUIDE_REF = os.path.join(REL, 'guidelines', 'g_civ_rand.md')      # 主域终版指南（只用于 selfcheck）
VCAP_SRC = os.path.join(REL, 'scoring', 's2_rule_matrix.py')
STORED_FINAL = os.path.join(REL, 'runs', 'CONCORD', 'FINAL_CIV.json')
STORED_ACC = os.path.join(REL, 'runs', 'CONCORD', 'CIV_ACCEPTANCE.json')
STORED_POOL = os.path.join(REL, 'runs', 'CONCORD', 'CIV_POOL_CONFIRM.json')
ANN_D0_HO = os.path.join(REL, 'outputs', 'CONCORD', 'civ_heldout_d0.jsonl')
ANN_RAND_HO = os.path.join(REL, 'outputs', 'CONCORD', 'civ_heldout_rand.jsonl')
ANN_D0_POOL = os.path.join(REL, 'outputs', 'CONCORD', 'civ_pool_d0.jsonl')
ANN_RAND_POOL = os.path.join(REL, 'outputs', 'CONCORD', 'civ_pool_rand.jsonl')
DOCS_HELDOUT = os.path.join(REL, 'data', 'CONCORD', 'civ_heldout.jsonl')
DOCS_POOL = os.path.join(REL, 'data', 'CONCORD', 'civ_pool.jsonl')
RELEASED_CORPORA = [os.path.join(REL, 'data', 'CONCORD', f) for f in ('civ_induction.jsonl', 'civ_heldout.jsonl', 'civ_pool.jsonl')] + \
                   [os.path.join(REL, 'data', 'CONCORD', f) for f in ('civ_en_induction.jsonl', 'civ_en_heldout.jsonl')] + \
                   [os.path.join(REL, 'data', 'V18', 'documents.jsonl')]
# ---- 本目录（读写）----
GEN_COPY = os.path.join(N1, 'gen', 'gen_nd1.py')
LEX_FORMAL = os.path.join(N1, 'lexicon', 'doc_lexicon_nd1.json')
LEX_SANDBOX = os.path.join(N1, 'lexicon', 'doc_lexicon_nd1_sandbox.json')
F_LOG = os.path.join(N1, 'logs', 'ND1_ACCESS_LOG.txt')
SBX = False                                                             # --scope sandbox 时置 True


def fp(*parts):
    """本目录内的路径；sandbox 作用域一律落到 sandbox/ 子目录。"""
    return os.path.join(N1, 'sandbox', *parts) if SBX else os.path.join(N1, *parts)


def f_lex():
    return LEX_SANDBOX if SBX else LEX_FORMAL


def f_batch(pool):
    return fp('batches', pool, 'batch.jsonl')


def f_ann(batch, arm):
    return fp('annotations', '%s_%s.jsonl' % (batch, arm))


POOLS = {  # 池: (id 前缀, 正式种子, 正式篇数, 沙盘种子, 沙盘篇数)
    'demo': ('ND1D', 20261214, 10, 20261220, 4),      # 示范池：只用来抽两篇示范，不进任何读数
    'dev':   ('ND1',  20261210, 50, 20261221, 3),      # 开发批：规则推导、配置选择、阈值导出
    'cert':  ('ND1C', 20261211, 50, 20261222, 3),      # 证书批：冻结之后才生成
}
SEED_DRAW = 20261215        # 从示范池抽两篇示范的种子
SEED_BOOT = 20261212        # 开发批 / 证书批文档自助的种子
B_BOOT = 2000
SEED_ANCHOR = 20261213      # 步骤零条目抽样与注入缺陷的种子
N_GOLD, N_CTRL, N_PER_DEFECT = 120, 56, 40
FALLBACK_FLOOR, FLOOR_MAIN = 0.85, 0.85                 # 规则给不出值时的回落；主域在用的地板（并列报）
ANCHOR_PRECONDITION = 0.90                              # 注入分析：两裁判共同拒收的类型替换 / 虚构跨度比例下限
LAYERS = {'A0': 0, 'A1': 1, 'A2': 2}                    # 并列时取层数少者
SECTION_TITLE = '## 6. 标注示例（完整文档；示范哪些表述不应抽取以及短语的边界）'
DS_URL = 'https:' + '//api.deepseek.com/v1/chat/completions'
GLM_URL = 'https:' + '//open.bigmodel.cn/api/paas/v4/chat/completions'


# ================= 以下函数段逐字拷贝（段哈希见 ND1_PIPELINE_BUILD.json；绝不就地执行来源脚本） =================
# ---- analyze_c1.py ----
def norm(t):
    t = ''.join(str(t).split())
    for suf in ['能力', '功能', '处理', '水平', '机制']:
        if t.endswith(suf) and len(t) > len(suf) + 1:
            t = t[:-len(suf)]
    return t


def strip_affix(t):
    """去常见后缀词（能力/功能/水平/机制等），实现后缀归一化匹配"""
    t = t.strip()
    for suf in ['能力', '功能', '水平', '机制', '处理']:
        if t.endswith(suf) and len(t) > len(suf) + 1:
            return t[:-len(suf)]
    return t


# ---- eval_v2.py ----
def _pair_ok(p_text, p_type, g_text, g_type, level):
    if p_type != g_type:
        return False
    a, b = strip_affix(p_text), strip_affix(g_text)
    if a == b:
        return True
    if level == 'strict':
        return False
    if level == 'tol':
        s, l = (a, b) if len(a) <= len(b) else (b, a)
        return bool(s) and s in l and len(s) / len(l) >= 0.8
    return (a in b) or (b in a)


def match_count(pred, gold, level='strict'):
    used_p = set(); tp = 0
    for g_text, g_type in gold:
        for pi, (p_text, p_type) in enumerate(pred):
            if pi in used_p:
                continue
            if _pair_ok(p_text, p_type, g_text, g_type, level):
                used_p.add(pi); tp += 1; break
    return tp


def f1_of(tp, P, G):
    p = tp / P if P else 0.0; r = tp / G if G else 0.0
    return (2 * p * r / (p + r) if p + r else 0.0)


def dedup(items):
    return list(dict.fromkeys(items))


def truncated(a):
    if 'n_out' in a:
        return False
    t = (a.get('raw_tail') or '').rstrip()
    return bool(t) and t[-1:] not in ('}', '`')


def is_cut(a, max_new=900):
    if 'n_out' in a:
        return a['n_out'] >= max_new
    return truncated(a)


def load_batch(path, meta, models=None):
    """eval_v2.load_batch 的拷贝（meta 由调用方给入；同语义：模型内后行覆盖前行）。"""
    ids = {d['id'] for d in meta}
    A = collections.defaultdict(dict)
    for l in open(path, encoding='utf-8'):
        r = json.loads(l)
        if r['qid'] in ids and (not models or r['model'] in models):
            A[r['model']][r['qid']] = r
    return {m: dict(v) for m, v in A.items()}


# ---- detect_bench.py ----
def match_pairs(pred, gold):
    """一对一贪心匹配（先严格后宽松），返回每个预测项的标签与被匹配金标下标集合。"""
    used = set(); labels = []
    for (pt, px) in pred:
        hit = None; lab = None
        for gi, (gt, gx) in enumerate(gold):
            if gi not in used and _pair_ok(pt, px, gt, gx, 'strict'):
                hit, lab = gi, '正确'; break
        if hit is None:
            for gi, (gt, gx) in enumerate(gold):
                if gi not in used and _pair_ok(pt, px, gt, gx, 'loose'):
                    hit, lab = gi, '边界'; break
        if hit is None:
            labels.append('错放')
        else:
            used.add(hit); labels.append(lab)
    return labels, used


# ---- label_models.py ----
def doc_f1(meta, A):
    o = {}
    for d in meta:
        q = d['id']; g = dedup([(norm(e['text']), e['type']) for e in d['gold_entities']])
        fs = []
        for m in A:
            if q in A[m]:
                p = dedup([(norm(e['text']), e['type']) for e in A[m][q]['entities']])
                fs.append(f1_of(match_count(p, g, 'strict'), len(p), len(g)))
        if fs: o[q] = sum(fs) / len(fs)
    return o


def boot_ci(vals, n=1000, seed=2026, lo_q=0.025, hi_q=0.975):
    """label_models.boot_ci 的拷贝；默认参数与原实现逐位一致。lo_q/hi_q 供 H3 的 90% 区间。"""
    rng = random.Random(seed); L = len(vals); ms = []
    if not L:
        return dict(lo=0.0, hi=0.0)
    for _ in range(n):
        ms.append(sum(vals[rng.randrange(L)] for _ in range(L)) / L)
    ms.sort()
    return dict(lo=ms[int(lo_q * n)], hi=ms[int(hi_q * n) - 1])


def paired_boot(a, b, n=1000, seed=2026):
    """逐文档配对差 a−b 的 bootstrap 区间（a、b 均为 {qid: 严格F1}）。"""
    ks = sorted(set(a) & set(b)); d = [a[k] - b[k] for k in ks]
    c = boot_ci(d, n, seed)
    c['mean'] = sum(d) / len(d) if d else 0.0
    return c


def build_votes(meta, A, models):
    """label_models.build_votes 的纯 Python 拷贝（票为 0/1，均值 = 整数/4，与 numpy 逐位一致）。"""
    items = sorted({(q, it) for m in models for q, a in A[m].items() for it in {(norm(e['text']), e['type']) for e in a['entities']}})
    sets = {m: {q: {(norm(e['text']), e['type']) for e in a['entities']} for q, a in A[m].items()} for m in models}
    Y = [[1.0 if it in sets[m][q] else 0.0 for m in models] for q, it in items]
    return items, Y


def num(x):
    return x if x == x else -1.0


# ---- s2_rule_matrix.py ----
SPAN_LEAD = re.compile(r'(提供|支持|具备|实现|拥有|包括)[^，。；、：]{0,8}$')


def load_wl_civ():
    """vcap 白名单 WL_CIV：从冻结源码文本按字面解析（不 import、不执行任何项目代码）。"""
    src = open(VCAP_SRC, encoding='utf-8').read()
    m = re.search(r'^WL_CIV\s*=\s*(\[[^\]]*\])', src, re.M)
    assert m, 'WL_CIV 未在 s2_rule_matrix.py 找到'
    return ast.literal_eval(m.group(1))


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


# ---- r4_common.py ----
def vcap(meta, A, wl):
    MD = {d['id']: d for d in meta}
    return {m: {q: dict(a, entities=[e for e in a['entities'] if not (e['type'] == 'Capability' and not prefix_verb(MD[q], norm(e['text']), wl))])
                for q, a in v.items()} for m, v in A.items()}


def num4(x):
    return round(float(x), 4) if x == x else None


def ent_stats(meta, A):
    """r4_common.ent_stats 的逐字拷贝（strict/lo/hi/loose/dev/cap_*/rho/guard/cut/per_model）。"""
    d = doc_f1(meta, A)
    ci = boot_ci(sorted(d.values()))
    spur = bd = miss = cs = cb = cm = 0
    ncap = gcap = ncut = nann = 0
    loose = []
    for dd in meta:
        q = dd['id']
        G = dedup([(norm(e['text']), e['type']) for e in dd['gold_entities']])
        cg = [x for x in G if x[1] == 'Capability']
        for m in A:
            if q not in A[m]:
                continue
            a = A[m][q]
            P = dedup([(norm(e['text']), e['type']) for e in a['entities']])
            labs, used = match_pairs(P, G)
            spur += labs.count('错放'); bd += labs.count('边界'); miss += len(G) - len(used)
            cp = [x for x in P if x[1] == 'Capability']
            ncap += len(cp); gcap += len(cg)
            labs2, used2 = match_pairs(cp, cg)
            cs += labs2.count('错放'); cb += labs2.count('边界'); cm += len(cg) - len(used2)
            ncut += int(bool(is_cut(a))); nann += 1
            loose.append(f1_of(match_count(P, G, 'loose'), len(P), len(G)))
    per_model = {}
    for m in A:
        dm = doc_f1(meta, {m: A[m]})
        if dm:
            per_model[m] = round(sum(dm.values()) / len(dm), 4)
    return dict(strict=round(sum(d.values()) / len(d), 4) if d else None, lo=num4(ci['lo']), hi=num4(ci['hi']),
                loose=round(sum(loose) / len(loose), 4) if loose else None,
                spur=spur, bd=bd, miss=miss, dev=spur + bd + miss, per_annotation=round((spur + bd + miss) / nann, 2) if nann else None,
                cap_spur=cs, cap_bd=cb, cap_miss=cm,
                rho=round(cs / (cs + cm), 4) if cs + cm else None,
                rho_incl=round((cs + cb) / (cs + cb + cm), 4) if cs + cb + cm else None,
                guard=round(ncap / gcap, 4) if gcap else None, cut=ncut, n_ann=nann, per_model=per_model), d


def rel_stats(meta, A, typed=True):
    """r4_common.rel_stats：关系层 strict F1（文档级，对模型取平均）。"""
    per, per_model = {}, collections.defaultdict(list)
    for dd in meta:
        q = dd['id']
        gr = set((norm(r['h']), norm(r['t']), r['type'] if typed else '') for r in dd['gold_relations'])
        fs = []
        for m in A:
            if q not in A[m]:
                continue
            pr = set((norm(r['h']), norm(r['t']), r['type'] if typed else '') for r in A[m][q].get('relations', []))
            f = f1_of(len(gr & pr), len(pr), len(gr))
            fs.append(f); per_model[m].append(f)
        if fs:
            per[q] = sum(fs) / len(fs)
    ci = boot_ci(sorted(per.values())) if per else dict(lo=0, hi=0)
    return dict(strict=round(sum(per.values()) / len(per), 4) if per else None, lo=num4(ci['lo']), hi=num4(ci['hi']), n=len(per),
                per_model={m: round(sum(v) / len(v), 4) for m, v in per_model.items()})


def mv_fused(meta, A, thr):
    """r4_common.mv_fused：多数投票（≥ thr 票份）融合为单一标注（实体与关系分别投票）。"""
    items, Y = build_votes(meta, A, M4)
    keep = collections.defaultdict(list)
    for (q, it), v in zip(items, Y):
        if sum(v) / len(v) >= thr - 1e-12:
            keep[q].append({'text': it[0], 'type': it[1]})
    rkeep = collections.defaultdict(list)
    for d in meta:
        q = d['id']
        cnt = collections.Counter()
        nmod = 0
        for m in A:
            if q in A[m]:
                nmod += 1
                for r in A[m][q].get('relations', []):
                    cnt[(norm(r['h']), norm(r['t']), r['type'])] += 1
        if nmod:
            for k, c in cnt.items():
                if c / nmod >= thr - 1e-12:
                    rkeep[q].append({'h': k[0], 't': k[1], 'type': k[2]})
    fused = {'mv': {d['id']: {'qid': d['id'], 'entities': keep.get(d['id'], []), 'relations': rkeep.get(d['id'], [])} for d in meta}}
    d = doc_f1(meta, fused)
    return fused, d


# ---- analyze_civ_pool.py（G1 池口径：集合交 F1） ----
def pool_set_docf1(meta, A):
    G = {d['id']: set(dedup([(norm(e['text']), e['type']) for e in d['gold_entities']])) for d in meta}
    D = {}
    for m, v in A.items():
        for q, a in v.items():
            p = set(dedup([(norm(e['text']), e['type']) for e in a['entities']]))
            g = G[q]
            D[(m, q)] = 2 * len(p & g) / (len(p) + len(g)) if (p or g) else 1.0
    return D


def pool_stats(d_all):
    """analyze_civ_pool.stats 的拷贝（strict = 模型均值再平均，CI = boot_ci 全精度）。"""
    per = {}
    for (m, q), v in d_all.items():
        per.setdefault(m, []).append(v)
    vals = {m: sum(v) / len(v) for m, v in per.items()}
    mean = sum(vals.values()) / len(vals)
    ci = boot_ci(sorted(d_all.values()))
    return {'strict': round(mean, 4), 'per_model': {k: round(v, 4) for k, v in vals.items()},
            'ci': {k: num(v) for k, v in ci.items()}}


# ---- compute_acceptance_matrix.py ----
def judge(s, s0):
    c = dict(i=(s['dev'] / s0['dev']) if s0['dev'] else None,
             ii=s['strict'], iii=s['rho'], iii_p=None, iv=s['guard'], rel=s.get('rel'))
    ok = dict(i=c['i'] <= ETA_MAX, ii=c['ii'] >= STRICT_MIN,
              iii=(s['rho'] is not None) and (s['rho'] <= RHO_MAX) and (s['rho'] <= s0['rho'] + 1e-9),
              iii_p=(s['cap_spur'] <= s0['cap_spur']) and (s['cap_miss'] <= s0['cap_miss']),
              iv=(s['guard'] is not None) and (s['guard'] >= GUARD_MIN))
    ok['rel_attested'] = (s.get('rel') or 0) >= STRICT_MIN
    c.update(ok=ok, pass_frozen=all(ok[k] for k in ('i', 'ii', 'iii', 'iv')),
             pass_revised=all(ok[k] for k in ('i', 'ii', 'iii_p', 'iv')))
    return c


# ---- run_repair.py（推理循环的忠实拷贝源） ----
def build_user(d, fmt):
    sents = '\n'.join(f'[{i+1}] {s}' for i, s in enumerate(d['sentences']))
    if fmt == 'compact':
        tail = '按指南的行格式输出（E|类型|文本 与 R|头|尾|关系类型），不要输出其他内容。'
    else:
        tail = '按指南输出 JSON（entities 与 relations），不要输出其他内容。'
    return f'请标注以下需求文档（共 {len(d["sentences"])} 句）：\n\n{sents}\n\n{tail}'


def parse_json(text):
    m = re.search(r'\{[\s\S]*\}', text)
    if m:
        try:
            d = json.loads(m.group(0))
            ents = [{'text': str(e['text']), 'type': str(e['type'])} for e in d.get('entities', [])
                    if isinstance(e, dict) and e.get('text') and e.get('type')]
            rels = [{'h': str(r['h']), 't': str(r['t']), 'type': str(r['type'])} for r in d.get('relations', [])
                    if isinstance(r, dict) and r.get('h') and r.get('t') and r.get('type')]
            return {'entities': ents, 'relations': rels, 'ok': True}
        except Exception:
            pass
    ents = re.findall(r'"text"\s*:\s*"([^"]+)"\s*,\s*"type"\s*:\s*"([^"]+)"', text)
    return {'entities': [{'text': t, 'type': ty} for t, ty in ents], 'relations': [], 'ok': False}


def parse_compact(text):
    ents, rels = [], []
    for ln in text.splitlines():
        ln = ln.strip().strip('`').strip()
        parts = [x.strip() for x in ln.split('|')]
        if len(parts) == 3 and parts[0] == 'E':
            ents.append({'text': parts[2], 'type': parts[1]})
        elif len(parts) == 4 and parts[0] == 'R':
            rels.append({'h': parts[1], 't': parts[2], 'type': parts[3]})
    return {'entities': ents, 'relations': rels, 'ok': bool(ents)}


# ================= 工具 =================

def sha256_file(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def now8():
    return datetime.now(timezone(timedelta(hours=8))).strftime('%Y-%m-%dT%H:%M:%S+08:00')


def log(msg):
    with open(F_LOG, 'a', encoding='utf-8') as f:
        f.write(f'[{now8()}] {msg}\n')


def read_jsonl(path):
    return [json.loads(l) for l in open(path, encoding='utf-8') if l.strip()]


def write_jsonl(path, rows):
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')


def dump_json(path, obj):
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
        f.write('\n')


def strip_gold(d):
    return {'id': d['id'], 'domain': d['domain'], 'sentences': d['sentences']}


def hf_cache_dir():
    c = os.environ.get('HF_HUB_CACHE', '')
    if c:
        return c
    h = os.environ.get('HF_HOME', '')
    if h:
        return os.path.join(h, 'hub')
    return os.path.join(os.path.expanduser('~'), '.cache', 'huggingface', 'hub')  # noqa: user home


def hf_snapshot(repo):
    """只读目录名（不读任何模型文件）：快照 commit 哈希取自 snapshots/ 目录名。"""
    d = os.path.join(hf_cache_dir(), 'models--' + repo.replace('/', '--'))
    sd = os.path.join(d, 'snapshots')
    if not os.path.isdir(sd):
        return {'repo': repo, 'cache_dir': d, 'snapshots': [], 'present': False}
    return {'repo': repo, 'cache_dir': d, 'snapshots': sorted(os.listdir(sd)), 'present': True}


def eq4(a, b):
    try:
        return a is not None and b is not None and round(float(a), 4) == round(float(b), 4)
    except (TypeError, ValueError):
        return a == b


def close(a, b, tol=1e-9):
    try:
        return a is not None and b is not None and abs(float(a) - float(b)) <= tol
    except (TypeError, ValueError):
        return a == b



# ================= gate =================

def g1_checks(rep):
    stored = json.load(open(STORED_FINAL, encoding='utf-8'))
    stored_pool = json.load(open(STORED_POOL, encoding='utf-8'))
    wl = load_wl_civ()
    out = []

    def chk(name, reproduced, stored_v, required=True):
        out.append(dict(gate='G1', name=name, reproduced=reproduced, stored=stored_v,
                        match=eq4(reproduced, stored_v), exact=close(reproduced, stored_v, 1e-12), required=required))

    meta_ho = read_jsonl(DOCS_HELDOUT)
    A0 = load_batch(ANN_D0_HO, meta_ho, M4)
    AR = load_batch(ANN_RAND_HO, meta_ho, M4)
    d0 = doc_f1(meta_ho, A0)
    chk('heldout.proto.strict', sum(d0.values()) / len(d0), stored['repair']['proto']['strict'])
    dr = doc_f1(meta_ho, AR)
    chk('heldout.rand_raw.strict', sum(dr.values()) / len(dr), stored['repair']['rand_raw']['strict'])
    drr = doc_f1(meta_ho, vcap(meta_ho, AR, wl))
    chk('heldout.rand_rules.strict', sum(drr.values()) / len(drr), stored['repair']['rand_rules']['strict'])

    meta_po = read_jsonl(DOCS_POOL)
    P0 = load_batch(ANN_D0_POOL, meta_po, M4)
    PR = load_batch(ANN_RAND_POOL, meta_po, M4)
    for nm, A_, st in (('pool_d0', P0, stored_pool['pool_d0']),
                       ('pool_rand', PR, stored_pool['pool_rand']),
                       ('pool_rand_vcap', vcap(meta_po, PR, wl), stored_pool['pool_rand_vcap'])):
        s_set = pool_stats(pool_set_docf1(meta_po, A_))          # 存档文件的计算口径
        d_df1 = doc_f1(meta_po, A_)                               # label_models.doc_f1 口径（论文验收口径）
        chk(f'{nm}.strict(setF1)', s_set['strict'], st['strict'])
        chk(f'{nm}.strict(docF1)', round(sum(d_df1.values()) / len(d_df1), 4), st['strict'], required=False)
        for m in M4:
            chk(f'{nm}.per_model.{m}', s_set['per_model'][m], st['per_model'][m], required=False)
    return out


ARMS_DEF = {  # r4_common.ARMS（仅用到复现所需臂）
    'heldout': [('proto', ANN_D0_HO, False), ('rand_raw', ANN_RAND_HO, False), ('rand_rules', ANN_RAND_HO, True)],
    'pool': [('proto', ANN_D0_POOL, False), ('rand_raw', ANN_RAND_POOL, False), ('rand_rules', ANN_RAND_POOL, True)],
}


def load_arm(split, ann_path, rules, wl):
    meta = read_jsonl(DOCS_POOL if split == 'pool' else DOCS_HELDOUT)
    A = load_batch(ann_path, meta, M4)
    return meta, (vcap(meta, A, wl) if rules else A)


def g2_checks(rep):
    stored = json.load(open(STORED_ACC, encoding='utf-8'))
    wl = load_wl_civ()
    out = []

    def match_val(mv, sv):
        if isinstance(sv, bool) or isinstance(mv, bool):
            return mv == sv
        if mv is None or sv is None:
            return mv == sv
        if isinstance(sv, (int, float)):
            return close(mv, sv, 1e-12)
        return mv == sv

    def add(split, nm, f, mv, sv, required):
        out.append(dict(gate='G2', name=f'arms.{split}.{nm}.{f}', reproduced=mv, stored=sv,
                        match=match_val(mv, sv), required=required))

    def cmp_entry(split, nm, mine, st, required_fields, optional_fields=(), ok_required=False):
        def get(obj, f):
            for part in f.split('.'):
                obj = obj.get(part) if isinstance(obj, dict) else None
            return obj
        for f in required_fields:
            add(split, nm, f, get(mine, f), get(st, f), True)
        for f in optional_fields:
            add(split, nm, f, get(mine, f), get(st, f), False)
        for k in ('i', 'ii', 'iii', 'iii_p', 'iv', 'rel_attested'):
            add(split, nm, f'ok.{k}', (mine.get('ok') or {}).get(k), (st.get('ok') or {}).get(k), ok_required)

    REQ = ['strict', 'lo', 'hi', 'dev', 'cap_spur', 'cap_bd', 'cap_miss', 'rho', 'guard', 'i',
           'pass_frozen', 'pass_revised']
    OPT = ['loose', 'per_annotation', 'cut', 'rho_incl', 'per_model', 'ii', 'iii', 'iv', 'rel']

    for split in ('heldout', 'pool'):
        S = {}
        for nm, fn, rules in ARMS_DEF[split]:
            meta, A = load_arm(split, fn, rules, wl)
            s, _ = ent_stats(meta, A)
            s['rel'] = rel_stats(meta, A, True)['strict']
            S[nm] = s
        st_rr = stored['arms'][split]['rand_rules']
        jr = judge(S['rand_rules'], S['proto'])
        cmp_entry(split, 'rand_rules', {**{k: S['rand_rules'].get(k) for k in set(REQ + OPT)}, **jr}, st_rr, REQ, OPT, ok_required=True)
        jrw = judge(S['rand_raw'], S['proto'])
        cmp_entry(split, 'rand_raw', {**{k: S['rand_raw'].get(k) for k in set(REQ + OPT)}, **jrw},
                  stored['arms'][split]['rand_raw'], [], OPT)   # 额外证据，不设门

        # 可部署配置：before = MV(D0, tau)；after = MV(rand 原始输出, tau)（与存档实现同构）
        mp, Ap = load_arm(split, ARMS_DEF[split][0][1], False, wl)
        mr, Ar = load_arm(split, ARMS_DEF[split][1][1], False, wl)
        fp, dp = mv_fused(mp, Ap, TAU)
        fr, dr = mv_fused(mr, Ar, TAU)
        sp, _ = ent_stats(mp, fp); sp['rel'] = rel_stats(mp, fp)['strict']
        sr, _ = ent_stats(mr, fr); sr['rel'] = rel_stats(mr, fr)['strict']
        jd = judge(sr, sp)
        mine = dict(strict=sr['strict'], lo=sr['lo'], hi=sr['hi'], dev=sr['dev'],
                    cap_spur=sr['cap_spur'], cap_bd=sr['cap_bd'], cap_miss=sr['cap_miss'],
                    rho=sr['rho'], guard=sr['guard'], tau_after=TAU,
                    **{k: jd[k] for k in ('i', 'ii', 'iii', 'iii_p', 'iv', 'rel', 'ok', 'pass_frozen', 'pass_revised')})
        mine['before'] = dict(strict=sp['strict'], dev=sp['dev'], cap_spur=sp['cap_spur'], cap_bd=sp['cap_bd'],
                              cap_miss=sp['cap_miss'], rho=sp['rho'], guard=sp['guard'], rel=sp['rel'], tau_before=TAU)
        st_d = stored['arms'][split]['deployable']
        cmp_entry(split, 'deployable', mine, st_d,
                  REQ + ['tau_after'] + [f'before.{k}' for k in ('strict', 'dev', 'cap_spur', 'cap_bd', 'cap_miss', 'rho', 'guard')],
                  ['before.rel', 'before.tau_before'], ok_required=True)
    return out



def gpu_preflight():
    try:
        r = subprocess.run(['nvidia-smi', '--query-gpu=memory.used,memory.total', '--format=csv,noheader,nounits'],
                           capture_output=True, text=True, timeout=30)
        lines = [l for l in r.stdout.strip().splitlines() if l.strip()]
        used = sum(int(l.split(',')[0]) for l in lines)
    except Exception as ex:
        print(f'拒绝启动：nvidia-smi 不可用（{ex}）。'); sys.exit(2)
    try:
        apps = subprocess.run(['nvidia-smi', '--query-compute-apps=pid,process_name,used_memory', '--format=csv,noheader'],
                              capture_output=True, text=True, timeout=30).stdout.strip()
    except Exception:
        apps = '(查询失败)'
    log(f'gpu_preflight: used={used} MiB (阈值 <{GPU_MAX_USED_MIB}) | compute-apps: {apps or "无"}')
    if used >= GPU_MAX_USED_MIB:
        print(f'拒绝启动：GPU 显存占用 {used} MiB ≥ {GPU_MAX_USED_MIB} MiB（他人实验在跑）。'); sys.exit(2)
    return used


def annotate_docs(docs, guideline_text, out_path, only_models=None, tag_prefix=''):
    """run_repair.py 推理循环的忠实拷贝（模型加载/chat template/greedy/seed/截断/行 schema/断点续跑一致）。"""
    os.environ.setdefault('HF_HUB_OFFLINE', '1')
    os.environ.setdefault('TRANSFORMERS_OFFLINE', '1')
    os.environ.setdefault('PYTORCH_CUDA_ALLOC_CONF', 'expandable_segments:True')
    import torch
    from transformers import AutoTokenizer, AutoModelForCausalLM
    fmt = 'compact'
    done = set()
    if os.path.exists(out_path):
        for l in open(out_path, encoding='utf-8'):
            try:
                r = json.loads(l); done.add((r['qid'], r['model']))
            except Exception:
                pass
    fout = open(out_path, 'a', encoding='utf-8')
    for tag, repo, ck in MODELS:
        if only_models and tag not in only_models:
            continue
        pending = [d for d in docs if (d['id'], tag) not in done]
        snap = hf_snapshot(repo)
        log(f'{tag_prefix}model-start: {tag} ({repo}, snapshot={snap["snapshots"][:1]}) pending={len(pending)} '
            f'out={os.path.basename(out_path)}')
        t0 = time.time()
        tok = AutoTokenizer.from_pretrained(repo, trust_remote_code=True)
        model = AutoModelForCausalLM.from_pretrained(repo, torch_dtype=torch.bfloat16,
                                                     attn_implementation='sdpa', device_map='cuda',
                                                     trust_remote_code=True)
        model.eval()
        tok.padding_side = 'left'
        if tok.pad_token_id is None:
            tok.pad_token = tok.eos_token
        print(f'--- [{tag}] loaded in {time.time()-t0:.0f}s, {len(pending)} docs', flush=True)
        for i, d in enumerate(pending):
            tc = time.time()
            torch.manual_seed(0); torch.cuda.manual_seed_all(0)
            msgs = [{'role': 'system', 'content': guideline_text},
                    {'role': 'user', 'content': build_user(d, fmt)}]
            try:
                text_in = tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True, **ck)
            except TypeError:
                text_in = tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True)
            enc = tok(text_in, return_tensors='pt', truncation=True, max_length=MAX_LENGTH).to('cuda')
            with torch.no_grad():
                out = model.generate(**enc, max_new_tokens=MAX_NEW, do_sample=False,
                                     pad_token_id=tok.pad_token_id)
            n_out = int(out.shape[1] - enc['input_ids'].shape[1])
            raw = tok.decode(out[0][enc['input_ids'].shape[1]:], skip_special_tokens=True)
            p = parse_compact(raw) if fmt == 'compact' else parse_json(raw)
            fout.write(json.dumps({'qid': d['id'], 'model': tag, 'k': 0, 'n_out': n_out,
                                   'latency': round(time.time()-tc, 1), 'parse_ok': p['ok'],
                                   'raw_tail': raw[-200:], 'entities': p['entities'], 'relations': p['relations']},
                                  ensure_ascii=False) + '\n')
            fout.flush()
            del enc, out
            torch.cuda.empty_cache()
            if (i + 1) % 10 == 0:
                print(f'[{tag}] {i+1}/{len(pending)} docs, {time.time()-t0:.0f}s', flush=True)
        del model
        gc.collect(); torch.cuda.empty_cache()
        log(f'{tag_prefix}model-end: {tag} | elapsed={time.time()-t0:.0f}s | rows={len(pending)} '
            f'| out_sha256={sha256_file(out_path) if os.path.exists(out_path) else None}')
    fout.close()



def fake_annotations(meta, seed=7):
    """确定性假标注（仅 dev 批，用于 CPU 测试 score 逻辑；绝不触碰真实 A/B 标注）。
    噪声设计：U 保留率 0.75 且错放项给前两个模型（2 票 → MV@0.3 保留，使 F_u 非完美、η 可算）；
    R 保留率 0.95 且错放项只给单模型（1 票 → 融合丢弃）；另加少量截断（首半段）边界错误与 n_out=900。
    返回 (A_U, A_R)，均为 {model: {qid: row}}。"""
    rng = random.Random(seed)
    AU = {m: {} for m in M4}; AR = {m: {} for m in M4}
    for di, d in enumerate(meta):
        for arm, p_keep, AD in (('U', 0.75, AU), ('R', 0.95, AR)):
            spur = rng.random() < (0.5 if arm == 'U' else 0.15)
            for mi, m in enumerate(M4):
                ents = [{'text': e['text'], 'type': e['type']} for e in d['gold_entities'] if rng.random() < p_keep]
                if spur and mi < 2:
                    ents.append({'text': '系统联动测试能力', 'type': 'Capability'})
                for e in list(ents):
                    t = e['text']
                    if len(t) >= 4 and rng.random() < 0.08:
                        ents.append({'text': t[:len(t) // 2], 'type': e['type']})   # 边界（截断）错误
                rels = [{'h': r['h'], 't': r['t'], 'type': r['type']} for r in d['gold_relations'] if rng.random() < 0.7]
                n_out = 900 if (di == 1 and mi == 0) or rng.random() < 0.05 else rng.randrange(300, 901)
                AD[m][d['id']] = {
                    'qid': d['id'], 'model': m, 'k': 0, 'n_out': n_out,
                    'latency': round(rng.uniform(5, 30), 1), 'parse_ok': True,
                    'raw_tail': 'E|Capability|系统联动测试能力', 'entities': ents, 'relations': rels}
    return AU, AR



# ================= 裁判提示词与注入缺陷构造（发布包 runs/anchor_injection/ 的逐字拷贝） =================
SYS_TMPL = ('你是标注质量审查员。依据下述类型定义判断给定实体是否应当从文档中抽取。\n'
            '类型定义：Capability=系统应具备的能力（动作名词短语）；Metric=含数值的指标要求；Object=业务对象；'
            'Condition=业务条件/环境；Domain=业务域；System=系统名；Platform=平台名。\n'
            '注意本语料的约定：Capability 金标为裸动作名词短语（不含"系统应提供"等引导语）；'
            'Metric 金标含比较词+数值+单位。判定只看该实体是否为文档中真实出现且类型恰当的一个标注项。\n'
            '最后必须以一行「判定：应当抽取」或「判定：不应当抽取」或「判定：歧义」结尾。')

TYPES = ['Capability', 'Metric', 'Object', 'Condition', 'Domain', 'System', 'Platform']


def build_prompt(d, text, typ):
    sents = '\n'.join(f'[{i+1}] {s}' for i, s in enumerate(d['sentences']))
    return f'需求文档：\n{sents}\n\n待判实体：「{text}」（标注类型：{typ}）\n\n请给出判定。'


def parse_verdict(t):
    if not t:
        return None
    t = re.sub(r'\s', '', str(t))
    if '不应当' in t or '不应抽取' in t:
        return '不应当'
    if '歧义' in t:
        return '歧义'
    if '应当' in t or '应抽取' in t:
        return '应当抽取'
    return None

def is_word(ch):
    return unicodedata.category(ch)[0] in ('L', 'N')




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



# ================= 命令体 =================
def require_gate():
    g_path = fp('ND1_GATE_REPORT.json')
    if not os.path.exists(g_path):
        print('拒绝启动：尚无 ND1_GATE_REPORT.json，先运行 gate。'); sys.exit(2)
    if not json.load(open(g_path, encoding='utf-8')).get('all_pass'):
        print('拒绝启动：gate 未全过。'); sys.exit(2)


def prereg_pinned():
    p = fp('prereg', 'ND1_PREREG.sha256')
    if not os.path.exists(p):
        print('拒绝：预注册尚未钉哈希（prereg/ND1_PREREG.sha256 不存在）。'); sys.exit(2)
    h = open(p, encoding='utf-8').read().split()[0]
    assert h == sha256_file(fp('prereg', 'ND1_PREREG.md')), '预注册文件与钉不符'


def gpu_preflight_nd1():
    try:
        r = subprocess.run(['nvidia-smi', '--query-gpu=memory.used,memory.total', '--format=csv,noheader,nounits'],
                           capture_output=True, text=True, timeout=30)
        used = sum(int(l.split(',')[0]) for l in r.stdout.strip().splitlines() if l.strip())
        apps = subprocess.run(['nvidia-smi', '--query-compute-apps=pid,process_name,used_memory', '--format=csv,noheader'],
                              capture_output=True, text=True, timeout=30).stdout.strip()
    except Exception as ex:
        print(f'拒绝启动：nvidia-smi 不可用（{ex}）。'); sys.exit(2)
    log(f'gpu_preflight: used={used} MiB (阈值 <{GPU_MAX_USED_MIB}) | compute-apps: {apps or "无"}')
    if used >= GPU_MAX_USED_MIB:
        print(f'拒绝启动：GPU 显存占用 {used} MiB ≥ {GPU_MAX_USED_MIB} MiB（他人实验在跑）。'); sys.exit(2)
    return used


# ---------- gate ----------
def cmd_gate(a):
    rep = g1_checks([]) + g2_checks([])
    for g in ('G1', 'G2'):
        rows = [c for c in rep if c['gate'] == g and c['required']]
        print(f'== {g}（必需项 {len(rows)}）==')
        for c in rows:
            print(f"  [{'PASS' if c['match'] else 'FAIL'}] {c['name']:<42s} reproduced={c['reproduced']}  stored={c['stored']}")
        extra = [c for c in rep if c['gate'] == g and not c['required']]
        print(f'  （参考项 {len(extra)}，其中不一致 {sum(1 for c in extra if not c["match"])}）')
    all_req = [c for c in rep if c['required']]
    all_pass = all(c['match'] for c in all_req)
    dump_json(fp('ND1_GATE_REPORT.json'), {'run': 'ND1', 'scope': 'sandbox' if SBX else 'formal', 'generated_at': now8(), 'all_pass': all_pass,
                                           'n_required': len(all_req), 'n_fail': sum(1 for c in all_req if not c['match']),
                                           'checks': rep})
    log(f'gate: all_pass={all_pass}（必需 {len(all_req)} 项，失败 {sum(1 for c in all_req if not c["match"])}）')
    print('GATE:', 'ALL PASS' if all_pass else 'FAIL')
    if not all_pass:
        sys.exit(1)


# ---------- 示范段渲染 ----------
def render_demo(d):
    """一份示范文档的行：编号句 + 正确输出（金标实体按首次出现去重；关系行不示范——与主域指南第 6 节同款）。"""
    L = ['文档：'] + ['[%d] %s' % (i + 1, s) for i, s in enumerate(d['sentences'])] + ['正确输出：']
    seen = set()
    for e in d['gold_entities']:
        k = (e['text'], e['type'])
        if k in seen:
            continue
        seen.add(k)
        L.append('E|%s|%s' % (e['type'], e['text']))
    return L


def compose_guideline(base_text, demos):
    blocks = ['示例%d（训练文档 %s，构造金标）：\n%s' % (i + 1, d['id'], '\n'.join(render_demo(d))) for i, d in enumerate(demos)]
    return base_text.rstrip('\n') + '\n\n\n' + SECTION_TITLE + '\n\n' + '\n\n'.join(blocks) + '\n'


def cmd_selfcheck(a):
    """渲染器自检：发布包 g_civ_rand.md 的第 6 节须能由 g_b0.md 与它点名的两篇源文档逐字重建。"""
    ref = open(GUIDE_REF, encoding='utf-8', newline='').read()
    ids = re.findall(r'示例\d（训练文档 ([^，]+)，构造金标）：', ref)
    assert len(ids) == 2, ids
    docs = {}
    for p in RELEASED_CORPORA[:3]:
        for l in open(p, encoding='utf-8'):
            if l.strip():
                r = json.loads(l); docs[r['id']] = r
    src_docs = []
    for i in ids:
        dom, k = i.rsplit('-', 1)
        cands = [d for d in docs.values() if d['id'] == i]
        if not cands:                                   # 发布的数据分片按 (text, type) 记金标，这里只要文本与类型
            cands = [d for d in docs.values() if d.get('domain') == dom and d['id'].endswith('-%s' % k)]
        d = cands[0]
        src_docs.append({'id': d['id'], 'sentences': d['sentences'],
                         'gold_entities': [{'text': e['text'], 'type': e['type']} for e in d['gold_entities']]})
    # 发布件是 CRLF 行尾（仓库按字节提交）；V18 管线以文本模式读指南，提示词里是 LF：这里同样按 LF 比较与组合
    ref_lf = ref.replace('\r\n', '\n')
    mine = compose_guideline(open(GUIDE_U, encoding='utf-8').read(), src_docs)
    ok = (mine == ref_lf)
    first = next((k for k in range(min(len(mine), len(ref_lf))) if mine[k] != ref_lf[k]), None)
    print('selfcheck: g_civ_rand.md recomposed from g_b0.md + %s -> %s%s' % (ids, 'IDENTICAL' if ok else 'DIFFERS', '' if ok else ' (first difference at %d: %r vs %r)' % (first, mine[first:first + 40], ref_lf[first:first + 40])))
    log('selfcheck: guideline renderer reproduces the released g_civ_rand.md: %s' % ok)
    if not ok:
        sys.exit(1)


# ---------- prepare ----------
def released_docs():
    out = []
    for p in RELEASED_CORPORA:
        if os.path.exists(p):
            out += [json.loads(l) for l in open(p, encoding='utf-8') if l.strip()]
    return out


def sent_set(d):
    return {''.join(s.split()) for s in d['sentences']}


def dedupe_report(pool, docs):
    """与 ND1 其他池、与已发布语料：完全重复的文档数，句级 Jaccard 的最大值。
    规范键 = '\\n'.join(sentences)（生成器的 text 字段由此而来；已发布分片文件不带 text，只带 sentences）。"""
    canon = lambda d: '\n'.join(d['sentences'])
    others = []
    for q in POOLS:
        if q != pool and os.path.exists(f_batch(q)):
            others += [('ND1/' + q, d) for d in read_jsonl(f_batch(q))]
    if not SBX:
        others += [('released', d) for d in released_docs()]
    texts = {canon(d) for _, d in others}
    dup = sum(1 for d in docs if canon(d) in texts)
    osets = [(tag, sent_set(d)) for tag, d in others]
    mx, mx_tag = 0.0, None
    for d in docs:
        s = sent_set(d)
        for tag, t in osets:
            j = len(s & t) / len(s | t)
            if j > mx + 1e-12:
                mx, mx_tag = j, tag
    return {'pool': pool, 'n_docs': len(docs), 'compared_against': sorted({t for t, _ in osets}),
            'exact_duplicate_documents': dup, 'max_sentence_jaccard': round(mx, 4), 'against': mx_tag}


def cmd_prepare(a):
    pool = a.pool
    prefix, seed, n, s_seed, s_n = POOLS[pool]
    seed, n = (s_seed, s_n) if SBX else (seed, n)
    if not SBX:
        prereg_pinned()
        if pool == 'cert':
            assert os.path.exists(fp('ND1_FROZEN_SPEC.json')), '证书批须在冻结规格写定之后才生成'
    out_dir = fp('batches', pool)
    r = subprocess.run([sys.executable, '-I', GEN_COPY, f_lex(), str(seed), str(n), out_dir, prefix],
                       capture_output=True, text=True, encoding='utf-8', errors='replace')
    assert r.returncode == 0, r.stderr[-600:]
    golds = {g['doc_id']: g for g in read_jsonl(os.path.join(out_dir, 'gold.jsonl'))}
    docs = read_jsonl(os.path.join(out_dir, 'documents.jsonl'))
    assert len(docs) == n and {d['id'] for d in docs} == set(golds), '文档与金标不一一对应'
    for d in docs:
        d['gold_entities'] = golds[d['id']]['entities']
        d['gold_relations'] = golds[d['id']]['relations']
    write_jsonl(f_batch(pool), docs)
    rep = dedupe_report(pool, docs)
    man_path = fp('ND1_BATCH_MANIFEST.json')
    man = json.load(open(man_path, encoding='utf-8')) if os.path.exists(man_path) else {'run': 'ND1', 'scope': 'sandbox' if SBX else 'formal', 'pools': {}}
    man['pools'][pool] = {'seed': seed, 'n': n, 'id_prefix': prefix, 'lexicon_sha256': sha256_file(f_lex()),
                          'generator_copy_sha256': sha256_file(GEN_COPY), 'batch_sha256': sha256_file(f_batch(pool)),
                          'ids': [d['id'] for d in docs], 'dedupe': rep, 'generated_at': now8()}
    man['generated_at'] = now8()
    dump_json(man_path, man)
    log(f"prepare[{pool}]: seed={seed} n={n} prefix={prefix} | sha(batch)={man['pools'][pool]['batch_sha256'][:12]}… | "
        f"exact duplicates {rep['exact_duplicate_documents']} | max sentence Jaccard {rep['max_sentence_jaccard']}")
    print(f"prepare OK [{pool}]: {len(docs)} docs, seed {seed}, prefix {prefix} | batch sha256 {man['pools'][pool]['batch_sha256']}")
    print('  dedupe:', json.dumps(rep, ensure_ascii=False))
    assert rep['exact_duplicate_documents'] == 0, '与已有语料有完全重复的文档'


# ---------- guideline ----------
def draw_demos():
    docs = read_jsonl(f_batch('demo'))
    ks = sorted(random.Random(SEED_DRAW).sample(range(len(docs)), 2))
    return [docs[k] for k in ks]


def cmd_build_guideline(a):
    demos = draw_demos()
    text = compose_guideline(open(GUIDE_U, encoding='utf-8').read(), demos)          # 基指南按 LF 读入（同 V18 的提示词）
    out = fp('guidelines', 'ND1_g_A1.md')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, 'w', encoding='utf-8', newline='\n') as f:
        f.write(text)
    rec = {'base': {'path': 'guidelines/g_b0.md (release; CRLF bytes as committed)', 'sha256_bytes': sha256_file(GUIDE_U),
                    'sha256_text_lf': hashlib.sha256(open(GUIDE_U, encoding='utf-8').read().encode('utf-8')).hexdigest()},
           'demos': [{'id': d['id'], 'n_sent': len(d['sentences']), 'n_gold_entities': len(d['gold_entities'])} for d in demos],
           'seed_draw': SEED_DRAW, 'a1': {'path': os.path.relpath(out, N1).replace(os.sep, '/'), 'sha256': sha256_file(out)},
           'built_at': now8()}
    dump_json(fp('ND1_GUIDELINE_BUILD.json'), rec)
    log(f"build-guideline: demos {[d['id'] for d in demos]} | sha(A1)={rec['a1']['sha256'][:12]}…")
    print('build-guideline OK:', [d['id'] for d in demos], '| sha256', rec['a1']['sha256'])


def load_a1():
    rec = json.load(open(fp('ND1_GUIDELINE_BUILD.json'), encoding='utf-8'))
    p = os.path.join(N1, rec['a1']['path'])                 # 记录里的相对路径已含 sandbox/（沙盘作用域）
    assert sha256_file(p) == rec['a1']['sha256'], 'A1 指南与构建记录不符'
    return open(p, encoding='utf-8').read()


# ---------- rules ----------
def derive_rule_table(meta):
    """引导词表：金标 Capability 跨度之前、同一小句内紧邻的两个字符；按（文档, 实体）计出现该引导词的次数。
    保留率 = prefix_verb(实体, 词表) 为真的金标 Capability 实体占比（与主域"由归纳金标导出、保留率 99.6%"同一读法）。"""
    cnt = collections.Counter()
    caps = 0; kept = 0
    table_verbs = collections.defaultdict(set)
    for d in meta:
        ss = [''.join(s.split()) for s in d['sentences']]
        for t, ty in dedup([(norm(e['text']), e['type']) for e in d['gold_entities']]):
            if ty != 'Capability':
                continue
            caps += 1
            for s in ss:
                start = 0
                while True:
                    i = s.find(t, start)
                    if i < 0:
                        break
                    pre = re.split(r'[，。；、：]', s[:i])[-1]
                    if len(pre) >= 2:
                        table_verbs[(d['id'], t)].add(pre[-2:])
                    start = i + 1
    for k, vs in table_verbs.items():
        for v in vs:
            cnt[v] += 1
    table = sorted(cnt)
    for d in meta:
        for t, ty in dedup([(norm(e['text']), e['type']) for e in d['gold_entities']]):
            if ty == 'Capability':
                kept += int(bool(table) and prefix_verb(d, t, table))
    return {'table': table, 'counts': dict(cnt.most_common()), 'gold_capabilities': caps,
            'retention': round(kept / caps, 4) if caps else None}


def cmd_derive_rules(a):
    meta = read_jsonl(f_batch('dev'))
    rec = derive_rule_table(meta)
    rec.update(batch='dev', n_docs=len(meta), batch_sha256=sha256_file(f_batch('dev')), derived_at=now8())
    os.makedirs(os.path.dirname(fp('rules', 'ND1_RULE_TABLE.json')), exist_ok=True)
    dump_json(fp('rules', 'ND1_RULE_TABLE.json'), rec)
    log(f"derive-rules: table={rec['table']} retention={rec['retention']} ({rec['gold_capabilities']} gold Capability entities)")
    print('derive-rules OK:', json.dumps({k: rec[k] for k in ('table', 'counts', 'gold_capabilities', 'retention')}, ensure_ascii=False))


def load_rule_table():
    return json.load(open(fp('rules', 'ND1_RULE_TABLE.json'), encoding='utf-8'))['table']


# ---------- sandbox ----------
def cmd_sandbox(a):
    require_gate(); used = gpu_preflight_nd1()
    dev = read_jsonl(f_batch('dev'))
    assert SBX and len(dev) == 3, '沙盘只在 sandbox 作用域、用草稿域的 3 篇文档'
    gu = open(GUIDE_U, encoding='utf-8').read(); ga1 = load_a1()
    wl = load_rule_table()
    stripped = [strip_gold(d) for d in dev]
    f0, f1 = fp('annotations', 'sbx_A0.jsonl'), fp('annotations', 'sbx_A1.jsonl')
    os.makedirs(os.path.dirname(f0), exist_ok=True)
    for p in (f0, f1):
        if os.path.exists(p):
            os.remove(p)
    log(f'sandbox: START used={used}MiB | 3 draft-domain docs × 1 model (qwen2.5-7b) × 2 guidelines = 6 calls | 提示词不含金标')
    t0 = time.time()
    annotate_docs(stripped, gu, f0, only_models={'qwen2.5-7b'}, tag_prefix='sandbox/A0 ')
    annotate_docs(stripped, ga1, f1, only_models={'qwen2.5-7b'}, tag_prefix='sandbox/A1 ')
    rows = read_jsonl(f0) + read_jsonl(f1)
    bad = [(r['qid'], r['model']) for r in rows if not r.get('parse_ok')]
    A0 = load_batch(f0, dev, M4); A1 = load_batch(f1, dev, M4)
    r0, _ = arm_readings(dev, A0); r1, _ = arm_readings(dev, vcap(dev, A1, wl))
    dev_read, thr = derive_all(dev, A0, A1, wl)
    rep = {'scope': 'sandbox', 'n_calls': len(rows), 'parse_failures': bad,
           'latency_s': sorted(r['latency'] for r in rows), 'n_out': [r['n_out'] for r in rows],
           'truncated_900': sum(1 for r in rows if r['n_out'] >= MAX_NEW),
           'strict_A0_raw': r0['strict'], 'strict_A1_vcap': r1['strict'], 'rule_table': wl,
           'threshold_derivation': thr, 'elapsed_s': round(time.time() - t0, 1), 'made_at': now8()}
    dump_json(fp('ND1_SANDBOX_REPORT.json'), rep)
    print(json.dumps(rep, ensure_ascii=False, indent=1))
    if bad:
        log(f'sandbox: 解析失败 {len(bad)} → 停止，不进入正式域')
        print('解析失败 → 停止'); sys.exit(1)
    log(f'sandbox: DONE elapsed={rep["elapsed_s"]}s'); print('沙盘通过。')


# ---------- run ----------
def check_cert(spec):
    """证书批须是冻结之后按冻结规格写定的种子、篇数与前缀生成的，且与批次清单里的哈希一致。"""
    man = json.load(open(fp('ND1_BATCH_MANIFEST.json'), encoding='utf-8'))
    c, want = man['pools']['cert'], spec['cert_pool']
    assert (c['seed'], c['n'], c['id_prefix']) == (want['seed'], want['n'], want['prefix']), '证书批的种子 / 篇数 / 前缀与冻结规格不符'
    assert c['generated_at'] >= spec['frozen_at'], '证书批不是在冻结之后生成的（时间戳为秒级分辨率，允许同秒）'
    assert sha256_file(f_batch('cert')) == c['batch_sha256'], '证书批与批次清单不符'
    return c


def cmd_run(a):
    require_gate(); used = gpu_preflight_nd1()
    assert a.arm in ('A0', 'A1') and a.batch in ('dev', 'cert')
    if not SBX:
        prereg_pinned()
        if a.batch == 'cert':
            check_cert(json.load(open(fp('ND1_FROZEN_SPEC.json'), encoding='utf-8')))
    guide = open(GUIDE_U, encoding='utf-8').read() if a.arm == 'A0' else load_a1()
    out = f_ann(a.batch, a.arm)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    docs = [strip_gold(d) for d in read_jsonl(f_batch(a.batch))]
    log(f'run: START arm={a.arm} batch={a.batch} | docs={len(docs)} out={os.path.basename(out)} | GPU used={used}MiB | 提示词不含金标')
    t0 = time.time()
    annotate_docs(docs, guide, out, tag_prefix=f'run/{a.batch}/{a.arm} ')
    log(f'run: DONE arm={a.arm} batch={a.batch} elapsed={time.time()-t0:.0f}s | out_sha256={sha256_file(out)}')
    print('RUN DONE ->', out)


# ---------- anchor ----------
def build_anchor_items(meta, rng):
    """步骤零的金标条目：开发批全部金标实体（按文档去重）按类型分层，比例配额取整（最大余数法）抽 N_GOLD 条。"""
    pool = []
    for d in meta:
        seen = set()
        for e in d['gold_entities']:
            if (e['text'], e['type']) not in seen:
                seen.add((e['text'], e['type'])); pool.append((d['id'], e['text'], e['type']))
    by = collections.defaultdict(list)
    for x in pool:
        by[x[2]].append(x)
    base = {t: N_GOLD * len(v) / len(pool) for t, v in by.items()}
    quota = {t: min(int(math.floor(base[t])), len(by[t])) for t in by}      # 池小于配额的类型全取
    rem = min(N_GOLD - sum(quota.values()), sum(len(by[t]) - quota[t] for t in by))
    for t in sorted(by, key=lambda t: -(base[t] - quota[t]))[:rem]:
        quota[t] += 1
    gold = []
    for t in sorted(by):
        gold += rng.sample(by[t], quota[t])
    return gold, quota, {t: len(v) for t, v in by.items()}


def cmd_anchor(a):
    assert a.stage in ('build', 'judge', 'read')
    if not SBX:
        prereg_pinned()
    meta = read_jsonl(f_batch('dev'))
    os.makedirs(fp('anchor'), exist_ok=True)
    f_items, f_judge = fp('anchor', 'nd1_items.jsonl'), fp('anchor', 'nd1_judge.jsonl')
    if a.stage == 'build':
        A0 = load_batch(f_ann('dev', 'A0'), meta, M4)
        got = {m: set(A0.get(m, {})) for m in M4}
        assert all(got[m] == {d['id'] for d in meta} for m in M4), '开发批 A0 标注不完整'
        global rng
        rng = random.Random(SEED_ANCHOR)                      # 注入缺陷构造函数（逐字拷贝）用的全局随机源
        gold, quota, pool_by = build_anchor_items(meta, rng)
        docs = {d['id']: d for d in meta}
        items = [{'item_id': 'ND1A-G%03d' % (i + 1), 'arm': 'gold', 'defect': None, 'rule': 'intact', 'qid': q, 'text': t, 'typ': y}
                 for i, (q, t, y) in enumerate(gold)]
        # 注入缺陷：金标条目按种子置换后均分三类，各 N_PER_DEFECT 条；未解析出的条目不计入
        order = list(gold); rng.shuffle(order)
        makers = [('D1', make_type_swap), ('D2', make_boundary_shift), ('D3', make_spurious_span)]
        inj = []; unresolved = collections.Counter(); swaps = collections.Counter(); rules = collections.Counter()
        n_def = min(N_PER_DEFECT, len(gold) // 3)
        for k, base in enumerate(order[:n_def * 3]):
            code, maker = makers[k // n_def]
            text, typ, rule = maker({'text': base[1], 'typ': base[2]}, d=docs[base[0]])
            rules[(code, rule)] += 1
            if rule == 'unresolved':
                unresolved[code] += 1; continue
            if code == 'D1':
                swaps['%s->%s' % (base[2], typ)] += 1
            inj.append({'item_id': 'ND1A-I%03d' % (len(inj) + 1), 'arm': 'inj', 'defect': code, 'rule': rule,
                        'qid': base[0], 'text': text, 'typ': typ, 'base': [base[1], base[2]]})
        # 对照条目：未修订臂 ≥3/4 票、不在该文档金标（归一化后），抽 N_CTRL
        ctrl_pool = []
        for d in meta:
            g = {(norm(e['text']), e['type']) for e in d['gold_entities']}
            votes = collections.Counter()
            for m in M4:
                for it in {(norm(e['text']), e['type']) for e in A0[m][d['id']]['entities']}:
                    votes[it] += 1
            ctrl_pool += [(d['id'], it[0], it[1]) for it, c in votes.items() if c >= 3 and it not in g]
        rng.shuffle(ctrl_pool)
        ctrl = ctrl_pool[:N_CTRL]
        items += [{'item_id': 'ND1A-C%03d' % (i + 1), 'arm': 'ctrl', 'defect': None, 'rule': 'consensus_nongold', 'qid': q, 'text': t, 'typ': y}
                  for i, (q, t, y) in enumerate(ctrl)]
        allit = items + inj
        rng.shuffle(allit)
        for k, x in enumerate(allit):
            x['order'] = k
        write_jsonl(f_items, allit)
        spec = {'experiment': 'ND1_step_zero', 'built_at': now8(), 'seed': SEED_ANCHOR, 'n_items': len(allit),
                'arms': {'gold': len(gold), 'ctrl': len(ctrl), 'ctrl_pool': len(ctrl_pool), 'inj': dict(collections.Counter(x['defect'] for x in inj))},
                'gold_quota_by_type': quota, 'gold_pool_by_type': pool_by, 'unresolved': dict(unresolved),
                'rules_by_defect': {'%s/%s' % k: v for k, v in sorted(rules.items())}, 'D1_swaps': dict(swaps),
                'prompt_sha256_SYS_TMPL': hashlib.sha256(SYS_TMPL.encode('utf-8')).hexdigest(),
                'items_sha256': sha256_file(f_items), 'dev_batch_sha256': sha256_file(f_batch('dev')), 'A0_sha256': sha256_file(f_ann('dev', 'A0'))}
        dump_json(fp('anchor', 'ND1_ANCHOR_ITEMS_SPEC.json'), spec)
        log(f"anchor build: {len(allit)} items (gold {len(gold)} / ctrl {len(ctrl)} of {len(ctrl_pool)} / inj {len(inj)}) | sha(items)={spec['items_sha256'][:12]}…")
        print('anchor build OK:', json.dumps({k: spec[k] for k in ('n_items', 'arms', 'gold_quota_by_type', 'rules_by_defect')}, ensure_ascii=False))
    elif a.stage == 'judge':
        ds_key = os.environ.get('DEEPSEEK_API_KEY'); glm_key = os.environ.get('ZHIPU_API_KEY')
        assert ds_key and glm_key, 'DEEPSEEK_API_KEY / ZHIPU_API_KEY 未设置'
        items = sorted(read_jsonl(f_items), key=lambda x: x['order'])
        docs = {d['id']: d for d in read_jsonl(f_batch('dev'))}
        done = set()
        if os.path.exists(f_judge):
            done = {json.loads(l)['item_id'] for l in open(f_judge, encoding='utf-8') if l.strip()}
        todo = [x for x in items if x['item_id'] not in done]
        stats = {'ds_calls': 0, 'glm_calls': 0, 'models': collections.Counter()}
        lock = threading.Lock()

        def post(url, key, body):
            req = urllib.request.Request(url, data=json.dumps(body).encode('utf-8'),
                                         headers={'Content-Type': 'application/json', 'Authorization': 'Bearer ' + key})
            with urllib.request.urlopen(req, timeout=180) as r:
                return json.loads(r.read().decode('utf-8'))

        def ds_call(messages, max_tokens=400, tries=6):
            for k in range(tries):
                try:
                    d = post(DS_URL, ds_key, {'model': 'deepseek-chat', 'messages': messages, 'temperature': 0, 'max_tokens': max_tokens})
                    with lock:
                        stats['ds_calls'] += 1; stats['models']['ds:' + str(d.get('model', ''))] += 1
                    return (d['choices'][0]['message']['content'] or '')
                except Exception:
                    time.sleep(4 * (k + 1))
            return None

        def glm_call(messages, max_tokens=2000, tries=5):
            for k in range(tries):
                try:
                    d = post(GLM_URL, glm_key, {'model': 'glm-4.6', 'messages': messages, 'temperature': 0, 'max_tokens': max_tokens, 'thinking': {'type': 'disabled'}})
                    msg = d['choices'][0]['message']
                    with lock:
                        stats['glm_calls'] += 1; stats['models']['glm:' + str(d.get('model', ''))] += 1
                    return msg.get('content') or msg.get('reasoning_content') or ''
                except Exception:
                    time.sleep(3 * (k + 1))
            return None

        def work(x):
            msgs = [{'role': 'system', 'content': SYS_TMPL}, {'role': 'user', 'content': build_prompt(docs[x['qid']], x['text'], x['typ'])}]
            t1 = ds_call(msgs, max_tokens=400); t2 = glm_call(msgs, max_tokens=2000)
            v1, v2 = parse_verdict(t1), parse_verdict(t2)
            if v1 is None:                              # 一次强化重试（与 G1 相同）
                t1b = ds_call(msgs + [{'role': 'assistant', 'content': ''}, {'role': 'user', 'content': '只输出一行：判定：应当抽取 / 判定：不应当抽取 / 判定：歧义'}], max_tokens=20)
                v1 = parse_verdict(t1b) or v1; t1 = (t1 or '') + ' || ' + (t1b or '')
            if v2 is None:
                t2b = glm_call([{'role': 'user', 'content': msgs[-1]['content'] + '\n\n只输出一行「判定：X」，X ∈ {应当抽取, 不应当抽取, 歧义}。'}], max_tokens=2000)
                v2 = parse_verdict(t2b) or v2; t2 = (t2 or '') + ' || ' + (t2b or '')
            rec = {'item_id': x['item_id'], 'arm': x['arm'], 'defect': x['defect'], 'rule': x['rule'], 'qid': x['qid'], 'text': x['text'], 'typ': x['typ'],
                   'ds': v1, 'glm': v2, 'raw_ds': (t1 or '')[-160:], 'raw_glm': (t2 or '')[-160:], 'ts': now8()}
            with lock:
                with open(f_judge, 'a', encoding='utf-8', newline='\n') as f:
                    f.write(json.dumps(rec, ensure_ascii=False) + '\n')
            time.sleep(0.3)
            return rec

        log(f'anchor judge: START done {len(done)} todo {len(todo)} | requested models deepseek-chat / glm-4.6 (thinking disabled)')
        with ThreadPoolExecutor(max_workers=a.workers) as ex:
            recs = list(ex.map(work, todo))
        nones = sum(1 for r in recs for j in ('ds', 'glm') if r[j] is None)
        msg = 'anchor judge: END %d judged | unparseable verdicts %d | calls ds %d glm %d | served models %s' % (len(recs), nones, stats['ds_calls'], stats['glm_calls'], json.dumps(stats['models'], ensure_ascii=False))
        log(msg); print(msg)
    else:
        recs = read_jsonl(f_judge)

        def vr(rows, j, val):
            v = [r[j] for r in rows if r[j] is not None]
            return round(sum(1 for x in v if x == val) / len(v), 4) if v else None

        def kappa(rows):
            a = [(r['ds'], r['glm']) for r in rows if r['ds'] and r['glm']]
            if not a:
                return None
            cats = sorted({x for p in a for x in p}); n = len(a)
            po = sum(1 for x, y in a if x == y) / n
            pe = sum((sum(1 for x, _ in a if x == c) / n) * (sum(1 for _, y in a if y == c) / n) for c in cats)
            return round((po - pe) / (1 - pe), 4) if pe < 1 else None
        G = [r for r in recs if r['arm'] == 'gold']; C = [r for r in recs if r['arm'] == 'ctrl']; I = [r for r in recs if r['arm'] == 'inj']

        def joint(rows, val):
            v = [r for r in rows if r['ds'] and r['glm']]
            return round(sum(1 for r in v if r['ds'] == val and r['glm'] == val) / len(v), 4) if v else None
        inj = {code: {'n': sum(1 for r in I if r['defect'] == code),
                      'joint_reject': joint([r for r in I if r['defect'] == code], '不应当'),
                      'ds_reject': vr([r for r in I if r['defect'] == code], 'ds', '不应当'),
                      'glm_reject': vr([r for r in I if r['defect'] == code], 'glm', '不应当')} for code in ('D1', 'D2', 'D3')}
        pre = (inj['D1']['joint_reject'] or 0) >= ANCHOR_PRECONDITION and (inj['D3']['joint_reject'] or 0) >= ANCHOR_PRECONDITION
        out = {'run': 'ND1', 'stage': 'step_zero', 'n_items': len(recs), 'n_gold': len(G), 'n_ctrl': len(C), 'n_inj': len(I),
               'gold_endorsement': {'ds': vr(G, 'ds', '应当抽取'), 'glm': vr(G, 'glm', '应当抽取')},
               'ctrl_reject': {'ds': vr(C, 'ds', '不应当'), 'glm': vr(C, 'glm', '不应当'), 'joint': joint(C, '不应当')},
               'gold_joint_reject': joint(G, '不应当'),
               'separation': {'ds': round(vr(G, 'ds', '应当抽取') - vr(C, 'ds', '应当抽取'), 4) if vr(G, 'ds', '应当抽取') is not None and vr(C, 'ds', '应当抽取') is not None else None,
                              'glm': round(vr(G, 'glm', '应当抽取') - vr(C, 'glm', '应当抽取'), 4) if vr(G, 'glm', '应当抽取') is not None and vr(C, 'glm', '应当抽取') is not None else None},
               'kappa': {'gold': kappa(G), 'ctrl': kappa(C), 'all': kappa(recs)},
               'injection': inj, 'injection_precondition': {'rule': '两裁判共同拒收的类型替换与虚构跨度条目各不低于 %.2f' % ANCHOR_PRECONDITION, 'met': bool(pre)},
               'unparseable': sum(1 for r in recs for j in ('ds', 'glm') if r[j] is None),
               'items_sha256': sha256_file(f_items), 'judge_sha256': sha256_file(f_judge), 'read_at': now8()}
        dump_json(fp('anchor', 'ND1_ANCHOR_READINGS.json'), out)
        print(json.dumps(out, ensure_ascii=False, indent=1))
        log(f"anchor read: gold endorsement ds={out['gold_endorsement']['ds']} glm={out['gold_endorsement']['glm']} | injection precondition met={pre}")


# ---------- readings ----------
def boot_lb_se(vals, n=B_BOOT, seed=SEED_BOOT):
    """文档自助：均值的 95% 下界与自助标准误（B、种子预注册）。"""
    rng = random.Random(seed); L = len(vals); ms = []
    if not L:
        return 0.0, 0.0
    mean = sum(vals) / L
    for _ in range(n):
        ms.append(sum(vals[rng.randrange(L)] for _ in range(L)) / L)
    ms.sort()
    return ms[int(0.025 * n)], (sum((m - mean) ** 2 for m in ms) / (n - 1)) ** 0.5


def arm_readings(meta, A, wl=None):
    """一个配置的读数：逐文档 strict set-F1（四标注者均值）、自助下界与标准误、偏离计数与 guard，以及关系层读数。"""
    if wl is not None:
        A = vcap(meta, A, wl)
    s, d = ent_stats(meta, A)
    vals = [d[q] for q in sorted(d)]
    lb, se = boot_lb_se(vals)
    s.update(lb=lb, se=se, rel=rel_stats(meta, A)['strict'], n_docs=len(vals))
    return s, d


def cond(s, s0, floor):
    """条件 (i)(ii)(iii′)(iv)(vi)；(ii) 读在下界上。"""
    eta = (s['dev'] / s0['dev']) if s0['dev'] else None
    ok = dict(i=eta is not None and eta <= ETA_MAX,
              ii=s['lb'] >= floor,
              iii_p=(s['cap_spur'] <= s0['cap_spur']) and (s['cap_miss'] <= s0['cap_miss']),
              iv=s['guard'] is not None and s['guard'] >= GUARD_MIN)
    mse = ((s['strict'] - floor) / s['se']) if s['se'] else None
    return dict(i=eta, ii=s['strict'], lo=s['lb'], se=s['se'], iv=s['guard'], mse=mse,
                vi=(mse is not None and mse > 2.0), ok=ok, all_pass=all(ok.values()),
                other_pass=all(ok[k] for k in ('i', 'iii_p', 'iv')))


def derive_floor(arms):
    """S8.7 规则的预注册操作化：按其余条件（(i)(iii′)(iv)）是否全满足分两组；间隙 = 满足组最小下界 − 不满足组最大下界；
    地板 = 间隙中点向下取整到 0.05；取整点落在间隙之外（间隙窄于 0.05）则阈值作废，按同一规则重设为间隙内最小的 0.05 格点；
    仍没有格点、或任一组为空、或两组交错，规则给不出值 → 回落 0.85 并标注。arms: {name: dict(lb, other_pass)}"""
    sat = {k: v['lb'] for k, v in arms.items() if v['other_pass']}
    uns = {k: v['lb'] for k, v in arms.items() if not v['other_pass']}
    out = {'rule': 'gap between the lowest lower bound of the configurations that meet the other conditions and the highest of those that do not; midpoint rounded down to 0.05',
           'satisfying': sat, 'not_satisfying': uns}
    if not sat or not uns:
        out.update(floor=FALLBACK_FLOOR, rule_identified=False, why='一组为空')
        return out
    lo_gap, hi_gap = max(uns.values()), min(sat.values())
    out.update(gap=[lo_gap, hi_gap])
    if hi_gap <= lo_gap:
        out.update(floor=FALLBACK_FLOOR, rule_identified=False, why='两组交错或相接，间隙不为正')
        return out
    mid = (lo_gap + hi_gap) / 2
    r = math.floor(mid / 0.05 + 1e-9) * 0.05
    out.update(midpoint=round(mid, 6), rounded_down=round(r, 2))
    if r > lo_gap:
        out.update(floor=round(r, 2), rule_identified=True)
        return out
    r2 = math.floor(lo_gap / 0.05 + 1e-9) * 0.05 + 0.05          # 间隙内最小的格点
    if r2 < hi_gap:
        out.update(floor=round(r2, 2), rule_identified=True, voided_once=True, why='取整点落在间隙之外，按同一规则重设为间隙内最小的格点')
        return out
    out.update(floor=FALLBACK_FLOOR, rule_identified=False, why='间隙内没有 0.05 格点')
    return out


def derive_all(meta, A0, A1, wl):
    """开发批：三个配置（A0 未修订；A1 加两篇示范；A2 = A1 + 验证规则）的读数、条件、阈值导出与配置选择。"""
    s0, d0 = arm_readings(meta, A0)
    s1, d1 = arm_readings(meta, A1)
    s2, d2 = arm_readings(meta, A1, wl)
    read = {'A0': s0, 'A1': s1, 'A2': s2}
    thr = derive_floor({k: {'lb': v['lb'], 'other_pass': cond(v, s0, 0.0)['other_pass']} for k, v in read.items()})
    floor = thr['floor']
    conds = {k: cond(v, s0, floor) for k, v in read.items()}
    adm = [k for k in ('A1', 'A2') if conds[k]['all_pass']]
    sel = None
    if adm:
        best = max(read[k]['strict'] for k in adm)
        sel = sorted([k for k in adm if read[k]['strict'] == best], key=lambda k: LAYERS[k])[0]
    # 融合（披露项，不参与选择）；四个标注者不全时（沙盘只有 1 个模型）不算
    fus = None
    if all(m in A0 and m in A1 for m in M4):
        fus = {}
        for k, A in (('A0', A0), ('A1', A1), ('A2', vcap(meta, A1, wl))):
            F, _ = mv_fused(meta, A, TAU)
            fus[k], _ = arm_readings(meta, F)
    pb = {k: {kk: num4(v) for kk, v in paired_boot(dm, d0, n=B_BOOT, seed=SEED_BOOT).items() if kk in ('mean', 'lo', 'hi')}
          for k, dm in (('A1', d1), ('A2', d2))}
    return {'batch': 'dev', 'n_docs': len(meta), 'arms': read, 'fused_disclosure': fus,
            'rule_table': wl, 'conditions': conds, 'admissible': adm, 'selected': sel, 'paired_boot': pb}, thr


def cmd_derive(a):
    if not SBX:
        prereg_pinned()
    meta = read_jsonl(f_batch('dev'))
    if a.dry:
        assert SBX, '--dry 只在 sandbox 作用域'
        os.makedirs(os.path.dirname(f_ann('dev', 'A0')), exist_ok=True)
        A0, A1 = fake_annotations(meta)
        for nm, A in (('A0', A0), ('A1', A1)):
            write_jsonl(f_ann('dev', nm), [A[m][q] for m in M4 for q in sorted(A[m])])
    A0 = load_batch(f_ann('dev', 'A0'), meta, M4); A1 = load_batch(f_ann('dev', 'A1'), meta, M4)
    for nm, A in (('A0', A0), ('A1', A1)):
        assert all({d['id'] for d in meta} <= set(A.get(m, {})) for m in M4), f'开发批 {nm} 标注不完整'
    wl = load_rule_table()
    log(f"derive: START dev n={len(meta)} | 读取金标（开发批评分用）| dry={bool(a.dry)}")
    dev, thr = derive_all(meta, A0, A1, wl)
    dev.update(dry_run=bool(a.dry), batch_sha256=sha256_file(f_batch('dev')),
               annotations={nm: sha256_file(f_ann('dev', nm)) for nm in ('A0', 'A1')},
               seeds={'boot': (B_BOOT, SEED_BOOT)}, derived_at=now8())
    dump_json(fp('ND1_DEV_READINGS.json'), dev)
    dump_json(fp('ND1_THRESHOLD_DERIVATION.json'), dict(thr, dev_readings_sha256=sha256_file(fp('ND1_DEV_READINGS.json')), derived_at=now8(), dry_run=bool(a.dry)))
    print(json.dumps({k: dev[k] for k in ('arms', 'conditions', 'admissible', 'selected')}, ensure_ascii=False, indent=1))
    print('threshold:', json.dumps(thr, ensure_ascii=False))
    log(f"derive: DONE floor={thr['floor']} selected={dev['selected']} admissible={dev['admissible']}")


# ---------- freeze ----------
def cmd_freeze(a):
    if not SBX:
        prereg_pinned()
    man = json.load(open(fp('ND1_BATCH_MANIFEST.json'), encoding='utf-8'))
    thr = json.load(open(fp('ND1_THRESHOLD_DERIVATION.json'), encoding='utf-8'))
    dev = json.load(open(fp('ND1_DEV_READINGS.json'), encoding='utf-8'))
    assert (SBX or not dev.get('dry_run')), '假标注的读数不能冻结（正式域）'
    assert sha256_file(fp('ND1_DEV_READINGS.json')) == thr['dev_readings_sha256']
    statement = open(fp('prereg', 'ND1_CONVENTION_STATEMENT.md'), encoding='utf-8').read()
    if not SBX:                                             # 正式域：惯例声明须由数据所有者签署（沙盘不要求）
        signed = [l for l in statement.split('\n') if l.startswith('签署（数据所有者，日期）：')]
        assert signed and len(signed[0].replace('签署（数据所有者，日期）：', '').strip()) >= 4 and '____' not in signed[0], '惯例声明尚未由数据所有者签署'
    anchor_path = fp('anchor', 'ND1_ANCHOR_READINGS.json')
    if not SBX:
        assert os.path.exists(anchor_path), '步骤零（有效性锚 + 注入分析）的读数尚无'
    anchor = json.load(open(anchor_path, encoding='utf-8')) if os.path.exists(anchor_path) else \
        {'items_sha256': None, 'judge_sha256': None, 'injection_precondition': {'met': None, 'note': '沙盘：未调用裁判模型'}}
    spec = {'run': 'ND1', 'frozen_at': now8(),
            'prereg': {'path': 'prereg/ND1_PREREG.md', 'sha256': sha256_file(fp('prereg', 'ND1_PREREG.md'))},
            'statement': {'path': 'prereg/ND1_CONVENTION_STATEMENT.md', 'sha256': sha256_file(fp('prereg', 'ND1_CONVENTION_STATEMENT.md'))},
            'generator': {'source_sha256': sha256_file(GEN_SRC), 'copy_sha256': sha256_file(GEN_COPY)},
            'lexicon': {'path': 'lexicon/doc_lexicon_nd1.json', 'sha256': sha256_file(LEX_FORMAL)},
            'batches': {k: {'seed': v['seed'], 'n': v['n'], 'sha256': v['batch_sha256'], 'prefix': v['id_prefix']} for k, v in man['pools'].items() if k != 'cert'},
            'cert_pool': {'seed': POOLS['cert'][1 if not SBX else 3], 'n': POOLS['cert'][2 if not SBX else 4], 'prefix': POOLS['cert'][0],
                          'note': '证书批在冻结之后才按这里写定的种子、篇数与前缀生成；实际哈希记入批次清单，由 check_cert 核对'},
            'guidelines': {'A0_sha256_bytes': sha256_file(GUIDE_U),
                           'A0_sha256_text_lf': hashlib.sha256(open(GUIDE_U, encoding='utf-8').read().encode('utf-8')).hexdigest(),
                           'A1': json.load(open(fp('ND1_GUIDELINE_BUILD.json'), encoding='utf-8'))},
            'rule_table': wl_table(), 'models': [hf_snapshot(repo) for _, repo, _ in MODELS],
            'decoding': {'greedy': True, 'do_sample': False, 'per_doc_seed': 0, 'precision': 'bf16', 'attn': 'sdpa', 'device_map': 'cuda',
                         'max_length_input': MAX_LENGTH, 'max_new_tokens': MAX_NEW, 'chat_template': 'apply_chat_template(add_generation_prompt=True)；Qwen3-8B enable_thinking=False'},
            'fusion_disclosure': {'method': 'majority vote (mv_fused)', 'tau': TAU},
            'threshold': thr, 'selected_arm': dev['selected'],
            'dev_readings_sha256': sha256_file(fp('ND1_DEV_READINGS.json')),
            'anchor': {'items_sha256': anchor['items_sha256'], 'judge_sha256': anchor['judge_sha256'], 'injection_precondition': anchor['injection_precondition']},
            'pipeline_script': {'path': os.path.basename(os.path.abspath(__file__)), 'sha256': sha256_file(os.path.abspath(__file__))},
            'seeds': {'demo_pool': POOLS['demo'][1], 'draw': SEED_DRAW, 'dev': POOLS['dev'][1], 'cert': POOLS['cert'][1], 'boot': (B_BOOT, SEED_BOOT), 'anchor': SEED_ANCHOR}}
    dump_json(fp('ND1_FROZEN_SPEC.json'), spec)
    log(f"freeze: ND1_FROZEN_SPEC.json 写入 | sha(spec)={sha256_file(fp('ND1_FROZEN_SPEC.json'))[:12]}… | floor={thr['floor']} selected={dev['selected']}")
    print('freeze OK -> floor', thr['floor'], '| selected arm', dev['selected'], '| sha256', sha256_file(fp('ND1_FROZEN_SPEC.json')))


def wl_table():
    return json.load(open(fp('rules', 'ND1_RULE_TABLE.json'), encoding='utf-8'))['table']


# ---------- score ----------
def cmd_score(a):
    spec = json.load(open(fp('ND1_FROZEN_SPEC.json'), encoding='utf-8'))
    self_sha = sha256_file(os.path.abspath(__file__))
    pipeline_changed = self_sha != spec['pipeline_script']['sha256']
    if pipeline_changed:            # V18 惯例：冻结后的管线勘误以带日期偏差记录 + 新哈希披露，verdict 如实带出
        m = re.search(r'管线勘误_sha256[：:]\s*([0-9a-f]{64})', open(fp('ND1_DEVIATIONS.md'), encoding='utf-8').read())
        assert m and m.group(1) == self_sha, '管线在冻结后改动且勘误未记录（ND1_DEVIATIONS.md 需含 管线勘误_sha256：<新哈希>）'
    meta = read_jsonl(f_batch('cert'))
    check_cert(spec)
    if a.dry:
        assert SBX, '--dry 只在 sandbox 作用域'
        os.makedirs(os.path.dirname(f_ann('cert', 'A0')), exist_ok=True)
        AU, AR = fake_annotations(meta)
        for nm, A in (('A0', AU), ('A1', AR)):
            write_jsonl(f_ann('cert', nm), [A[m][q] for m in M4 for q in sorted(A[m])])
    sel = spec['selected_arm'] or 'A1'
    A0 = load_batch(f_ann('cert', 'A0'), meta, M4); A1 = load_batch(f_ann('cert', 'A1'), meta, M4)
    for nm, A in (('A0', A0), ('A1', A1)):
        assert all({d['id'] for d in meta} <= set(A.get(m, {})) for m in M4), f'证书批 {nm} 标注不完整'
    wl = spec['rule_table']
    floor = spec['threshold']['floor']
    log(f"score: START cert n={len(meta)} | 读取金标（证书批评分用，仅此一次）| selected={sel} floor={floor} dry={bool(a.dry)}")
    s0, d0 = arm_readings(meta, A0)
    s1, d1 = arm_readings(meta, A1)
    s2, d2 = arm_readings(meta, A1, wl)
    read = {'A0': s0, 'A1': s1, 'A2': s2}; dmap = {'A0': d0, 'A1': d1, 'A2': d2}
    conds = {k: cond(v, s0, floor) for k, v in read.items() if k != 'A0'}
    conds['A0'] = cond(s0, s0, floor)
    # 取整点处判决翻转 → 阈值作废（本次不发证书）
    mid = spec['threshold'].get('midpoint')
    at_mid = cond(read[sel], s0, mid)['all_pass'] if mid is not None else None
    void = (at_mid is not None) and (at_mid != conds[sel]['all_pass'])
    anchor_ok = spec['anchor']['injection_precondition']['met']
    cert = bool(conds[sel]['all_pass']) and not void and anchor_ok and not a.dry
    verdict = {'run': 'ND1', 'generated_at': now8(), 'dry_run': bool(a.dry),
               'verdict': 'CERTIFY' if cert else 'REJECT', 'certificate_issued': cert,
               'selected_arm': sel, 'floor': floor,
               'why': ('选定臂六条件全过' if cert else
                       '注入分析的前提未满足，不发证书' if not anchor_ok else
                       '判决在取整点处翻转，阈值作废' if void else '选定臂在证书批上有条件不过')}
    out = {'run': 'ND1', 'generated_at': now8(), 'tau': TAU, 'batch': 'cert', 'n_docs': len(meta),
           'cert_batch_sha256': sha256_file(f_batch('cert')), 'arms': read, 'conditions': conds,
           'conditions_at_main_floor': {k: cond(v, s0, FLOOR_MAIN) for k, v in read.items()},
           'conditions_at_midpoint': {k: cond(v, s0, mid) for k, v in read.items()} if mid is not None else None,
           'threshold_void_on_cert': void,
           'paired_boot': {k: {kk: num4(v) for kk, v in paired_boot(dmap[k], d0, n=B_BOOT, seed=SEED_BOOT).items() if kk in ('mean', 'lo', 'hi')} for k in ('A1', 'A2')},
           'truncation': {nm: {m: sum(1 for q, r_ in A[m].items() if is_cut(r_, MAX_NEW)) for m in M4} for nm, A in (('A0', A0), ('A1', A1))},
           'parse_failures': {nm: [(m, q) for m in M4 for q, r_ in A[m].items() if not r_.get('parse_ok')] for nm, A in (('A0', A0), ('A1', A1))},
           'anchor_injection_precondition': spec['anchor']['injection_precondition']}
    dump_json(fp('ND1_OPERANDS.json'), out)
    verdict['pipeline_hash_changed_since_freeze'] = pipeline_changed
    dump_json(fp('ND1_VERDICT.json'), verdict)
    dev = json.load(open(fp('ND1_DEV_READINGS.json'), encoding='utf-8')) if os.path.exists(fp('ND1_DEV_READINGS.json')) else None
    write_record(dev=dev, thr=spec['threshold'], sel=sel, cert=out, verdict=verdict, spec=spec)
    log(f"score: DONE verdict={verdict['verdict']} ({verdict['why']})")
    print('VERDICT:', verdict['verdict'], '|', verdict['why'])
    for k in ('A1', 'A2'):
        c = conds[k]
        print(f"  [cert] {k}: eta={c['i']} strict={c['ii']} LB={c['lo']} M/SE={c['mse']} i={c['ok']['i']} iii'={c['ok']['iii_p']} iv={c['ok']['iv']} -> {'PASS' if c['all_pass'] else 'FAIL'}")


def fmt4(x):
    return '—' if x is None else f'{x:.4f}'


def r4(d):
    return {k: round(v, 4) for k, v in (d or {}).items()}


def write_record(dev, thr, sel, cert, verdict, spec):
    L = ['# ND1 证书记录 —— 新域（港口集装箱码头）上行使一次新域规则（仪器先于配置）', '',
         '**性质**：第一方（同方）符合性声明；合成参照、构造性金标；预注册先钉哈希，阈值由开发批读数按 S8.7 规则导出并写定之后才生成证书批。', '',
         f"**判决**：**{verdict['verdict']}**（{verdict['why']}），{verdict['generated_at']}。", '',
         '## 1. 身份', '', '| 项 | 值 |', '|---|---|',
         f"| 预注册 | `ND1_PREREG.md`，SHA-256 `{spec['prereg']['sha256'][:12]}…` |",
         f"| 冻结件 | `ND1_FROZEN_SPEC.json`，SHA-256 `{sha256_file(fp('ND1_FROZEN_SPEC.json'))[:12]}…` |",
         f"| 词表 | 新域词表 SHA-256 `{spec['lexicon']['sha256'][:12]}…`（零重叠核对见 `ND1_LEXICON_CHECK.json`） |",
         f"| 池 | 示范池 {spec['batches']['demo']['n']} 篇（种子 {spec['batches']['demo']['seed']}）；开发批 {spec['batches']['dev']['n']} 篇（种子 {spec['batches']['dev']['seed']}）；证书批 {spec['cert_pool']['n']} 篇（种子 {spec['cert_pool']['seed']}，冻结后生成） |",
         '| 访问日志 | `ND1_ACCESS_LOG.txt`（UTC+8） |', '',
         '## 2. 阈值导出（开发批；S8.7 规则）', '',
         f"- 满足其余条件的配置的下界：{json.dumps(r4(thr.get('satisfying')), ensure_ascii=False)}；不满足的：{json.dumps(r4(thr.get('not_satisfying')), ensure_ascii=False)}",
         f"- 间隙 {[round(x, 4) for x in thr['gap']] if thr.get('gap') else None}；中点 {round(thr['midpoint'], 4) if thr.get('midpoint') is not None else None}；向下取整 {thr.get('rounded_down')}；**地板 = {thr.get('floor')}**（规则{'识别出值' if thr.get('rule_identified') else '未识别出值，回落 0.85'}{("；" + thr['why']) if thr.get('why') else ''}）",
         f"- 配置选择：{sel}（开发批上可采纳的配置：{json.dumps(dev.get('admissible') if dev else [], ensure_ascii=False)}）", '',
         '## 3. 证书批操作数', '', '| 配置 | (i) η ≤ 0.5 | (ii) 下界 ≥ 地板 | (iii′) 不增 | (iv) guard ≥ 0.7 | (vi) M/SE > 2 | 判读 |', '|---|---|---|---|---|---|---|']
    for k in ('A1', 'A2'):
        c = cert['conditions'][k]
        L.append(f"| {k} | {fmt4(c['i'])} | {fmt4(c['ii'])}（下界 {fmt4(c['lo'])}） | {'是' if c['ok']['iii_p'] else '否'} | {fmt4(c['iv'])} | {fmt4(c['mse'])} | {'**通过**' if c['all_pass'] else '**不过**'} |")
    L += ['', f"- 同时报：地板取主域的 0.85 时的判读 " + json.dumps({k: v['all_pass'] for k, v in cert['conditions_at_main_floor'].items()}, ensure_ascii=False)
              + f"；间隙中点处的判读 " + json.dumps({k: v['all_pass'] for k, v in (cert['conditions_at_midpoint'] or {}).items()}, ensure_ascii=False)
              + f"；证书批上阈值是否作废：{cert['threshold_void_on_cert']}",
          f"- 步骤零注入分析的前提：{json.dumps(cert['anchor_injection_precondition'], ensure_ascii=False)}",
          '- 条件 (v)：合成参照上不适用（与 V18 预注册 §3 同款处理，如实注明）。',
          '- 融合配置（多数投票，τ = 0.3）只作披露，见 `ND1_DEV_READINGS.json` / `ND1_OPERANDS.json`。', '',
          '## 4. 治理与披露', '',
          '1. 数据所有者签署惯例声明（同方，如实记录）；2. 裁判模型与标注模型谱系不同；3. 本记录由 `nd1_pipeline.py` 写出，管线哈希在冻结规格里。', '']
    name = 'ND1_CERTIFICATE_RECORD_DRYRUN.md' if verdict.get('dry_run') else 'ND1_CERTIFICATE_RECORD.md'
    if verdict.get('dry_run'):
        L.insert(0, '**（DRY 假数据测试件 —— 无读数效力，不进任何记录链）**'); L.insert(1, '')
    with open(fp(name), 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(L) + '\n')


# ---------- main ----------
def main():
    global SBX, F_LOG
    ap = argparse.ArgumentParser(description='ND1 new-domain instrument-first certificate pipeline')
    ap.add_argument('--scope', choices=['formal', 'sandbox'], default='formal')
    sub = ap.add_subparsers(dest='cmd', required=True)
    sub.add_parser('gate'); sub.add_parser('selfcheck')
    sp = sub.add_parser('prepare'); sp.add_argument('--pool', required=True, choices=['demo', 'dev', 'cert'])
    sub.add_parser('build-guideline'); sub.add_parser('derive-rules'); sub.add_parser('sandbox')
    sp = sub.add_parser('run'); sp.add_argument('--arm', required=True, choices=['A0', 'A1']); sp.add_argument('--batch', required=True, choices=['dev', 'cert'])
    sp = sub.add_parser('anchor'); sp.add_argument('--stage', required=True, choices=['build', 'judge', 'read']); sp.add_argument('--workers', type=int, default=4)
    sp = sub.add_parser('derive'); sp.add_argument('--dry', action='store_true')
    sub.add_parser('freeze')
    sp = sub.add_parser('score'); sp.add_argument('--dry', action='store_true')
    a = ap.parse_args()
    SBX = (a.scope == 'sandbox')
    os.makedirs(os.path.dirname(fp('logs', 'ND1_ACCESS_LOG.txt')), exist_ok=True)
    F_LOG = fp('logs', 'ND1_ACCESS_LOG.txt')
    log(f'invoke[{a.scope}]: ' + ' '.join(f'{k}={v}' for k, v in vars(a).items() if k not in ('cmd', 'scope')) + f' cmd={a.cmd}')
    {'gate': cmd_gate, 'selfcheck': cmd_selfcheck, 'prepare': cmd_prepare, 'build-guideline': cmd_build_guideline,
     'derive-rules': cmd_derive_rules, 'sandbox': cmd_sandbox, 'run': cmd_run, 'anchor': cmd_anchor,
     'derive': cmd_derive, 'freeze': cmd_freeze, 'score': cmd_score}[a.cmd](a)


if __name__ == '__main__':
    main()
