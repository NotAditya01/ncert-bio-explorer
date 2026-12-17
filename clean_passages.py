import argparse
import json
import re
from pathlib import Path

reprint_pat = re.compile(r"(?m)^Reprint\s+\d{4}-\d{2}\s*$")
hyphen_pat = re.compile(r"([A-Za-z])-\n([a-z])")
heading_pat = re.compile(r"^(?:\d+\.\d+(?:\.\d+)?\s+[A-Z].*|SUMMARY|EXERCISES)$")
header_pat = re.compile(
    r"^(?:\d{1,3}\n[A-Z][A-Z\s:,'\-().]+\n|[A-Z][A-Z\s:,'\-().]+\n\d{1,3}\n)"
)


def clean_top_bottom(txt):
    # drop reprint line at bottom and running header + page no at top
    txt = reprint_pat.sub("", txt).strip()
    txt = header_pat.sub("", txt, count=1).strip()
    return txt


def fix_lines(txt):
    txt = hyphen_pat.sub(r"\1\2", txt)
    # some headings have number on its own line like 2.4\nKINGDOM PLANTAE
    txt = re.sub(r"(?m)^(\d+\.\d+(?:\.\d+)?)\n([A-Z][^\n]+)$", r"\1 \2", txt)
    lines = [ln.strip() for ln in txt.splitlines()]

    paras = []
    buf = []

    for ln in lines:
        if not ln:
            if buf:
                paras.append(" ".join(buf))
                buf = []
            continue

        is_head = bool(heading_pat.match(ln)) or (ln.isupper() and 3 < len(ln) < 80)
        is_item = bool(re.match(r"^(?:[-•*]|\(?\d+[.)]|\([a-z]\))\s+", ln))

        if is_head or is_item:
            if buf:
                paras.append(" ".join(buf))
                buf = []
            paras.append(ln)
            continue

        if buf and re.search(r"[.?!:]$", buf[-1]) and re.match(r"^[A-Z0-9‘“\"(]", ln):
            paras.append(" ".join(buf))
            buf = []

        buf.append(ln)

    if buf:
        paras.append(" ".join(buf))

    return "\n\n".join(paras).strip()


def split_sections(txt):
    blocks = [b.strip() for b in txt.split("\n\n") if b.strip()]
    if not blocks:
        return []

    groups = []
    cur = []
    for b in blocks:
        if heading_pat.match(b) and cur:
            groups.append(cur)
            cur = [b]
        else:
            cur.append(b)
    if cur:
        groups.append(cur)

    # dont leave tiny heading-only chunks like chapter toc boxes
    out = []
    for g in groups:
        chunk = "\n\n".join(g).strip()
        if out and len(g) == 1 and heading_pat.match(chunk):
            out[-1] = out[-1] + "\n\n" + chunk
        elif out and len(out[-1]) < 80 and not heading_pat.match(out[-1].splitlines()[0]):
            out[-1] = out[-1] + "\n\n" + chunk
        else:
            out.append(chunk)

    return [c for c in out if c.strip()]


def handle_row(row):
    txt = clean_top_bottom(row["text"])
    txt = fix_lines(txt)
    parts = split_sections(txt)
    if not parts:
        return []

    pid = row["passage_id"]
    prefix = pid[:-4] if pid.endswith("-001") else pid

    res = []
    for i, part in enumerate(parts, start=1):
        res.append(
            {
                "passage_id": f"{prefix}-{i:03d}",
                "document_id": row["document_id"],
                "physical_page_number": row["physical_page_number"],
                "text": part,
                "source_page_ids": list(row["source_page_ids"]),
            }
        )
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True, type=Path)
    ap.add_argument("--output", required=True, type=Path)
    args = ap.parse_args()

    n_in = 0
    n_out = 0
    args.output.parent.mkdir(parents=True, exist_ok=True)

    with args.input.open("r", encoding="utf-8") as fin, args.output.open("w", encoding="utf-8") as fout:
        for line in fin:
            line = line.strip()
            if not line:
                continue
            n_in += 1
            row = json.loads(line)
            for item in handle_row(row):
                fout.write(json.dumps(item, ensure_ascii=False) + "\n")
                n_out += 1

    print(f"Baseline passages read: {n_in}")
    print(f"Improved passages written: {n_out}")


if __name__ == "__main__":
    main()
