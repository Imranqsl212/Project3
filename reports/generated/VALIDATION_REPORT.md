# Validation report

**Decision:** PASS WITH WARNINGS — prespecified automated contract thresholds passed; listed exceptions still require review.

This report evaluates the release-level document extractor on the pinned Big Local News snapshot.
It distinguishes source completeness, value validity, extractor agreement, and publication
readiness. The companion structured configuration is treated as a **silver reference**, not
infallible ground truth.

## Reproducibility

- Dataset: `stanforddams/biglocal`
- Revision: `4e9cd487de2b4781bc40b39a92295b0ee6827034`
- Split: `train`
- Raw fingerprint: `bfefb7b1dd318d6f`
- Reference fingerprint: `282a32a7e77b698b`
- Reference SHA-256: `72dc5ce6109a95e7e7454d13dfcbed61d3e39ad4e3986dc875c145eebb6b12b5`
- Input rows: 965

## Executive result

- 964/965 rows were accepted as press releases.
- 1/965 rows were retained in quarantine; none
  were silently deleted.
- URL sets match one-to-one between the `html` and `default` configurations.
- The pipeline extracted 5,643 event candidates and
  526 explicit name-and-age candidates. These are **exploratory candidates**,
  not publication-ready facts. The supplied fixed purposive QA sample and row-level candidate
  tables require independent adjudication.

## Why “populated” is not the same as “valid”

The companion `default` configuration has a non-empty `date_last_updated` value in all
965 rows, but only 962 values parse as dates.
The other 3 values appear to be article prose mistakenly stored
in that field, consistent with substring-based extraction.
This pipeline reads `meta[property="article:modified_time"]` instead of searching body text for
the word “updated.”

| Source URL | Invalid populated value |
| --- | --- |
| https://www.ice.gov/news/releases/child-predator-arrests-human-trafficking-highlight-most-viewed-articles-2015 | ICE Enforcement and Removal Operations (ERO) enforces the nation’s immigration laws by identifying, arresting and removing aliens who present a danger to national security. In 2015… |
| https://www.ice.gov/news/releases/ice-releases-new-information-extensive-criminal-history-illegal-alien-ian-roberts-who | Roberts updated his address with USCIS. |
| https://www.ice.gov/news/releases/meet-one-medias-non-criminals-ice-washington-arrests-another-illegal-alien-fugitive | In February, the Security Alliance for Fugitive Enforcement Task Force in El Salvador provided updated information regarding Morales-Mejia’s possible presence in Northern Virginia.… |

## Automated gates

| Gate | Status | Observed | Requirement | Interpretation |
| --- | --- | --- | --- | --- |
| source_schema | PASS | 0 errors | 0 errors | Raw rows require non-empty url/html; reference rows require all documented fields. |
| url_uniqueness | PASS | raw=965/965, reference=965/965 | 100% unique in each config | Titles are not keys; the pipeline joins only on normalized source URL. |
| one_to_one_join | PASS | shared=965 | identical URL sets | The HTML and structured configurations must describe the same source documents. |
| row_accounting | PASS | input=965, accepted=964, quarantined=1 | input = accepted + quarantined | No row may disappear silently. |
| release_signature | PASS | 964/965 accepted | >= 99% accepted; all exceptions quarantined | A page must have the release DOM, dates, canonical identity, and article body. |
| primary_body_selector | PASS | 100.000% | >= 99.0% | Fallback growth is treated as template drift, not silently accepted. |
| title_reference_agreement | PASS | exact=965/965; paired agreement=100.000% | exact/reference-present >= 99.0% | Agreement is measured only where both the DOM extraction and silver reference have a value; the gate also penalizes missing extracted values. |
| topics_reference_agreement | PASS | exact=964/964; paired agreement=100.000% | exact/reference-present >= 99.0% | Agreement is measured only where both the DOM extraction and silver reference have a value; the gate also penalizes missing extracted values. |
| published_date_reference_agreement | PASS | exact=964/964; paired agreement=100.000% | exact/reference-present >= 99.0% | Agreement is measured only where both the DOM extraction and silver reference have a value; the gate also penalizes missing extracted values. |
| dateline_city_reference_agreement | PASS | exact=964/964; paired agreement=100.000% | exact/reference-present >= 99.0% | Agreement is measured only where both the DOM extraction and silver reference have a value; the gate also penalizes missing extracted values. |
| body_similarity | PASS | median=1.000, p05=1.000 | median >= 0.99 and p05 >= 0.95 | Token F1 tolerates documented block-level differences in the silver reference. |
| body_outlier_review | WARN | 10/964 below 0.90 token F1 | every outlier enters a human review queue | Low similarity can mean a DOM omission or useful content missing from the silver reference. |
| evidence_offsets | PASS | 0 invalid offsets | 0 invalid offsets | Every candidate must link back to an exact source-text span. |
| silver_reference_validity | WARN | 3 populated modified-date values are not dates | report completeness and validity separately | The companion structured data is a comparison reference, not ground truth. |
| candidate_layer_publication_readiness | WARN | 5643 event and 526 person candidates | independent row-level adjudication before journalistic use | Candidate rules preserve evidence, but automated invariants do not establish action, legal-stage, count, person-role, or relation accuracy. |

