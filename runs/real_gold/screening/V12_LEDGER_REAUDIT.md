# V12 run-6 error-ledger re-audit (E1, review-7 R2-W1)

Post-verdict, script-only re-audit of every certified-scope unit against the official text column (train_in.tsv.xz col 6 — the same bytes the models read). Strict verdict NOT recomputed: mean 0.8668 / LB 0.7897 REJECT stands.

## 1. Disputed ledger entries

- **row237_jurisdiction_CALIFORNIA** → `gold_printed_elsewhere_not_as_governing_law` (1 occurrence(s)) — evidence: "e defined under\nthe version of the Uniform Trade Secrets Act adopted and in effect in the State of California, as amended from time to\ntime during the term of this Agreement, the provisions of which defining"
- **row240_jurisdiction_FLORIDA** → `gold_printed_in_governing_law_clause` (6 occurrence(s)) — evidence: "Law. This Agreement shall be governed by and construed in accordance with the laws of the State of\nFlorida, other than such laws, rules, regulations and case law that would result in the application of the"
- **row249_jurisdiction_FLORIDA** → `gold_printed_in_governing_law_clause` (4 occurrence(s)) — evidence: "greement shall be governed in all respects and be interpreted by and under the laws of the State of Florida, and venue for any action\nhereunder shall lie in Pinellas County, Florida.\nSECTION 14\nASSIGNMENT"
- **row243_term_2_years** → `no_duration_printed` (0 occurrence(s))

## 2. Jurisdiction coverage over all 20 gate rows
- gold printed in a governing-law clause: 18/20; printed elsewhere only: 2; not found: 0 []

## 3. Exact counterfactuals (fix = prediction set to gold)

| variant | mean | sd | LB95 | verdict |
|---|---|---|---|---|
| fix owner-side 5 units | 0.95 | 0.1221 | 0.9028 | PASS |
| fix model-side 3 (given owner fixed) | 1 | 0.0 | 1.0 | PASS |
| fix model-side 3 only | 0.9167 | 0.1481 | 0.8594 | PASS |

## 4. Filtered variants

| variant | excluded units | mean | sd | LB95 | verdict |
|---|---|---|---|---|---|
| F0 original (audit-ambiguous) | 5 | 0.8917 | 0.2043 | 0.8127 | REJECT |
| F1 re-audit (confirmed owner units only) | 6 | 0.9417 | 0.1458 | 0.8853 | PASS |

F1 withdraws the two retracted owner-suspicion flags (240-jurisdiction, 249-jurisdiction) from the exclusion set; the withdrawn units were correct predictions read from the printed clause.

## 5. Per-unit evidence table

