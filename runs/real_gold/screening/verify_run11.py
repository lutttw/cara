#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""verify_run11.py -- recompute Table 9 (gate column) of the CARA paper from the
released per-document predictions of run 11 (certificate run V17; CoNLL-2003
English NER; 100 gate articles).

What it does
  1. Reads V17_GATE_SPLIT_RELEASE.json (the 100 gate document ids in scoring order;
     doc_id = sha256 of the article text: sentences joined by newline, tokens by a
     single space, UTF-8).
  2. Reads v17_gate_predictions.jsonl (three arms: certified / unrepaired_d0_star /
     demo_repair_r1; predicted (type, verbatim text) items only).
  3. Loads gold from YOUR own copy of the CoNLL-2003 English test set B
     (--eng_testb path\\to\\eng.testb, IOB1 tags decoded exactly as in the run) or,
     alternatively, from a gate-gold JSON keyed by doc_id (--gold_json, format
     {"<doc_id>": {"gold": [["TYPE", "span"], ...]}, ...}).
  4. Scores every arm on every gate document with the paper's statistic:
     document-level strict set-F1, item = (TYPE, norm_span); norm_span lower-cases
     and collapses whitespace/quote runs. Reports mean, SD (n-1), and the one-sided
     95% lower bound LB95 = mean - t(0.95, 99) * SD / sqrt(100) with the printed
     t(0.95, 99) = 1.6604.
  5. Prints TABLE 9 REPRODUCED only if all four printed values agree at the
     printed precision (3 decimals): certified 0.926, its lower bound 0.909,
     unrepaired 0.534, demonstration-only repair 0.449.

Honesty about tolerance: a computed value passes iff its 3-decimal rounding
(Python round, half-even on binary floats) equals the printed value, i.e. the
computed value lies within +/-0.0005 of the printed one. The run's own verdict
records 4-decimal values (0.9264 / SD 0.1056 / LB 0.9089; 0.5343; 0.4489); this
script also prints its 4-decimal results so you can compare against those. Using
the 4-decimal t quantile 1.6604 instead of the exact 1.660391... changes LB95 by
less than 1e-6.

Dependencies: Python standard library only (no numpy needed for this script).

