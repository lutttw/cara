# -*- coding: utf-8 -*-
r"""ND2 (screen of public datasets of the target genre): the mechanical tests, run on downloaded third-party files.

Reads the four candidate datasets that carry extraction gold and could be downloaded, and writes one JSON of counts.
Nothing but counts is written: no sentence of a third-party dataset enters the output.
The input files are third-party data and are not redistributed with the release; they are read with the interpreter's
isolated mode (-I) and the script is kept outside their directories. Interpreter: any Python 3 (standard library only;
the two .xlsx workbooks are read as zip archives of XML).

Usage: python -I nd2_screen_counts.py <download_root> <out_json>
  <download_root> holds  metro/  (spreadsheet + ten BIO files),  autofactory/data/  (three split workbooks),
  autofactory/sys01/  (optional: one system's labelled workbook and its specification files),
  codeaccord/data/  (six CSV files),  aerobert/  (one text file).
"""
import ast, collections, csv, hashlib, io, json, os, re, statistics, sys, unicodedata
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
csv.field_size_limit(10 ** 8)
ROOT, OUT = sys.argv[1], sys.argv[2]
INPUTS = {}


def path(*parts):
    p = os.path.join(ROOT, *parts)
    if not os.path.isfile(p):
        return None
    if parts not in INPUTS:
        INPUTS[parts] = {'bytes': os.path.getsize(p), 'sha256': hashlib.sha256(open(p, 'rb').read()).hexdigest()}
    return p


def norm(s):
    return ''.join(ch for ch in unicodedata.normalize('NFKC', s) if not ch.isspace())


def xlsx_rows(p):
    """The rows of the first worksheet of an .xlsx workbook as lists of cell values (None for an absent
    cell), padded to the worksheet's width: shared strings and cell values, as text. Standard library only."""
    import zipfile, xml.etree.ElementTree as ET
    # the namespace is joined from two literals on purpose: the anonymous repository masks URL-shaped text
    # in the files it serves, and a masked namespace would stop this script from running
    NS = '{http' + '://schemas.openxmlformats.org/spreadsheetml/2006/main}'
    with zipfile.ZipFile(p) as z:
        shared = []
        if 'xl/sharedStrings.xml' in z.namelist():
            for si in ET.fromstring(z.read('xl/sharedStrings.xml')).iter(NS + 'si'):
                shared.append(''.join(t.text or '' for t in si.iter(NS + 't')))
        sheet = sorted(n for n in z.namelist() if n.startswith('xl/worksheets/sheet') and n.endswith('.xml'))[0]
        root = ET.fromstring(z.read(sheet))
        width = 1
        dim = root.find(NS + 'dimension')
        if dim is not None and ':' in dim.get('ref', ''):
            for ch in dim.get('ref').split(':')[1]:
                if ch.isalpha():
                    width = width * 26 + (ord(ch) - 64)
        rows = []
        for row in root.iter(NS + 'row'):
            cells = {}
            for c in row.iter(NS + 'c'):
                col = 0
                for ch in c.get('r'):
                    if not ch.isalpha():
                        break
                    col = col * 26 + (ord(ch) - 64)
                v = c.find(NS + 'v')
                if c.get('t') == 's' and v is not None:
                    val = shared[int(v.text)]
                elif c.get('t') == 'inlineStr':
                    val = ''.join(t.text or '' for t in c.iter(NS + 't'))
                else:
                    val = v.text if v is not None else None
                if val is not None:
                    cells[col - 1] = val
            w = max(width, (max(cells) + 1) if cells else 1)
            rows.append([cells.get(i) for i in range(w)])
        return rows


def density(per):
    """entities per document: the readings the screening record prints"""
    n = len(per)
    return {'documents': n, 'units': sum(per), 'mean': round(sum(per) / n, 3) if n else None,
            'median': statistics.median(per) if n else None, 'min': min(per) if n else None, 'max': max(per) if n else None,
            'ge8': sum(1 for k in per if k >= 8), 'zero': sum(1 for k in per if k == 0)}


def bio_scan(sentences):
    """sentences: list of (tokens, tags). Returns entity count per sentence, type counts, BIO violations."""
    per, types, viol, ntok = [], collections.Counter(), 0, 0
    for toks, tags in sentences:
        assert len(toks) == len(tags), 'token / tag length mismatch'
        ntok += len(toks); k = 0; prev = 'O'
        for t in tags:
            if t.startswith('B-'):
                k += 1; types[t[2:]] += 1
            elif t.startswith('I-'):
                if prev == 'O' or prev[2:] != t[2:]:
                    viol += 1
            else:
                types['(other)'] += 1
            prev = t
        per.append(k)
    return {'tokens': ntok, 'entities': sum(per), 'types': dict(sorted(types.items(), key=lambda kv: -kv[1])),
            'bio_I_violations': viol, 'per_document': density(per)}