| row | key | gold | verdict | class | evidence |
|---|---|---|---|---|---|
| 234 | jurisdiction | New_York | OK | `gold_printed_in_governing_law_clause` | any dispute under this Agreement will be governed by and construed under the laws of the\nState of New York without regard to any of its conflict of laws princi… |
| 234 | party | Momentive_Specialty_Chemicals_Inc. | OK | `gold_printed_verbatim` | EEMENT\nThis Master Confidentiality and Joint Development Agreement (“Agreement”) is by and between Momentive Specialty Chemicals Inc., with a\nprincipal place … |
| 234 | party | Momentive_Performance_Materials_Inc. | OK | `gold_printed_verbatim` | c., with a\nprincipal place of business at 180 East Broad Street, Columbus, Ohio 43215 (“MSC”), and Momentive Performance Materials Inc., with a principal\nplac… |
| 234 | term | 20_years | OK | `no_duration_printed` | — |
| 235 | jurisdiction | Missouri | OK | `gold_printed_in_governing_law_clause` | validity of this Agreement shall be governed by and construed according to the law of the State of Missouri. This\nAgreement and the exhibits thereto constitute… |
| 235 | party | Anheuser-Busch_Companies_Inc. | OK | `printed_variant_of_gold_found` | ipate in the Group\nInsurance Plan for Certain Employees of Anheuser-Busch Companies, Inc. and its Subsidiaries (“Group Insurance Plan”), except |
| 235 | party | Mark_T._Bobak | OK | `gold_printed_verbatim` | oughout this Consulting and Non-Disclosure\nAgreement and General Release as “Anheuser-Busch”), and MARK T. BOBAK (“Bobak”), residing in St. Louis, Missouri, mu… |
| 235 | term | 5_years | ERR | `duration_printed` | rants\nmade to Bobak prior to 2005 shall not terminate and shall remain exercisable for a period of five years following termination of\nemployment (or, if shor… |
| 236 | jurisdiction | California | OK | `gold_printed_in_governing_law_clause` | Law. This Agreement shall be governed by and\nconstrued in accordance with the laws of the State of California\napplicable to agreements made and to be performe… |
| 236 | party | Yahoo! | ERR | `gold_printed_verbatim` | ndisclosure Agreement (this “Agreement”) is entered into this 2nd day of July, 2011, by and between Yahoo! Inc., a Delaware\ncorporation (“Yahoo”) and the under… |
| 236 | party | Interclick_Inc. | ERR | `gold_not_found` | — |
| 236 | term | 1_year | OK | `duration_printed` | to be\nbound by its obligations of confidentiality and other obligations\nhereunder for a period of one (1) year from the date hereof, provided\nthat with respe… |
| 237 | jurisdiction | California | ERR | `gold_printed_elsewhere_not_as_governing_law` | e defined under\nthe version of the Uniform Trade Secrets Act adopted and in effect in the State of California, as amended from time to\ntime during the term of… |
| 237 | party | Social_Reality_Inc. | OK | `printed_variant_of_gold_found` | of the latter of the two signatures appearing below between Social Reality, Inc. (“Employer”) and Dustin Suchter\n(“Executive”).\nPurp |
| 237 | party | Dustin_Suchter | OK | `gold_printed_verbatim` | e of the latter of the two signatures appearing below between Social Reality, Inc. (“Employer”) and Dustin Suchter\n(“Executive”).\nPurpose. Employer wishes to … |
| 238 | jurisdiction | California | OK | `gold_printed_in_governing_law_clause` | igns. This Agreement will be governed by and construed in accordance\nwith the laws of the State of California (without giving effect to principles of conflicts… |
| 238 | party | Biosite_Inc. | OK | `printed_variant_of_gold_found` | )(6) 5 dex99e6.htm CONFIDENTIALITY AGREEMENT BY AND BETWEEN BIOSITE INC AND\nBECKMAN COULTER, INC.\nEXHIBIT (e)(6)\nCONFIDENTIALITY |
| 238 | party | Beckman_Coulter_Inc. | OK | `printed_variant_of_gold_found` | een BIOSITE INCORPORATED\n(“Biosite”), on the one hand, and BECKMAN COULTER, INC. (together with its subsidiaries and affiliates, “Beck |
| 239 | jurisdiction | Texas | OK | `gold_printed_in_governing_law_clause` | ties. THIS AGREEMENT WILL BE GOVERNED BY AND CONSTRUED IN ACCORDANCE WITH THE LAWS OF\nTHE STATE OF TEXAS APPLICABLE TO AGREEMENTS MADE AND TO BE PERFORMED WITH… |
| 239 | party | Avista_Capital_Holdings_LP | OK | `printed_variant_of_gold_found` | e and entered into this 13 day of July, 2012 by and between Avista Capital\nHoldings, LP (“Avista”) and Union Drilling, Inc., a Delawa |
| 239 | party | Union_Drilling_Inc. | OK | `printed_variant_of_gold_found` | by and between Avista Capital\nHoldings, LP (“Avista”) and Union Drilling, Inc., a Delaware corporation (“Union”).\nWHEREAS, Avista a |
| 239 | term | 1_year | OK | `duration_printed` | . This Agreement shall terminate, and all provisions hereof shall be of no further force or effect, one year from the date of this\nAgreement, unless either par… |
| 240 | jurisdiction | Florida | OK | `gold_printed_in_governing_law_clause` | Law. This Agreement shall be governed by and construed in accordance with the laws of the State of\nFlorida, other than such laws, rules, regulations and case l… |
| 240 | party | Sun_Energy_Solar_Inc. | OK | `printed_variant_of_gold_found` | -10.6 11 ex106.htm EXHIBIT 10.6 EMPLOYMENT CONTRACT BETWEEN SUN ENERGY SOLAR, INC.\n(NOW KNOWN AS SUNOVIA SOLAR, INC.) AND BOB FUG |
| 240 | party | Robert_Fugerer | OK | `gold_printed_verbatim` | 6408 Parkland Drive, Suite 104, Sarasota, Florida 34243, United States of America\n("Company"), and Robert Fugerer, an individual residing in the state of Flori… |
| 241 | jurisdiction | Ohio | OK | `gold_printed_in_governing_law_clause` | -------------------------------------\nThis Agreement shall be governed by the laws of the State of Ohio. -3- The remainder of this page intentionally left\nbla… |
| 241 | party | Belcan_Corporation | ERR | `gold_printed_verbatim` | EEMENT (the "Agreement") is made and entered\ninto as of the 1st day of April, 2003, by and between BELCAN CORPORATION, an Ohio corporation ("Belcan"), and\nARC… |
| 241 | party | Arc_Communication_Inc. | ERR | `printed_variant_of_gold_found` | -- -- - -- - -- - -- Richard J.\nLajoie, Jr. Vice President ARC COMMUNICATIONS, INC. BY: /s/ Michael Rubel ----------------------------- |
| 242 | jurisdiction | Delaware | OK | `gold_printed_in_governing_law_clause` | ter agreement), and shall be\ngoverned by and construed in accordance with the laws of the State of Delaware, without giving effect to the principles of conflic… |
| 242 | party | Leonard_Green_and_Partners_LP | OK | `gold_not_found` | — |
| 242 | party | Bj’S_Wholesale_Inc. | OK | `printed_variant_of_gold_found` | our consideration of a possible negotiated transaction with BJ’s Wholesale, Inc. (collectively with its subsidiaries,\naffiliates and |
| 242 | term | 18_months | OK | `duration_printed` | pany.\nLeonard Green & Partners, L.P.\nMarch 21, 2011\nPage 9\nThis letter agreement will terminate 18 months from the date hereof (except to the extent an earl… |
| 243 | jurisdiction | New_York | OK | `gold_printed_in_governing_law_clause` | Agreement shall be governed by and construed\nin accordance with the internal laws of the State of New York, without reference to its conflicts of law principle… |
| 243 | party | Intel_Corporation | OK | `gold_printed_verbatim` | hashua, Chairman and Chief Technology Officer\nDear Amnon:\nIn connection with the consideration by Intel Corporation (“Intel”) of a possible transaction involv… |
| 243 | party | Mobileye_N.V. | OK | `gold_printed_verbatim` | with the consideration by Intel Corporation (“Intel”) of a possible transaction involving Intel and Mobileye N.V. (the\n“Company”) or one or more shareholders o… |
| 243 | term | 2_years | OK | `no_duration_printed` | — |
| 244 | jurisdiction | New_York | OK | `gold_printed_in_governing_law_clause` | \n16. This Agreement shall be governed by and construed in accordance with the laws of the State of New York, United States of America,\nwithout giving effect t… |
| 244 | party | Sybase_Inc. | OK | `gold_not_found` | — |
| 244 | party | Sap_Ag | OK | `gold_printed_verbatim` | ion, having a place of business at One Sybase Drive, Dublin, California 94568, USA (“Company”), and SAP AG, a German\ncompany with its place of business at Diet… |
| 244 | term | 1_year | OK | `duration_printed` | the exercise of any right, power or privilege\nhereunder.\n18. The term of this Agreement shall be one (1) year beginning with the Effective Date, unless termin… |
| 245 | jurisdiction | Pennsylvania | OK | `gold_printed_elsewhere_not_as_governing_law` | e Retirement Income Security Act, 29 U.S .C. §1101 et seq.; 42 U.S .C. §1981 (“Section\n1981”); the Pennsylvania Human Relations Act (“PHRA”), 43 P.S. §951 et s… |
| 245 | party | Orthovita_Inc. | OK | `gold_printed_verbatim` | ial Separation Agreement and General Release (hereafter “Agreement”) is entered into by and between Orthovita Inc.\n(hereafter “Orthovita” or “Company”), and Do… |
| 245 | party | Donald_L._Scanlan | OK | `gold_printed_verbatim` | greement”) is entered into by and between Orthovita Inc.\n(hereafter “Orthovita” or “Company”), and Donald L. Scanlan (hereafter “Employee”). As used in this Ag… |
| 246 | jurisdiction | New_York | ERR | `gold_printed_in_governing_law_clause` | .2 Governing Law. This Agreement shall be governed\nby and construed in accordance with the laws of New York, USA, without conflicts of laws principles thereof.… |
| 246 | party | Ctrip.Com_International_Ltd. | OK | `gold_not_found` | — |
| 246 | party | Qi_Ji | OK | `gold_printed_verbatim` | September 2003 ("Effective Date") by and between\nCtrip.com International, Ltd. (the "Company") and Qi Ji (the "Director"). The Company and the Director are her… |
| 247 | jurisdiction | Rhode_Island | OK | `gold_printed_in_governing_law_clause` | ngs. This Agreement shall be governed by and construed in accordance with the laws of the\nstate of Rhode Island. The headings of the sections contained in this… |
| 247 | party | Cvs_Pharmacy_Inc. | OK | `gold_not_found` | — |
| 248 | jurisdiction | California | OK | `gold_printed_in_governing_law_clause` | .\n10. This Agreement shall be interpreted and enforced in accordance with the laws of the State of California, regardless of any choice of law\nprinciples.\nTh… |
| 248 | party | Myogen | ERR | `gold_printed_verbatim` | sure Agreement (“Agreement”) is made effective as of May 19, 2006 (“Effective Date”) by and between Myogen,\na Delaware corporation with offices at 7575 West 10… |
| 248 | party | Gilead_Sciences_Inc. | ERR | `printed_variant_of_gold_found` | est 103rd Ave, #102, Westminster, CO 80021 (“Company”), and Gilead Sciences, Inc., a Delaware\ncorporation with offices at 333 Lakeside |
| 248 | term | 5_years | ERR | `duration_printed` | tiations at any time.\n7. Each party’s obligations under this Agreement as a Recipient shall expire five (5) years from the Effective Date.\n8. Recipient acknow… |
| 249 | jurisdiction | Florida | OK | `gold_printed_in_governing_law_clause` | greement shall be governed in all respects and be interpreted by and under the laws of the State of Florida, and venue for any action\nhereunder shall lie in Pi… |
| 249 | party | Community_Bank_Corporation_Of_America | ERR | `gold_printed_verbatim` | N, NON-SOLICITATION, AND NON-DISCLOSURE AGREEMENT (“Agreement”) is entered into by and\namong First Community Bank Corporation of America, First Community Bank … |
| 249 | party | Clifton_E._Tufts | ERR | `gold_printed_verbatim` | mmunity Bank Corporation of America, First Community Bank of America (collectively, “Employer”) and Clifton E. Tufts\n(“Employee”).\nWHEREAS, Employee serves as… |
| 250 | jurisdiction | New_York | OK | `gold_printed_in_governing_law_clause` | , and construed in accordance with, the internal law, and not the law of conflicts, of the State of New York, without giving effect to any\nchoice of law or con… |
| 250 | party | Burlington_Coat_Factory_Holdings_Inc. | OK | `printed_variant_of_gold_found` | EEMENT\nTHIS AGREEMENT is made as of April 13, 2006 between Burlington Coat Factory Holdings, Inc., a Delaware corporation (the\n“Compa |
| 250 | party | Stephen_Milstein | OK | `gold_printed_verbatim` | EX-2.4 5 dex24.htm NON-COMPETITION AND CONFIDENTIALITY AGREEMENT - STEPHEN MILSTEIN\nExhibit 2.4\nBURLINGTON COAT FACTORY HOLDINGS, INC.\nNON-COMPETITION AND CO… |
| 251 | jurisdiction | Delaware | OK | `gold_printed_in_governing_law_clause` | Law. This agreement shall be governed by and construed in accordance with the laws of the State of Delaware without\nregard to its principles of conflicts of la… |
| 251 | party | Rib-X_Pharmaceuticals_Inc. | OK | `printed_variant_of_gold_found` | EVELOPMENTS AGREEMENT\nAs a condition of my employment with Rib-X Pharmaceuticals, Inc. its subsidiaries, affiliates, successors or assigns ( |
| 251 | party | Mark_Leuchtenberger | OK | `gold_not_found` | — |
| 252 | jurisdiction | California | OK | `gold_printed_in_governing_law_clause` | ill be governed by and construed and enforced in accordance with the internal laws of\nthe State of California, without giving effect to the conflict of laws pr… |
| 252 | party | 99¢_Only_Stores | OK | `gold_printed_verbatim` | s Confidentiality Agreement dated as of January 27, 2011 (the “Agreement”), is entered into between 99¢ Only Stores, a California\ncorporation (the Company”), a… |
| 252 | party | Leonard_Green_and_Partners_LP | OK | `printed_variant_of_gold_found` | Only Stores, a California\ncorporation (the Company”), and Leonard Green & Partners, L.P., a Limited Partnership (“Counterparty”). E |
| 253 | jurisdiction | Delaware | OK | `gold_printed_in_governing_law_clause` | ged to be liable to the Company unless and to the extent that the Court of Chancery of the State of Delaware, or the court in which such\nProceeding shall have … |
| 253 | party | Lydall_Inc. | OK | `gold_not_found` | — |
| 253 | party | David_Freeman | OK | `gold_printed_verbatim` | \nATTEST:\nLYDALL, INC.,\nBy /s/ Mary A. Tremblay\nBy /s/ W. Leslie Duffy, Esq.\n9\nINDEMNITEE\n/s/ David Freeman\nDavid Freeman\nxxxxxxxxx\nxxxxxxxxx\n10\nConf… |