Self-test (no gold, no data files needed):  python verify_run11.py --selftest
Real check:                                  python verify_run11.py --eng_testb eng.testb
Scoring functions are copies (verbatim logic) of the ones used for the run
(v16_common.py, SHA-256 86a810b9... in V17_FROZEN_SPEC.json); nothing is imported
from the run directory.
"""
import argparse, hashlib, json, math, os, re, statistics, sys, tempfile

T_CRIT_K100 = 1.6604        # t(0.95, df=99), printed in the verdict and in the Table 9 notes
T_CRIT_SELFTEST = 2.9200    # t(0.95, df=2), used only inside the 3-document self-test
EXPECTED_TABLE9 = {         # Table 9, gate column, printed precision (3 decimals)
    "certified_mean": 0.926,
    "certified_lb95": 0.909,
    "unrepaired_d0_star_mean": 0.534,
    "demo_repair_r1_mean": 0.449,
}
VERDICT_4DP = {             # V17_VERDICT.json, for the stricter 4-decimal cross-check
    "certified": {"mean": 0.9264, "sd": 0.1056, "lb95": 0.9089},
    "unrepaired_d0_star": {"mean": 0.5343},
    "demo_repair_r1": {"mean": 0.4489},
}
RAW_TESTB_SHA256 = "0632f32c090ef31c223135b7fee3187a7cf8e65c4015c7866bb7783428cdd9a6"
SEALED_GOLD_SHA256 = "e0cc83b556c98a97c34344aa3bf7017aa0f5f37befcff9b2670ade9ad05375a6"
TYPES = ("PER", "ORG", "LOC", "MISC")

# ---------------- scoring functions (copied from the run's v16_common.py) ----------------
LINE_RE = re.compile(r"^\s*(?:E\s*\|)?\s*(PER|ORG|LOC|MISC)\s*\|\s*(.+?)\s*$", re.I)


def parse_output(text):
    """E protocol: one entity per line, E|TYPE|<verbatim text>. NONE = no entities."""
    items, bad = [], 0
    for ln in (text or "").splitlines():
        ln = ln.strip().lstrip("-\u2022* ").strip().strip("`").strip()
        if not ln:
            continue
        if ln.upper() == "NONE":
            continue
        m = LINE_RE.match(ln)
        if m:
            items.append((m.group(1).upper(), m.group(2).strip().strip('"')))
        else:
            bad += 1
    return items, bad


def parse_output_json(text):
    """JSON protocol: a JSON array of {"type": ..., "text": ...} objects."""
    s = text or ""
    items, bad = [], 0
    i, j = s.find("["), s.rfind("]")
    arr = None
    if i >= 0 and j > i:
        try:
            arr = json.loads(s[i:j + 1])
        except Exception:
            arr = None
    if isinstance(arr, list):
        for o in arr:
            if isinstance(o, dict) and str(o.get("type", "")).upper() in TYPES and str(o.get("text", "")).strip():
                items.append((str(o["type"]).upper(), str(o["text"]).strip()))
            else:
                bad += 1
        return items, bad
    for m in re.finditer(r'"type"\s*:\s*"(PER|ORG|LOC|MISC)"\s*,\s*"text"\s*:\s*"((?:[^"\\]|\\.)*)"', s, re.I):
        try:
            items.append((m.group(1).upper(), json.loads('"' + m.group(2) + '"').strip()))
        except Exception:
            items.append((m.group(1).upper(), m.group(2).strip()))
    return items, (s.count('"type"') - len(items)) if '"type"' in s else (0 if not s.strip() or s.strip().upper() == "NONE" else 1)


PARSERS = {"certified": parse_output, "unrepaired_d0_star": parse_output_json, "demo_repair_r1": parse_output}


def norm_span(s):
    """Item normalisation, verbatim from the run: lower-case; whitespace and
    quote runs collapse to single spaces."""
    return re.sub(r"[\s\"'\u201c\u201d\u00ab\u00bb]+", " ", s or "").strip().lower()


def item_set(pairs, cs=False):
    if cs:
        return {(t.upper(), re.sub(r"\s+", "", s or "")) for t, s in pairs if s and s.strip()}
    return {(t.upper(), norm_span(s)) for t, s in pairs if norm_span(s)}


def score_article(pred_items, gold_items, cs=False):
    """Document-level strict set-F1 + deviation counts, verbatim from the run."""
    P, G = item_set(pred_items, cs), item_set(gold_items, cs)
    tp, fp, fn = P & G, P - G, G - P
    boundary, aligned = set(), set()
    for p in fp:
        for g in fn:
            if p[0] == g[0] and (p[1] in g[1] or g[1] in p[1]):
                boundary.add(p)
                aligned.add(g)
                break
    spurious, omitted = fp - boundary, fn - aligned
    wrong_type = {p for p in spurious if any(p[1] == g[1] and p[0] != g[0] for g in omitted)}
    f1 = 1.0 if not P and not G else 2 * len(tp) / (len(P) + len(G))
    Pc, Gc = item_set(pred_items, True), item_set(gold_items, True)
    f1_cs = 1.0 if not Pc and not Gc else 2 * len(Pc & Gc) / (len(Pc) + len(Gc))
    return {"f1": f1, "f1_cs": f1_cs, "n_pred": len(P), "n_gold": len(G), "tp": len(tp),
            "spurious": len(spurious), "boundary": len(boundary), "omitted": len(omitted), "wrong_type": len(wrong_type)}


# ---------------- CoNLL-2003 reading (copied from the run) ----------------
def parse_conll_articles(path):
    """Articles = blocks between -DOCSTART- lines; sentences = blocks of 'token tag' lines."""
    docs, art, sent = [], [], []
    def flush_sent():
        nonlocal sent
        if sent:
            art.append(sent)
            sent = []
    def flush_art():
        nonlocal art
        flush_sent()
        if art:
            docs.append(art)
            art = []
    for ln in open(path, encoding="utf-8"):
        ln = ln.rstrip("\n")
        if ln.startswith("-DOCSTART-"):
            flush_art()
            continue
        if not ln.strip():
            flush_sent()
            continue
        p = ln.split()
        sent.append((p[0], p[-1]))
    flush_art()
    return docs


def decode_iob1(tags):
    """IOB1 decoding, verbatim from the run: I-X begins a new entity unless the
    previous tag continues the same type."""
    items, i, n = [], 0, len(tags)
    while i < n:
        g = tags[i]
        if g == "O":
            i += 1
            continue
        X = g[2:]
        j = i + 1
        while j < n and tags[j] == "I-" + X:
            j += 1
        items.append((X, i, j))
        i = j
    return items


def sha_hex(s):
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def article_id_and_gold(art):
    """-> (doc_id, gold items); doc_id = sha256 of the article text (sentences
    joined by newline, tokens by single space) -- exactly the run's identity."""
    sents = [" ".join(t for t, _ in s) for s in art]
    text = "\n".join(sents)
    gold = []
    for s in art:
        for X, i, j in decode_iob1([g for _, g in s]):
            gold.append((X, " ".join(s[k][0] for k in range(i, j))))
    return sha_hex(text), gold


