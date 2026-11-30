# Dataset (split archive)

The dataset is a 267 MB zip split into <100 MB parts (GitHub's file limit).
`real_answer.jsonl` and `real_challenge.jsonl` are **not** included.

## How to reassemble (받는 사람)
```bash
cat data_share/frost_data.zip.part* > frost_data.zip
unzip frost_data.zip        # -> creates the data/ folder
rm frost_data.zip           # (optional)
```

Contents: per-site single-page recordings (`<site>.jsonl`, no blank background)
and their blank-background versions (`<site>_bg_blank.jsonl`), 16 files total.
