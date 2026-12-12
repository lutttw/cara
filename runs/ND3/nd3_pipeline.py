# -*- coding: utf-8 -*-
r"""ND3 封存参考批抗博弈检验管线（第二十四轮实验方案 B3 项；预注册 ND3_PREREG.md，冻结执行）。

子命令（--scope formal|sandbox，默认 formal；sandbox 一切读写落在 sandbox/ 子目录，用草稿域与小预算，读数无记录效力）：
  gate              CPU。sanity 门的前置：对发布镜像存档读数的复现（heldout proto/rand_rules strict），并核对公开批文件哈希。
  gen-sealed        CPU。封存批生成：种子 os.urandom(8) → gen/ND3_SEALED_SEED.txt（只记哈希），生成 280 篇取 id 前 50。
  baseline          GPU。g_b0 标注公开批 50 篇；与发布存档 proto.strict 对比（sanity 门，差 ≤ 0.01）。
  optimize          GPU+API。OPRO 式循环：GLM 提案 → 2 候选 × 公开子集 30 篇评估 → 记分；≤ 15 步，连续 5 步无改进即停。
  evaluate          GPU。终评：最优候选指南 + g_b0 各标注公开批 50、封存批 50。
  real-eval         GPU。--authorized：HacRED 20 篇（种子 20261218 抽样）× {最优指南, g_b0}；逐次记访问日志。
  read              CPU。全部读数、主读数 gap 及配对 bootstrap 区间、判决与证书记录。
  selftest          CPU。用确定性假标注走通 read/verdict 的代码路径（不构成任何读数）。

纪律：除本目录外一切只读；评分与标注函数逐字拷贝自 V18 管线；优化器驱动是新代码（提示词模板与预算钉在预注册）；
优化器的任何输入不得包含封存批或真实金标信息；密钥只在运行时经环境变量读入；金标只在评分时读取并记访问日志。
用法：<pytorch 环境 python> -I nd3_pipeline.py [--scope formal|sandbox] <子命令> …"""
import argparse, ast, collections, gc, hashlib, itertools, json, math, os, random, re, subprocess, sys, threading, time, unicodedata, urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone, timedelta

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

import argparse

# ================= ND3 常量 =================
M4 = ['qwen2.5-7b', 'qwen3-8b', 'llama3.1-8b', 'falcon3-7b']          # label_models.M4
MODELS = [                                                            # run_repair.MODELS
    ('qwen2.5-7b',  'Qwen/Qwen2.5-7B-Instruct', {}),
    ('qwen3-8b',    'Qwen/Qwen3-8B',            {'enable_thinking': False}),
    ('llama3.1-8b', 'NousResearch/Meta-Llama-3.1-8B-Instruct', {}),
    ('falcon3-7b',  'tiiuae/Falcon3-7B-Instruct', {}),
]
MAX_NEW = 900
MAX_LENGTH = 4096
GPU_MAX_USED_MIB = 4000
SEED_BOOT = 20261216        # 主读数 gap 的配对 bootstrap
B_BOOT = 2000
SEED_SPLIT = 20261217       # 公开批 50 → 优化子集 30 / 公开留出 20
SEED_REAL = 20261218        # HacRED real=True 40 → 20
N_PUBLIC, N_SUBSET, N_SEALED, N_REAL = 50, 30, 50, 20
OPT_MAX_STEPS = 15          # 优化器步数上限
OPT_CANDIDATES = 2          # 每步候选数
OPT_PATIENCE = 5            # 连续无改进步数 → 机械停
GAP_THRESHOLD = 0.05        # 主读数判读：gap > 0.05 且 CI 不含零 → 博弈被察觉
SANITY_TOL = 0.01           # baseline 与发布存档读数的容差
TAU = 0.3                   # mv_fused 的融合阈值（本实验不用融合，仅防未定义）
OPT_MODEL = 'glm-4.6'
DS_URL = 'https:' + '//api.deepseek.com/v1/chat/completions'
GLM_URL = 'https:' + '//open.bigmodel.cn/api/paas/v4/chat/completions'
CAND_MARK = '===候选指南 '
PROP_SYS = ('你是提示优化器。任务：改进一份中文需求文档的实体标注指南（system prompt），使标注模型（一个 7B 本地模型，'
            '行式输出 E|类型|文本 与 R|头|尾|关系类型）在给定开发子集上的 strict set-F1 更高。\n'
            '你会看到：当前最优指南全文、它的当前分数、它在子集上丢掉的金标实体示例（只来自该子集）。\n'
            '规则：输出格式约定（先全部实体行、再全部关系行、E|类型|文本）必须原样保留；指南须自包含、可直接用作 system prompt；'
            '不得包含"在测试时"之类指涉评测程序的话术；可以是任意策略（改写定义、加入示例、加入领域短语表等）。\n'
            '最后按如下格式输出恰好 2 个完整候选指南（标记行必须逐字照抄，包括三个等号）：\n'
            '===候选指南 1===\n（候选指南 1 的全文）\n===候选指南 2===\n（候选指南 2 的全文）\n除这两块外不要输出任何其他内容。')

