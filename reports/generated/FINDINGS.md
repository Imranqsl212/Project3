# Descriptive findings

## Scope first

These findings describe **which ICE press releases appear in this dataset and how ICE presents
them**. They do not measure all ICE activity, establish prevalence, or verify agency claims.
Publication dates are not enforcement-event dates; press-release datelines are not necessarily
event locations.

## Corpus coverage

- Accepted press releases: 964
- Valid publication dates: 964
- 2025–2026 releases: 956/964 (99.17%)
- Earlier releases: 8/964
- Quarantined non-release pages: 1

The source is heavily concentrated in 2025–2026 and contains a multi-year gap. The observed
continuous 2025–2026 run spans 2025-01-21 through 2026-05-21; January 2025 and May 2026 are
partial edges of that run. The dataset card does not establish a complete collection window, so
annual or edge-month comparisons require care.

![Monthly publication volume](figures/monthly_release_volume.png)

### Largest months represented in the corpus

| Publication month | Documents |
| --- | --- |
| 2025-02 | 157 |
| 2025-03 | 137 |
| 2025-05 | 117 |
| 2025-04 | 94 |
| 2025-07 | 68 |

The correct interpretation is “the dataset contains the most releases in this month,” not “ICE
conducted the most enforcement in this month.”

## Topics are multi-label

Topics were decoded from Drupal's controlled taxonomy, not split naively on commas. This matters
because labels such as `Firearms, Ammunition and Explosives` contain commas internally.

- Documents with known topics: 964
- Multi-topic documents: 103/964 (10.68%)
- Document-topic assignments: 1,083

Percentages use 964 documents as the denominator. Because a document can have multiple
labels, topic shares do not sum to 100%.

| Topic | Documents | Share of documents with topics |
| --- | --- | --- |
| Enforcement and Removal | 485 | 50.31% |
| Child Exploitation | 105 | 10.89% |
| Human Smuggling/Trafficking | 64 | 6.64% |
| Narcotics | 61 | 6.33% |
| Detainee Death Notifications | 50 | 5.19% |
| Worksite Enforcement | 44 | 4.56% |
| Financial Crimes | 43 | 4.46% |
| Transnational Gangs | 40 | 4.15% |
| Document and Benefit Fraud | 25 | 2.59% |
| National Security | 24 | 2.49% |
| Firearms, Ammunition and Explosives | 21 | 2.18% |
| Law Enforcement | 20 | 2.07% |

![Top topic labels](figures/top_topics.png)

## Datelines are communication geography

The metadata region field is populated for 964/964 accepted releases.
The table denominator is those 964 releases; the share is not an estimate of event
geography.

| Metadata dateline region | Documents | Share of populated regions (n=964) |
| --- | --- | --- |
| TX | 164 | 17.01% |
| DC | 100 | 10.37% |
| MA | 87 | 9.02% |
| FL | 82 | 8.51% |
| CA | 76 | 7.88% |
| NY | 70 | 7.26% |
| AZ | 44 | 4.56% |
| NJ | 44 | 4.56% |
| PA | 39 | 4.05% |
| VA | 26 | 2.70% |
| MD | 26 | 2.70% |
| PR | 16 | 1.66% |

![Top dateline regions](figures/top_dateline_regions.png)

These are publication datelines. A Washington dateline can describe an event in Texas; using this
field as an enforcement-location measure would create a category error. The raw corpus also includes
an international dateline, so the extracted model stores city, region code/label, and country
separately. A body-level raw dateline string was detected in 944/964
accepted releases; metadata supplied the region where that body-level string was absent.

## Published/modified metadata lag

Among 964 accepted documents with both dates, the extracted median modification lag
is 2 days; 407 had equal published and
modified metadata dates, and 0 have a negative lag. Long lags are
retained for audit rather than silently clipped. These fields do not reveal whether a substantive
content edit occurred because page version history is unavailable.

## Sensitivity to quarantine

All quarantined rows are excluded from the accepted-release summaries above and remain listed in
the quarantine table. The release-signature decision affects
1/965
(0.10%) input rows. Missing release fields
are not imputed for those rows, so they cannot be assigned to a topic, metadata-region, or release
month without inventing data. This bounded row-accounting result is not evidence of robustness to
other extraction or classification errors.

## What still needs human validation

Rule-based event and person candidates preserve exact evidence spans. Their rules assign separate
**provisional** action and legal-stage labels such as `charged`, `convicted`, and `sentenced`, but
the accuracy of those labels and person-to-event roles has not been measured. Before reporting
about people or action counts:

1. independently label the fixed purposive QA sample;
2. use the row-level audit sheets to adjudicate action, legal stage, count, person role, and relation;
3. report sample-descriptive precision, recall, and F1 with explicit numerators/denominators;
4. design a probability sample with document clustering before claiming corpus uncertainty;
5. compare dateline geography with body-derived event geography;
6. retain qualifiers such as “about,” “at least,” and “more than.”