# ---------------------------------------------------------------- Metro (Chinese metro design-code requirement sentences)
def screen_metro():
    xl = path('metro', 'Metro_Code_Chapters_18_to_22_Data.xlsx')
    if not xl:
        return None
    rows = xlsx_rows(xl)[1:]
    sheet = [(str(r[0]).strip(), str(r[1]).strip()) for r in rows if r[0] is not None]
    files = sorted(f for f in os.listdir(os.path.join(ROOT, 'metro')) if f.endswith('_bio.txt'))
    # the spreadsheet label is a digit code followed by its name in Chinese; only the code is recorded
    out = {'spreadsheet_rows': len(sheet), 'spreadsheet_label_code_counts': dict(sorted(collections.Counter(l[:1] for _, l in sheet).items())),
           'bio_files': files, 'split': {}, 'types_by_file': {}}
    sents = {'train': [], 'test': []}
    per_file = {}
    for f in files:
        raw = io.open(path('metro', f), encoding='utf-8').read().replace('\r', '')
        blocks = [b for b in raw.split('\n\n') if b.strip()]
        ss = []
        for b in blocks:
            lines = [l for l in b.split('\n') if l.strip()]
            ss.append(([l.split(' ')[0] for l in lines], [l.split(' ')[1] for l in lines]))
        per_file[f] = bio_scan(ss)
        out['types_by_file'][f] = per_file[f]['types']
        sents['train' if '_train_' in f else 'test'].extend(ss)
    for sp in ('train', 'test'):
        out['split'][sp] = bio_scan(sents[sp])
    allsent = sents['train'] + sents['test']
    out['whole'] = bio_scan(allsent)
    joined = [''.join(t) for t, _ in allsent]
    sheet_set = set(norm(c) for c, _ in sheet)
    out['verbatim'] = {'bio_sentences_found_in_spreadsheet': sum(1 for j in joined if norm(j) in sheet_set),
                       'bio_sentences': len(joined), 'spreadsheet_distinct_after_whitespace_removal': len(sheet_set)}
    out['integrity'] = {'duplicate_bio_sentences': len(joined) - len(set(joined)),
                        'test_sentences_also_in_train': sum(1 for j in joined[len(sents['train']):] if j in set(joined[:len(sents['train'])]))}
    # per-file: does the sheet's label agree with the file's requirement type
    lab_of = {norm(c): l for c, l in sheet}
    want = {'fun': '0', 'des': '4', 'inter': '1', 'per': '2', 'phy': '3'}
    bad = seen = 0
    for f in files:
        key = f.split('_')[0]
        raw = io.open(os.path.join(ROOT, 'metro', f), encoding='utf-8').read().replace('\r', '')
        for b in [b for b in raw.split('\n\n') if b.strip()]:
            j = norm(''.join(l.split(' ')[0] for l in b.split('\n') if l.strip()))
            if j in lab_of:
                seen += 1; bad += (not lab_of[j].startswith(want[key]))
    out['label_agreement'] = {'bio_sentences_matched_to_a_spreadsheet_label': seen, 'disagreeing': bad}
    return out


# ---------------------------------------------------------------- AutoFactory (LLM-augmented manufacturing requirement specifications)
def _xlsx_sentences(p):
    rows = xlsx_rows(p)[1:]
    sents, run, maxrun, header_like = [[]], 0, 0, 0
    for r in rows:
        if r[0] is None:
            if sents[-1]:
                sents.append([])
            run += 1; maxrun = max(maxrun, run)
        else:
            run = 0
            if r[1] is None or r[3] is None:
                header_like += 1; continue
            sents[-1].append((str(r[0]), str(r[3])))
    sents = [s for s in sents if s]
    return [([t for t, _ in s], [g for _, g in s]) for s in sents], maxrun, header_like


def _workbook(p):
    ss, maxrun, header_like = _xlsx_sentences(p)
    r = bio_scan(ss)
    per = [sum(1 for g in tags if g.startswith('B-')) for _, tags in ss]
    r['per_document'] = density(per)
    r['max_consecutive_blank_rows'] = maxrun
    r['rows_without_a_label'] = header_like
    txt = collections.Counter(' '.join(t) for t, _ in ss)
    r['distinct_sentences'] = len(txt)
    r['repeated_sentences'] = sum(n - 1 for n in txt.values() if n > 1)
    return r