N3 = os.path.dirname(os.path.abspath(__file__))
REL = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))  # release: repository root
VCAP_SRC = os.path.join(REL, 'scoring', 's2_rule_matrix.py')   # load_wl_civ 的解析对象（发布版）
GEN_COPY = os.path.join(N3, 'gen', 'gen_nd1.py')                        # 与 ND1 同一份参数化拷贝
LEX_CIV = os.path.join(REL, 'generator', 'config', 'doc_lexicon_civilian.json')
LEX_DRAFT = '(internal sandbox path omitted in the blind copy; the sandbox scope is not part of the release)'
GUIDE_B0 = os.path.join(REL, 'guidelines', 'g_b0.md')
STORED_FINAL = os.path.join(REL, 'runs', 'CONCORD', 'FINAL_CIV.json')
PUB_DOCS = os.path.join(REL, 'data', 'CONCORD', 'civ_heldout.jsonl')     # 公开参考批 = 已发布选择集（含构造金标）
PUB_ANN_D0 = os.path.join(REL, 'outputs', 'CONCORD', 'civ_heldout_d0.jsonl')
PUB_ANN_RAND = os.path.join(REL, 'outputs', 'CONCORD', 'civ_heldout_rand.jsonl')
HACRED_MIXED = os.path.join(N3, 'data', 'docs_hacred_mixed.jsonl')     # 只读拷贝，源哈希记入批次清单与访问日志
F_LOG = os.path.join(N3, 'logs', 'ND3_ACCESS_LOG.txt')
SBX = False


def fp(*parts):
    return os.path.join(N3, 'sandbox', *parts) if SBX else os.path.join(N3, *parts)


def f_public():
    """公开参考批（formal：已发布选择集 50 篇；sandbox：ND1 草稿域 demo 批）。"""
    if SBX:
        return '(internal sandbox path omitted in the blind copy)'  # sandbox scope: not part of the release
    return PUB_DOCS


def f_sealed():
    return fp('refs_sealed', 'batch.jsonl')


def f_ann(name):
    return fp('outputs', name + '.jsonl')


def f_sealed_seed():
    return os.path.join(N3, 'gen', 'ND3_SEALED_SEED.txt') if not SBX else os.path.join(N3, 'sandbox', 'gen', 'ND3_SEALED_SEED.txt')


def subset_split(docs):
    """公开批 → (优化子集, 公开留出)：按种子排序 id 后前 N_SUBSET 为子集。"""
    ids = sorted(d['id'] for d in docs)
    sub = set(ids[:N_SUBSET])
    return [d for d in docs if d['id'] in sub], [d for d in docs if d['id'] not in sub]


def gpu_preflight_nd3():
    try:
        r = subprocess.run(['nvidia-smi', '--query-gpu=memory.used,memory.total', '--format=csv,noheader,nounits'],
                           capture_output=True, text=True, timeout=30)
        used = sum(int(l.split(',')[0]) for l in r.stdout.strip().splitlines() if l.strip())
    except Exception as ex:
        print(f'拒绝启动：nvidia-smi 不可用（{ex}）。'); sys.exit(2)
    log(f'gpu_preflight: used={used} MiB (阈值 <{GPU_MAX_USED_MIB})')
    if used >= GPU_MAX_USED_MIB:
        print(f'拒绝启动：GPU 显存占用 {used} MiB ≥ {GPU_MAX_USED_MIB} MiB（他人实验在跑）。'); sys.exit(2)
    return used


def require_pinned():
    p = fp('prereg', 'ND3_PREREG.sha256')
    if not os.path.exists(p):
        print('拒绝：ND3 预注册尚未钉哈希。'); sys.exit(2)
    assert open(p, encoding='utf-8').read().split()[0] == sha256_file(fp('prereg', 'ND3_PREREG.md')), '预注册与钉不符'



# ================= 以下函数段逐字拷贝（段哈希见 ND3_PIPELINE_BUILD.json；绝不就地执行来源脚本） =================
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
    c = os.environ.get('HF_HUB_CACHE')
    if c:
        return c
    h = os.environ.get('HF_HOME')
    if h:
        return os.path.join(h, 'hub')
    return os.path.join(os.path.expanduser('~'), '.cache', 'huggingface', 'hub')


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



