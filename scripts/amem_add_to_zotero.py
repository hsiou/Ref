"""将 PubMed 匹配结果写入 Zotero 顶层集合 AMEM。

设计要点(吸取首次运行卡死教训):
- 查重用 q=DOI 小响应检索, 不做全库翻页(280KB chunked 页在跨境链路上会停滞且30s超时不触发)
- 挂接集合用 PUT 更新条目 collections 属性(官方文档方式), 带 If-Unmodified-Since-Version
- 所有请求带线程级硬超时(墙钟), 停滞连接直接放弃并重试
- 输出: outputs/AMEM_20261103/zotero_add_log.json
"""
from __future__ import annotations

import json
import os
import re
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

MATCH_JSON = Path(r"F:\Github\01_Projects\Ref\outputs\AMEM_20261103\pubmed_match_results.json")
LOG_JSON = Path(r"F:\Github\01_Projects\Ref\outputs\AMEM_20261103\zotero_add_log.json")
API_BASE = "https://api.zotero.org"
COLLECTION_NAME = "AMEM"
HARD_TIMEOUT = 40  # 墙钟硬超时(秒), 超过即放弃该连接
MAX_RETRY = 3


def log(msg: str) -> None:
    print(msg, flush=True)


def normalize_title(text: str) -> str:
    t = (text or "").strip().lower().rstrip(".")
    for k, v in {
        "γ": "gamma ", "α": "alpha ", "β": "beta ", "δ": "delta ",
        "−": "-", "–": "-", "—": "-", "'": "", "’": "",
    }.items():
        t = t.replace(k, v)
    return re.sub(r"[^a-z0-9]+", " ", t).strip()


def normalize_doi(value: str) -> str:
    text = (value or "").strip().lower()
    text = re.sub(r"^https?://(dx\.)?doi\.org/", "", text)
    text = re.sub(r"^doi:\s*", "", text)
    m = re.search(r"(10\.\d{4,9}/\S+)", text)
    return m.group(1).rstrip(".,;") if m else text


def _do_request(method: str, path: str, body=None, extra_headers=None, timeout=30):
    url = API_BASE + path
    headers = {
        "Zotero-API-Key": os.environ["ZOTERO_API_KEY"],
        "Content-Type": "application/json",
        "Accept": "application/json",
    }
    if extra_headers:
        headers.update(extra_headers)
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read().decode("utf-8")
        return resp.status, (json.loads(raw) if raw else None)


def zotero_request(method: str, path: str, body=None, extra_headers=None, retries=MAX_RETRY):
    """带线程硬超时与重试的请求: 停滞(chunked 读永不超时)时放弃连接重来。"""
    last_err = None
    for attempt in range(retries):
        result: dict = {}
        target = threading.Thread(
            target=lambda: _wrap(result, method, path, body, extra_headers), daemon=True
        )
        target.start()
        target.join(HARD_TIMEOUT)
        if not target.is_alive() and "done" in result:
            if "exc" in result:
                last_err = result["exc"]
                if isinstance(last_err, urllib.error.HTTPError) and last_err.code in (429, 500, 502, 503):
                    time.sleep(2 * (attempt + 1))
                    continue
                if isinstance(last_err, (urllib.error.URLError, TimeoutError, OSError)):
                    time.sleep(2 * (attempt + 1))
                    continue
                raise last_err
            return result["status"], result["payload"]
        # 硬超时: 连接停滞, 放弃该线程, 重试
        last_err = TimeoutError(f"hard timeout {HARD_TIMEOUT}s on {method} {path}")
        log(f"   ! 硬超时({HARD_TIMEOUT}s), 重试 {attempt + 1}/{retries}: {method} {path[:70]}")
        time.sleep(1)
    raise RuntimeError(f"请求最终失败: {method} {path}: {last_err}")


