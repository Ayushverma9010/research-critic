"""Multi-source academic literature search APIs."""

import xml.etree.ElementTree as ET

import requests

from config import CONTACT_EMAIL, TIMEOUT


def _paper_record(
    *,
    source: str,
    title: str | None,
    abstract: str | None,
    year=None,
    authors: list | None = None,
    url: str | None = None,
    doi: str | None = None,
    pmid: str | None = None,
    journal: str | None = None,
    study_type: str | None = None,
    extra: dict | None = None,
) -> dict:
    record = {
        "source": source,
        "title": title,
        "abstract": abstract,
        "year": year,
        "authors": authors or [],
        "url": url,
        "doi": doi,
        "pmid": pmid,
        "journal": journal,
        "study_type": study_type,
        "full_text_available": bool(doi),
        "query_origin": "",
    }
    if extra:
        record.update(extra)
    return record


def search_semantic_scholar(query: str, limit: int = 5) -> list[dict]:
    url = "https://api.semanticscholar.org/graph/v1/paper/search"
    params = {
        "query": query,
        "limit": limit,
        "fields": "title,abstract,year,authors,url,tldr,venue,externalIds,journal",
    }
    try:
        resp = requests.get(url, params=params, timeout=TIMEOUT)
        resp.raise_for_status()
        data = resp.json().get("data", [])
    except requests.RequestException as exc:
        print(f"[Semantic Scholar] {exc}")
        return []

    results = []
    for paper in data:
        external = paper.get("externalIds") or {}
        tldr = (paper.get("tldr") or {}).get("text")
        journal = (paper.get("journal") or {}).get("name")
        results.append(
            _paper_record(
                source="Semantic Scholar",
                title=paper.get("title"),
                abstract=paper.get("abstract") or tldr,
                year=paper.get("year"),
                authors=[a.get("name") for a in (paper.get("authors") or [])],
                url=paper.get("url"),
                doi=external.get("DOI"),
                pmid=external.get("PubMed"),
                journal=journal,
            )
        )
    return results


def _reconstruct_openalex_abstract(inverted_index: dict) -> str:
    if not inverted_index:
        return ""
    position_word = {}
    for word, positions in inverted_index.items():
        for pos in positions:
            position_word[pos] = word
    return " ".join(position_word[i] for i in sorted(position_word))


def search_openalex(query: str, limit: int = 5) -> list[dict]:
    url = "https://api.openalex.org/works"
    params = {"search": query, "per-page": limit, "mailto": CONTACT_EMAIL}
    try:
        resp = requests.get(url, params=params, timeout=TIMEOUT)
        resp.raise_for_status()
        data = resp.json().get("results", [])
    except requests.RequestException as exc:
        print(f"[OpenAlex] {exc}")
        return []

    results = []
    for paper in data:
        authorships = paper.get("authorships") or []
        authors = [
            a.get("author", {}).get("display_name")
            for a in authorships
            if a.get("author")
        ]
        doi = paper.get("doi", "").replace("https://doi.org/", "") if paper.get("doi") else None
        results.append(
            _paper_record(
                source="OpenAlex",
                title=paper.get("title"),
                abstract=_reconstruct_openalex_abstract(paper.get("abstract_inverted_index")),
                year=paper.get("publication_year"),
                authors=authors,
                url=paper.get("id"),
                doi=doi,
                journal=(paper.get("primary_location") or {}).get("source", {}).get("display_name"),
            )
        )
    return results


def search_pubmed(query: str, limit: int = 5) -> list[dict]:
    esearch_url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"
    try:
        resp = requests.get(
            esearch_url,
            params={"db": "pubmed", "term": query, "retmode": "json", "retmax": limit},
            timeout=TIMEOUT,
        )
        resp.raise_for_status()
        ids = resp.json().get("esearchresult", {}).get("idlist", [])
    except requests.RequestException as exc:
        print(f"[PubMed esearch] {exc}")
        return []

    if not ids:
        return []

    efetch_url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"
    try:
        resp = requests.get(
            efetch_url,
            params={"db": "pubmed", "id": ",".join(ids), "rettype": "abstract", "retmode": "xml"},
            timeout=TIMEOUT,
        )
        resp.raise_for_status()
        root = ET.fromstring(resp.content)
    except (requests.RequestException, ET.ParseError) as exc:
        print(f"[PubMed efetch] {exc}")
        return []

    results = []
    for article in root.findall(".//PubmedArticle"):
        title_el = article.find(".//ArticleTitle")
        abstract_parts = [
            (el.text or "") for el in article.findall(".//AbstractText")
        ]
        year_el = article.find(".//PubDate/Year")
        pmid_el = article.find(".//PMID")
        doi_el = article.find(".//ArticleId[@IdType='doi']")
        authors = [
            f"{a.findtext('ForeName', '')} {a.findtext('LastName', '')}".strip()
            for a in article.findall(".//Author")
            if a.find("LastName") is not None
        ]
        pmid = pmid_el.text if pmid_el is not None else None
        results.append(
            _paper_record(
                source="PubMed",
                title=title_el.text if title_el is not None else None,
                abstract=" ".join(abstract_parts) if abstract_parts else None,
                year=year_el.text if year_el is not None else None,
                authors=authors,
                url=f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/" if pmid else None,
                pmid=pmid,
                doi=doi_el.text if doi_el is not None else None,
            )
        )
    return results