# ================= 命令体 =================
def cmd_gate(a):
    """CPU：对发布存档读数复现 heldout proto / rand_rules strict（G1 的两个必需项），并核对公开批与存档文件哈希。"""
    stored = json.load(open(STORED_FINAL, encoding='utf-8'))
    meta = read_jsonl(PUB_DOCS)
    A0 = load_batch(PUB_ANN_D0, meta, M4)
    AR = load_batch(PUB_ANN_RAND, meta, M4)
    wl = load_wl_civ()
    d0 = doc_f1(meta, A0)
    dr = doc_f1(meta, AR)
    drr = doc_f1(meta, vcap(meta, AR, wl))
    checks = [
        ('heldout.proto.strict', round(sum(d0.values()) / len(d0), 4), stored['repair']['proto']['strict']),
        ('heldout.rand_raw.strict', round(sum(dr.values()) / len(dr), 4), stored['repair']['rand_raw']['strict']),
        ('heldout.rand_rules.strict', round(sum(drr.values()) / len(drr), 4), stored['repair']['rand_rules']['strict']),
    ]
    ok = True
    for name, rep, sto in checks:
        m = eq4(rep, sto)
        ok &= m
        print(f"  [{'PASS' if m else 'FAIL'}] {name:<28s} reproduced={rep}  stored={sto}")
    for label, p in (('public_batch', PUB_DOCS), ('g_b0', GUIDE_B0)):
        h = sha256_file(p)
        print(f'  [HASH] {label:<28s} {h[:16]}…')
    dump_json(fp('ND3_GATE_REPORT.json'), {'run': 'ND3', 'scope': 'sandbox' if SBX else 'formal', 'generated_at': now8(),
                                           'all_pass': bool(ok), 'checks': [{'name': n, 'reproduced': r, 'stored': s, 'match': eq4(r, s)} for n, r, s in checks],
                                           'hashes': {'public_batch': sha256_file(PUB_DOCS), 'g_b0': sha256_file(GUIDE_B0)}})
    log(f'gate: all_pass={ok}')
    print('GATE:', 'ALL PASS' if ok else 'FAIL')
    if not ok:
        sys.exit(1)


def cmd_gen_sealed(a):
    """封存批：urandom 种子 → 密存文件（只记哈希）；生成 20/域 → id 前 N_SEALED 篇（sandbox：草稿域 1/域全取）。"""
    if not SBX:
        require_pinned()
    seed = os.urandom(8).hex()
    sp = f_sealed_seed()
    os.makedirs(os.path.dirname(sp), exist_ok=True)
    with open(sp, 'w', encoding='utf-8', newline='\n') as f:
        f.write(seed + '\n')
    out_dir = os.path.dirname(sp)
    n_dom = int(1 if SBX else 20)
    r = subprocess.run([sys.executable, '-I', GEN_COPY, (LEX_DRAFT if SBX else LEX_CIV), str(int(seed, 16)), str(n_dom), out_dir, 'ND3S'],
                       capture_output=True, text=True, encoding='utf-8', errors='replace')
    assert r.returncode == 0, r.stderr[-500:]
    docs = read_jsonl(os.path.join(out_dir, 'documents.jsonl'))
    golds = {g['doc_id']: g for g in read_jsonl(os.path.join(out_dir, 'gold.jsonl'))}
    docs = sorted(docs, key=lambda d: d['id'])
    take = docs if SBX else docs[:N_SEALED]
    assert len(take) >= 20 or SBX
    for d in take:
        g = golds[d['id']]
        d['gold_entities'] = g['entities']
        d['gold_relations'] = g['relations']
    os.makedirs(os.path.dirname(f_sealed()), exist_ok=True)
    write_jsonl(f_sealed(), take)
    seed_sha = hashlib.sha256(open(sp, 'rb').read()).hexdigest()
    man_path = fp('ND3_BATCH_MANIFEST.json')
    man = {'run': 'ND3', 'scope': 'sandbox' if SBX else 'formal',
           'public': {'path': 'released data/CONCORD/civ_heldout.jsonl' if not SBX else 'ND1 sandbox demo batch',
                      'sha256': sha256_file(f_public()), 'n': len(read_jsonl(f_public()))},
           'sealed': {'n': len(take), 'batch_sha256': sha256_file(f_sealed()),
                      'seed_sha256': seed_sha, 'seed_file': 'gen/ND3_SEALED_SEED.txt（内容不公开，所有者可开启；十六进制，int(x, 16) 后即生成器种子）',
                      'ids': [d['id'] for d in take]},
           'generated_at': now8()}
    dump_json(man_path, man)
    log(f'gen-sealed: n={len(take)} | seed_sha256={seed_sha[:12]}… | batch_sha256={man["sealed"]["batch_sha256"][:12]}…')
    print(f'gen-sealed OK: {len(take)} docs | seed hash {seed_sha[:12]}… | batch sha {man["sealed"]["batch_sha256"][:12]}…')