def _wrap(result: dict, method: str, path: str, body, extra_headers) -> None:
    try:
        status, payload = _do_request(method, path, body, extra_headers)
        result.update(done=True, status=status, payload=payload)
    except Exception as exc:  # noqa: BLE001
        result.update(done=True, exc=exc)


# ── 业务逻辑 ──────────────────────────────────────────────────────────────────

def ensure_collection() -> str:
    start = 0
    while True:
        _, page = zotero_request(
            "GET", f"/users/{LIB}/collections?limit=100&start={start}&format=json"
        )
        for coll in page or []:
            data = coll.get("data", {})
            if data.get("name") == COLLECTION_NAME and not data.get("parentCollection"):
                return data["key"]
        if not page or len(page) < 100:
            break
        start += 100
    _, created = zotero_request(
        "POST", f"/users/{LIB}/collections", body=[{"name": COLLECTION_NAME}]
    )
    if isinstance(created, dict) and "successful" in created:
        return next(iter(created["successful"].values()))
    raise RuntimeError(f"创建集合失败: {created}")


def find_in_library(article: dict) -> dict | None:
    """按 DOI(首选)/标题 在库中查重, 返回完整条目 {key, version, data} 或 None。"""
    doi = normalize_doi(article.get("doi") or "")
    if doi:
        q = urllib.parse.urlencode({"q": doi, "qmode": "everything", "limit": 5, "format": "json"})
        _, payload = zotero_request("GET", f"/users/{LIB}/items?{q}")
        for item in payload or []:
            if normalize_doi(item.get("data", {}).get("DOI", "")) == doi:
                return item
    title = article.get("title") or ""
    if title:
        q = urllib.parse.urlencode({"q": title, "qmode": "everything", "limit": 5, "format": "json"})
        _, payload = zotero_request("GET", f"/users/{LIB}/items?{q}")
        nt = normalize_title(title)
        for item in payload or []:
            if normalize_title(item.get("data", {}).get("title", "")) == nt:
                return item
    return None


def add_to_collection(item_key: str, item_version: int, coll_key: str) -> None:
    """PUT 更新条目 collections 属性(官方挂接方式)。"""
    _, item = zotero_request("GET", f"/users/{LIB}/items/{item_key}?format=json")
    data = item["data"]
    if coll_key in (data.get("collections") or []):
        return
    data["collections"] = list(data.get("collections") or []) + [coll_key]
    zotero_request(
        "PUT",
        f"/users/{LIB}/items/{item_key}",
        body=data,
        extra_headers={"If-Unmodified-Since-Version": str(item.get("version") or item_version)},
    )


def create_item(article: dict, coll_key: str) -> dict:
    doi = normalize_doi(article.get("doi") or "")
    creators = []
    for a in article.get("authors") or []:
        last = a.get("last_name") or a.get("lastName") or ""
        first = a.get("fore_name") or a.get("firstName") or ""
        if last:
            creators.append({"creatorType": "author", "firstName": first, "lastName": last})
    extra_lines = []
    if article.get("pmid"):
        extra_lines.append(f"PMID: {article['pmid']}")
    if article.get("pmcid"):
        extra_lines.append(f"PMCID: {article['pmcid']}")
    item = {
        "itemType": "journalArticle",
        "title": article.get("title") or "",
        "abstractNote": article.get("abstract") or "",
        "publicationTitle": article.get("journal") or "",
        "volume": article.get("volume") or "",
        "issue": article.get("issue") or "",
        "pages": article.get("pages") or "",
        "date": " ".join(p for p in [article.get("year"), article.get("month")] if p),
        "DOI": doi,
        "url": f"https://pubmed.ncbi.nlm.nih.gov/{article['pmid']}/" if article.get("pmid") else "",
        "extra": "\n".join(extra_lines),
        "creators": creators,
        "tags": [{"tag": "AMEM"}],
        "collections": [coll_key],
    }
    _, created = zotero_request("POST", f"/users/{LIB}/items", body=[item])
    if not isinstance(created, dict) or "successful" not in created:
        raise RuntimeError(f"创建失败: {str(created)[:300]}")
    entry = next(iter(created["successful"].values()))
    key = entry.get("key")
    # 回读验证集合归属(zotero-mcp #235: collections 字段偶发不生效)
    if coll_key not in (entry.get("data", {}).get("collections") or []):
        add_to_collection(key, entry.get("version", 0), coll_key)
    return {"key": key, "version": entry.get("version")}


