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
