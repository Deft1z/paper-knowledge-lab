"""Collect only explicit source links from local reading indexes and shortcuts.

Run: py scripts/collect-sources.py
The output covers every PDF under D:/桌面/ai4s/参考论文. Missing links stay null.
"""

from __future__ import annotations

import json
import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit


PROJECT = Path(__file__).resolve().parent.parent
ROOT = PROJECT.parent / "参考论文"
OUTPUT = PROJECT / "data" / "catalog-sources.json"


class PaperIndexParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.cards = []
        self.rows = []
        self.card = None
        self.row = None
        self.anchor = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "details":
            self.card = {"anchors": []}
        elif tag == "tr":
            self.row = {"anchors": []}
        elif tag == "a" and (self.card is not None or self.row is not None):
            self.anchor = {"href": attrs.get("href", ""), "text": ""}

    def handle_data(self, data):
        if self.anchor is not None:
            self.anchor["text"] += data

    def handle_endtag(self, tag):
        if tag == "a" and self.anchor is not None:
            self.anchor["text"] = self.anchor["text"].strip()
            if self.card is not None:
                self.card["anchors"].append(self.anchor)
            if self.row is not None:
                self.row["anchors"].append(self.anchor)
            self.anchor = None
        elif tag == "details" and self.card is not None:
            self.cards.append(self.card)
            self.card = None
        elif tag == "tr" and self.row is not None:
            if self.row["anchors"]:
                self.rows.append(self.row)
            self.row = None


def relative(path: Path) -> str | None:
    try:
        return path.resolve().relative_to(ROOT.resolve()).as_posix()
    except ValueError:
        return None


def local_pdf(html_path: Path, href: str) -> str | None:
    if not href or urlsplit(href).scheme or href.startswith("//"):
        return None
    raw = unquote(href.split("#", 1)[0].split("?", 1)[0])
    if not raw.lower().endswith(".pdf"):
        return None
    path = (html_path.parent / raw).resolve()
    return relative(path) if path.is_file() else None


def is_pdf_url(url: str) -> bool:
    parsed = urlsplit(url)
    path = parsed.path.lower()
    return path.endswith(".pdf") or "/pdf/" in path or path.startswith("/pdf")


def choose_links(anchors: list[dict]) -> tuple[str | None, str | None, str | None]:
    remote = [a for a in anchors if a["href"].startswith("https://")]
    pdfs = [a for a in remote if is_pdf_url(a["href"])]
    records = [
        a for a in remote
        if not is_pdf_url(a["href"])
        and (re.search(r"正式|题录|来源|出版|论文页|原文页|article|record|DOI", a["text"], re.I)
             or urlsplit(a["href"]).netloc.lower() == "doi.org")
    ]
    official = records[0]["href"] if records else None
    pdf = pdfs[0]["href"] if pdfs else None
    doi_url = next((a["href"] for a in remote if urlsplit(a["href"]).netloc.lower() == "doi.org"), None)
    doi = unquote(urlsplit(doi_url).path.lstrip("/")) if doi_url else None
    return official or pdf, pdf, doi


def main():
    rows = {
        relative(path): {
            "relativePath": relative(path),
            "officialUrl": None,
            "pdfUrl": None,
            "doi": None,
            "license": None,
            "licenseUrl": None,
            "evidence": [],
        }
        for path in ROOT.rglob("*.pdf")
    }

    for html_path in ROOT.rglob("*.html"):
        parser = PaperIndexParser()
        parser.feed(html_path.read_text(encoding="utf-8", errors="replace"))
        evidence_file = relative(html_path)
        for card in parser.cards + parser.rows:
            local_paths = {local_pdf(html_path, a["href"]) for a in card["anchors"]}
            local_paths.discard(None)
            if len(local_paths) != 1:
                continue
            official, pdf, doi = choose_links(card["anchors"])
            for rel in local_paths:
                row = rows.get(rel)
                if row is None or not (official or pdf or doi):
                    continue
                row["officialUrl"] = row["officialUrl"] or official
                row["pdfUrl"] = row["pdfUrl"] or pdf
                row["doi"] = row["doi"] or doi
                marker = {"file": evidence_file, "kind": "indexed_link"}
                if marker not in row["evidence"]:
                    row["evidence"].append(marker)

    # These three pairs were manually verified when the initial knowledge-base
    # pages were prepared. The filename mapping is explicit; no fuzzy matching.
    curated = {
        "NeuSym-RAG_ACL2025.pdf": ("https://aclanthology.org/2025.acl-long.311/", "https://aclanthology.org/2025.acl-long.311.pdf", "10.18653/v1/2025.acl-long.311"),
        "27_ChatExtract_NatureCommunications_2024.pdf": ("https://www.nature.com/articles/s41467-024-45914-8", "https://www.nature.com/articles/s41467-024-45914-8.pdf", "10.1038/s41467-024-45914-8"),
        "24_NJU_Song_2024_NER.pdf": ("https://ai.nju.edu.cn/rinc/publish/graduate.html", "https://ai.nju.edu.cn/rinc/publish/download/2024graduate/MG21330038ssh1.pdf", None),
    }
    for rel, (official, pdf, doi) in curated.items():
        if rel in rows:
            rows[rel]["officialUrl"] = official
            rows[rel]["pdfUrl"] = pdf
            rows[rel]["doi"] = doi
            if rel != "24_NJU_Song_2024_NER.pdf":
                rows[rel]["license"] = "CC BY 4.0"
                rows[rel]["licenseUrl"] = "https://creativecommons.org/licenses/by/4.0/"
            rows[rel]["evidence"].append({"file": "paper-knowledge-lab/dist/data/papers.json", "kind": "curated_entry"})

    shortcuts = []
    for shortcut in ROOT.rglob("*.url"):
        content = shortcut.read_text(encoding="utf-8-sig", errors="replace")
        match = re.search(r"^URL=(https?://\S+)", content, re.M)
        shortcuts.append({"relativePath": relative(shortcut), "url": match.group(1) if match else None})

    output = {
        "version": 1,
        "root": "参考论文",
        "papers": [rows[key] for key in sorted(rows)],
        "shortcuts": sorted(shortcuts, key=lambda x: x["relativePath"]),
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    matched = sum(bool(x["officialUrl"] or x["pdfUrl"]) for x in output["papers"])
    print(f"{len(output['papers'])} PDF; {matched} with source links; {len(shortcuts)} shortcuts; wrote {OUTPUT}")


if __name__ == "__main__":
    main()
