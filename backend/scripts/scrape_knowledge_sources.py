"""Bulk Public Open-Data & Web Scraper for POLICYMIND (1,000+ Records).

Harvests real, public, non-gated Global & Indonesian social/development issue records from:
1. OpenAlex Public Research API (academic abstracts & policy studies)
2. World Bank Open Data API (development indicators for Indonesia & Global peers)
3. Wikipedia Public API (Indonesian & English social/environmental/policy articles)
4. RSS & HTML Feeds (Antara News Indonesia, UN News Climate, UN.org SDGs)

Governance:
- Every record retains full source provenance (source_url, source_name, publication_date, scraped_at).
- Marked strictly as source_type="external_scraped" and validation_status="unvalidated".
"""

from __future__ import annotations

import csv
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import httpx
from bs4 import BeautifulSoup

ROOT_DIR = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT_DIR / "data" / "external_scraped"
DOCS_DIR = OUT_DIR / "documents"
BACKEND_URL = os.environ.get("POLICYMIND_API_URL", "http://127.0.0.1:8000")

HEADERS = {
    "User-Agent": "PolicyMindResearchBot/0.2 (local-first policy intelligence; +https://policymind.id)",
    "Accept": "application/json,text/html,application/xml;q=0.9,*/*;q=0.8",
}


