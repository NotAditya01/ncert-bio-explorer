"""Explore and verify the NCERT Biology dataset for RAG Under Pressure (Task 02)."""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import pymupdf


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Verify NCERT Biology PDFs, manifest counts, and Page IDs."
    )
    parser.add_argument(
        "--manifest",
        type=Path,
        default=Path("data/manifest.json"),
        help="Path to data/manifest.json (default: data/manifest.json)",
    )
    parser.add_argument(
        "--pages",
        type=Path,
        default=Path("data/pages.jsonl"),
        help="Path to data/pages.jsonl (default: data/pages.jsonl)",
    )
    parser.add_argument(
        "--data-root",
        type=Path,
        default=Path("."),
        help="Directory containing NCERT_RAG_DATA/ (default: current directory)",
    )
    return parser.parse_args()


def load_manifest(manifest_path: Path) -> tuple[str, list[dict]]:
    with manifest_path.open("r", encoding="utf-8") as f:
        data = json.load(f)
    return data.get("corpus_version", "unknown"), data.get("documents", [])


def check_pdfs(
    documents: list[dict], data_root: Path
) -> tuple[dict[int, dict[str, int]], list[str], list[str]]:
    class_stats: dict[int, dict[str, int]] = defaultdict(
        lambda: {"pdfs": 0, "pages": 0}
    )
    missing_pdfs: list[str] = []
    count_mismatches: list[str] = []

    for doc in documents:
        cls = int(doc["class"])
        doc_id = doc["document_id"]
        expected_pages = int(doc["physical_page_count"])
        pdf_path = data_root / doc["relative_path"]

        if not pdf_path.is_file():
            missing_pdfs.append(f"{doc_id}: missing file at {pdf_path}")
            continue

        with pymupdf.open(pdf_path) as pdf:
            actual_pages = len(pdf)

        class_stats[cls]["pdfs"] += 1
        class_stats[cls]["pages"] += actual_pages

        if actual_pages != expected_pages:
            count_mismatches.append(
                f"{doc_id}: expected {expected_pages} pages, found {actual_pages}"
            )

    return class_stats, missing_pdfs, count_mismatches


def check_pages(
    pages_path: Path, documents: list[dict]
) -> tuple[int, int, list[str], list[str], list[str]]:
    page_id_counts: Counter[str] = Counter()
    doc_positions: dict[str, list[int]] = defaultdict(list)
    total_rows = 0

    with pages_path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            row = json.loads(line)
            total_rows += 1
            page_id_counts[row["page_id"]] += 1
            doc_positions[row["document_id"]].append(int(row["physical_page_number"]))

    duplicate_ids = [
        f"{pid} (x{cnt})" for pid, cnt in page_id_counts.items() if cnt > 1
    ]

    missing_positions: list[str] = []
    duplicate_positions: list[str] = []

    manifest_ids = {doc["document_id"] for doc in documents}
    for doc in documents:
        doc_id = doc["document_id"]
        expected_count = int(doc["physical_page_count"])
        positions = doc_positions.get(doc_id, [])
        pos_counts = Counter(positions)

        for pos, cnt in sorted(pos_counts.items()):
            if cnt > 1:
                duplicate_positions.append(f"{doc_id} page {pos} (x{cnt})")

        expected_set = set(range(1, expected_count + 1))
        actual_set = set(pos_counts.keys())
        for missing in sorted(expected_set - actual_set):
            missing_positions.append(f"{doc_id} page {missing}")
        for extra in sorted(actual_set - expected_set):
            missing_positions.append(f"{doc_id} unexpected page {extra}")

    for extra_doc in sorted(set(doc_positions.keys()) - manifest_ids):
        missing_positions.append(f"{extra_doc}: present in pages.jsonl but not manifest")

    return (
        total_rows,
        len(page_id_counts),
        duplicate_ids,
        missing_positions,
        duplicate_positions,
    )


def main() -> int:
    args = parse_args()
    corpus_version, documents = load_manifest(args.manifest)
    class_stats, missing_pdfs, count_mismatches = check_pdfs(documents, args.data_root)
    (
        total_rows,
        unique_ids,
        duplicate_ids,
        missing_positions,
        duplicate_positions,
    ) = check_pages(args.pages, documents)

    total_pdfs = sum(s["pdfs"] for s in class_stats.values())
    total_pages = sum(s["pages"] for s in class_stats.values())

    print(f"Dataset version: {corpus_version}")
    print(f"Manifest chapters: {len(documents)}")
    print()
    print(f"{'Collection':<12} {'PDFs opened':>12} {'Pages counted':>14}")
    print("-" * 40)
    for cls in sorted({int(d["class"]) for d in documents}):
        stats = class_stats[cls]
        print(f"{'Class ' + str(cls):<12} {stats['pdfs']:>12} {stats['pages']:>14}")
    print("-" * 40)
    print(f"{'Total':<12} {total_pdfs:>12} {total_pages:>14}")
    print()
    print(f"Page list rows: {total_rows}")
    print(f"Unique Page IDs: {unique_ids}")
    print(f"Missing PDFs ({len(missing_pdfs)}):")
    for item in missing_pdfs[:10]:
        print(f"  - {item}")
    if len(missing_pdfs) > 10:
        print(f"  ... and {len(missing_pdfs) - 10} more")

    print(f"Page count mismatches ({len(count_mismatches)}):")
    for item in count_mismatches:
        print(f"  - {item}")

    print(f"Duplicate Page IDs ({len(duplicate_ids)}):")
    for item in duplicate_ids:
        print(f"  - {item}")

    print(f"Missing/unexpected page positions ({len(missing_positions)}):")
    for item in missing_positions:
        print(f"  - {item}")

    print(f"Duplicate page positions ({len(duplicate_positions)}):")
    for item in duplicate_positions:
        print(f"  - {item}")

    has_errors = any(
        [
            missing_pdfs,
            count_mismatches,
            duplicate_ids,
            missing_positions,
            duplicate_positions,
        ]
    )
    return 1 if has_errors else 0


if __name__ == "__main__":
    sys.exit(main())
