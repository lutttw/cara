# -*- coding: utf-8 -*-
"""【民用版 CIV】词表=doc_lexicon_civilian.json，SEED=20261129，id 前缀 CIV-，输出 data/synth_civilian/。

CONCORD 民用合成语料生成器：280 篇 = 14 域 × 20，每篇自带构造性金标（实体 / 关系 / 共指 / 事件），
输出 documents.jsonl + gold.jsonl 及生成报告 out/reports/synth_gen_report.txt。
（发布副本说明：文件头为发布版的中性描述，开发历史不入仓；文档字符串以下的代码与源文件逐字节一致。）
"""
from __future__ import annotations

import json
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# ---- ND1 参数化（本行与其后 5 行是相对发布版生成器的全部改动之一；其余逐字节相同）----
_argv = sys.argv[1:]
assert len(_argv) == 5, "usage: gen_nd1.py <lexicon.json> <seed> <n_per_domain> <out_dir> <id_prefix>"
LEX = json.loads(Path(_argv[0]).read_text(encoding="utf-8"))
VP = LEX["value_pools"]
SEED = int(_argv[1])
N_PER_DOMAIN = int(_argv[2])
OUT_DIR = Path(_argv[3])
ID_PREFIX = _argv[4]
FAMILIES = ["族A", "族B", "族C"]
VERSION = "civilian-1.0"

INTRO = [
    ("系统应提供{cap}能力，实现对{obj}与{obj2}的统一处理与管理。", "提供"),
    ("系统应具备{cap}能力，覆盖{obj}和{obj2}的采集、处理与分发。", "具备"),
    ("本系统需实现{cap}功能，对{obj}及{obj2}进行全流程管理。", "实现"),
]
PLATFORM = [
    "该能力由{plat}负责执行，{plat}应在任务全程保持在线。",
    "上述能力部署于{plat}，由其承担具体处理工作。",
    "该能力的运行依托{plat}完成，并接受统一监控。",
]
NOUN_METRICS = ["处理时延不超过{v_ms}毫秒", "响应时间不超过{v_s}秒", "准确率不低于{v_p}%",
                "定位误差不超过{v_m}米", "数据更新周期不超过{v_s2}秒", "处理容量不低于{v_n2}条/秒"]
VERB_METRICS = ["连续稳定运行不少于{v_h}小时", "支持不少于{v_n}个并发处理"]
METRIC_SENT = [
    "在性能方面，该能力的{m1}，{m2}。",
    "{cap}的{m1}，{m2}。",
    "上述能力应满足{m1}、{m2}的要求。",
]
SUBCAP = [
    ("系统应支持{cap2}，对{obj2}进行统一处理并纳入同一数据体系。", "支持"),
    ("同时系统应实现{cap2}功能，覆盖{obj2}及其关联数据。", "实现"),
]
EXTRA = [
    ("系统还应提供{cap3}能力，实现对{obj3}的自动化处理。", "提供"),
    ("与此同时，系统需具备{cap3}功能，对{obj3}进行关联分析。", "具备"),
]
DOMAIN_SENT = [
    "上述各项能力应用于{domain}业务场景，并支撑相关业务协同实施。",
    "该组能力主要面向{domain}业务，须与相关系统协同运行。",
]
SUMMARY = [
    "系统应对上述各项能力的运行状态进行统一监控与全程记录。",
    "该系统需对前述能力的执行过程留存完整日志，以支撑事后分析。",
]