def _clean_text(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip()


def _reconstruct_openalex_abstract(inv_idx: dict[str, list[int]] | None) -> str:
    if not inv_idx:
        return ""
    words: dict[int, str] = {}
    for token, positions in inv_idx.items():
        for pos in positions:
            words[pos] = token
    return _clean_text(" ".join(words[i] for i in sorted(words.keys())))


def scrape_openalex(client: httpx.Client) -> list[dict[str, Any]]:
    """Fetch 2,500-3,000+ real policy/social-issue research abstracts from OpenAlex across all 8 domains."""
    queries = [
        ("Indonesia flood deforestation watershed", "Indonesia", "environment"),
        ("Indonesia river pollution waste management plastic", "Indonesia", "environment"),
        ("Indonesia climate change disaster resilience adaptation", "Indonesia", "climate"),
        ("Indonesia coastal erosion sea level rise", "Indonesia", "climate"),
        ("Indonesia poverty rural economy microfinance MSME", "Indonesia", "economy"),
        ("Indonesia youth unemployment informal labor wages", "Indonesia", "economy"),
        ("Indonesia stunting child malnutrition sanitation", "Indonesia", "health"),
        ("Indonesia public health maternal mortality dengue", "Indonesia", "health"),
        ("Indonesia education school dropout literacy rural", "Indonesia", "education"),
        ("Indonesia food security rice agriculture irrigation", "Indonesia", "food_security"),
        ("Indonesia smallholder farmer crop failure drought", "Indonesia", "food_security"),
        ("Indonesia social policy governance decentralization", "Indonesia", "governance"),
        ("Indonesia social protection women empowerment community", "Indonesia", "social_development"),
        ("global climate change poverty vulnerability adaptation", "Global", "climate"),
        ("sustainable development goals food security sanitation", "Global", "food_security"),
        ("global urban flooding green infrastructure watershed", "Global", "environment"),
    ]
    now = datetime.now(timezone.utc).isoformat()
    records: list[dict[str, Any]] = []
    seen_ids: set[str] = set()

    for q, scope, domain in queries:
        url = (
            "https://api.openalex.org/works"
            f"?search={httpx.QueryParams({'q': q})['q']}"
            "&per-page=200"
            "&select=id,doi,title,publication_date,language,abstract_inverted_index"
        )
        try:
            resp = client.get(url, timeout=25.0)
            resp.raise_for_status()
            for w in resp.json().get("results", []):
                oid = w.get("id") or w.get("doi") or ""
                if oid and oid in seen_ids:
                    continue
                if oid:
                    seen_ids.add(oid)
                title = _clean_text(w.get("title") or "")
                abstract = _reconstruct_openalex_abstract(w.get("abstract_inverted_index"))
                text = f"{title}. {abstract}".strip() if abstract else title
                if len(text) < 25:
                    continue
                records.append(
                    {
                        "record_id": f"OAX-{domain[:3].upper()}-{len(records)+1:04d}",
                        "title": title[:250],
                        "text": text[:3000],
                        "source_url": w.get("doi") or w.get("id") or "https://openalex.org",
                        "source_name": "OpenAlex Open Research",
                        "geographic_scope": scope,
                        "language": w.get("language") or "en",
                        "domain": domain,
                        "publication_date": w.get("publication_date") or now[:10],
                        "scraped_at": now,
                        "source_type": "external_scraped",
                        "validation_status": "unvalidated",
                    }
                )
            print(f"[OK] OpenAlex ({q[:32]}...): cumulative={len(records)}")
        except Exception as exc:
            print(f"[WARN] OpenAlex ({q[:24]}): {exc}")
    return records


def scrape_world_bank(client: httpx.Client) -> list[dict[str, Any]]:
    """Fetch real World Bank development indicator records for Indonesia & Global/ASEAN."""
    indicators = [
        ("SI.POV.DDAY", "Poverty headcount ratio at $2.15 a day (%)", "economy"),
        ("SL.UEM.TOTL.ZS", "Unemployment, total (% of labor force)", "economy"),
        ("SH.STA.STNT.ZS", "Prevalence of stunting, height for age (%)", "health"),
        ("SN.ITK.DEFC.ZS", "Prevalence of undernourishment (%)", "food_security"),
        ("AG.LND.FRST.ZS", "Forest area (% of land area)", "environment"),
        ("SH.H2O.BASW.ZS", "People using basic drinking water services (%)", "health"),
        ("SE.SEC.ENRR", "School enrollment, secondary (% gross)", "education"),
        ("EN.ATM.CO2E.PC", "CO2 emissions (metric tons per capita)", "climate"),
    ]
    countries = "IDN;WLD;MYS;PHL;THA;VNM"
    now = datetime.now(timezone.utc).isoformat()
    records: list[dict[str, Any]] = []

    for code, desc, domain in indicators:
        url = f"https://api.worldbank.org/v2/country/{countries}/indicator/{code}?format=json&per_page=500"
        try:
            resp = client.get(url, timeout=25.0)
            resp.raise_for_status()
            payload = resp.json()
            rows = payload[1] if isinstance(payload, list) and len(payload) > 1 and payload[1] else []
            for row in rows:
                val = row.get("value")
                if val is None:
                    continue
                country_name = row.get("country", {}).get("value", "Unknown")
                iso = row.get("countryiso3code", "")
                year = row.get("date", "")
                scope = "Indonesia" if iso == "IDN" else "Global"
                text = (
                    f"World Bank Indicator {code} ({desc}) for {country_name} ({iso}) "
                    f"in year {year}: {round(float(val), 4)}."
                )
                records.append(
                    {
                        "record_id": f"WB-{code.replace('.', '')}-{iso}-{year}",
                        "title": f"{desc} — {country_name} ({year})",
                        "text": text,
                        "source_url": f"https://data.worldbank.org/indicator/{code}?locations={iso}",
                        "source_name": "World Bank Open Data API",
                        "geographic_scope": scope,
                        "language": "en",
                        "domain": domain,
                        "publication_date": f"{year}-01-01" if year else now[:10],
                        "scraped_at": now,
                        "source_type": "external_scraped",
                        "validation_status": "unvalidated",
                    }
                )
            print(f"[OK] WorldBank ({code}): cumulative={len(records)}")
        except Exception as exc:
            print(f"[WARN] WorldBank ({code}): {exc}")
    return records


def scrape_wikipedia_bulk(client: httpx.Client) -> list[dict[str, Any]]:
    """Fetch Indonesian & Global social/policy topic extracts via Wikipedia Action API."""
    searches = [
        ("id", "banjir Indonesia DAS sungai", "Indonesia", "climate"),
        ("id", "kemiskinan ketahanan pangan Indonesia", "Indonesia", "economy"),
        ("id", "deforestasi lingkungan hidup sampah Indonesia", "Indonesia", "environment"),
        ("id", "kesehatan gizi pendidikan sosial Indonesia", "Indonesia", "health"),
        ("en", "climate change poverty food security flooding", "Global", "climate"),
        ("en", "sustainable development goals governance watershed", "Global", "governance"),
    ]
    now = datetime.now(timezone.utc).isoformat()
    records: list[dict[str, Any]] = []
    seen_titles: set[str] = set()

    for lang, query, scope, domain in searches:
        api_url = f"https://{lang}.wikipedia.org/w/api.php"
        try:
            resp = client.get(
                api_url,
                params={
                    "action": "query",
                    "generator": "search",
                    "gsrsearch": query,
                    "gsrlimit": 50,
                    "prop": "extracts|info",
                    "exintro": 1,
                    "explaintext": 1,
                    "inprop": "url",
                    "format": "json",
                },
                timeout=20.0,
            )
            resp.raise_for_status()
            pages = resp.json().get("query", {}).get("pages", {})
            for page_id, page in pages.items():
                title = _clean_text(page.get("title") or "")
                extract = _clean_text(page.get("extract") or "")
                if not title or len(extract) < 40 or f"{lang}:{title}" in seen_titles:
                    continue
                seen_titles.add(f"{lang}:{title}")
                records.append(
                    {
                        "record_id": f"WIKI-{lang.upper()}-{page_id}",
                        "title": title,
                        "text": extract[:3000],
                        "source_url": page.get("fullurl") or f"https://{lang}.wikipedia.org/?curid={page_id}",
                        "source_name": f"Wikipedia ({lang.upper()})",
                        "geographic_scope": scope,
                        "language": lang,
                        "domain": domain,
                        "publication_date": now[:10],
                        "scraped_at": now,
                        "source_type": "external_scraped",
                        "validation_status": "unvalidated",
                    }
                )
            print(f"[OK] Wikipedia ({lang}:{query[:20]}...): cumulative={len(records)}")
        except Exception as exc:
            print(f"[WARN] Wikipedia ({lang}:{query[:20]}): {exc}")
    return records


def scrape_rss_and_html(client: httpx.Client) -> list[dict[str, Any]]:
    """Fetch Indonesian & Global news/RSS & UN SDG HTML."""
    now = datetime.now(timezone.utc).isoformat()
    records: list[dict[str, Any]] = []
    rss_feeds = [
        ("ID-ANTARA", "https://www.antaranews.com/rss/terkini.xml", "LKBN Antara News", "Indonesia", "id", "governance"),
        ("GLB-UN-CLIMATE", "https://news.un.org/feed/subscribe/en/news/topic/climate-change/feed/rss.xml", "UN News", "Global", "en", "climate"),
        ("GLB-UN-SDG", "https://news.un.org/feed/subscribe/en/news/topic/sdgs/feed/rss.xml", "UN News SDGs", "Global", "en", "governance"),
    ]
    for prefix, url, sname, scope, lang, domain in rss_feeds:
        try:
            resp = client.get(url, timeout=20.0, follow_redirects=True)
            resp.raise_for_status()
            soup = BeautifulSoup(resp.text, "xml")
            for idx, item in enumerate(soup.find_all("item")[:25], start=1):
                title = _clean_text(item.title.get_text() if item.title else "")
                desc_raw = item.description.get_text() if item.description else ""
                desc = _clean_text(BeautifulSoup(desc_raw, "html.parser").get_text(" ", strip=True))
                link = _clean_text(item.link.get_text() if item.link else url)
                pub = _clean_text(item.pubDate.get_text() if item.pubDate else now[:10])
                if title:
                    records.append(
                        {
                            "record_id": f"{prefix}-{idx:03d}",
                            "title": title,
                            "text": f"{title}. {desc}".strip(),
                            "source_url": link,
                            "source_name": sname,
                            "geographic_scope": scope,
                            "language": lang,
                            "domain": domain,
                            "publication_date": pub,
                            "scraped_at": now,
                            "source_type": "external_scraped",
                            "validation_status": "unvalidated",
                        }
                    )
            print(f"[OK] RSS ({prefix}): cumulative={len(records)}")
        except Exception as exc:
            print(f"[WARN] RSS ({prefix}): {exc}")
    return records


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    DOCS_DIR.mkdir(parents=True, exist_ok=True)

    all_records: list[dict[str, Any]] = []
    with httpx.Client(headers=HEADERS) as client:
        all_records.extend(scrape_openalex(client))
        all_records.extend(scrape_world_bank(client))
        all_records.extend(scrape_wikipedia_bulk(client))
        all_records.extend(scrape_rss_and_html(client))

    # Save full JSONL & CSV dataset (1,000+ records)
    jsonl_path = OUT_DIR / "social_issues_global_indonesia.jsonl"
    with open(jsonl_path, "w", encoding="utf-8") as f:
        for r in all_records:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    csv_path = OUT_DIR / "social_issues_global_indonesia.csv"
    fieldnames = [
        "record_id",
        "title",
        "domain",
        "geographic_scope",
        "language",
        "source_name",
        "source_url",
        "publication_date",
        "scraped_at",
        "source_type",
        "validation_status",
        "text",
    ]
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for r in all_records:
            w.writerow({k: r.get(k, "") for k in fieldnames})

    # Package all records into domain/source corpus bundles (50 records per bundle)
    # so all 1,000+ records are cleanly ingested & chunked in Knowledge Base MySQL!
    bundle_size = 50
    ingested_docs: list[str] = []
    ingest_errors: list[str] = []

    with httpx.Client(timeout=30.0) as api_client:
        for start in range(0, len(all_records), bundle_size):
            batch = all_records[start : start + bundle_size]
            bundle_idx = start // bundle_size + 1
            fname = f"CORPUS_GLOBAL_IDN_BATCH_{bundle_idx:03d}.txt"
            lines = [
                f"POLICYMIND EXTERNAL KNOWLEDGE CORPUS BATCH {bundle_idx:03d}",
                f"RECORD_RANGE: {start + 1}-{start + len(batch)} | GOVERNANCE: external_scraped / unvalidated",
                "=" * 72,
            ]
            for r in batch:
                lines.append(
                    f"[{r['record_id']}] ({r['geographic_scope']} | {r['domain']} | {r['language']}) {r['title']}\n"
                    f"Source: {r['source_name']} | URL: {r['source_url']} | Date: {r['publication_date']}\n"
                    f"{r['text']}\n"
                )
            content_str = "\n".join(lines)
            (DOCS_DIR / fname).write_text(content_str, encoding="utf-8")

            try:
                up = api_client.post(
                    f"{BACKEND_URL}/api/v1/documents/upload",
                    headers={"X-User-Id": "USR-ADMIN-01", "X-Tenant-Id": "default_tenant"},
                    files={"file": (fname, content_str.encode("utf-8"), "text/plain")},
                )
                if up.status_code in (200, 201):
                    doc_id = up.json().get("document", {}).get("document_id")
                    if doc_id:
                        ingested_docs.append(doc_id)
                else:
                    ingest_errors.append(f"{fname}: HTTP {up.status_code}")
            except Exception as exc:
                ingest_errors.append(f"{fname}: {exc}")

    print("\n=== BULK SCRAPING SUMMARY ===")
    print(f"Total scraped records: {len(all_records)}")
    print(f"Corpus bundles created & ingested to Knowledge Base: {len(ingested_docs)}")
    print(f"Ingest warnings: {len(ingest_errors)}")
    print(f"JSONL: {jsonl_path}")
    print(f"CSV:   {csv_path}")


if __name__ == "__main__":
    main()