## Field-level silver-reference comparison

Coverage asks whether the DOM extractor produced a value when the reference had one. Agreement is
normalized exact match among pairs where both had values. Image and body disagreements are reviewed
as possible reference defects because the DOM may preserve material omitted by the reference.

| Field | Reference present | Extracted present | Paired | Coverage | Exact / paired | Extra DOM values |
| --- | --- | --- | --- | --- | --- | --- |
| title | 965 | 965 | 965 | 100.00% | 965/965 (100.00%) | 0 |
| subtitle | 176 | 176 | 176 | 100.00% | 176/176 (100.00%) | 0 |
| topics | 964 | 964 | 964 | 100.00% | 964/964 (100.00%) | 0 |
| published_date | 964 | 965 | 964 | 100.00% | 964/964 (100.00%) | 1 |
| modified_date | 962 | 965 | 962 | 100.00% | 962/962 (100.00%) | 3 |
| dateline_raw | 946 | 944 | 938 | 99.15% | 938/938 (100.00%) | 6 |
| dateline_city | 964 | 964 | 964 | 100.00% | 964/964 (100.00%) | 0 |
| dateline_region | 964 | 964 | 964 | 100.00% | 964/964 (100.00%) | 0 |
| body_text | 964 | 964 | 964 | 100.00% | 937/964 (97.20%) | 0 |
| image_urls | 525 | 548 | 525 | 100.00% | 515/525 (98.10%) | 23 |

### Body-text similarity

- Compared: 964
- Normalized exact matches: 937
  (97.20%)
- Below 0.90 token F1: 10
- Below 0.95 token F1: 12
- Mean token F1: 0.9971
- Median token F1: 1.0000
- 5th percentile token F1: 1.0000
- Minimum token F1: 0.3456

Exact text is intentionally not the only criterion: the raw DOM can contain headings, table rows,
captions, or cards that the silver reference omitted.

### Review queue

The pipeline wrote 78 non-exact comparisons to
`tables/validation_issues.csv`; these are audit leads, not automatically classified extractor
errors. That queue includes token/character lengths, first-difference context, and blank
adjudication columns. The ten lowest body-text scores are shown below.

