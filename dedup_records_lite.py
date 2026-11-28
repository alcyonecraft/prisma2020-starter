#!/usr/bin/env python3
"""Starter RIS/BibTeX deduplicator (MIT Licensed, zero external dependencies)."""

from __future__ import annotations

import csv
import re
import sys
from pathlib import Path

BIB_ENTRY_RE = re.compile(r"@(\w+)\s*\{\s*([^,\s]+)\s*,(.*?)\n\s*\}", re.DOTALL)
BIB_FIELD_RE = re.compile(r"(\w+)\s*=\s*[\{\"](.*?)[\}\"](?:\s*,|\s*$)", re.DOTALL)


def _norm_title(s: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9\s]", " ", s.lower())).strip()


def _norm_doi(d: str) -> str:
    return re.sub(r"^https?://(?:dx\.)?doi\.org/", "", d.strip().lower()).rstrip(".,;)")


def parse_file(path: Path) -> list[dict[str, str]]:
    text = path.read_text(encoding="utf-8", errors="replace")
    rows: list[dict[str, str]] = []
    if path.suffix.lower() == ".ris":
        cur: dict[str, str] = {}
        for line in text.splitlines():
            m = re.match(r"^([A-Z0-9]{2})\s{2}-\s*(.*)$", line)
            if not m:
                continue
            tag, val = m.group(1), m.group(2).strip()
            if tag == "ER" and cur:
                rows.append({"source": path.name, "title": cur.get("title", ""), "year": cur.get("year", "")[:4], "doi": _norm_doi(cur.get("doi", ""))})
                cur = {}
            elif tag in ("TI", "T1"):
                cur["title"] = val
            elif tag in ("PY", "Y1"):
                cur["year"] = val
            elif tag == "DO":
                cur["doi"] = val
    else:
        for match in BIB_ENTRY_RE.finditer(text):
            fields = {k.lower(): re.sub(r"\s+", " ", v).strip() for k, v in BIB_FIELD_RE.findall(match.group(3))}
            rows.append({"source": path.name, "title": fields.get("title", ""), "year": fields.get("year", "")[:4], "doi": _norm_doi(fields.get("doi", ""))})
    return rows


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print("Usage: python3 dedup_records_lite.py <export1.ris> [export2.bib ...]", file=sys.stderr)
        return 2
    all_rows = [r for p in argv[1:] for r in parse_file(Path(p))]
    seen_dois, seen_titles, unique = set(), set(), []
    for r in all_rows:
        tk = (_norm_title(r["title"]), r["year"])
        if (r["doi"] and r["doi"] in seen_dois) or (tk[0] and tk in seen_titles):
            continue
        if r["doi"]:
            seen_dois.add(r["doi"])
        if tk[0]:
            seen_titles.add(tk)
        unique.append(r)
    out = Path("deduplicated_lite.csv")
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["source", "title", "year", "doi"])
        w.writeheader()
        w.writerows(unique)
    print(f"Imported {len(all_rows)} -> {len(unique)} unique ({len(all_rows) - len(unique)} duplicates removed) -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
