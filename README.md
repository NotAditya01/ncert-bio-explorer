# NCERT Biology Dataset Explorer

Python 3.12 script for Task 02 of RAG Under Pressure. It verifies the NCERT Biology PDFs against `data/manifest.json` and `data/pages.jsonl`, counts PDFs and physical pages per class, checks Page ID uniqueness, and reports missing files or page-count mismatches.

## Setup

```bash
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS / Linux:
# source .venv/bin/activate

pip install -r requirements.txt
```

## Inputs

Place or point the script to:
- `data/manifest.json` and `data/pages.jsonl` from the `RAGUnderPressure` repository
- The parent directory that contains `NCERT_RAG_DATA/`

## Run

```bash
python explore_dataset.py --manifest path/to/data/manifest.json --pages path/to/data/pages.jsonl --data-root path/to/parent_of_NCERT_RAG_DATA
```

If you run the script from a directory that already has `data/` and `NCERT_RAG_DATA/`, you can omit the flags:

```bash
python explore_dataset.py
```

## Task 03: Passage Cleaning (`clean_passages.py`)

`clean_passages.py` cleans the baseline jsonl from `scripts/extract_pages.py`. It drops reprint footers and top running headers, joins broken hyphen words and line wraps, and splits pages that have multiple numbered sections while keeping `document_id`, `physical_page_number` and `source_page_ids` same.

```bash
# run from RAGUnderPressure repo root:
python scripts/extract_pages.py --dataset-root ../NCERT_RAG_DATA --output generated/task03-baseline.jsonl
python scripts/validate_retrieval.py --passages generated/task03-baseline.jsonl

python ../ncert-bio-explorer/clean_passages.py --input generated/task03-baseline.jsonl --output generated/task03-improved.jsonl
python scripts/validate_retrieval.py --passages generated/task03-improved.jsonl
```
