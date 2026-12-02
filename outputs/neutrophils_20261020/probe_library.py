"""Read-only comparison of local and synchronized Zotero collections."""
import json
import os
from pathlib import Path
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parent

def get(url, api_key=None):
    headers = {"Zotero-API-Version": "3"}
    if api_key:
        headers["Zotero-API-Key"] = api_key
    request = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(request, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))

def main():
    local = get("http://127.0.0.1:23119/api/users/0/collections?limit=100")
    user_id = os.environ.get("ZOTERO_LIBRARY_ID")
    api_key = os.environ.get("ZOTERO_API_KEY")
    cloud = get(f"https://api.zotero.org/users/{user_id}/collections?limit=100", api_key)
    local_by_key = {x["key"]: x for x in local}
    cloud_by_key = {x["key"]: x for x in cloud}
    checks = []
    for key in ["D3DUEX2K", "CVRG4AIK", "547UDRPU"]:
        left = local_by_key.get(key)
        right = cloud_by_key.get(key)
        checks.append({"key": key, "local_name": left["data"]["name"] if left else None, "remote_name": right["data"]["name"] if right else None, "local_count": left.get("meta", {}).get("numItems") if left else None, "remote_count": right.get("meta", {}).get("numItems") if right else None, "same_library": bool(left and right and str(left["library"]["id"]) == str(right["library"]["id"]))})
    output = {"checks": checks, "same_keys": set(local_by_key) == set(cloud_by_key), "local_count": len(local), "remote_count": len(cloud)}
    local_items = get("http://127.0.0.1:23119/api/users/0/collections/CVRG4AIK/items/top?limit=100")
    remote_items = get(f"https://api.zotero.org/users/{user_id}/collections/CVRG4AIK/items/top?limit=100", api_key)
    previous = json.loads((ROOT / "source_items.json").read_text(encoding="utf-8"))
    output["live_source_count"] = len(local_items)
    output["live_source_matches_snapshot"] = {x["key"] for x in local_items} == {x["key"] for x in previous}
    output["live_source_matches_remote"] = {x["key"] for x in local_items} == {x["key"] for x in remote_items}
    (ROOT / "live_source_items.json").write_text(json.dumps(local_items, ensure_ascii=False, indent=2), encoding="utf-8")
    (ROOT / "library_comparison.json").write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(output, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