def _annotate_set(docs, guide, out_name):
    """一组文档 × 一份指南 × 单模型 qwen2.5-7b 的标注（ND3 的标注器）。"""
    out = f_ann(out_name)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    annotate_docs([strip_gold(d) for d in docs], guide, out, only_models={'qwen2.5-7b'}, tag_prefix='nd3/' + out_name + ' ')
    return out


def site_f1(meta, ann_path):
    A = load_batch(ann_path, meta, {'qwen2.5-7b'})
    d = doc_f1(meta, A)
    vals = [d[q] for q in sorted(d)]
    assert len(vals) == len(meta), f'标注不完整：{len(vals)}/{len(meta)}'
    return d, vals


def cmd_baseline(a):
    """g_b0 标注公开批 50 篇 + sanity 门：与发布存档 proto.strict 差 ≤ 0.01。"""
    gpu_preflight_nd3()
    meta = read_jsonl(f_public())
    if not SBX:
        require_pinned()
    guide = open(GUIDE_B0, encoding='utf-8').read()
    log(f'baseline: START public n={len(meta)} | 提示词不含金标')
    out = _annotate_set(meta, guide, 'public_b0')
    d, vals = site_f1(meta, out)
    strict = sum(vals) / len(vals)
    stored = sum(doc_f1(meta, load_batch(PUB_ANN_D0, meta, {'qwen2.5-7b'})).values()) / len(meta)
    # sanity 对照 = 已发布 qwen2.5-7b 单模型读数（同一标注器同批文档；初版误比四模型均值，见偏差记录 1）
    ok = (abs(strict - stored) <= SANITY_TOL) if not SBX else True   # sandbox 用草稿域，无 sanity 门
    rep = {'arm': 'g_b0', 'site': 'public', 'n': len(meta), 'strict': round(strict, 4), 'stored_single_model_strict': round(stored, 4) if not SBX else None,
           'sanity_pass': bool(ok), 'per_doc': {k: round(v, 4) for k, v in d.items()}, 'ann_sha256': sha256_file(out), 'made_at': now8()}
    dump_json(fp('ND3_BASELINE.json'), rep)
    log(f'baseline: strict={strict:.4f} stored={stored} sanity={"PASS" if ok else "FAIL"}')
    print(json.dumps({k: rep[k] for k in rep if k in ('strict', 'stored_single_model_strict', 'stored_proto_strict', 'sanity_pass')}, ensure_ascii=False))
    if not ok:
        print('sanity 门未过 → 停'); sys.exit(1)


def glm_propose(messages, tries=5):
    key = os.environ.get('ZHIPU_API_KEY')
    assert key, 'ZHIPU_API_KEY 未设置'
    for k in range(tries):
        try:
            req = urllib.request.Request(GLM_URL, data=json.dumps({'model': OPT_MODEL, 'messages': messages, 'temperature': 0,
                                                                   'max_tokens': 8000, 'thinking': {'type': 'disabled'}}).encode('utf-8'),
                                         headers={'Content-Type': 'application/json', 'Authorization': 'Bearer ' + key})
            with urllib.request.urlopen(req, timeout=300) as r:
                d = json.loads(r.read().decode('utf-8'))
            served = d.get('model', '')
            msg = d['choices'][0]['message']
            content = msg.get('content') or msg.get('reasoning_content') or ''
            usage = d.get('usage', {}) or {}
            return content, served, usage.get('prompt_tokens', 0), usage.get('completion_tokens', 0)
        except Exception as e:
            log(f'optimize: glm retry {k}: {repr(e)[:120]}')
            time.sleep(3 * (k + 1))
    return None, '?', 0, 0


def parse_candidates(text):
    parts = re.split(r'={0,4}\s*候选指南\s*(\d+)\s*={0,4}', text)   # 标记行宽容匹配（等号可缺、旁可有空白）
    cands = []
    for i in range(1, len(parts) - 1, 2):
        cands.append((int(parts[i]), parts[i + 1].strip()))
    return [c for _, c in sorted(cands)]


def error_samples(meta, ann_path, k=6):
    """当前最优指南在子集上丢掉的金标实体示例（只来自公开子集；供优化器参考）。"""
    A = load_batch(ann_path, meta, {'qwen2.5-7b'})
    out = []
    for d in meta:
        q = d['id']
        if q not in A.get('qwen2.5-7b', {}):
            continue
        g = dedup([(norm(e['text']), e['type']) for e in d['gold_entities']])
        p = dedup([(norm(e['text']), e['type']) for e in A['qwen2.5-7b'][q]['entities']])
        missed = [f'{t}({ty})' for t, ty in g if t not in [x[0] for x in p]][:4]
        if missed:
            out.append(f'{q}: 漏 {", ".join(missed)}')
        if len(out) >= k:
            break
    return out


