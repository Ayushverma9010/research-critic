"""PDF discovery via Unpaywall and download helpers."""

import hashlib
from pathlib import Path

import requests

from config import PDF_CACHE_DIR, TIMEOUT, UNPAYWALL_EMAIL


def find_open_access_pdf_url(doi: str | None) -> str | None:
    if not doi:
        return None
    doi = doi.replace("https://doi.org/", "").strip()
    url = f"https://api.unpaywall.org/v2/{doi}"
    try:
        resp = requests.get(url, params={"email": UNPAYWALL_EMAIL}, timeout=TIMEOUT)
        if resp.status_code != 200:
            return None
        data = resp.json()
        oa = data.get("best_oa_location") or {}
        pdf_url = oa.get("url_for_pdf") or oa.get("url")
        return pdf_url
    except requests.RequestException as exc:
        print(f"[Unpaywall] {exc}")
        return None


def download_pdf(url: str, paper_id: str) -> Path | None:
    if not url:
        return None
    safe_id = hashlib.md5(paper_id.encode()).hexdigest()[:16]
    dest = PDF_CACHE_DIR / f"{safe_id}.pdf"
    if dest.exists() and dest.stat().st_size > 1000:
        return dest
    try:
        resp = requests.get(
            url,
            timeout=TIMEOUT,
            headers={"User-Agent": f"ScientificMentor/1.0 (mailto:{UNPAYWALL_EMAIL})"},
        )
        resp.raise_for_status()
        content_type = resp.headers.get("content-type", "")
        if "pdf" not in content_type.lower() and not url.lower().endswith(".pdf"):
            return None
        dest.write_bytes(resp.content)
        return dest
    except requests.RequestException as exc:
        print(f"[PDF download] {exc}")
        return None


def resolve_pdf_path(paper: dict) -> Path | None:
    doi = paper.get("doi")
    pdf_url = paper.get("pdf_url") or find_open_access_pdf_url(doi)
    if not pdf_url:
        return None
    paper_id = doi or paper.get("pmid") or paper.get("title") or "unknown"
    return download_pdf(pdf_url, str(paper_id))
