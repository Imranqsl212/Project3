# Project3: ICE HTML Extraction

[![CI](https://github.com/Imranqsl212/Project3/actions/workflows/ci.yml/badge.svg)](https://github.com/Imranqsl212/Project3/actions/workflows/ci.yml)
[![Python 3.10–3.12](https://img.shields.io/badge/python-3.10%E2%80%933.12-3776AB.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-8C1515.svg)](LICENSE)

This is my data extraction project for
[Big Local News' ICE press-release dataset](https://huggingface.co/datasets/stanforddams/biglocal).
The raw data is full ICE.gov HTML, so the main job is to extract the actual press-release content
instead of accidentally analyzing the page header, footer, navigation, or social links.

The project builds a document table, keeps source/provenance fields, compares my extracted values
with the structured Big Local News companion data, and writes reports that show what passed, what
needs review, and what should not be overclaimed.

One important quality check: `date_last_updated` is filled in all 965 structured rows, but only 962
of those values are real dates. Three values are article text. So I report completeness and validity
separately instead of just saying the field is "100% complete."

## Assignment answer: design and validate a data extraction pipeline

The assignment asked me to design a data extraction pipeline and validate it for use. My design is
not just "load HTML and call `get_text()`." I treated the Hugging Face dataset as two linked data
sources:

- `html`: raw ICE.gov pages;
- `default`: structured Big Local News rows used as a comparison reference.

The pipeline has five stages:

| Stage | What it does | Why it matters |
|---|---|---|
| 1. Source loading | Loads both Hugging Face configs at a pinned revision and joins rows by normalized URL | Makes the run reproducible and avoids assuming row order |
| 2. HTML parsing | Uses BeautifulSoup to parse the page DOM, not whole-page text | Keeps navigation, footer, and social links out of the dataset |
| 3. Field extraction | Extracts title, dates, topics, dateline, body text, tables, images, canonical URL, and source hashes | Produces a document dataset with provenance for every row |
| 4. Quarantine | Separates pages that look like release URLs but are not valid press releases | Prevents bad rows from silently entering the analysis |
| 5. Validation and reporting | Compares extracted fields with the structured companion data and writes CSV/JSON/Markdown outputs | Shows what is ready to use, what needs review, and what cannot be claimed yet |

The validation checks are split into different kinds of quality questions:

| Validation question | Example check | Result on this snapshot |
|---|---|---:|
| Completeness | Did the pipeline produce the required fields? | `.nr-body` found for 964/964 accepted releases |
| Validity | Are present values actually usable? | `date_last_updated` is 965/965 present but only 962/965 valid dates |
| Join integrity | Do the raw HTML and structured configs match by URL? | 965/965 URL join |
| Silver agreement | Do extracted fields match the Big Local News structured record? | title 965/965, topics 964/964, publication date 964/964 plus 1 DOM-only |
| Body similarity | Does extracted body text match the reference text closely? | median token F1 = 1.000; 10/964 below 0.90 sent to review |
| Evidence offsets | Do event/person candidates point back to exact body-text spans? | 0 invalid offsets |
| Candidate readiness | Are event/person rows independently verified? | not yet; candidate-only until human review |

My final decision is: the **document-level extraction is usable with warnings**, but the
event/person candidate layer should be treated as an audit queue, not as verified facts. This is why
the project includes `reports/generated/VALIDATION_REPORT.md`, `reports/generated/audit_sample.csv`,
`reports/generated/event_candidate_audit.csv`, and `reports/generated/person_candidate_audit.csv`.

This validation design also answers the issue from my previous feedback: I do not report a field as
"good" just because it is filled in. I separate numerator/denominator, present vs. valid values,
exact matches vs. fuzzy body matches, and document-level extraction vs. unverified candidate
extraction.

## Results

Source revision:
[`4e9cd487de2b4781bc40b39a92295b0ee6827034`](https://huggingface.co/datasets/stanforddams/biglocal/tree/4e9cd487de2b4781bc40b39a92295b0ee6827034)

| Result | Observed |
|---|---:|
| Raw HTML rows | 965 |
| Accepted press releases | 964 |
| Quarantined non-release pages | 1 |
| URL join between configs | 965/965 |
| Primary `.nr-body` selector coverage on accepted releases | 964/964 |
| Title exact agreement among paired values | 965/965 |
| Topic exact agreement among paired values | 964/964 |
| Publication-date exact agreement among paired values | 964/964, plus 1 DOM-only value |
| Normalized exact body matches | 937/964 |
| Median body token F1 | 1.000 |
| Body pairs below 0.90 F1, routed to review | 10/964 |
| Valid source `date_last_updated` values | 962/965 |
| Multi-topic releases | 103/964 |
| Event candidates with exact evidence spans | 5,643 |
| Explicit name-and-age candidates with exact evidence spans | 526 |
| Invalid evidence offsets | 0 |

The one quarantined row is `https://www.ice.gov/news/releases/social`. It looks like a release URL,
but the canonical URL is `/newsroom/social`, the Drupal type is `basic_page`, and it does not have a
release body or topic taxonomy.

The accepted document records pass the checks I set for structure and agreement with the companion
dataset. There are still warnings, including 10 body-text outliers that should be reviewed by hand.
This is not a claim that every extracted fact is correct. Event and person rows are marked
**candidate-only** until someone reviews them.

Read the generated [validation report](reports/generated/VALIDATION_REPORT.md) and
[descriptive findings](reports/generated/FINDINGS.md).

![Monthly ICE press releases represented in the dataset](reports/generated/figures/monthly_release_volume.png)

*Gold bars mark incomplete edge months. This chart measures documents in the corpus, not
enforcement activity.*

## Why I did more than the starter snippet

The assignment's `soup.get_text(" ", strip=True)` is useful for orientation, but each raw record is
a complete ICE.gov page. If I used whole-page text, the output would include the government banner,
navigation, footer, media contacts, and social links. I extract from `.nr-body` first and only use
fallbacks when that expected section is missing.

I also added checks for source issues that would change the analysis:

- missing values are the literal string `"not found"`, not nulls;
- topic labels are multi-label, but labels such as
  `Firearms, Ammunition and Explosives` contain commas themselves;
- multiple image URLs are stored in one semicolon-delimited source field;
- publication date and last-modified date are different concepts;
- a press-release dateline is not necessarily an enforcement-event location;
- two different releases share the same headline, so title is not a key;
- one `state` value is `Peru`, so the geography model cannot be U.S.-only;
- the structured config is useful as a silver reference but contains known extraction errors.

## How it works

```mermaid
flowchart LR
    A["HF html config<br/>raw ICE.gov pages"] --> B["Source contract<br/>schema + URL checks"]
    R["HF default config<br/>silver reference"] --> V
    B --> C["DOM-scoped extraction<br/>text + metadata + tables"]
    C --> D{"Release signature"}
    D -->|valid| E["Document table<br/>provenance + confidence"]
    D -->|invalid| Q["Quarantine<br/>nothing silently dropped"]
    E --> V["Validation<br/>coverage + validity + agreement"]
    E --> X["Event/person candidates<br/>exact evidence offsets"]
    X --> H["Purposive QA + row audit<br/>independent adjudication"]
    V --> O["Reports, CSV, JSONL,<br/>Parquet, and figures"]
    H --> O
```

### Extraction order

| Field | Primary source | Safe fallback |
|---|---|---|
| Document type | `dataLayer.entityBundle` | none; unknown type is reviewed |
| Canonical URL | `link[rel=canonical]` | requested URL retained separately |
| Title | `.nr-title h1` | `og:title`, then `h1`, then `<title>` |
| Published / modified | `article:published_time` / `article:modified_time` | `.nr-meta` for publication only |
| Topics | `dataLayer.entityTaxonomy.news_release_topics` | unsplit `.nr-meta` text with warning |
| Dateline | `.nr-meta` plus first body block | nullable |
| Body | `.nr-body` semantic blocks | article-body selector with warning |
| Images | hero anchors and body images | nullable |
| Tables | `.nr-body table` | preserved as nested rows |

The code does not run page JavaScript. It only parses the JSON-like metadata already embedded in
the page.

## Quick start

Python 3.12 is recommended.

```bash
git clone https://github.com/Imranqsl212/Project3.git
cd Project3
make setup
make check
make reproduce
```

`make reproduce` downloads the two public Hugging Face configs at the pinned revision, processes all
965 rows, and rebuilds the reports. Raw HTML and large local outputs are ignored by Git.

For a faster smoke run:

```bash
make sample
```

Direct CLI usage:

```bash
.venv/bin/ice-news-pipeline run \
  --revision 4e9cd487de2b4781bc40b39a92295b0ee6827034 \
  --workers 4 \
  --output-dir outputs/full \
  --report-dir reports/generated
```

Offline JSONL input is also supported:

```bash
.venv/bin/ice-news-pipeline run \
  --raw-jsonl path/to/raw.jsonl \
  --reference-jsonl path/to/reference.jsonl
```

## Outputs

| Artifact | Purpose |
|---|---|
| `outputs/full/documents.{jsonl,csv,parquet}` | Rich and flattened document tables |
| `outputs/full/event_candidates.jsonl` | Exploratory action candidates with evidence |
| `outputs/full/person_candidates.jsonl` | Explicit name-and-age candidates with evidence |
| `outputs/full/validation.json` | Machine-readable gates, metrics, and review issues |
| `outputs/full/run_manifest.json` | Revision, fingerprints, runtime, and package versions |
| `reports/generated/VALIDATION_REPORT.md` | Human-readable release decision |
| `reports/generated/FINDINGS.md` | Descriptive patterns with denominator and scope caveats |
| `reports/generated/audit_sample.csv` | Fixed purposive document-level QA queue |
| `reports/generated/event_candidate_audit.csv` | Row-level action/stage/count adjudication sheet |
| `reports/generated/person_candidate_audit.csv` | Row-level person/role/relation adjudication sheet |
| `reports/generated/tables/validation_issues.csv` | Silver mismatches with diff diagnostics and review columns |
| `reports/generated/figures/` | Reproducible publication, topic, and dateline charts |

## Validation design

I separated validation into four questions:

1. **Completeness:** was a value produced?
2. **Validity:** does the value satisfy its type and domain contract?
3. **Silver agreement:** does it agree with Big Local News' structured companion record?
4. **Accuracy:** does an independently labeled sample confirm novel event/person extraction?

Only the first three can be automated from this dataset alone. That is why the document layer can
pass the automated checks while the event/person candidate layer still needs review. See
[methodology](docs/METHODOLOGY.md), [data dictionary](docs/DATA_DICTIONARY.md), and
[annotation guide](docs/ANNOTATION_GUIDE.md).

The offline test suite covers compound topic labels, international datelines, template fallback,
non-release quarantine, legal-stage separation, count qualifiers, table preservation, exact
evidence offsets, and `"not found"` normalization.

After an independent reviewer completes the audit CSV:

```bash
.venv/bin/ice-news-pipeline evaluate-audit \
  reports/generated/audit_sample.csv \
  --output-json reports/generated/gold_evaluation.json
```

The command refuses blank labels and reports sample-level micro precision, recall, and F1 for event
and person candidates. It does **not** report a corpus confidence interval because the QA queue is a
challenge sample, not a probability sample.

```bash
make check
# Ruff: pass
# mypy --strict: pass
# pytest: 26 passed
# branch-aware coverage gate: >= 75%
```

## Responsible interpretation

This corpus contains ICE-authored public statements, not a random or complete sample of ICE
activity. A rise in press-release volume is not evidence of a rise in enforcement. A dateline may
identify the publishing office rather than the event. Charges and allegations are not convictions.
Country of origin, citizenship, and residence must remain separate and must never be inferred from
a name.

The descriptive report says "the dataset contains" instead of making population, causal, or
independent factual claims about people discussed by ICE.

## Source and license

- Dataset: [stanforddams/biglocal](https://huggingface.co/datasets/stanforddams/biglocal)
- Data creator: [Big Local News at Stanford University](https://biglocalnews.org/)
- Original pages: [ICE Newsroom](https://www.ice.gov/newsroom)
- Dataset and this code are MIT-licensed; source-page use remains subject to applicable terms.
