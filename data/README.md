# Data policy

Raw ICE HTML is intentionally excluded from Git. The pinned Hugging Face snapshot is about
100 MB in memory and can be reproduced from its source revision.

- `raw/`: optional local source files.
- `processed/`: optional local analytical exports.
- `gold/`: small, reviewable annotation templates only.

Run `make reproduce` to download the source through `datasets`, rebuild the extracted tables,
and regenerate the validation report. The pipeline records the dataset revision and fingerprints
in its run manifest.