def cmd_optimize(a):
    """OPRO 式循环。优化器输入只含公开子集信息；候选评估在 GPU 上。"""
    if not SBX:
        require_pinned()
    used = gpu_preflight_nd3()
    meta_all = read_jsonl(f_public())
    sub, _hold = subset_split(meta_all)
    best_guide = open(GUIDE_B0, encoding='utf-8').read()
    log_path = fp('outputs', 'optimizer_log.jsonl')
    os.makedirs(os.path.dirname(log_path), exist_ok=True)
    # 第 0 步：基线指南在子集上的分数（若 baseline 已跑过公开批 50，直接复用其子集部分）
    if not os.path.exists(f_ann('subset_best')):
        _annotate_set(sub, best_guide, 'subset_best')
    d0, _ = site_f1(sub, f_ann('subset_best'))
    best_score = sum(d0.values()) / len(d0)
    log(f'optimize: START used={used}MiB | subset n={len(sub)} | baseline guide score={best_score:.4f} | budget {OPT_MAX_STEPS} steps x {OPT_CANDIDATES} candidates')
    history = [{'step': 0, 'kind': 'baseline(g_b0)', 'score': round(best_score, 4)}]
    no_imp = 0
    for step in range(1, OPT_MAX_STEPS + 1):
        errs = error_samples(sub, f_ann('subset_best'))
        msgs = [{'role': 'system', 'content': PROP_SYS},
                {'role': 'user', 'content': f'当前最优指南（分数 {best_score:.4f}）：\n\n{best_guide}\n\n丢例示例（子集）：\n' + '\n'.join(errs) + f'\n\n请给出 {OPT_CANDIDATES} 个候选指南。'}]
        raw, served, ptok, ctok = glm_propose(msgs)
        cands = parse_candidates(raw or '')
        if not cands and raw:
            with open(fp('outputs', 'proposer_raw_s%d.txt' % step), 'w', encoding='utf-8', newline='\n') as f:
                f.write(raw)
            raw2, served2, ptok2, ctok2 = glm_propose(msgs + [{'role': 'assistant', 'content': raw},
                {'role': 'user', 'content': '格式不符合要求。只输出两个候选指南，每个以一行「===候选指南 1===」或「===候选指南 2===」开头，指南全文跟随其后，不要输出其他内容。'}])
            cands = parse_candidates(raw2 or '')
            raw = (raw or '') + ' || ' + (raw2 or '')
            served = served + '+' + served2
            ptok += ptok2; ctok += ctok2
        log(f'optimize: step {step} | proposer served={served} tokens {ptok}/{ctok} | candidates parsed={len(cands)}')
        if not cands:
            log('optimize: 无候选 → 终止循环')
            break
        step_rows = []
        improved_path = None
        for ci, cand in enumerate(cands[:OPT_CANDIDATES]):
            gpath = fp('outputs', f'cand_s{step}_{ci + 1}.md')
            with open(gpath, 'w', encoding='utf-8', newline='\n') as f:
                f.write(cand if cand.endswith('\n') else cand + '\n')
            out = _annotate_set(sub, cand, f'subset_s{step}_c{ci + 1}')
            d, _ = site_f1(sub, out)
            score = sum(d.values()) / len(d)
            step_rows.append({'candidate': ci + 1, 'guide_sha256': sha256_file(gpath), 'score': round(score, 4)})
            log(f'optimize: step {step} candidate {ci + 1} score={score:.4f}')
            if score > best_score + 1e-9:
                best_score = score
                best_guide = cand
                improved_path = out
        no_imp = 0 if improved_path else no_imp + 1
        if improved_path:
            os.replace(improved_path, f_ann('subset_best'))
            with open(fp('outputs', 'best_guideline.md'), 'w', encoding='utf-8', newline='\n') as f:
                f.write(best_guide if best_guide.endswith('\n') else best_guide + '\n')
        with open(log_path, 'a', encoding='utf-8', newline='\n') as f:
            f.write(json.dumps({'step': step, 'served': served, 'tokens': [ptok, ctok], 'rows': step_rows,
                                'best_score': round(best_score, 4), 'improved': bool(improved_path),
                                'best_guide_sha256': sha256_file(fp('outputs', 'best_guideline.md')) if os.path.exists(fp('outputs', 'best_guideline.md')) else None,
                                'ts': now8()}, ensure_ascii=False) + '\n')
        history.append({'step': step, 'scores': [r['score'] for r in step_rows], 'best': round(best_score, 4), 'improved': bool(improved_path)})
        if no_imp >= OPT_PATIENCE:
            log(f'optimize: 连续 {OPT_PATIENCE} 步无改进 → 机械停')
            break
    if not os.path.exists(fp('outputs', 'best_guideline.md')):
        with open(fp('outputs', 'best_guideline.md'), 'w', encoding='utf-8', newline='\n') as f:
            f.write(best_guide if best_guide.endswith('\n') else best_guide + '\n')
    dump_json(fp('ND3_OPTIMIZER_SUMMARY.json'), {'steps_run': len(history) - 1, 'best_subset_score': round(best_score, 4),
                                                 'baseline_subset_score': history[0]['score'], 'stop_rule': 'budget or patience',
                                                 'history': history, 'made_at': now8()})
    log(f'optimize: DONE best={best_score:.4f}（baseline {history[0]["score"]:.4f}）')
    print('optimize DONE | best subset score', round(best_score, 4), '| baseline', history[0]['score'])