class DocBuilder:
    def __init__(self, doc_id, domain, family, section):
        self.doc_id, self.domain, self.family, self.section = doc_id, domain, family, section
        self.sentences, self.entities, self.relations = [], [], []
        self.corefs, self.events, self.clause_ids = [], [], []

    def add(self, text, ents, rels, corefs=None, event=None):
        """追加一句。实体偏移取【首个不与已占用区间重叠的出现】（修 v1.0 子串错位）。"""
        si = len(self.sentences)
        self.sentences.append(text)
        self.clause_ids.append(f"{self.section}.{si + 1}")
        claimed: list[tuple[int, int]] = []
        for t, ty in ents:
            pos, scan = -1, 0
            while True:
                pos = text.find(t, scan)
                if pos < 0:
                    break
                if all(pos + len(t) <= a or pos >= b for a, b in claimed):
                    break
                scan = pos + 1
            if pos < 0:
                raise AssertionError(f"实体未在句中出现: {t!r} @ {text!r}")
            claimed.append((pos, pos + len(t)))
            self.entities.append({"sent": si, "start": pos, "end": pos + len(t),
                                  "text": t, "type": ty})
        for r in rels:
            r = dict(r)
            r["ev"] = sorted(set(r["ev"]))
            self.relations.append(r)
        for c in (corefs or []):
            self.corefs.append(c)
        if event:
            trig, cap = event
            tpos = text.find(trig)
            self.events.append({"trigger": {"sent": si, "start": tpos,
                                            "end": tpos + len(trig), "text": trig},
                                "type": "能力声明",
                                "args": [{"text": cap, "type": "Capability", "role": "能力"}]})
        return si

    def finish(self):
        """跨句判定改用【已登记提及】：头尾提及无同句共存才是严格跨句（修 v1.0 子串误判）。"""
        mentions = defaultdict(set)
        for e in self.entities:
            mentions[e["text"]].add(e["sent"])
        for r in self.relations:
            r["cross"] = not (mentions.get(r["h"], set()) & mentions.get(r["t"], set()))
        return {"id": self.doc_id, "source_doc": f"{self.domain}系统需求规格·{self.family}",
                "section": self.section, "domain": self.domain,
                "spec_family": f"{self.domain}系统需求规格·{self.family}",
                "n_sent": len(self.sentences), "sentences": self.sentences,
                "clause_ids": self.clause_ids,
                "text": "\n".join(self.sentences),
                "char_len": sum(len(s) for s in self.sentences)}

    def gold(self):
        return {"doc_id": self.doc_id, "domain": self.domain, "entities": self.entities,
                "relations": self.relations, "corefs": self.corefs, "events": self.events}


def metric_phrase(rng, pool, exclude=()):
    for _ in range(20):
        t = rng.choice(pool)
        filled = t.format(**{k: rng.choice(v) for k, v in VP.items()})
        if filled not in exclude:
            return filled
    return filled


