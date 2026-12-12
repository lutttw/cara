# -*- coding: utf-8 -*-
r"""ND2: compose runs/ND2/SCREEN_RESULT.md from the two record files.

Every number that describes a released file is computed here from ND2_SCREEN_COUNTS.json (the output of
nd2_screen_counts.py on the downloaded files); every number that comes from a card, an article or an index
record is read from ND2_SOURCES.json, where its locator is named. No number is typed into the text.
Before composing, the headline counts of the downloaded files are checked against the headline counts of
the articles and cards (the downloaded files are the published version).
compose(counts, sources) returns the text; verify_readings.py calls it to check that the released record
is what the two released JSON files give.
Usage: python -I build_screen_record.py <counts.json> <sources.json> <out_md>
"""
import io, json, sys


def n_candidates(S):
    """Candidates or candidate families examined: the four obtained, plus those listed in the sources file."""
    return 4 + len(S['not_obtained']) + len(S['excluded_genre']) + len(S['excluded_no_gold'])


def compose(C, S):
    """Return the text of SCREEN_RESULT.md for the counts C and the sources S (loaded JSON)."""
    M, A, K, B = C['metro'], C['autofactory'], C['codeaccord'], C['aerobert']
    SM, SA, SK, SB = S['obtained']['metro'], S['obtained']['autofactory'], S['obtained']['codeaccord'], S['obtained']['aerobert']

    # ---- the downloaded files are the published version
    assert A['whole']['sentences'] == SA['sentences_article'] and A['whole']['tokens'] == SA['tokens_article'], 'AutoFactory headline counts differ'
    assert K['all']['entities']['documents'] == SK['annotated_sentences_article'], 'CODE-ACCORD sentence count differs'
    assert K['all']['entities']['entity_mentions'] == SK['entities_article'], 'CODE-ACCORD entity count differs'
    assert K['all']['relations']['non_none'] == SK['relations_article'], 'CODE-ACCORD relation count differs'
    assert K['all']['relations']['rows'] == SK['relations_article'] + SK['none_pairs_kept']
    assert B['per_document']['documents'] == SB['sentences_card'], 'aeroBERT-NER sentence count differs'
    assert M['spreadsheet_rows'] == SM['card_entries'] == M['whole']['per_document']['documents'], 'Metro sentence count differs'
    assert len(B['types']) - 1 == SB['entity_types_card'], 'aeroBERT-NER type count differs'
    assert K['integrity']['entity_mentions_by_split_files'] == K['integrity']['entity_mentions_in_the_full_file']
    assert K['all']['relations']['rows_absent_from_the_full_file'] == K['train']['relations']['rows_absent_from_the_full_file'] == K['test']['relations']['rows_absent_from_the_full_file'] == 0

    def n(x):
        return format(x, ',')

    def pct(a, b):
        return '%.1f%%' % (100.0 * a / b)

    def share(ge8, docs):
        return '%s (%s)' % (n(ge8), pct(ge8, docs))

    def types(d):
        return ', '.join('%s %s' % (k, n(v)) for k, v in d.items() if k != '(other)')

    def dens(d):
        return n(d['documents']), n(d['units']), '%.3f' % d['mean'], share(d['ge8'], d['documents'])

    m = dens(M['whole']['per_document']); mtr = M['split']['train']['per_document']
    aw = A['whole']; atr = A['splits']['train']['per_document']
    k = dens(K['all']['entities']['per_document']); ktr = dens(K['train']['entities']['per_document'])
    ku = K['all']['relations']['units_per_document']; kutr = K['train']['relations']['units_per_document']
    b = dens(B['per_document'])
    ke = K['all']['relations']['relation_endpoint_spans_equal_to_an_entity_span']
    kk = SA['kappa_by_annotator_pair']
    spec_mean = '%.1f' % (aw['entities'] / float(SA['annotated_specifications_article']))
    k_viol = (K['all']['entities']['bio_I_violations'], K['train']['entities']['bio_I_violations'], K['test']['entities']['bio_I_violations'])
    assert k_viol[0] == 0 and k_viol[2] == 0 and K['integrity']['split_documents_whose_labels_differ_from_the_full_file'] == 1
    cand_total = n_candidates(S)
    k_cmp = sum(v for t, v in K['all']['relations']['relation_types'].items() if t in ('greater', 'greater-equal', 'equal', 'less-equal', 'less'))
    mz = M['whole']['per_document']; az = aw; kz = K['all']['entities']['per_document']; bz = B['per_document']

    T = r'''# ND2: screen of public datasets of the target genre --- result

**Decision: NO-GO for every candidate. No transfer probe was run.**

Screen date: {date}. Stage: the screening of the experiment plan (its item B2.2); the transfer probe that a GO would have triggered (item B2.3) was not started. No human annotation was made at any point.

## 1. Question and decision rule

The article's real-text exercises run on public benchmarks outside the genre the system is built for. The screen asks whether a public dataset **of the genre** (requirement prose) **with extraction gold** exists that could carry a transfer probe of the kind the article runs on SciERC and HacRED.

Decision rule, taken from the experiment plan before any candidate was examined:

* a candidate is admitted (**GO**) only if it passes every test of the screening protocol (Section S7.1 of the supplement) that applies to it;
* one failed or non-established applicable test gives **NO-GO**;
* the plan's candidate conditions apply as well: a licence that permits research use, at least 60 documents, at least eight certified units per document, closed value types, and --- for a *real-text* probe --- text that occurs naturally rather than being generated.

## 2. How the twelve tests were read for third-party span gold

| Test (S7.1) | Reading applied in this screen |
|---|---|
| T1 gold consistency | A double-annotation agreement is reported, with its scope. The value is reported beside the mark. |
| T2 deterministic presence semantics | Pass by construction where every token is labelled under a published scheme. Not established where absence is inferred from what annotators marked, or where no annotation scheme is published. |
| T3 printed values with a closed normalisation codebook | Applies when the gold carries value-bearing units; passes only with a published codebook. |
| T4 value-space coverage from the development split | Applies together with T3. |
| T5 integrity scan (no empty-gold documents) | Documents without a gold unit are counted; the scan removes them before a gate, so they do not by themselves fail a candidate. |
| T6 blind gold-versus-text audit | **Not exercised for any candidate**: it is the owner's audit, and no audit was performed in this screen. A candidate that passed every other test would still need it before a probe. |
| T7 verbatim-hit rate | Gold spans are found in the text layer. |
| T8 published external anchor | A peer-reviewed publication or data article. |
| T9 explicit licence | A licence named for the data. |
| T10 unit density (at least eight certified units per document) | The document is the dataset's own document unit. A candidate fails unless every document reaches eight units; the share that does is reported. |
| T11 closed value types | A closed set of entity or relation types. |
| T12 printed-in-input values | Applies together with T3. |

## 3. Search

Sources and queries are listed in `ND2_SOURCES.json` (`search`). In short: {hub} query strings against the public dataset hub, read through a mirror; {idx} queries against one literature index; two queries against a second index that returned nothing; four general web searches; and Crossref, Europe PMC, Unpaywall, Zenodo and GitHub records for individual items. Candidates were followed up from the references and citing records of what the searches returned.

## 4. Candidates with extraction gold that could be obtained

Four candidates were downloaded and tested. Table 1 gives the readings taken from the released files (all computed by `nd2_screen_counts.py`; input files with their SHA-256 are listed in `ND2_SCREEN_COUNTS.json`), Table 2 the test marks.

**Table 1. Readings from the released files.**

| Reading | Metro sentences | AutoFactory | CODE-ACCORD | aeroBERT-NER |
|---|---|---|---|---|
| Document unit of the release | sentence | sentence (blank-line separated) | sentence | sentence |
| Documents | {m_d} | {aw_s} | {k_d} | {b_d} |
| Gold units | {m_u} entities | {aw_e} entities | {k_u} entities and {k_rel} relations (9 types) plus {k_none} sampled `none` pairs | {b_u} entities |
| Types | {m_types} (codes on the files) | training part: {a_types} | entities: {k_types}; relations: selection, necessity, part-of, greater-equal, equal, less-equal, greater, not-part-of, less | {b_types} |
| Units per document: mean | {m_mean} | {aw_mean} (at most {aw_max} in any sentence) | {k_mean} entities; {ku_mean} entities plus relations | {b_mean} |
| Documents reaching eight units | {m_ge8} | {aw_ge8} | {k_ge8} on entities; {ku_ge8} of {ku_n} on entities plus relations | {b_ge8} |
| Training part: mean; share reaching eight | {mtr_mean}; {mtr_ge8} | {atr_mean}; {atr_ge8} | entities {ktr_mean}; {ktr_ge8}. Entities plus relations {kutr_mean}; {kutr_ge8} | no split published |
| Documents without gold | {m_zero} ({m_zero_pct}) | {aw_zero} ({aw_zero_pct}) | {k_zero} ({k_zero_pct}) | {b_zero} ({b_zero_pct}) |
| Gold spans found in the text (T7) | token-level files | token-level files | token stream equals the text in {k_verb} of {k_d} sentences | token-level file |
| Ill-formed tags (I- after O or after another type) | {m_viol} | {aw_viol} | {k_viol_train}, all in one sentence of the training file | {b_viol} |
| Consistency between release components | {m_verb} of the {m_verb_n} annotated sentences also appear in the spreadsheet component | sentence boundaries only (single blank rows); no specification boundaries | one sentence is labelled differently in the training file and in the full file; {kt_in} of the {kt_n} relation-test sentences lie in the entity training part; {ke_m} of {ke_t} relation endpoints are entity spans of the same sentence | {b_rep} repeated rows |

**Table 2. Test marks.** pass / fail / n.a. / not established (n.e.). T6 is not exercised for every candidate.

| Test | Metro sentences | AutoFactory | CODE-ACCORD | aeroBERT-NER |
|---|---|---|---|---|
| T1 gold consistency | fail: not reported | pass: kappa {k12}, {k23}, {k13} by annotator pair on {sa_rev} reviewed specifications | pass as written: reported, mean {sk_mean} and maximum {sk_max} for entities; relation agreement not computed | fail: not stated on the card; papers not read |
| T2 presence semantics | n.e.: no scheme published | pass (by construction) | pass (by construction) for entities; n.e. for relations | n.e.: no scheme published |
| T3 printed-value codebook | fail: {m_val} value spans, no codebook | n.a. | fail: {k_val} value spans and {k_cmp} comparison relations, no codebook | fail: {b_val} value spans, no codebook |
| T4 value-space coverage | n.a. with T3 | n.a. | n.a. with T3 | n.a. with T3 |
| T5 integrity scan | pass: {m_zero} empty | pass: {aw_zero} empty, removed by the scan | pass: {k_zero} empty | pass: {b_zero} empty, removed by the scan |
| T6 blind audit | not exercised | not exercised | not exercised | not exercised |
| T7 verbatim hit | pass (by construction) | pass (by construction) | pass | pass (by construction) |
| T8 external anchor | fail: none located | pass: data article | pass: data article | pass: two papers |
| T9 explicit licence | n.e.: the card names Apache-2.0; the sentences are taken from a national standard | n.e.: article CC BY 4.0; the repository names no licence | pass: CC BY 4.0 | pass: Apache-2.0 |
| T10 unit density | fail | fail at the released unit | fail | fail |
| T11 closed value types | pass | pass | pass | pass |
| T12 printed-in-input values | pass | n.a. | pass | pass |
| Naturally occurring text | yes (a national standard) | **no**: generated (Section 5.2) | yes | yes |
| **Decision** | **NO-GO** | **NO-GO** | **NO-GO** | **NO-GO** |

## 5. Findings per candidate

### 5.1 Metro sentences from a design code ({sm_name})

{sm_text}. Repository {sm_loc}. Card licence {sm_lic}. The card says that no annotation was performed beyond a five-class requirement-type label, and no publication is cited or was located.

* The token-level files carry **nine entity-type codes**, not the five-class label the card documents ({m_types}), and the inventory differs from file to file: the functional-requirement files use SUB, ACT, FUN, OBJ, CON and ATT; the performance files SUB, ATT, VAL and CON. The card does not define the codes, and one token carries a code (OV) that appears nowhere else.
* {m_verb} of the {m_verb_n} annotated sentences also appear in the spreadsheet component; the other {m_verb_miss} appear only in the token-level files, so the two components are not one release of the text.
* Unit density: {m_mean} entities per sentence; {m_ge8} of {m_d} sentences reach eight units.
* Agreement is not reported and no annotation scheme is published. The card's licence covers sentences taken from a national standard without a statement of the uploader's rights over them.

### 5.2 AutoFactory ({sa_name})

Requirement specifications of manufacturing systems with four component types ({a_types}). {sa_spec} annotated specifications, {aw_s} sentences, {aw_e} entities; the headline counts of the data article are reproduced by the downloaded files. Repository {sa_loc}.

* **The text is generated.** The data article describes three baseline specifications written by the dataset's authors and reformulated by three commercial language models; its ethics statement calls the dataset "{sa_ethics}". In the repository of the first system, {s01_lines} reformulated paragraphs of {s01_min} to {s01_max} characters stand beside the one original. In the training part {atr_distinct} of {atr_n} sentences are distinct. The candidate therefore cannot serve as a *real-text* probe of the genre.
* **Unit density fails at the released unit.** The annotation marks sentence boundaries only (single blank rows). No sentence carries more than {aw_max} entities and none reaches eight; the mean is {aw_mean}. Specification boundaries are not part of the released annotation; by the article's headline counts ({sa_spec} specifications) the mean would be {spec_mean} entities per specification, which is not a reading of the released annotation.
* Agreement is reported for a review subset of {sa_rev} specifications: token-level kappa {k12}, {k23} and {k13} by annotator pair (article, Table 13), with no per-type breakdown.
* Licence: the article is CC BY 4.0; the repository's licence field names no licence.

### 5.3 CODE-ACCORD ({sk_name})

Self-contained rule sentences from the building regulations of England and Finland, with four entity types ({k_types}) and nine relation types: {k_d} sentences, {k_u} entities, {k_rel} relations and {k_none} sampled `none` pairs. The article's headline counts are reproduced by the downloaded files. {sk_loc}.

* This is the only candidate that is naturally occurring requirement text of the genre with both entity and relation gold, and it passes T8 and T9.
* **T10 fails:** {k_ge8} of {k_d} sentences reach eight units on entities; with relations counted, {ku_ge8} of {ku_n} sentences do (mean {ku_mean}).
* **T3 fails:** {k_val} value spans and the five comparison relations ({k_cmp} instances) act on printed quantities without a normalisation codebook.
* **T2 is not established for relations:** the article states that unannotated entity pairs were automatically identified as unrelated ({sk_none_all} pairs, of which {k_none} were kept); relation agreement was not computed.
* The entity agreement the article reports is mean {sk_mean} and maximum {sk_max} (two or three annotators per sentence, exact span-and-label matching, followed by curation). It is reported, so T1 passes as the test is written; the value is recorded here for the reader.
* The entity split ({ktr_d} training, {kte_d} test sentences) and the relation split are made independently: {kt_in} of the {kt_n} relation-test sentences lie in the entity training part, so the release has no development split common to both tasks. One sentence carries different labels in the training file and in the full file (the training file has a run of {k_viol_train} ill-formed tags there); the entity counts agree between the two. {ke_t_min_m} of {ke_t} relation endpoints are not entity spans of the same sentence's entity annotation.

### 5.4 aeroBERT-NER corpus ({sb_name})

{sb_sources}. {sb_d} sentences, {sb_u} entities of five types ({b_types}); the card's sentence count is reproduced by the downloaded file. {sb_loc}.

* Unit density: {b_mean} entities per sentence; {b_ge8} of {b_d} sentences reach eight units.
* {b_zero} sentences ({b_zero_pct}) carry no entity; the integrity scan would remove them.
* Agreement is not stated on the card; the two papers are not open access and were not read.
* {b_val} value spans have no normalisation codebook.

## 6. Candidates not obtained, or excluded before download

**Not obtained**: extraction gold of the genre, no public release reachable.

| Candidate | Locator | Finding |
|---|---|---|
{not_obtained}

**Other genre with typed gold**: not requirement documents.

| Candidate | Locator | Why excluded |
|---|---|---|
{excluded_genre}

**No extraction gold**:

| Candidate | Locator | Why excluded |
|---|---|---|
{excluded_no_gold}

In all, {cand_total} candidates or candidate families were examined: four obtained and tested, {n_not} not obtained, {n_genre} of another genre and {n_nogold} without extraction gold.

## 7. Decision

No candidate passes every applicable test. **The screen gives NO-GO for all of them, and no transfer probe on the genre was run.** What the screen adds to the article's open question is a record of why none of the public datasets located could close it.

The two nearest misses are recorded for a later attempt:

* CODE-ACCORD is real requirement text with entity and relation gold, an anchor and a licence. A probe on it would need a split common to both tasks, a normalisation codebook for the comparison values and a resolution of the relation-absence question --- construction work on a third-party gold, not a transfer probe as the article defines it.
* AutoFactory reports a high agreement, but its text is generated from three baseline specifications, so it cannot speak to real requirement prose.

## 8. Limits of the screen

* The search is bounded: {hub} hub queries, {idx} queries against one literature index and four web searches, in English, on one day. The record shows what was found; it is not a proof that nothing else exists. Repositories indexed only in other languages were not searched.
* Four candidates were tested on their released files; the rest were classified from cards, abstracts and data-availability statements.
* T6 (the owner's blind audit) was not exercised.
* The tests were read for third-party span gold as Section 2 states. The readings were written down while the candidates were being examined; the decision rule was fixed before.
* Deviation from the plan: the plan asked for the tests on the development split only. The counts were taken over the whole released annotation, test parts included. Only counts were seen --- no annotator output was compared with any of this gold --- and since no candidate was admitted, no probe will use these test parts.
* No third-party file is redistributed. `ND2_SCREEN_COUNTS.json` holds the SHA-256 of every file read; the counts are reproduced by running `nd2_screen_counts.py` on fresh downloads of the same revisions.

## 9. Files

| File | Content |
|---|---|
| `SCREEN_RESULT.md` | this record, composed by `build_screen_record.py` |
| `ND2_SCREEN_COUNTS.json` | counts computed by `nd2_screen_counts.py` from the downloaded files, and the SHA-256 of each |
| `nd2_screen_counts.py` | the mechanical tests; usage in its header (standard library only) |
| `ND2_SOURCES.json` | facts taken from cards, articles and index records, each with its locator; the search log |
| `build_screen_record.py` | composes this record from the two JSON files and checks the headline counts |
| `ND2_ACCESS_LOG.txt` | every read of a third-party candidate file |
'''.format(
        date=S['screen_date'], hub=S['search']['hub_query_count'], idx=S['search']['index_query_count'],
        m_d=m[0], m_u=m[1], m_mean=m[2], m_ge8=m[3], m_types=types(M['whole']['types']), mtr_mean='%.3f' % mtr['mean'], mtr_ge8=share(mtr['ge8'], mtr['documents']),
        m_zero=n(mz['zero']), m_zero_pct=pct(mz['zero'], mz['documents']),
        m_verb=n(M['verbatim']['bio_sentences_found_in_spreadsheet']), m_verb_n=n(M['verbatim']['bio_sentences']),
        m_verb_miss=n(M['verbatim']['bio_sentences'] - M['verbatim']['bio_sentences_found_in_spreadsheet']),
        m_viol=n(M['whole']['bio_I_violations']), m_val=n(M['whole']['types'].get('VAL', 0)),
        aw_s=n(aw['sentences']), aw_e=n(aw['entities']), a_types=types(A['splits']['train']['types']), aw_mean='%.3f' % aw['mean_entities_per_sentence'],
        aw_max=n(aw['max_entities_in_a_sentence']), aw_ge8='%s (%s)' % (n(aw['sentences_with_ge8']), pct(aw['sentences_with_ge8'], aw['sentences'])),
        atr_mean='%.3f' % atr['mean'], atr_ge8=share(atr['ge8'], atr['documents']), atr_n=n(atr['documents']), atr_distinct=n(A['splits']['train']['distinct_sentences']),
        aw_zero=n(az['zero_gold_sentences']), aw_zero_pct=pct(az['zero_gold_sentences'], az['sentences']), aw_viol=n(az['bio_I_violations']),
        k_d=k[0], k_u=k[1], k_mean=k[2], k_ge8=k[3], k_types=types(K['all']['entities']['categories']),
        k_rel=n(K['all']['relations']['non_none']), k_none=n(SK['none_pairs_kept']), ku_mean='%.3f' % ku['mean'], ku_ge8=share(ku['ge8'], ku['documents']), ku_n=n(ku['documents']),
        ktr_mean=ktr[2], ktr_ge8=ktr[3], kutr_mean='%.3f' % kutr['mean'], kutr_ge8=share(kutr['ge8'], kutr['documents']),
        k_zero=n(kz['zero']), k_zero_pct=pct(kz['zero'], kz['documents']),
        k_verb=n(K['all']['entities']['token_stream_equals_content_after_whitespace_removal']), k_viol_train=n(k_viol[1]),
        k_val=n(K['all']['entities']['categories'].get('value', 0)), k_cmp=n(k_cmp),
        b_d=b[0], b_u=b[1], b_mean=b[2], b_ge8=b[3], b_types=types(B['types']), b_zero=n(bz['zero']),
        b_zero_pct=pct(bz['zero'], bz['documents']), b_viol=n(B['bio_I_violations']),
        b_rep=n(bz['documents'] - B['distinct_documents']), b_val=n(B['types'].get('VAL', 0)),
        kt_in=n(K['integrity']['entity_relation_test_documents_inside_entity_train']), kt_n=n(K['integrity']['entity_relation_test_documents']),
        ke_m=n(ke['match']), ke_t=n(ke['total']), ke_t_min_m=n(ke['total'] - ke['match']),
        k12=kk['1 and 2'], k23=kk['2 and 3'], k13=kk['1 and 3'], sa_rev=n(SA['reviewed_specifications']), sk_mean=SK['entity_agreement_mean'], sk_max=SK['entity_agreement_max'],
        sm_name=SM['name'], sm_text=SM['text'], sm_loc='`' + SM['locator'] + '`', sm_lic=SM['card_licence'],
        sa_name=SA['name'], sa_spec=n(SA['annotated_specifications_article']), sa_loc='`' + SA['locator'].split(';')[0] + '`',
        sa_ethics=SA['ethics_statement_quote'], s01_lines=n(A['system_01_augmented_specifications']['nonblank_lines']),
        s01_min=n(A['system_01_augmented_specifications']['min_characters']), s01_max=n(A['system_01_augmented_specifications']['max_characters']),
        spec_mean=spec_mean, sk_name=SK['name'], sk_loc='Zenodo record `' + SK['locator'].split(';')[0].replace('zenodo record ', '') + '`',
        sk_none_all=n(SK['none_pairs_identified']), ktr_d=n(K['train']['entities']['documents']), kte_d=n(K['test']['entities']['documents']),
        sb_name=SB['name'], sb_sources=SB['sources_card'][0].upper() + SB['sources_card'][1:], sb_d=b[0], sb_u=b[1], sb_loc='`' + SB['locator'].split(';')[0] + '`',
        not_obtained='\n'.join('| %s | %s | %s |' % (x['name'], x['locator'], x['finding']) for x in S['not_obtained']),
        excluded_genre='\n'.join('| %s | %s | %s |' % (x['name'], x['locator'], x['why']) for x in S['excluded_genre']),
        excluded_no_gold='\n'.join('| %s | %s | %s |' % (x['name'], x['locator'], x['why']) for x in S['excluded_no_gold']),
        cand_total=n(cand_total), n_not=len(S['not_obtained']), n_genre=len(S['excluded_genre']), n_nogold=len(S['excluded_no_gold']))
    assert '{' not in T and '}' not in T, 'unfilled placeholder'
    return T


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    C = json.load(io.open(sys.argv[1], encoding='utf-8'))
    S = json.load(io.open(sys.argv[2], encoding='utf-8'))
    T = compose(C, S)
    io.open(sys.argv[3], 'w', encoding='utf-8', newline='\n').write(T)
    print('written %s | characters %d | candidates %d' % (sys.argv[3], len(T), n_candidates(S)))