def screen_autofactory():
    out = {'splits': {}}
    tot = []
    for sp in ('Train', 'Valid', 'Test'):
        p = path('autofactory', 'data', '%s_data_with_numeric_tags.xlsx' % sp)
        if p:
            r = _workbook(p); out['splits'][sp.lower()] = r
    vals = list(out['splits'].values())
    if vals:
        out['whole'] = {'sentences': sum(v['per_document']['documents'] for v in vals), 'tokens': sum(v['tokens'] for v in vals),
                        'entities': sum(v['entities'] for v in vals),
                        'mean_entities_per_sentence': round(sum(v['entities'] for v in vals) / sum(v['per_document']['documents'] for v in vals), 3),
                        'max_entities_in_a_sentence': max(v['per_document']['max'] for v in vals),
                        'sentences_with_ge8': sum(v['per_document']['ge8'] for v in vals),
                        'zero_gold_sentences': sum(v['per_document']['zero'] for v in vals),
                        'bio_I_violations': sum(v['bio_I_violations'] for v in vals),
                        'max_consecutive_blank_rows': max(v['max_consecutive_blank_rows'] for v in vals)}
    sysp = path('autofactory', 'sys01', 'labeled_Single_Conveyor_Transport.xlsx')
    if sysp:
        out['system_01_labelled_workbook'] = _workbook(sysp)
    aug = path('autofactory', 'sys01', '02_augmented_specs_head.txt')
    if aug:
        lines = [l for l in io.open(aug, encoding='utf-8', errors='replace').read().split('\n') if l.strip()]
        out['system_01_augmented_specifications'] = {'nonblank_lines': len(lines), 'min_characters': min(map(len, lines)),
                                                     'median_characters': statistics.median(map(len, lines)), 'max_characters': max(map(len, lines))}
    return out


# ---------------------------------------------------------------- CODE-ACCORD (building-regulation rule sentences, entities + relations)
def screen_codeaccord():
    p0 = path('codeaccord', 'data', 'entities_all.csv')
    if not p0:
        return None

    def load(name):
        p = path('codeaccord', 'data', name)
        with io.open(p, encoding='utf-8-sig', newline='') as f:
            return list(csv.DictReader(f))

    def ents(rows):
        out = {}
        for r in rows:
            toks = r['processed_content'].split(); tags = r['label'].split()
            assert len(toks) == len(tags), 'token / tag length mismatch'
            spans, cur, viol = [], None, 0
            for i, t in enumerate(tags):
                if t.startswith('B-'):
                    if cur: spans.append(cur)
                    cur = [t[2:], i, i]
                elif t.startswith('I-'):
                    if cur and cur[0] == t[2:]:
                        cur[2] = i
                    else:
                        viol += 1            # an I- tag after O or after another type is not a unit
                else:
                    if cur: spans.append(cur); cur = None
            if cur: spans.append(cur)
            md = r['metadata']
            meta = ast.literal_eval(md) if md.startswith('{') else {'ID': md}
            out[r['example_id']] = {'surfaces': [' '.join(toks[a: b + 1]) for _, a, b in spans], 'types': [t for t, _, _ in spans],
                                    'label': r['label'], 'content': r['content'], 'joined': ''.join(toks), 'viol': viol, 'meta': meta}
        return out

    res = {}
    E = {}
    for split in ('all', 'train', 'test'):
        e = ents(load('entities_%s.csv' % split)); E[split] = e
        per = [len(v['surfaces']) for v in e.values()]
        # categories are the types of the spans, a span being what the B- tags start
        cat = collections.Counter(t for v in e.values() for t in v['types'])
        res[split] = {'entities': {'documents': len(e), 'entity_mentions': sum(per), 'categories': dict(sorted(cat.items(), key=lambda kv: -kv[1])),
                                   'per_document': density(per), 'bio_I_violations': sum(v['viol'] for v in e.values()),
                                   'token_stream_equals_content_after_whitespace_removal': sum(1 for v in e.values() if norm(v['joined']) == norm(v['content']))}}
    R = {}
    full_rows = {(x['example_id'], x['tagged_sentence'], x['relation_type']) for x in load('relations_all.csv')}
    for split in ('all', 'train', 'test'):
        rows = load('relations_%s.csv' % split)
        by = collections.defaultdict(list)
        for r in rows:
            by[r['example_id']].append(r)
        R[split] = by
        rt = collections.Counter(r['relation_type'] for r in rows)
        # relation rows of a split file that the full file does not carry (none expected; a reading, not an assumption)
        missing = sum(1 for x in rows if (x['example_id'], x['tagged_sentence'], x['relation_type']) not in full_rows) if split != 'all' else 0
        non = {k: sum(1 for x in v if x['relation_type'] != 'none') for k, v in by.items()}
        e = E[split]
        ids = [k for k in e if k in by]
        match = total = bad = 0
        for k in ids:
            surf = set(e[k]['surfaces'])
            for x in by[k]:
                m = re.match(r'.*<e1>(.*?)</e1>.*<e2>(.*?)</e2>.*', x['tagged_sentence'], flags=re.S)
                if not m:
                    bad += 1; continue
                for s in (m.group(1), m.group(2)):
                    total += 1; match += (s in surf)
        units = [len(e[k]['surfaces']) + non[k] for k in ids]
        res[split]['relations'] = {'rows': len(rows), 'relation_types': dict(sorted(rt.items(), key=lambda kv: -kv[1])),
                                   'non_none': sum(non.values()), 'documents_with_relations': len(by),
                                   'non_none_per_document_over_documents_with_relations': density(list(non.values())),
                                   'documents_in_both_files': len(ids), 'units_per_document': density(units),
                                   'relation_endpoint_spans_equal_to_an_entity_span': {'match': match, 'total': total, 'unparsable': bad},
                                   'rows_absent_from_the_full_file': missing}
    ea, etr, ete = E['all'], E['train'], E['test']
    ctrain = set(norm(v['content']) for v in etr.values())
    res['integrity'] = {'distinct_documents': len(set(norm(v['content']) for v in ea.values())), 'documents': len(ea),
                        'entity_example_ids_in_both_train_and_test': len(set(etr) & set(ete)),
                        'entity_test_documents_whose_text_is_in_entity_train': sum(1 for v in ete.values() if norm(v['content']) in ctrain),
                        'entity_relation_test_documents_inside_entity_train': len(set(R['test']) & set(etr)),
                        'entity_relation_test_documents': len(R['test']), 'entity_train_documents': len(etr),
                        'entity_train_plus_test_equals_all': len(etr) + len(ete) == len(ea) and not (set(etr) & set(ete))}
    # do the split files carry the same labels as the full file, document by document?
    res['integrity']['split_documents_whose_labels_differ_from_the_full_file'] = sum(
        1 for e in (etr, ete) for k, v in e.items() if k in ea and v['label'] != ea[k]['label'])
    res['integrity']['entity_mentions_by_split_files'] = sum(len(v['surfaces']) for v in etr.values()) + sum(len(v['surfaces']) for v in ete.values())
    res['integrity']['entity_mentions_in_the_full_file'] = sum(len(v['surfaces']) for v in ea.values())
    return res