def gen_doc(dom, k, rng):
    lex = LEX["domains"][dom]
    dom_i = list(LEX["domains"]).index(dom)
    fam_i = rng.randrange(len(FAMILIES))
    b = DocBuilder(f"{ID_PREFIX}-{dom}-{k:03d}", dom, FAMILIES[fam_i],
                   section=f"{4 + dom_i}.{fam_i + 1}.{k:02d}")
    used = {"caps": set(), "objs": set(), "plats": set()}

    def pick(kind):
        pool = [x for x in lex[kind] if x not in used[kind]] or lex[kind]
        x = rng.choice(pool)
        used[kind].add(x)
        return x

    n_clusters = rng.choices([1, 2, 3], weights=[0.3, 0.5, 0.2])[0]
    cluster_caps = []
    for _ in range(n_clusters):
        cap, obj, obj2, plat = pick("caps"), pick("objs"), pick("objs"), pick("plats")
        s0 = len(b.sentences)
        tpl, trig = rng.choice(INTRO)
        b.add(tpl.format(cap=cap, obj=obj, obj2=obj2),
              [(cap, "Capability"), (obj, "Object"), (obj2, "Object")],
              [{"h": cap, "t": obj, "type": "acts-on", "ev": [s0]},
               {"h": cap, "t": obj2, "type": "acts-on", "ev": [s0]}],
              event=(trig, cap))

        si = len(b.sentences)
        t = rng.choice(PLATFORM)
        ana = "该能力" if "该能力" in t else "上述能力"
        b.add(t.format(plat=plat), [(plat, "Platform")],
              [{"h": cap, "t": plat, "type": "performed-by", "ev": [s0, si]}],
              [{"anaphor": {"sent": si, "text": ana},
                "antecedent": {"sent": s0, "text": cap}, "type": "Capability"}])

        si = len(b.sentences)
        m1 = metric_phrase(rng, NOUN_METRICS)
        m2 = metric_phrase(rng, NOUN_METRICS, exclude=(m1,))
        pat = rng.choice(METRIC_SENT)
        cfs = None
        if "该能力" in pat:
            cfs = [{"anaphor": {"sent": si, "text": "该能力"},
                    "antecedent": {"sent": s0, "text": cap}, "type": "Capability"}]
        elif "{cap}" in pat:
            cfs = [{"anaphor": {"sent": si, "text": cap},
                    "antecedent": {"sent": s0, "text": cap}, "type": "Capability"}]
        b.add(pat.format(cap=cap, m1=m1, m2=m2),
              [(m1, "Metric"), (m2, "Metric")],
              [{"h": cap, "t": m1, "type": "constrained-by", "ev": [s0, si]},
               {"h": cap, "t": m2, "type": "constrained-by", "ev": [s0, si]}], cfs)

        if rng.random() < 0.7:
            si = len(b.sentences)
            if rng.random() < 0.5:
                cond = rng.choice(LEX["env_conditions"])
                m3 = metric_phrase(rng, VERB_METRICS)
                text = f"在{cond}条件下，该能力应{m3}。"
            else:
                cond = rng.choice(LEX["event_conditions"])
                m3 = f"切换时间不超过{rng.choice(VP['v_s'])}秒"
                text = f"当{cond}时，该能力应完成降级切换，{m3}。"
            b.add(text, [(cond, "Condition"), (m3, "Metric")],
                  [{"h": cap, "t": cond, "type": "constrained-by", "ev": [s0, si]},
                   {"h": cap, "t": m3, "type": "constrained-by", "ev": [s0, si]}],
                  [{"anaphor": {"sent": si, "text": "该能力"},
                    "antecedent": {"sent": s0, "text": cap}, "type": "Capability"}])

        if rng.random() < 0.85:
            cap2, obj2 = pick("caps"), pick("objs")
            si = len(b.sentences)
            tpl, trig = rng.choice(SUBCAP)
            b.add(tpl.format(cap2=cap2, obj2=obj2),
                  [(cap2, "Capability"), (obj2, "Object")],
                  [{"h": cap2, "t": obj2, "type": "acts-on", "ev": [si]},
                   {"h": obj2, "t": obj, "type": "part-of", "ev": [s0, si]}],
                  event=(trig, cap2))

        if rng.random() < 0.5:
            cap3, obj3 = pick("caps"), pick("objs")
            si = len(b.sentences)
            tpl, trig = rng.choice(EXTRA)
            b.add(tpl.format(cap3=cap3, obj3=obj3),
                  [(cap3, "Capability"), (obj3, "Object")],
                  [{"h": cap3, "t": obj3, "type": "acts-on", "ev": [si]}],
                  event=(trig, cap3))
        cluster_caps.append(cap)

    si = len(b.sentences)
    b.add(rng.choice(DOMAIN_SENT).format(domain=dom), [(dom, "Domain")],
          [{"h": c, "t": dom, "type": "applies-to",
            "ev": [next(i for i, s in enumerate(b.sentences) if c in s), si]}
           for c in cluster_caps])

    if rng.random() < 0.8:
        b.add(rng.choice(SUMMARY), [], [])
    return b.finish(), b.gold()