| URL | Token F1 | Reference / DOM tokens | First difference |
| --- | --- | --- | --- |
| https://www.ice.gov/news/releases/ice-operations-between-feb-1-and-feb-6 | 0.3456 | 158 / 752 | insert at reference tokens 82:82, DOM tokens 82:676; reference context: 'the U.S. Marshals Service for a whole-of-government approach. Track quarterly ICE arrest, detention and removal statistics'; DOM context: 'the U.S. Marshals Service for a whole-of-government approach. U.S. Immigration and Customs Enforcement officers arrest an undocumented Guatemalan alien charged with trespassing and possessing a loaded handgun and [… 574 changed tokens omitted …] Track quarterly ICE arrest, detention and removal statistics' |
| https://www.ice.gov/news/releases/ice-operations-during-week-jan-27 | 0.6316 | 149 / 323 | insert at reference tokens 73:73, DOM tokens 73:247; reference context: 'the U.S. Marshals Service in a whole-of-government approach. Track quarterly ICE arrest, detention and removal statistics'; DOM context: 'the U.S. Marshals Service in a whole-of-government approach. Federal law enforcement officials locate and arrest an illegal alien during an enhanced enforcement operation Jan. 29 in Baltimore. An [… 154 changed tokens omitted …] Track quarterly ICE arrest, detention and removal statistics' |
| https://www.ice.gov/news/releases/ice-operations-feb-7-feb-13 | 0.6410 | 132 / 281 | insert at reference tokens 56:56, DOM tokens 56:205; reference context: 'Baltimore and several other cities across the nation. Track quarterly ICE arrest, detention and removal statistics'; DOM context: 'Baltimore and several other cities across the nation. Federal law enforcement officers hold an illegal alien after an enforcement operation in San Diego, California, Feb. 7. An ICE [… 129 changed tokens omitted …] Track quarterly ICE arrest, detention and removal statistics' |
| https://www.ice.gov/news/releases/ice-law-enforcement-partners-arrest-more-200-alien-offenders-during-enhanced | 0.7882 | 1883 / 1224 | delete at reference tokens 535:579, DOM tokens 535:535; reference context: 'with ICE New York arrested Gonzales April 6. Camilo Cesar Gonzales-Encalada, 23, an illegally present Spanish national and member of the Sureños gang whose criminal history includes convictions [… 24 changed tokens omitted …] Alexander Steven Jimbo-Perez, 25, an illegally present Ecuadoran'; DOM context: 'with ICE New York arrested Gonzales April 6. Alexander Steven Jimbo-Perez, 25, an illegally present Ecuadoran' |
| https://www.ice.gov/news/releases/connecticut-sanctuary-no-more-ice-federal-partners-remove-dangerous-illegal-aliens | 0.8222 | 1331 / 930 | delete at reference tokens 456:480, DOM tokens 456:456; reference context: 'includes a conviction for sex assault in 2008. Efren Mauricio Guallpa-Shurshanay, an illegal 43- year-old alien from Ecuador, in Danbury, Connecticut. Guallpa-Shurshanay’s criminal history includes a conviction for [… 4 changed tokens omitted …] Ruben Antonio Fuentes Ruben Antonio Fuentes, an illegal'; DOM context: 'includes a conviction for sex assault in 2008. Ruben Antonio Fuentes Ruben Antonio Fuentes, an illegal' |
| https://www.ice.gov/news/releases/ice-federal-partners-arrest-nearly-1500-illegal-aliens-massachusetts-during | 0.8450 | 2217 / 1621 | delete at reference tokens 992:1096, DOM tokens 992:992; reference context: 'officers arrested him in Lynn. An illegally present 55-year-old Salvadoran national with an active Interpol Red Notice for aggravated homicide, robbery, aggravated kidnap and theft in El Salvador. [… 84 changed tokens omitted …] 32-year-old Guatemalan national and registered sex offender who'; DOM context: 'officers arrested him in Lynn. An illegally present 32-year-old Guatemalan national and registered sex offender who' |
| https://www.ice.gov/news/releases/ice-los-angeles-announces-239-illegal-aliens-were-arrested-during-recent-operation | 0.8713 | 345 / 266 | delete at reference tokens 103:123, DOM tokens 103:103; reference context: 'deadly weapon, parole violations, drug violations and more. Lan Pham , 49, of Vietnam, convicted involuntary manslaughter, assault with a deadly weapon, parole violations, drug violations and more. Manuel Angel Rodriguez Martinez Manuel Angel Rodriguez Martinez,'; DOM context: 'deadly weapon, parole violations, drug violations and more. Manuel Angel Rodriguez Martinez Manuel Angel Rodriguez Martinez,' |
| https://www.ice.gov/news/releases/ice-leads-joint-operation-southern-indiana | 0.8756 | 612 / 478 | delete at reference tokens 201:237, DOM tokens 201:201; reference context: 'x2 and operating while intoxicated/endangerment. Previously removed 2011. Criminal History: 2007 disorderly intoxication and resisting law enforcement with violence; 2010 possession of cocaine and failure to appear for [… 16 changed tokens omitted …] Amin Reynosa-Diaz, 29, arrested in Evansville, Indiana. Reynosa-Diaz'; DOM context: 'x2 and operating while intoxicated/endangerment. Previously removed 2011. Amin Reynosa-Diaz, 29, arrested in Evansville, Indiana. Reynosa-Diaz' |
| https://www.ice.gov/news/releases/ice-europol-law-enforcement-partners-dismantle-major-illicit-drug-networks-global | 0.8938 | 2562 / 2075 | delete at reference tokens 1048:1175, DOM tokens 1048:1048; reference context: 'be oxycodone, but were in fact, fentanyl pills. Incognito Market sold more than $100 million of narcotics — including hundreds of kilograms of cocaine and methamphetamine as well [… 107 changed tokens omitted …] Central District of California \| Two Southern California'; DOM context: 'be oxycodone, but were in fact, fentanyl pills. Central District of California \| Two Southern California' |
| https://www.ice.gov/news/releases/ice-law-enforcement-partners-arrest-almost-200-alien-offenders-during-4-day | 0.8958 | 964 / 778 | delete at reference tokens 622:689, DOM tokens 622:622; reference context: 'tattoos on his arms, legs and chest. A 47-year-old illegally present Guatemalan alien whose criminal history includes drug possession, illegal reentry, aggravated assault, trespassing, disorderly conduct and sexual [… 47 changed tokens omitted …] 25-year-old illegally present Guatemalan alien whose criminal history'; DOM context: 'tattoos on his arms, legs and chest. A 25-year-old illegally present Guatemalan alien whose criminal history' |

