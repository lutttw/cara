# -*- coding: utf-8 -*-
"""
gen_documents_en.py —— S-C ESWA 线英文语料生成器 v2.0（独立工件，与中文 v1.1 零共享数据）。

设计（2026-11-20 用户锁定路线）：
  - 英文模板+词库全新撰写（非翻译），民用/政府智能系统需求规格 14 域 × 100 篇 = 1400 篇
  - 新种子 20261120；与中文主域 280 集零互引零共享
  - 继承 v1.1 构造范式：真值由槽位定义构造性写入（实体 span/关系/证据句 ID/回指链/事件）
  - 关系 schema 不变（acts-on/performed-by/constrained-by/applies-to/part-of），RAPL 管线直迁
  - v2.0 新增：NOTA 干扰句（提及真实实体但零关系，1-2 句/篇，p≈0.75+0.20）
  - 英文回指链："this capability" / "the aforementioned capability" → 能力先行词
不变项：偏移取首个不与已占用区间重叠的出现；跨句判定用已登记提及；逐句条款号。
"""
from __future__ import annotations

import json
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LEX = json.loads((ROOT / "generator" / "config" / "doc_lexicon_en.json").read_text(encoding="utf-8"))  # release: lexicon lives in generator/config/
VP = LEX["value_pools"]
SEED = 20261120
N_PER_DOMAIN = 100
FAMILIES = ["Family A", "Family B", "Family C"]
VERSION = "en-v2.0"

INTRO = [
    ("The system shall provide {cap} capability, enabling unified processing of {obj} and {obj2}.", "provide"),
    ("The system shall be equipped with {cap} capability, covering the collection, processing, and distribution of {obj} and {obj2}.", "equipped"),
    ("The system shall implement {a_cap} {cap} feature that manages {obj} and {obj2} end to end.", "implement"),
]
PLATFORM = [
    "This capability shall be operated by {plat}, which shall remain online throughout the mission.",
    "The aforementioned capability shall be deployed on {plat}, which shall carry out the processing workload.",
    "This capability shall rely on {plat} and shall be monitored centrally.",
]
NOUN_METRICS = ["a processing latency of no more than {v_ms} ms", "a response time of no more than {v_s} s",
                "an accuracy of no less than {v_p}%", "a localization error of no more than {v_m} m",
                "a data refresh interval of no more than {v_s2} s", "a throughput of no less than {v_n2} records per second"]
VERB_METRICS = ["operate continuously for at least {v_h} hours", "support at least {v_n} concurrent processing tasks"]
METRIC_SENT = [
    "In terms of performance, this capability shall achieve {m1}, together with {m2}.",
    "{cap} shall achieve {m1}, together with {m2}.",
    "The aforementioned capability shall satisfy {m1} as well as {m2}.",
]
SUBCAP = [
    ("The system shall further support {cap2}, providing unified handling of {obj2} within a common data framework.", "support"),
    ("In addition, the system shall implement {a_cap2} {cap2} feature covering {obj2} and its associated data.", "implement"),
]
EXTRA = [
    ("The system shall also provide {a_cap3} {cap3} capability for automated handling of {obj3}.", "provide"),
    ("In parallel, the system shall be equipped with {a_cap3} {cap3} feature performing linked analysis over {obj3}.", "equipped"),
]
DOMAIN_SENT = [
    "The capabilities described above shall be applied to {domain} scenarios and shall support coordinated execution.",
    "This group of capabilities primarily targets {domain} operations and shall run in coordination with related systems.",
]
SUMMARY = [
    "The system shall log the operating state of all capabilities described above and retain the records end to end.",
    "The system shall keep complete execution logs for the aforementioned capabilities to support after-action review.",
]
DISTRACTOR_LEADS = ["In addition,", "Furthermore,", "Separately,", "For reference,", "Moreover,"]

ANA_THIS = "this capability"
ANA_ABOVE = "the aforementioned capability"


def art(phrase: str) -> str:
    """不定冠词：元音（含 h 弱读）前用 an。"""
    return "an" if phrase[:1].lower() in "aeiou" else "a"


def lower_first(s: str) -> str:
    return s[0].lower() + s[1:] if s and s[:1].isupper() else s


def extract_ana(template: str) -> str:
    """从模板取回指短语的原文（保留模板中的大小写）。"""
    low = template.lower()
    if ANA_THIS.lower() in low:
        i = low.find(ANA_THIS.lower())
        return template[i:i + len(ANA_THIS)]
    i = low.find(ANA_ABOVE.lower())
    return template[i:i + len(ANA_ABOVE)]


