# Data dictionary

## `documents`

One row per requested source page. Accepted releases and quarantined pages are both retained.

| Field | Type | Description |
|---|---|---|
| `document_id` | string | Stable 20-character SHA-256 prefix derived from canonical/request URL |
| `input_url` | string | URL supplied by the Hugging Face `html` config |
| `canonical_url` | nullable string | Page canonical URL |
| `title` | nullable string | Release headline |
| `subtitle` | nullable string | Secondary headline; absence is usually legitimate |
| `description` | nullable string | HTML meta description |
| `published_date` | nullable ISO date | Page publication date |
| `modified_date` | nullable ISO date | Page last-modified date, separate from publication |
| `date_raw` | nullable string | Human-readable date in `.nr-meta` |
| `dateline_raw` | nullable string | Text before the first dateline dash in the body |
| `dateline_city` | nullable string | Publishing dateline locality |
| `dateline_region` | nullable string | Displayed state/region/country label |
| `dateline_region_code` | nullable string | Template code such as `TX`, `DC`, or `PE` |
| `dateline_country` | nullable string | Explicit/inferred dateline country |
| `topics` | list[string] | Ordered controlled-taxonomy labels |
| `body_text` | nullable string | DOM-scoped article text with semantic line boundaries |
| `paragraphs` | list[string] | Ordered semantic text segments |
| `tables` | list[object] | Table index, headers, and rows |
| `image_urls` | list[string] | Absolute hero/body image URLs |
| `word_count` | integer | Token count of `body_text` |
| `paragraph_count` | integer | Count of semantic segments |
| `source_sha256` | string | SHA-256 of the raw HTML |
| `entity_bundle` | nullable string | Drupal entity type |
| `parse_status` | enum | `accepted` or `quarantined` |
| `quality_flags` | list[string] | Missingness, fallback, identity, and template warnings |
| `field_provenance` | map[string,string] | Extraction method per populated field |
| `field_confidence` | map[string,float] | Method confidence per populated field |

`dateline_*` fields describe publication geography and must not be interpreted as enforcement-event
geography without body-level validation.

## `event_candidates`

Exploratory rows; not verified facts.

| Field | Type | Description |
|---|---|---|
| `event_id` | string | Stable document-scoped candidate ID |
| `document_id` | string | Parent document |
| `action_type` | enum-like string | Arrest, charge, conviction, sentence, removal, detention, or transfer |
| `legal_stage` | string | `charged`, `convicted`, `sentenced`, or `agency_claim` |
| `count_min` | nullable integer | Exact/lower/range minimum |
| `count_max` | nullable integer | Exact/approximate/range maximum |
| `count_qualifier` | nullable string | `exact`, `more_than`, `at_least`, `about`, `approximately`, `nearly`, or `range` |
| `evidence_text` | string | Exact candidate sentence |
| `evidence_start` / `evidence_end` | integer | Character offsets into document `body_text` |
| `extraction_method` | string | Versioned rule identifier |
| `confidence` | float | Method confidence, not calibrated probability |

## `person_candidates`

Only explicit name-and-age patterns are emitted.

| Field | Type | Description |
|---|---|---|
| `mention_id` | string | Stable document-scoped mention ID |
| `document_id` | string | Parent document |
| `name_raw` | string | Name as stated |
| `age` | nullable integer | Explicit age; never inferred |
| `residence_raw` | nullable string | Explicit “of PLACE” phrase |
| `origin_country_raw` | nullable string | Explicit citizen/national/native-of phrase |
| `evidence_text` | string | Exact containing semantic block |
| `evidence_start` / `evidence_end` | integer | Character offsets into document body |
| `extraction_method` | string | Versioned rule identifier |
| `confidence` | float | Rule confidence, pending calibration |

Residence, citizenship, nationality, and country of origin are not interchangeable.

## Validation terminology

| Term | Meaning |
|---|---|
| Reference present | Silver field is not null/sentinel and, for dates, parses |
| Extracted present | Pipeline produced a non-null normalized value |
| Coverage | Both present / reference present |
| Agreement | Normalized exact matches / both present |
| False positive | DOM value exists where silver reference is missing; requires review, not automatic rejection |
| Quarantine | Row retained but excluded from accepted descriptive analysis |
