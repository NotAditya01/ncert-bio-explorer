"""Simple TF-IDF and cosine similarity search for NCERT Biology passages.

Uses only Python standard library modules. Ranks passages purely from text
and keeps source page references intact.
"""

from __future__ import annotations

import argparse
from collections import Counter
import json
import math
from pathlib import Path
import re


TOKEN_RE = re.compile(r"[a-z0-9]+")


def tokenize(text: str) -> list[str]:
    return TOKEN_RE.findall(text.lower())


def load_jsonl(path: Path) -> list[dict]:
    rows = []
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")


def compute_tf(counts: Counter[str], sublinear: bool) -> dict[str, float]:
    weights = {}
    for term, count in counts.items():
        if sublinear:
            weights[term] = 1.0 + math.log(count)
        else:
            weights[term] = float(count)
    return weights


def build_index(passages: list[dict], sublinear: bool = True) -> dict:
    doc_freq: Counter[str] = Counter()
    doc_counts: list[Counter[str]] = []

    for passage in passages:
        tokens = tokenize(passage["text"])
        counts = Counter(tokens)
        doc_counts.append(counts)
        for term in counts:
            doc_freq[term] += 1

    total_docs = len(passages)
    idf = {}
    for term, df in doc_freq.items():
        # Smooth IDF so terms that appear in every passage still get a small positive weight
        idf[term] = math.log((total_docs + 1) / (df + 1)) + 1.0

    vectors = []
    norms = []
    for counts in doc_counts:
        tf = compute_tf(counts, sublinear=sublinear)
        vec = {}
        norm_sq = 0.0
        for term, tf_val in tf.items():
            w = tf_val * idf[term]
            vec[term] = w
            norm_sq += w * w
        vectors.append(vec)
        norms.append(math.sqrt(norm_sq))

    return {
        "passages": passages,
        "idf": idf,
        "vectors": vectors,
        "norms": norms,
        "sublinear": sublinear,
    }


def search_question(index: dict, question_text: str, k: int) -> list[tuple[float, dict]]:
    tokens = tokenize(question_text)
    if not tokens:
        return []

    q_counts = Counter(tokens)
    q_tf = compute_tf(q_counts, sublinear=index["sublinear"])
    idf = index["idf"]

    q_vec = {}
    q_norm_sq = 0.0
    for term, tf_val in q_tf.items():
        if term not in idf:
            continue
        w = tf_val * idf[term]
        q_vec[term] = w
        q_norm_sq += w * w

    if q_norm_sq == 0.0:
        return []

    q_norm = math.sqrt(q_norm_sq)
    hits = []

    for i, doc_vec in enumerate(index["vectors"]):
        doc_norm = index["norms"][i]
        if doc_norm == 0.0:
            continue

        dot = 0.0
        for term, q_weight in q_vec.items():
            d_weight = doc_vec.get(term)
            if d_weight is not None:
                dot += q_weight * d_weight

        if dot > 0.0:
            score = dot / (q_norm * doc_norm)
            hits.append((score, index["passages"][i]))

    # Sort highest score first; break ties by passage_id for stable output
    hits.sort(key=lambda item: (-item[0], item[1]["passage_id"]))

    seen = set()
    results = []
    for score, passage in hits:
        pid = passage["passage_id"]
        if pid in seen:
            continue
        seen.add(pid)
        results.append((score, passage))
        if len(results) >= k:
            break

    return results


def short_preview(text: str, limit: int) -> str:
    clean = " ".join(text.split())
    if len(clean) <= limit:
        return clean
    return clean[: limit - 3] + "..."


def print_hits(question_id: str, question_text: str, hits: list[tuple[float, dict]], preview_chars: int) -> None:
    print(f"\n[{question_id}] {question_text}")
    if not hits:
        print("  (no matches)")
        return

    for rank, (score, passage) in enumerate(hits, start=1):
        pages = ", ".join(passage["source_page_ids"])
        print(
            f"  #{rank} score={score:.4f} | id={passage['passage_id']} "
            f"| doc={passage['document_id']} | pages={pages}"
        )
        if preview_chars > 0:
            print(f"     {short_preview(passage['text'], preview_chars)}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--passages", type=Path, required=True, help="Input passages JSONL")
    parser.add_argument("--questions", type=Path, help="Input questions JSONL")
    parser.add_argument("--query", help="Single question string to run")
    parser.add_argument("--question-id", default="q-001", help="ID used with --query")
    parser.add_argument("--k", type=int, default=3, help="Max results per question")
    parser.add_argument("--output", type=Path, help="Optional output JSONL path")
    parser.add_argument("--plain-tf", action="store_true", help="Use raw counts instead of 1 + log(tf)")
    parser.add_argument("--preview-chars", type=int, default=160, help="Preview length in terminal output")
    args = parser.parse_args()

    if not args.questions and not args.query:
        parser.error("Provide either --questions or --query")
    if args.k < 1:
        parser.error("--k must be at least 1")

    passages = load_jsonl(args.passages)
    if args.questions:
        questions = load_jsonl(args.questions)
    else:
        questions = [{"question_id": args.question_id, "question": args.query}]

    index = build_index(passages, sublinear=not args.plain_tf)
    output_rows = []

    for q in questions:
        qid = q["question_id"]
        qtext = q["question"]
        hits = search_question(index, qtext, args.k)
        print_hits(qid, qtext, hits, args.preview_chars)
        output_rows.append({
            "question_id": qid,
            "passage_ids": [passage["passage_id"] for _, passage in hits],
        })

    if args.output:
        write_jsonl(args.output, output_rows)
        print(f"\nSaved {len(output_rows)} ranked results to {args.output}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())