def search_europe_pmc(query: str, limit: int = 5) -> list[dict]:
    url = "https://www.ebi.ac.uk/europepmc/webservices/rest/search"
    params = {"query": query, "format": "json", "pageSize": limit, "resultType": "core"}
    try:
        resp = requests.get(url, params=params, timeout=TIMEOUT)
        resp.raise_for_status()
        rows = resp.json().get("resultList", {}).get("result", [])
    except requests.RequestException as exc:
        print(f"[Europe PMC] {exc}")
        return []

    results = []
    for row in rows:
        authors_raw = row.get("authorString") or ""
        authors = [a.strip() for a in authors_raw.split(",") if a.strip()]
        results.append(
            _paper_record(
                source="Europe PMC",
                title=row.get("title"),
                abstract=row.get("abstractText"),
                year=row.get("pubYear"),
                authors=authors,
                url=f"https://europepmc.org/article/MED/{row.get('pmid')}"
                if row.get("pmid")
                else row.get("pmcid"),
                doi=row.get("doi"),
                pmid=str(row.get("pmid")) if row.get("pmid") else None,
                journal=row.get("journalTitle"),
                study_type=row.get("pubType"),
            )
        )
    return results


def search_crossref(query: str, limit: int = 5) -> list[dict]:
    url = "https://api.crossref.org/works"
    params = {"query": query, "rows": limit, "mailto": CONTACT_EMAIL}
    try:
        resp = requests.get(url, params=params, timeout=TIMEOUT)
        resp.raise_for_status()
        items = resp.json().get("message", {}).get("items", [])
    except requests.RequestException as exc:
        print(f"[Crossref] {exc}")
        return []

    results = []
    for item in items:
        authors = []
        for author in item.get("author") or []:
            name = " ".join(filter(None, [author.get("given"), author.get("family")]))
            if name:
                authors.append(name)
        doi = item.get("DOI")
        year = None
        issued = (item.get("issued") or {}).get("date-parts") or [[]]
        if issued and issued[0]:
            year = issued[0][0]
        results.append(
            _paper_record(
                source="Crossref",
                title=(item.get("title") or [None])[0],
                abstract=item.get("abstract"),
                year=year,
                authors=authors,
                url=f"https://doi.org/{doi}" if doi else None,
                doi=doi,
                journal=(item.get("container-title") or [None])[0],
                study_type=(item.get("type") or ""),
            )
        )
    return results


def search_arxiv(query: str, limit: int = 5) -> list[dict]:
    url = "http://export.arxiv.org/api/query"
    params = {"search_query": f"all:{query}", "start": 0, "max_results": limit}
    try:
        resp = requests.get(url, params=params, timeout=TIMEOUT)
        resp.raise_for_status()
    except requests.RequestException as exc:
        print(f"[arXiv] {exc}")
        return []

    ns = {"atom": "http://www.w3.org/2005/Atom"}
    root = ET.fromstring(resp.content)
    results = []
    for entry in root.findall("atom:entry", ns):
        title = (entry.findtext("atom:title", default="", namespaces=ns) or "").strip()
        summary = (entry.findtext("atom:summary", default="", namespaces=ns) or "").strip()
        published = entry.findtext("atom:published", default="", namespaces=ns)
        authors = [
            a.findtext("atom:name", default="", namespaces=ns)
            for a in entry.findall("atom:author", ns)
        ]
        link = entry.findtext("atom:id", default="", namespaces=ns)
        results.append(
            _paper_record(
                source="arXiv",
                title=title,
                abstract=summary,
                year=published[:4] if published else None,
                authors=authors,
                url=link,
            )
        )
    return results


def _dedupe_papers(papers: list[dict]) -> list[dict]:
    seen: set[str] = set()
    unique: list[dict] = []
    for paper in papers:
        key = (paper.get("doi") or paper.get("pmid") or paper.get("title") or "").strip().lower()
        if not key or key in seen:
            continue
        seen.add(key)
        unique.append(paper)
    return unique


def search_all_sources(query: str, per_source: int = 2) -> list[dict]:
    papers: list[dict] = []
    papers += search_semantic_scholar(query, per_source)
    papers += search_europe_pmc(query, per_source)
    papers += search_pubmed(query, per_source)
    papers += search_openalex(query, per_source)
    papers += search_crossref(query, per_source)
    papers += search_arxiv(query, max(1, per_source // 2))
    papers = [p for p in papers if p.get("abstract") or p.get("title")]
    return _dedupe_papers(papers)