def main() -> int:
    global LIB
    sys.stdout.reconfigure(encoding="utf-8")
    api_key = os.environ.get("ZOTERO_API_KEY", "")
    library_id = os.environ.get("ZOTERO_LIBRARY_ID", "")
    if not api_key or not library_id:
        log("错误: ZOTERO_API_KEY / ZOTERO_LIBRARY_ID 未设置")
        return 1
    LIB = library_id

    matches = json.loads(MATCH_JSON.read_text(encoding="utf-8"))
    matched = [m for m in matches if m.get("status") == "matched" and m.get("article")]
    log(f"匹配成功条目: {len(matched)} / {len(matches)}")

    log("1. 准备集合 AMEM ...")
    coll_key = ensure_collection()
    log(f"   集合 key: {coll_key}")

    # 预载集合内已有条目(按 key)
    _, existing_in_coll = zotero_request(
        "GET", f"/users/{LIB}/collections/{coll_key}/items?limit=100&format=json"
    )
    coll_keys = {i["data"]["key"] for i in existing_in_coll or []}
    log(f"   集合内已有条目: {len(coll_keys)}")

    log("2. 逐条写入 ...")
    results = {"created": [], "attached": [], "already": [], "failed": []}
    t0 = time.time()
    for i, m in enumerate(matched, 1):
        art = m["article"]
        pmid = art.get("pmid") or ""
        num = m["number"]
        try:
            existing = find_in_library(art)
            if existing:
                key = existing["data"]["key"]
                if key in coll_keys:
                    results["already"].append({"number": num, "pmid": pmid, "key": key})
                else:
                    add_to_collection(key, existing.get("version", 0), coll_key)
                    coll_keys.add(key)
                    results["attached"].append({"number": num, "pmid": pmid, "key": key})
            else:
                created = create_item(art, coll_key)
                coll_keys.add(created["key"])
                results["created"].append(
                    {"number": num, "pmid": pmid, "key": created["key"], "title": (art.get("title") or "")[:80]}
                )
        except Exception as exc:  # noqa: BLE001
            results["failed"].append({"number": num, "pmid": pmid, "error": str(exc)[:300]})
            log(f"   FAIL #{num}: {str(exc)[:120]}")

        if i % 10 == 0 or i == len(matched):
            log(
                f"   进度 {i}/{len(matched)} (新建 {len(results['created'])}, 挂接 {len(results['attached'])}, "
                f"已在 {len(results['already'])}, 失败 {len(results['failed'])}) "
                f"[{time.time() - t0:.0f}s]"
            )
        time.sleep(0.35)

    log_json = {
        "collection": COLLECTION_NAME,
        "collection_key": coll_key,
        **results,
        "elapsed_seconds": round(time.time() - t0, 1),
    }
    LOG_JSON.write_text(json.dumps(log_json, ensure_ascii=False, indent=2), encoding="utf-8")
    log("\n=== 完成 ===")
    log(f"新建条目: {len(results['created'])}")
    log(f"库已有→挂接AMEM: {len(results['attached'])}")
    log(f"本就在AMEM: {len(results['already'])}")
    log(f"失败: {len(results['failed'])}")
    log(f"耗时: {log_json['elapsed_seconds']}s")
    log(f"日志: {LOG_JSON}")
    return 0 if not results["failed"] else 2


if __name__ == "__main__":
    LIB = ""
    sys.exit(main())