# ---------------- released-file loading ----------------
def load_released(pred_path, split_path):
    split = json.load(open(split_path, encoding="utf-8"))
    order = split["gate_ids_in_scoring_order"]
    assert split["k"] == 100 and len(order) == 100, "released split must hold 100 ids"
    arms = {}
    n_rows = 0
    for l in open(pred_path, encoding="utf-8"):
        if not l.strip():
            continue
        r = json.loads(l)
        n_rows += 1
        arms.setdefault(r["arm"], {})[r["doc_id"]] = r["entities"]
    assert n_rows == 300, f"expected 300 records (100 docs x 3 arms), found {n_rows}"
    for arm in ("certified", "unrepaired_d0_star", "demo_repair_r1"):
        assert arm in arms and set(arms[arm]) == set(order), f"arm {arm} does not cover the gate ids exactly"
    return order, arms, split


# ---------------- gold loading ----------------
def load_gold_testb(path, order):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    file_sha = h.hexdigest()
    print(f"eng.testb file SHA-256: {file_sha}")
    if file_sha == RAW_TESTB_SHA256:
        print("  matches the byte-identical source used by the run (synalp/NER mirror, corpus/CoNLL-2003/eng.testb).")
    else:
        print("  NOTE: differs from the byte-identical run source "
              f"({RAW_TESTB_SHA256}); continuing -- articles are matched by per-article text hash, and the script aborts unless all 100 gate articles match.")
    arts = parse_conll_articles(path)
    print(f"eng.testb articles found: {len(arts)} (the run used the mirror's 231)")
    by_id = {}
    for art in arts:
        d, gold = article_id_and_gold(art)
        by_id[d] = gold
    matched = [d for d in order if d in by_id]
    print(f"gate articles matched by text hash: {len(matched)}/100")
    if len(matched) != 100:
        print("ABORT: your eng.testb does not contain the 100 gate articles (content mismatch). "
              "No scores are printed and no reproduction is claimed. Check that your file is the "
              "CoNLL-2003 English testb with the same tokenisation as the synalp/NER mirror.")
        sys.exit(2)
    return {d: by_id[d] for d in order}


def load_gold_json(path, order, expect_sha, allow_any):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    file_sha = h.hexdigest()
    print(f"gold JSON file SHA-256: {file_sha}")
    if expect_sha and file_sha != expect_sha and not allow_any:
        print("ABORT: this gold JSON is not the run's sealed gate gold and --allow_any_gold_json was not given.")
        sys.exit(2)
    raw = json.load(open(path, encoding="utf-8"))
    missing = [d for d in order if d not in raw or "gold" not in raw[d]]
    if missing:
        print(f"ABORT: gold JSON misses {len(missing)} gate documents.")
        sys.exit(2)
    return {d: [(t, s) for t, s in raw[d]["gold"]] for d in order}