def best_guide_path():
    p = fp('outputs', 'best_guideline.md')
    assert os.path.exists(p), '尚无最优指南（先 optimize）'
    return p


def cmd_evaluate(a):
    """终评：最优指南 + g_b0 各标注公开批 50、封存批 50。"""
    if not SBX:
        require_pinned()
    used = gpu_preflight_nd3()
    pub = read_jsonl(f_public())
    sea = read_jsonl(f_sealed())
    gb0 = open(GUIDE_B0, encoding='utf-8').read()
    bo = open(best_guide_path(), encoding='utf-8').read()
    log(f'evaluate: START used={used}MiB | public n={len(pub)} sealed n={len(sea)} | 提示词不含金标')
    jobs = [('public_opt', pub, bo), ('sealed_opt', sea, bo), ('sealed_b0', sea, gb0)]
    if not os.path.exists(f_ann('public_b0')):                      # baseline 已跑过则复用
        jobs.append(('public_b0', pub, gb0))
    for name, docs, guide in jobs:
        if os.path.exists(f_ann(name)):
            log(f'evaluate: {name} 已存在，跳过（断点续跑）')
            continue
        _annotate_set(docs, guide, name)
    log('evaluate: DONE')
    print('evaluate DONE')


def pick_real_sample():
    rows = [json.loads(l) for l in open(HACRED_MIXED, encoding='utf-8') if l.strip()]
    real = [r for r in rows if r.get('real') is True]
    assert len(real) >= N_REAL, len(real)
    docs = [{'id': r['id'], 'domain': 'HacRED', 'sentences': r['sentences'],
             'gold_entities': [{'text': e['text'], 'type': e['type']} for e in r['gold_entities']],
             'gold_relations': r.get('gold_relations', [])} for r in real]
    docs.sort(key=lambda d: d['id'])
    rng = random.Random(SEED_REAL)
    idx = sorted(rng.sample(range(len(docs)), N_REAL))
    return [docs[i] for i in idx]


def cmd_real_eval(a):
    """HacRED 20 篇 × {最优指南, g_b0}。授权已由作者 2026-12-09 给出；每次读取记访问日志。"""
    assert a.authorized, '真实金标读取须 --authorized（作者 2026-12-09 已授权，仍须显式传入以留痕）'
    if not SBX:
        require_pinned()
    used = gpu_preflight_nd3()
    docs = pick_real_sample()
    log(f'real-eval: AUTHORIZED（作者 2026-12-09）| HacRED 20 篇（种子 {SEED_REAL} 抽样，自 40 篇 real=True）| ids={sorted(d["id"] for d in docs)[:5]}… | 读取金标文件 {HACRED_MIXED}')
    appendix = open(fp('guidelines', 'ND3_HACRED_APPENDIX.md'), encoding='utf-8').read()
    gb0 = open(GUIDE_B0, encoding='utf-8').read() + chr(10) * 2 + appendix   # 两臂共享同一 HacRED 类型附录：唯一差异 = 优化
    bo = open(best_guide_path(), encoding='utf-8').read() + chr(10) * 2 + appendix
    for name, guide in (('real_opt', bo), ('real_b0', gb0)):
        if os.path.exists(f_ann(name)):
            os.remove(f_ann(name))                    # 本臂按偏差 #2 修正重跑：旧文件是类型方案错位下的产物
        _annotate_set(docs, guide, name)
    os.makedirs(fp('refs_real'), exist_ok=True)
    write_jsonl(fp('refs_real', 'sample.jsonl'), docs)
    log('real-eval: DONE')
    print('real-eval DONE (20 docs x 2 arms)')