# ---------------------------------------------------------------- aeroBERT-NER (aerospace texts, five entity types)
def screen_aerobert():
    p = path('aerobert', 'all_text_annotation_NER.txt')
    if not p:
        return None
    raw = io.open(p, encoding='utf-8', errors='replace').read()
    sents, odd, header = collections.OrderedDict(), 0, 0
    for l in raw.replace('\r', '').split('\n'):
        if not l.strip():
            continue
        parts = l.split('*')
        if len(parts) != 3:
            odd += 1; continue
        s, w, t = (x.strip() for x in parts)
        if t == 'Tag':
            header += 1; continue
        sents.setdefault(s, []).append((w, t))
    r = bio_scan([( [w for w, _ in v], [t for _, t in v]) for v in sents.values()])
    r['odd_lines'] = odd; r['header_lines'] = header
    txt = collections.Counter(''.join(w for w, _ in v) for v in sents.values())
    r['distinct_documents'] = len(txt); r['repeated_rows'] = sum(n - 1 for n in txt.values() if n > 1)
    return r


out = {'metro': screen_metro(), 'autofactory': screen_autofactory(), 'codeaccord': screen_codeaccord(), 'aerobert': screen_aerobert()}
out['inputs'] = {'/'.join(k): v for k, v in sorted(INPUTS.items())}
out['run'] = {'script_sha256': hashlib.sha256(open(os.path.abspath(__file__), 'rb').read()).hexdigest(),
              'python': sys.version.split()[0], 'xlsx_reader': 'standard library (zipfile + XML)',
              'interpreter_in_isolated_mode': bool(sys.flags.isolated)}
json.dump(out, io.open(OUT, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
for name in ('metro', 'autofactory', 'codeaccord', 'aerobert'):
    d = out[name]
    print(name, 'absent' if d is None else 'ok', '' if d is None else json.dumps({k: v for k, v in d.items() if k in ('whole', 'split', 'integrity', 'verbatim')}, ensure_ascii=False)[:900])
print('inputs:', len(INPUTS), '| written', OUT)