# ---------------- aggregation / reporting ----------------
def aggregate(per, t_crit):
    f1 = [d["f1"] for d in per]
    k = len(f1)
    m = statistics.mean(f1)
    sd = statistics.stdev(f1) if k > 1 else 0.0
    lb = m - t_crit * sd / math.sqrt(k)
    tot = {key: sum(d[key] for d in per) for key in ("n_pred", "n_gold", "tp", "spurious", "boundary", "omitted", "wrong_type")}
    return {"mean": m, "sd": sd, "lb95": lb,
            "mean4": round(m, 4), "sd4": round(sd, 4), "lb4": round(lb, 4),
            "total": tot, "degeneracy": round(tot["n_pred"] / tot["n_gold"], 4) if tot["n_gold"] else None}


def score_arm(arm, doc_entities, gold, order):
    return [score_article([(e["type"], e["text"]) for e in doc_entities[arm][d]], list(gold[d])) for d in order]


def run_check(pred_path, split_path, gold, order):
    _, arms, _ = load_released(pred_path, split_path)
    results = {}
    print()
    print("Per-arm results on the 100 gate articles (document-level strict set-F1):")
    print("arm                   mean     SD       LB95     n_pred/n_gold/tp/spur/bnd/omit/wtype  degeneracy")
    for arm in ("certified", "unrepaired_d0_star", "demo_repair_r1"):
        per = score_arm(arm, arms, gold, order)
        a = aggregate(per, T_CRIT_K100)
        results[arm] = a
        t = a["total"]
        print(f"{arm:<20} {a['mean4']:<8} {a['sd4']:<8} {a['lb4']:<8} "
              f"{t['n_pred']}/{t['n_gold']}/{t['tp']}/{t['spurious']}/{t['boundary']}/{t['omitted']}/{t['wrong_type']}"
              f"{' ' * (37 - len(str(t['n_pred']) + str(t['n_gold']) + str(t['tp']) + str(t['spurious']) + str(t['boundary']) + str(t['omitted']) + str(t['wrong_type'])))}"
              f"{a['degeneracy']}")
    print()
    print("Comparison with Table 9 (gate column), printed precision, 3 decimals:")
    checks = [
        ("certified mean", round(results["certified"]["mean"], 3), EXPECTED_TABLE9["certified_mean"]),
        ("certified LB95", round(results["certified"]["lb95"], 3), EXPECTED_TABLE9["certified_lb95"]),
        ("unrepaired mean", round(results["unrepaired_d0_star"]["mean"], 3), EXPECTED_TABLE9["unrepaired_d0_star_mean"]),
        ("demonstration mean", round(results["demo_repair_r1"]["mean"], 3), EXPECTED_TABLE9["demo_repair_r1_mean"]),
    ]
    ok = True
    for name, got, exp in checks:
        good = (got == exp)
        ok = ok and good
        print(f"  {name:<20} computed {got:<6} printed {exp:<6} {'OK' if good else 'MISMATCH'}")
    print()
    print("4-decimal detail (the run's verdict records 0.9264 / SD 0.1056 / LB95 0.9089; "
          "0.5343; 0.4489):")
    print(f"  certified        mean {results['certified']['mean4']}  SD {results['certified']['sd4']}  LB95 {results['certified']['lb4']}")
    print(f"  unrepaired_d0_*  mean {results['unrepaired_d0_star']['mean4']}")
    print(f"  demo_repair_r1   mean {results['demo_repair_r1']['mean4']}")
    print()
    print("Tolerance: a printed value is considered reproduced iff the computed value rounds to it "
          "at 3 decimals (within +/-0.0005); LB95 uses the printed t(0.95, 99) = 1.6604.")
    if ok:
        print("TABLE 9 REPRODUCED")
    else:
        print("NOT REPRODUCED: at least one printed value disagrees at 3 decimals.")
    return ok


