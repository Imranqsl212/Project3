# Methodology

## Research objective

This project tests whether raw ICE press-release HTML can be turned into a clean document dataset
without losing track of where each value came from. For each output row, I keep the source URL,
extraction method, confidence, warnings, evidence spans, and validation results.

The validated layer is one row per published document. Event and person rows are a separate
candidate layer because one document can mention several actions and people.

## Source and reproducibility

The pipeline pins Hugging Face revision:

```text
stanforddams/biglocal
4e9cd487de2b4781bc40b39a92295b0ee6827034
```

It loads both `train` splits:

- `html`: 965 rows of `{url, html}`;
- `default`: 965 structured comparison rows.

The configurations currently have the same unique URL sets, but the code does not assume the row
order is the same. It normalizes URLs, joins on URL, fails on duplicate keys or an incomplete join,
records Arrow fingerprints, and hashes the reference rows and raw HTML pages.

The card's prose mentions `html.jsonl` and `index.csv`, but the authoritative config points to
`train.jsonl` and `index.jsonl`. The code relies on the config and pinned revision rather than those
prose filenames.

## Missingness

The source represents missing values as `"not found"`. The normalizer maps a documented set of
sentinels to `None` while preserving raw source rows in the Hugging Face cache. Reporting separates:

- missing;
- present and valid;
- present but invalid;
- extracted by primary selector;
- extracted by fallback;
- quarantined.

This is why `date_last_updated` is reported as 965/965 populated but only 962/965 valid.

## Release-level extraction

### Source type and identity

`dataLayer.entityBundle == "news_release"` is the strongest release signal I found. Canonical URL,
requested URL, and source SHA-256 are stored separately. A canonical conflict is quarantined instead
of silently merging records.

### Metadata

Fields use stable, scoped DOM sources:

- `.nr-title h1`;
- `.nr-subtitle`;
- `meta[property="article:published_time"]`;
- `meta[property="article:modified_time"]`;
- `.nr-meta .locality` and adjacent region/country spans;
- `link[rel="canonical"]`.

Fallbacks are ordered, assigned lower confidence, and counted. If fallback use rises later, that
could mean ICE changed its page template.

### Topics

The visible topic string cannot be split on commas because some real topic labels contain commas
themselves, and many documents have multiple labels. The parser decodes the JSON object inside
`dataLayer.push(...)` and retains the ordered values of:

```text
entityTaxonomy.news_release_topics
```

It never calls `eval()` and never executes page JavaScript.

### Body and tables

Only `.nr-body` is parsed. Text is grouped from paragraphs, list items, headings, captions, block
quotes, and table rows. Navigation and footer content stay outside the output.

Tables are also stored as nested headers and rows so lists and numeric tables do not disappear when
the document is flattened.

### Geography

The data model stores `dateline_city`, `dateline_region`, `dateline_region_code`, and
`dateline_country`. It does not treat the dateline as the event location. International datelines
such as Lima, Peru stay valid instead of failing a U.S.-only rule.

## Candidate extraction

The experimental layer looks for sentences with explicit action language:

- arrest/apprehension;
- removal/deportation;
- detention;
- charge/indictment;
- conviction/guilty plea;
- sentencing;
- transfer.

Legal stages remain distinct. Counts retain uncertainty:

| Phrase | Representation |
|---|---|
| `12` | `min=12`, `max=12`, `exact` |
| `more than 12` | `min=12`, `max=null`, `more_than` |
| `at least 12` | `min=12`, `max=null`, `at_least` |
| `about 12` | `min=null`, `max=12`, `about` |
| `between 10 and 12` | `min=10`, `max=12`, `range` |

Person candidates require an explicit capitalized name followed by an explicit age. Country of
origin and residence are captured only when the text states them. Sex/gender is not inferred from
names or pronouns.

Every candidate stores `evidence_text`, `evidence_start`, and `evidence_end`. A hard gate verifies
that slicing the normalized body at those offsets reproduces the evidence byte-for-byte.
Numeric counts are linked to a concrete action mention within the same local clause. When that
relation is ambiguous, the count stays null and confidence is lowered. Action and legal-stage values
remain provisional until reviewed.

## Validation

### Contract gates

Hard failures:

- missing required source fields;
- empty URL or HTML;
- duplicate config URL;
- unequal URL sets;
- broken row accounting;
- primary-selector coverage below threshold;
- core exact-match/reference-present rate below threshold;
- invalid evidence offsets.

Quarantine:

- missing release body/title/date;
- non-release Drupal entity;
- canonical URL conflict;
- unexpected source domain/path;
- suspiciously short body.

Warnings:

- source defects;
- low-similarity outliers routed to review;
- novel candidate data without independent gold labels.

### Silver comparison

Exact normalized comparison is used for title, topics, publication date, city, region, and other
scalar fields. Body text additionally uses bag-of-token F1:

```text
precision = overlapping token count / extracted token count
recall    = overlapping token count / reference token count
F1        = 2 × precision × recall / (precision + recall)
```

The body gate requires median token F1 >= 0.99 and fifth-percentile F1 >= 0.95. Every non-exact pair
is exported to a review queue, and any value below 0.90 produces a warning. Exact agreement is not
always the only correct answer because the raw DOM sometimes contains headings, cards, tables, or
images that the structured reference omitted.

### Gold validation still required

The fixed-seed **purposive QA sample** intentionally includes:

- quarantine;
- oldest and newest documents;
- shortest and longest bodies;
- tables;
- multi-topic records;
- fallback paths;
- seeded random documents.

This challenge set is useful for finding failures, but it is not a probability sample. Inclusion
probabilities are unequal or unknown, and candidates are clustered within documents. Precision,
recall, and F1 are therefore sample-level metrics, not corpus estimates.

An independent reviewer should label `reports/generated/audit_sample.csv` for document-level
counts, `event_candidate_audit.csv` for action/legal-stage/count accuracy, and
`person_candidate_audit.csv` for entity/role/relation accuracy. Candidate data should not be used as
facts until those rows are reviewed. Corpus inference would need a separate probability sample and a
cluster-aware estimator.

## Analysis rules

- Every percentage includes a numerator and denominator.
- Multi-label topic shares may exceed 100% in total.
- Incomplete edge months are named.
- Publication volume is not called enforcement volume.
- Dateline region is not called event location.
- Descriptions refer to ICE statements, allegations, or charges at the appropriate legal stage.
- Quarantine sensitivity is reported.

## Future releases and drift

The parser function accepts `{url, html}` independently of Hugging Face. For future updates, a
scheduled run should upsert by canonical URL and source SHA-256, keep old page versions, record the
parser version, and quarantine unfamiliar templates. Field provenance makes fallback usage easy to
track.