class DocBuilder:
    def __init__(self, doc_id, domain, family, section):
        self.doc_id, self.domain, self.family, self.section = doc_id, domain, family, section
        self.sentences, self.entities, self.relations = [], [], []
        self.corefs, self.events, self.clause_ids = [], [], []
        self.distractor_sents = []

    def add(self, text, ents, rels, corefs=None, event=None):
        """追加一句。实体偏移取首个不与已占用区间重叠的出现（继承 v1.1 修复）。"""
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
                raise AssertionError(f"entity not found in sentence: {t!r} @ {text!r}")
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
                                "type": "capability declaration",
                                "args": [{"text": cap, "type": "Capability", "role": "capability"}]})
        return si

    def finish(self):
        """跨句判定用已登记提及（继承 v1.1 修复）。"""
        mentions = defaultdict(set)
        for e in self.entities:
            mentions[e["text"]].add(e["sent"])
        for r in self.relations:
            r["cross"] = not (mentions.get(r["h"], set()) & mentions.get(r["t"], set()))
        disp = self.domain.replace("_", " ")
        return {"id": self.doc_id, "source_doc": f"{disp} system requirement specification · {self.family}",
                "section": self.section, "domain": self.domain,
                "spec_family": f"{disp} system requirement specification · {self.family}",
                "n_sent": len(self.sentences), "sentences": self.sentences,
                "clause_ids": self.clause_ids,
                "distractor_sents": self.distractor_sents,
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


def add_distractors(b, rng, used):
    """NOTA 干扰句：提及真实实体（登记 span 金标）但零关系。"""
    pool = sorted(used["objs"] | used["plats"])
    if not pool:
        return 0
    n = rng.choices([1, 2], weights=[0.78, 0.22])[0]
    made = 0
    for _ in range(n):
        x = rng.choice(pool)
        ty = "Platform" if x in used["plats"] else "Object"
        lead = rng.choice(DISTRACTOR_LEADS)
        t = lower_first(rng.choice(LEX["distractor_templates"]).format(x=x))
        si = b.add(f"{lead} {t}", [(x, ty)], [])
        b.distractor_sents.append(si)
        made += 1
    return made


def gen_doc(dom, k, rng):
    lex = LEX["domains"][dom]
    dom_i = list(LEX["domains"]).index(dom)
    fam_i = rng.randrange(len(FAMILIES))
    b = DocBuilder(f"SYNTHEN-{dom}-{k:03d}", dom, FAMILIES[fam_i],
                   section=f"{4 + dom_i}.{fam_i + 1}.{k:02d}")
    disp = dom.replace("_", " ")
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
        b.add(tpl.format(cap=cap, a_cap=art(cap), obj=obj, obj2=obj2),
              [(cap, "Capability"), (obj, "Object"), (obj2, "Object")],
              [{"h": cap, "t": obj, "type": "acts-on", "ev": [s0]},
               {"h": cap, "t": obj2, "type": "acts-on", "ev": [s0]}],
              event=(trig, cap))

        si = len(b.sentences)
        t = rng.choice(PLATFORM)
        ana = extract_ana(t)
        b.add(t.format(plat=plat), [(plat, "Platform")],
              [{"h": cap, "t": plat, "type": "performed-by", "ev": [s0, si]}],
              [{"anaphor": {"sent": si, "text": ana},
                "antecedent": {"sent": s0, "text": cap}, "type": "Capability"}])

        si = len(b.sentences)
        m1 = metric_phrase(rng, NOUN_METRICS)
        m2 = metric_phrase(rng, NOUN_METRICS, exclude=(m1,))
        pat = rng.choice(METRIC_SENT)
        cfs = None
        if ANA_THIS.lower() in pat.lower():
            cfs = [{"anaphor": {"sent": si, "text": extract_ana(pat)},
                    "antecedent": {"sent": s0, "text": cap}, "type": "Capability"}]
        elif ANA_ABOVE.lower() in pat.lower():
            cfs = [{"anaphor": {"sent": si, "text": extract_ana(pat)},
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
                text = f"Under {cond} conditions, {ANA_THIS} shall {m3}."
            else:
                cond = rng.choice(LEX["event_conditions"])
                m3 = f"a switchover time of no more than {rng.choice(VP['v_s'])} s"
                text = f"Whenever {cond} occurs, {ANA_THIS} shall complete degraded switchover with {m3}."
            b.add(text, [(cond, "Condition"), (m3, "Metric")],
                  [{"h": cap, "t": cond, "type": "constrained-by", "ev": [s0, si]},
                   {"h": cap, "t": m3, "type": "constrained-by", "ev": [s0, si]}],
                  [{"anaphor": {"sent": si, "text": ANA_THIS},
                    "antecedent": {"sent": s0, "text": cap}, "type": "Capability"}])

        if rng.random() < 0.85:
            cap2, obj2 = pick("caps"), pick("objs")
            si = len(b.sentences)
            tpl, trig = rng.choice(SUBCAP)
            b.add(tpl.format(cap2=cap2, a_cap2=art(cap2), obj2=obj2),
                  [(cap2, "Capability"), (obj2, "Object")],
                  [{"h": cap2, "t": obj2, "type": "acts-on", "ev": [si]},
                   {"h": obj2, "t": obj, "type": "part-of", "ev": [s0, si]}],
                  event=(trig, cap2))

        if rng.random() < 0.5:
            cap3, obj3 = pick("caps"), pick("objs")
            si = len(b.sentences)
            tpl, trig = rng.choice(EXTRA)
            b.add(tpl.format(cap3=cap3, a_cap3=art(cap3), obj3=obj3),
                  [(cap3, "Capability"), (obj3, "Object")],
                  [{"h": cap3, "t": obj3, "type": "acts-on", "ev": [si]}],
                  event=(trig, cap3))
        cluster_caps.append(cap)

    add_distractors(b, rng, used)

    si = len(b.sentences)
    b.add(rng.choice(DOMAIN_SENT).format(domain=disp), [(disp, "Domain")],
          [{"h": c, "t": disp, "type": "applies-to",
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

    assert len({d["text"] for d in docs}) == len(docs), "duplicate documents found"
    for d, g in zip(docs, golds):
        assert d["n_sent"] == len(d["sentences"]) == len(d["clause_ids"])
        for e in g["entities"]:
            s = d["sentences"][e["sent"]]
            assert s[e["start"]:e["end"]] == e["text"], f"{d['id']} offset mismatch: {e}"
        for ev in g["events"]:
            s = d["sentences"][ev["trigger"]["sent"]]
            assert s[ev["trigger"]["start"]:ev["trigger"]["end"]] == ev["trigger"]["text"], \
                f"{d['id']} trigger offset mismatch"

    outd = ROOT / "data" / "synth_en"
    outd.mkdir(parents=True, exist_ok=True)
    (outd / "documents_en.jsonl").write_text(
        "\n".join(json.dumps(x, ensure_ascii=False) for x in docs), encoding="utf-8")
    (outd / "gold_en.jsonl").write_text(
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
    n_distractor_sents = sum(len(d["distractor_sents"]) for d in docs)

    def pct(v, q):
        s = sorted(v)
        return s[min(len(s) - 1, int((len(s) - 1) * q))]

    rep = ["=" * 64, f"Synthetic requirement corpus report (ReqDocSynth-EN {VERSION})", "=" * 64,
           f"documents {len(docs)} ({len(LEX['domains'])} domains x {N_PER_DOMAIN}), full constructive gold (entities/relations/corefs/events)",
           f"seed {SEED} | relation schema: acts-on/performed-by/constrained-by/applies-to/part-of",
           f"(1) doc length: median {pct(lens,.5)} chars  P25 {pct(lens,.25)}  P75 {pct(lens,.75)}",
           f"(2) sentences/doc: median {pct(sents,.5)}  P75 {pct(sents,.75)}  max {max(sents)}",
           f"(3) entity density: {len(ents)/len(docs):.1f} mentions/doc  {len(ents)/sum(sents):.1f} mentions/sentence",
           "    type distribution: " + ", ".join(f"{k}:{v}" for k, v in etype.most_common()),
           f"(4) relations: {len(rels)/len(docs):.1f} per doc  " + ", ".join(f"{k}:{v}" for k, v in rtype.most_common()),
           f"(5) cross-sentence rate: strict {cross}/{len(rels)} = {cross/len(rels)*100:.1f}%   wide(ev>=2 sent) {wide/len(rels)*100:.1f}%",
           f"(6) coref chains: {sum(len(g['corefs']) for g in golds)}",
           f"(7) NOTA distractor sentences: {n_distractor_sents} ({n_distractor_sents/len(docs):.2f}/doc)",
           f"(8) events: {len(evs)} (trigger offsets verified)",
           "per-domain: " + ", ".join(f"{k}:{v}" for k, v in doms.most_common())]
    out = ROOT / "out" / "reports" / "synth_en_gen_report.txt"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(rep), encoding="utf-8")
    print("\n".join(rep))
    return 0


if __name__ == "__main__":
    sys.exit(main())