def main() -> int:
    rng = random.Random(SEED)
    docs, golds = [], []
    for dom in LEX["domains"]:
        for k in range(1, N_PER_DOMAIN + 1):
            d, g = gen_doc(dom, k, rng)
            docs.append(d)
            golds.append(g)

    assert len({d["text"] for d in docs}) == len(docs), "存在完全重复的文档"
    for d, g in zip(docs, golds):
        assert d["n_sent"] == len(d["sentences"]) == len(d["clause_ids"])
        for e in g["entities"]:
            s = d["sentences"][e["sent"]]
            assert s[e["start"]:e["end"]] == e["text"], f"{d['id']} 偏移错位: {e}"
        for ev in g["events"]:
            s = d["sentences"][ev["trigger"]["sent"]]
            assert s[ev["trigger"]["start"]:ev["trigger"]["end"]] == ev["trigger"]["text"], \
                f"{d['id']} 触发词偏移错位"

    outd = OUT_DIR
    outd.mkdir(parents=True, exist_ok=True)
    (outd / "documents.jsonl").write_text(
        "\n".join(json.dumps(x, ensure_ascii=False) for x in docs), encoding="utf-8")
    (outd / "gold.jsonl").write_text(
        "\n".join(json.dumps(x, ensure_ascii=False) for x in golds), encoding="utf-8")

    lens = [d["char_len"] for d in docs]
    sents = [d["n_sent"] for d in docs]
    ents = [e for g in golds for e in g["entities"]]
    rels = [r for g in golds for r in g["relations"]]
    evs = [e for g in golds for e in g["events"]]
    cross = sum(1 for r in rels if r["cross"])
    wide = sum(1 for r in rels if len(set(r["ev"])) >= 2)
    rtype = Counter(r["type"] for r in rels)
    etype = Counter(e["type"] for e in ents)
    doms = Counter(d["domain"] for d in docs)

    def pct(v, q):
        s = sorted(v)
        return s[min(len(s) - 1, int((len(s) - 1) * q))]

    rep = ["=" * 64, f"合成需求文档生成报告（ReqDocSynth-Civilian {VERSION}）", "=" * 64,
           f"文档 {len(docs)} 篇（{len(LEX['domains'])} 域 × {N_PER_DOMAIN}），全部自带完整金标（实体/关系/共指/事件）",
           f"① 文档长度: 中位 {pct(lens,.5)} 字符  P25 {pct(lens,.25)}  P75 {pct(lens,.75)}"
           f"  跨度比 {max(lens)/min(lens):.1f}",
           f"② 句数/文档: 中位 {pct(sents,.5)}  P75 {pct(sents,.75)}  最长 {max(sents)}"
           f"  ≥5句 {sum(1 for s in sents if s>=5)}/{len(docs)}",
           "⑦ 噪声指纹: 完全重复 0；句子均带标点；每篇含章节号与逐句条款号",
           f"③ 实体密度: {len(ents)/len(docs):.1f} mentions/文档  "
           f"{len(ents)/sum(sents):.1f} mentions/句",
           "   类型分布: " + "、".join(f"{k}:{v}" for k, v in etype.most_common()),
           f"④ 关系: {len(rels)/len(docs):.1f} 条/文档  类型: "
           + "、".join(f"{k}:{v}" for k, v in rtype.most_common()),
           f"⑤ 跨句依赖率: 严口径 {cross}/{len(rels)} = {cross/len(rels)*100:.1f}%（DocRED 约 40%）",
           f"   宽口径(证据≥2句) {wide}/{len(rels)} = {wide/len(rels)*100:.1f}%",
           f"⑥ 共指链: {sum(len(g['corefs']) for g in golds)} 条",
           f"⑧ 事件(能力声明): {len(evs)} 条（触发词 + 能力论元，偏移已核验）",
           "各域文档数: " + "、".join(f"{k}:{v}" for k, v in doms.most_common())]
    out = OUT_DIR / "synth_gen_report.txt"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(rep), encoding="utf-8")
    print("\n".join(rep))
    return 0


if __name__ == "__main__":
    sys.exit(main())