# ---------------- self-test on a synthetic stand-in (no gold, no benchmark data) ----------------
SYN_TESTB = """-DOCSTART- -DOCSTART- O

John I-PER
Smith I-PER
works O
at O
Acme I-ORG
Corp I-ORG
in O
Paris I-LOC
. O

-DOCSTART- -DOCSTART- O

The O
weather O
is O
nice O
today O
. O

-DOCSTART- -DOCSTART- O

John I-PER
met O
John I-PER
in O
New I-LOC
York I-LOC
. O
"""

def selftest():
    print("SELF-TEST on a synthetic 3-document CoNLL stand-in (no real data):")
    tmp = tempfile.mkdtemp(prefix="verify_run11_selftest_")
    tb = os.path.join(tmp, "eng.testb")
    open(tb, "w", encoding="utf-8", newline="\n").write(SYN_TESTB)
    arts = parse_conll_articles(tb)
    assert len(arts) == 3, f"selftest parse found {len(arts)} articles, expected 3"
    ids = []
    gold = {}
    for art in arts:
        d, g = article_id_and_gold(art)
        ids.append(d)
        gold[d] = g
    # hand-checked gold: A = PER 'John Smith', ORG 'Acme Corp', LOC 'Paris'
    assert sorted(gold[ids[0]]) == [("LOC", "Paris"), ("ORG", "Acme Corp"), ("PER", "John Smith")], gold[ids[0]]
    assert gold[ids[1]] == [], gold[ids[1]]
    # C has the duplicate-type case: two gold occurrences of PER 'John' (the list keeps
    # occurrences; score_article's item_set collapses them to one set item)
    assert sorted(gold[ids[2]]) == [("LOC", "New York"), ("PER", "John"), ("PER", "John")], gold[ids[2]]

    pred_rows = []
    preds = {
        "certified": {ids[0]: "E|PER|John Smith\nE|ORG|Acme Corp\nE|LOC|London",
                      ids[1]: "NONE",
                      ids[2]: "E|PER|John\nE|PER|John\nE|PER|John Smith"},
        "unrepaired_d0_star": {ids[0]: '[{"type": "PER", "text": "John Smith"}, {"type": "ORG", "text": "Acme Corp"}, {"type": "LOC", "text": "Paris"}]',
                               ids[1]: "[]",
                               ids[2]: '[{"type": "PER", "text": "John"}, {"type": "LOC", "text": "New York"}]'},
        "demo_repair_r1": {ids[0]: "E|LOC|Paris",
                           ids[1]: "NONE",
                           ids[2]: ""},
    }
    # hand-checked per-document F1 (strict set-F1 on normalised (TYPE, span) sets):
    #   certified: A tp=2 of |P|=3,|G|=3 -> 2/3 ; B both empty -> 1.0 ; C tp=1 of |P|=2,|G|=2 -> 0.5
    #   unrepaired: exact on all three -> 1.0, 1.0, 1.0
    #   demo: A tp=1 of |P|=1,|G|=3 -> 0.5 ; B -> 1.0 ; C predicts nothing -> 0.0
    expect_f1 = {
        "certified": [2.0 / 3.0, 1.0, 0.5],
        "unrepaired_d0_star": [1.0, 1.0, 1.0],
        "demo_repair_r1": [0.5, 1.0, 0.0],
    }
    for arm, m in preds.items():
        for d in ids:
            items, nbad = PARSERS[arm](m[d])
            pred_rows.append({"doc_id": d, "gate_rank": ids.index(d), "arm": arm,
                              "finish": "stop", "n_parse_bad": nbad,
                              "entities": [{"type": t, "text": s} for t, s in items]})
    pj = os.path.join(tmp, "pred.jsonl")
    with open(pj, "w", encoding="utf-8", newline="\n") as f:
        for r in pred_rows:
            f.write(json.dumps(r) + "\n")
    sj = os.path.join(tmp, "split.json")
    json.dump({"k": 3, "gate_ids_in_scoring_order": ids}, open(sj, "w", encoding="utf-8"))

    for arm in preds:
        rows = {r["doc_id"]: r["entities"] for r in pred_rows if r["arm"] == arm}
        per = [score_article([(e["type"], e["text"]) for e in rows[d]], list(gold[d])) for d in ids]
        got = [d["f1"] for d in per]
        assert all(abs(a - b) < 1e-9 for a, b in zip(got, expect_f1[arm])), f"{arm}: per-doc F1 {got} != {expect_f1[arm]}"
        print(f"  {arm:<20} per-doc F1 {['%.4f' % x for x in got]} (hand-checked: OK)")

    a = aggregate([score_article([(e["type"], e["text"]) for e in {r['doc_id']: r['entities'] for r in pred_rows if r['arm'] == 'certified'}[d]], list(gold[d])) for d in ids], T_CRIT_SELFTEST)
    # t(0.95, df=2) = 2.9200; hand-checked: mean 0.7222, SD 0.2546, LB95 0.2930
    assert a["mean4"] == 0.7222 and a["sd4"] == 0.2546 and a["lb4"] == 0.2930, \
        f"certified aggregate {a['mean4']}/{a['sd4']}/{a['lb4']} != 0.7222/0.2546/0.2930"
    b = aggregate([score_article([(e["type"], e["text"]) for e in {r['doc_id']: r['entities'] for r in pred_rows if r['arm'] == 'demo_repair_r1'}[d]], list(gold[d])) for d in ids], T_CRIT_SELFTEST)
    # hand-checked: mean 0.5000, SD 0.5000, LB95 0.5 - 2.9200*0.5/sqrt(3) = -0.3429
    assert b["mean4"] == 0.5 and b["sd4"] == 0.5 and b["lb4"] == -0.3429, \
        f"demo aggregate {b['mean4']}/{b['sd4']}/{b['lb4']} != 0.5/0.5/-0.3429"
    c = aggregate([score_article([(e["type"], e["text"]) for e in {r['doc_id']: r['entities'] for r in pred_rows if r['arm'] == 'unrepaired_d0_star'}[d]], list(gold[d])) for d in ids], T_CRIT_SELFTEST)
    assert c["mean4"] == 1.0 and c["sd4"] == 0.0 and c["lb4"] == 1.0, "unrepaired aggregate wrong"
    print("  aggregates: certified 0.7222/0.2546/0.2930, unrepaired 1.0000/0.0000/1.0000, "
          "demo 0.5000/0.5000/-0.3429 (hand-checked: OK)")
    print("SELFTEST PASS")
    print("(the self-test exercises the same scoring/aggregate code and the same released-file "
          "loading path used for the real check; it does not touch any gold)")