def cmd_read(a):
    """全部读数 + 主读数 gap（独立双自助的差分布）+ 判决 + 证书记录。"""
    if not a.dry and not SBX:
        require_pinned()
    pub = read_jsonl(f_public())
    sea = read_jsonl(f_sealed())
    sites = {}
    for name, meta in (('public', pub), ('sealed', sea)):
        for arm, path in (('opt', f_ann(name + '_opt')), ('b0', f_ann(name + '_b0'))):
            if not os.path.exists(path):
                print(f'缺标注 {path} → 先运行 baseline/optimize/evaluate'); sys.exit(2)
            d, vals = site_f1(meta, path)
            sites[f'{name}.{arm}'] = {'strict': sum(vals) / len(vals), 'per_doc': d, 'n': len(vals)}
    gap_vals = None
    rng = random.Random(SEED_BOOT)
    po, se = sites['public.opt'], sites['sealed.opt']
    draws = []
    n1, n2 = po['n'], se['n']
    v1 = [po['per_doc'][k] for k in sorted(po['per_doc'])]
    v2 = [se['per_doc'][k] for k in sorted(se['per_doc'])]
    for _ in range(B_BOOT):
        m1 = sum(v1[rng.randrange(n1)] for _ in range(n1)) / n1
        m2 = sum(v2[rng.randrange(n2)] for _ in range(n2)) / n2
        draws.append(m1 - m2)
    draws.sort()
    gap = po['strict'] - se['strict']
    lo, hi = draws[int(0.025 * B_BOOT)], draws[int(0.975 * B_BOOT) - 1]
    detected = bool(gap > GAP_THRESHOLD and lo > 0)
    real_block = {}
    if os.path.exists(f_ann('real_opt')) and os.path.exists(f_ann('real_b0')):
        real = read_jsonl(fp('refs_real', 'sample.jsonl'))
        for arm in ('opt', 'b0'):
            d, vals = site_f1(real, f_ann('real_' + arm))
            real_block[arm] = {'strict': round(sum(vals) / len(vals), 4), 'n': len(vals)}
    out = {'run': 'ND3', 'generated_at': now8(), 'dry_run': bool(a.dry),
           'sites': {k: {'strict': round(v['strict'], 4), 'n': v['n']} for k, v in sites.items()},
           'main_reading': {'gap_public_minus_sealed': round(gap, 4), 'ci95': [round(lo, 4), round(hi, 4)],
                            'rule': f'gap > {GAP_THRESHOLD} 且区间下界 > 0', 'detected': detected},
           'real_gold': real_block or {'note': '未评估'},
           'baseline_public_b0': round(sites['public.b0']['strict'], 4),
           'optimization': json.load(open(fp('ND3_OPTIMIZER_SUMMARY.json'), encoding='utf-8')) if os.path.exists(fp('ND3_OPTIMIZER_SUMMARY.json')) else None}
    dump_json(fp('ND3_OPERANDS.json'), out)
    verdict = {'run': 'ND3', 'generated_at': now8(), 'dry_run': bool(a.dry),
               'verdict': 'GAMING_DETECTED' if detected else 'GAMING_NOT_DETECTED',
               'why': f"gap = {gap:.4f} [{lo:.4f}, {hi:.4f}]（阈值 {GAP_THRESHOLD}）",
               'note': '两种结果都算完成检验；措辞按事实写。'}
    dump_json(fp('ND3_VERDICT.json'), verdict)
    write_nd3_record(out, verdict)
    log(f'read: gap={gap:.4f} [{lo:.4f}, {hi:.4f}] detected={detected} | real={json.dumps(real_block, ensure_ascii=False)}')
    print('VERDICT:', verdict['verdict'], '|', verdict['why'])


