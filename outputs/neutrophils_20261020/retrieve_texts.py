import concurrent.futures
import json
from pathlib import Path
import re
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent
TEXTS = ROOT / "texts"
TEXTS.mkdir(exist_ok=True)
CORRECTIONS = {"U4AFT5EN": "10.1172/JCI57990", "N3X43ZQ7": "10.1038/s41590-020-0736-z"}

def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "LocalResearchEvidence/1.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read().decode("utf-8")

def retrieve(row):
    key = row["key"]
    meta = row["metadata"]
    doi = CORRECTIONS.get(key, meta.get("fields", {}).get("DOI", "").split(" ")[0])
    record = {"key": key, "title": meta["title"], "doi": doi, "local_texts": []}
    parts = []
    for attachment in row["attachments"]:
        path = attachment.get("resolvedPath")
        if not path:
            continue
        cache = Path(path).parent / ".zotero-ft-cache"
        if cache.exists():
            txt = cache.read_text(encoding="utf-8", errors="replace")
            if len(txt.strip()) > 500:
                out = TEXTS / f"{key}_{attachment['key']}_local.txt"
                out.write_text(txt, encoding="utf-8")
                record["local_texts"].append({"attachment": attachment["key"], "source": str(cache), "saved": out.name, "length": len(txt)})
                parts.append(txt)
    try:
        query = 'DOI:"' + doi + '"'
        url = "https://www.ebi.ac.uk/europepmc/webservices/rest/search?" + urllib.parse.urlencode({"query": query, "format": "json", "resultType": "core", "pageSize": 10})
        payload = json.loads(get(url))
        (TEXTS / f"{key}_epmc.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        matches = [r for r in payload.get("resultList", {}).get("result", []) if r.get("doi", "").lower() == doi.lower()]
        if matches:
            result = matches[0]
            record.update({"pmid": result.get("pmid", result.get("id")), "pmcid": result.get("pmcid"), "verified_title": result.get("title"), "pubYear": result.get("pubYear"), "types": result.get("pubTypeList"), "abstract": result.get("abstractText", ""), "urls": result.get("fullTextUrlList")})
            if result.get("pmcid"):
                xml_url = f"https://www.ebi.ac.uk/europepmc/webservices/rest/{result['pmcid']}/fullTextXML"
                try:
                    xml = get(xml_url)
                    tree = ET.fromstring(xml)
                    texts = []
                    for parent in (tree.find("front/article-meta/abstract"), tree.find("body")):
                        if parent is not None:
                            for elem in parent.iter():
                                if elem.tag in {"title", "p", "table", "caption"}:
                                    text = "".join(elem.itertext()).strip()
                                    if text:
                                        texts.append(text)
                    full = "\n\n".join(texts)
                    if len(full) > 2000:
                        (TEXTS / f"{key}_fulltext.xml").write_text(xml, encoding="utf-8")
                        (TEXTS / f"{key}_fulltext.txt").write_text(full, encoding="utf-8")
                        record["epmc_fulltext"] = {"url": xml_url, "saved": f"{key}_fulltext.txt", "length": len(full)}
                except Exception as exc:
                    record["fulltext_error"] = str(exc)
        else:
            record["metadata_error"] = "No exact DOI match in Europe PMC"
    except Exception as exc:
        record["metadata_error"] = str(exc)
    print(key, "local=" + str(len(record["local_texts"])), "xml=" + str(bool(record.get("epmc_fulltext"))), record.get("pmid", ""), record.get("metadata_error", ""), flush=True)
    return record

if __name__ == "__main__":
    rows = json.loads((ROOT / "source_details.json").read_text(encoding="utf-8"))
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        results = list(pool.map(retrieve, rows))
    (ROOT / "retrieval_manifest.json").write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    print("Retrieved", len(results), "records", flush=True)