def main():
    ap = argparse.ArgumentParser(description="Recompute Table 9 (gate column) from the released run-11 predictions.")
    ap.add_argument("--predictions", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "v17_gate_predictions.jsonl"))
    ap.add_argument("--split", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "V17_GATE_SPLIT_RELEASE.json"))
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--eng_testb", help="path to YOUR copy of the CoNLL-2003 English test set B file")
    g.add_argument("--gold_json", help="gate gold JSON keyed by doc_id: {\"<sha256>\": {\"gold\": [[TYPE, span], ...]}}")
    g.add_argument("--selftest", action="store_true", help="run the built-in synthetic self-test (no data needed)")
    ap.add_argument("--expect_gold_sha256", default=SEALED_GOLD_SHA256)
    ap.add_argument("--allow_any_gold_json", action="store_true")
    args = ap.parse_args()
    if args.selftest:
        selftest()
        return
    order, _, split = load_released(args.predictions, args.split)
    if args.eng_testb:
        gold = load_gold_testb(args.eng_testb, order)
    else:
        gold = load_gold_json(args.gold_json, order, args.expect_gold_sha256, args.allow_any_gold_json)
    print(f"split source: {split['source_file']} (sha256 {split['source_sha256']}); rule: {split['rule']}")
    ok = run_check(args.predictions, args.split, gold, order)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
