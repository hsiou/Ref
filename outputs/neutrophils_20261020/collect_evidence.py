"""Read-only collection inventory and primary-source text retrieval."""
import concurrent.futures
import json
import os
from pathlib import Path
import shutil
import subprocess
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parent
CLI = shutil.which("cli-anything-zotero")
ENV = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1")

def save(name, data):
    (ROOT / name).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

def cli(*args):
    proc = subprocess.run([CLI, "--backend", "sqlite", "--data-dir", r"F:\Github\Zotero", "--json", *args], capture_output=True, env=ENV, encoding="utf-8", timeout=60)
    if proc.returncode:
        raise RuntimeError(proc.stderr)
    return json.loads(proc.stdout)

def request(url, data=None, content_type="text/plain"):
    req = urllib.request.Request(url, data=data, headers={"Content-Type": content_type, "User-Agent": "LocalResearchEvidence/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            return {"url": url, "status": resp.status, "body": resp.read().decode("utf-8")}
    except urllib.error.HTTPError as exc:
        return {"url": url, "status": exc.code, "body": exc.read().decode("utf-8", errors="replace")[:2000]}
    except Exception as exc:
        return {"url": url, "error": str(exc)}

def main():
    collections = cli("collection", "list")
    save("collections_before.json", collections)
    nested = cli("collection", "items", "CVRG4AIK")
    source = cli("collection", "items", "547UDRPU")
    save("nested_source_items.json", nested)
    save("source_items.json", source)
    print(f"Nested: {len(nested)}; top-level candidate articles: {len(source)}", flush=True)
    def get_item(item):
        key = item["key"]
        return {"key": key, "metadata": cli("item", "get", key), "attachments": cli("item", "attachments", key)}
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        details = list(pool.map(get_item, source))
    save("source_details.json", details)
    for row in details:
        m = row["metadata"]
        f = m.get("fields", {})
        print(row["key"], f.get("date", ""), f.get("DOI", ""), m["title"], "attachments=" + str(len(row["attachments"])), flush=True)
    endpoints = [
        request("http://127.0.0.1:23119/connector/ping"),
        request("http://127.0.0.1:23119/cli-bridge/eval", b"return {ok: true};"),
        request("http://localhost:23119/cli-bridge/eval", b"return {ok: true};"),
        request("http://127.0.0.1:23119/api/users/0/collections?limit=100"),
        request("https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=DOI:10.1038/nature15367&format=json"),
    ]
    save("preflight.json", endpoints)
    for result in endpoints:
        print(result["url"], result.get("status"), result.get("error", result.get("body", "")[:120]), flush=True)

if __name__ == "__main__":
    main()