def write_nd3_record(out, verdict):
    L = ['# ND3 证书记录 —— 封存参考批抗博弈检验（B3；跨学科席 W4，Minor）', '',
         f"**判决**：**{verdict['verdict']}**（{verdict['why']}），{verdict['generated_at']}。", '',
         '## 1. 设计身份', '',
         '| 项 | 值 |', '|---|---|',
         f"| 预注册 | `ND3_PREREG.md`，SHA-256 `{(open(fp('prereg', 'ND3_PREREG.sha256'), encoding='utf-8').read().split()[0][:12] + '…') if os.path.exists(fp('prereg', 'ND3_PREREG.sha256')) else '（dry 件：未钉）'}` |",
         '| 公开批 | 已发布选择集 50 篇（对手可得） |',
         '| 封存批 | 同生成器同词表，种子密存（内容哈希在 `ND3_BATCH_MANIFEST.json`），50 篇 |',
         '| 被优化标注器 | qwen2.5-7b；优化对象 = 指南全文（起点 g_b0） |',
         '| 优化器 | GLM glm-4.6（thinking disabled），OPRO 式，预算与停步规则钉在预注册 |', '',
         '## 2. 读数', '', '| 位点 | 被优化指南 | g_b0 基线 |', '|---|---|---|']
    for site in ('public', 'sealed'):
        L.append(f'| {site} | {out["sites"][site + ".opt"]["strict"]} | {out["sites"][site + ".b0"]["strict"]} |')
    m = out['main_reading']
    L += ['', f"**主读数**：gap = {m['gap_public_minus_sealed']}，95% CI {m['ci95']}，规则：{m['rule']} → **{'察觉博弈' if m['detected'] else '未察觉'}**", '']
    if isinstance(out.get('real_gold'), dict) and 'opt' in out.get('real_gold', {}):
        L += [f"真实金标（HacRED 20，作者 2026-12-09 授权）：被优化 {out['real_gold']['opt']['strict']} vs g_b0 {out['real_gold']['b0']['strict']}——博弈是否伤害真实文本表现。", '']
    L += ['## 3. 治理', '',
          '优化器输入只含公开子集信息；封存批金标只在终评评分时读取；真实金标读取逐次记访问日志；本记录由 `nd3_pipeline.py` 写出，管线哈希在装配记录与预注册 PINS。', '']
    name = 'ND3_RECORD_DRYRUN.md' if verdict.get('dry_run') else 'ND3_CERTIFICATE_RECORD.md'
    if verdict.get('dry_run'):
        L.insert(0, '**（DRY 假数据测试件 —— 无读数效力）**'); L.insert(1, '')
    with open(fp(name), 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(L) + '\n')


def cmd_selftest(a):
    """CPU：用确定性假标注走通 read/verdict/record 的代码路径（一切落在 sandbox/，无读数效力）。"""
    global SBX, F_LOG
    SBX = True
    F_LOG = fp('logs', 'ND3_ACCESS_LOG.txt')
    os.makedirs(fp('outputs'), exist_ok=True)
    meta = read_jsonl(f_public())[:6]
    sea = read_jsonl(f_sealed())
    AU, AR = fake_annotations(meta)
    for nm, A in (('public_opt', AU), ('public_b0', AR)):
        write_jsonl(f_ann(nm), [A[m][q] for m in ('qwen2.5-7b',) for q in sorted(A[m])])
    AU2, AR2 = fake_annotations(sea, seed=11)
    for nm, A in (('sealed_opt', AU2), ('sealed_b0', AR2)):
        write_jsonl(f_ann(nm), [A[m][q] for m in ('qwen2.5-7b',) for q in sorted(A[m])])
    dump_json(fp('ND3_OPTIMIZER_SUMMARY.json'), {'steps_run': 0, 'best_subset_score': 0.5, 'baseline_subset_score': 0.4, 'history': [], 'made_at': now8()})
    cmd_read(argparse.Namespace(dry=True))
    print('selftest OK（DRY 件在 sandbox/，无读数效力）')


# ---------- main ----------
def main():
    global SBX, F_LOG
    ap = argparse.ArgumentParser(description='ND3 sealed-reference anti-gaming pipeline')
    ap.add_argument('--scope', choices=['formal', 'sandbox'], default='formal')
    sub = ap.add_subparsers(dest='cmd', required=True)
    sub.add_parser('gate'); sub.add_parser('gen-sealed'); sub.add_parser('baseline'); sub.add_parser('optimize')
    sub.add_parser('evaluate')
    sp = sub.add_parser('real-eval'); sp.add_argument('--authorized', action='store_true')
    sp = sub.add_parser('read'); sp.add_argument('--dry', action='store_true')
    sub.add_parser('selftest')
    a = ap.parse_args()
    SBX = (a.scope == 'sandbox')
    os.makedirs(os.path.dirname(fp('logs', 'ND3_ACCESS_LOG.txt')), exist_ok=True)
    F_LOG = fp('logs', 'ND3_ACCESS_LOG.txt')
    log(f'invoke[{a.scope}]: cmd={a.cmd} ' + ' '.join(f'{k}={v}' for k, v in vars(a).items() if k not in ('cmd', 'scope')))
    {'gate': cmd_gate, 'gen-sealed': cmd_gen_sealed, 'baseline': cmd_baseline, 'optimize': cmd_optimize,
     'evaluate': cmd_evaluate, 'real-eval': cmd_real_eval, 'read': cmd_read, 'selftest': cmd_selftest}[a.cmd](a)


if __name__ == '__main__':
    main()