## Quarantine

| URL | Drupal entity type | Quality flags |
| --- | --- | --- |
| https://www.ice.gov/news/releases/social | basic_page | canonical_url_mismatch; missing_body; missing_topics; title_fallback; unexpected_entity_bundle:basic_page |

## Reference-data audit

- Unique source URLs: 965/965
- Valid publication dates: 964/965
- Valid modified dates: 962/965
- Duplicate-title groups: 1
- Non-US region labels in the field documented as `state`:
  Peru
- Companion-config valid publication/modified pairs: 961
- Companion-config pairs with equal date metadata: 405
- Companion-config negative metadata lags: 0
- Companion-config median metadata lag: 2 days
- DOM-extracted valid publication/modified pairs: 964
- DOM-extracted pairs with equal date metadata: 407
- DOM-extracted negative metadata lags: 0
- DOM-extracted median metadata lag: 2.0 days

The duplicate headline confirms that title is not a safe primary key. The international dateline
confirms that a geography model needs region and country rather than a U.S.-only state validator.
Modified metadata cannot establish whether a substantive content edit occurred because page
version history is not available.

## Publication-readiness decision

The accepted document records passed the project's prespecified structural and silver-agreement thresholds. This is an automated contract result, not proof of ground-truth accuracy. 10 body outliers below 0.90 token F1 await human adjudication.

The **event/person candidate layer remains on hold for journalistic use**. The document-level QA
sheet can produce sample-descriptive micro precision/recall/F1; the row-level event and person
audit sheets are required to adjudicate provisional action, legal-stage, count, role, and relation
labels. No corpus confidence interval is reported from the purposive sample.

This is a corpus of ICE-authored public statements. It is not a census of enforcement actions, and
an ICE allegation is not an independently verified fact.
