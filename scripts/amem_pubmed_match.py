"""对提取的参考文献做 PubMed 分层匹配。

策略: DOI 精确检索 → 标题精确检索 → 标题+第一作者+年份 检索。
输出: outputs/AMEM_20261103/pubmed_match_results.json
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import time
from pathlib import Path

PUBMED_BIN = Path(r"F:\Github\01_Projects\Ref\pubmed-cli\pubmed.exe")
IN_JSON = Path(r"F:\Github\01_Projects\Ref\outputs\AMEM_20261103\references_extracted.json")
OUT_JSON = Path(r"F:\Github\01_Projects\Ref\outputs\AMEM_20261103\pubmed_match_results.json")

SLEEP_BETWEEN = 0.4  # 限速 (~2.5 req/s, 低于 NCBI 3 req/s 上限)


def pubmed(args: list[str]) -> dict:
    cmd = [str(PUBMED_BIN), *args, "--json"]
    last_err: Exception | None = None
    for attempt in range(4):
        try:
            done = subprocess.run(
                cmd, check=True, capture_output=True, text=True, encoding="utf-8", timeout=60
            )
            return json.loads(done.stdout)
        except (subprocess.TimeoutExpired, subprocess.CalledProcessError) as exc:
            last_err = exc
            # 瞬时网络/限速失败统一退避重试
            time.sleep(2 * (attempt + 1))
    stderr = ""
    if isinstance(last_err, subprocess.CalledProcessError):
        stderr = (last_err.stderr or "").strip()
    raise RuntimeError(f"pubmed {' '.join(args)} failed after retries: {stderr[:200]}") from last_err


def search_ids(query: str, limit: int = 3) -> list[str]:
    time.sleep(SLEEP_BETWEEN)
    result = pubmed(["search", query, "--limit", str(limit)])
    return result.get("ids") or []


def fetch_article(pmid: str) -> dict:
    time.sleep(SLEEP_BETWEEN)
    articles = pubmed(["fetch", pmid])
    return articles[0] if articles else {}


def first_author_last(ref: dict) -> str:
    authors = ref.get("authors") or ""
    first = authors.split(",")[0].strip()
    # "Rama P" / "van der Worp HB" → 取最后一段作为姓(对 van der 需整体)
    parts = first.split()
    if not parts:
        return ""
    if parts[0].lower() in {"van", "von", "der", "de", "la", "van der", "van der"}:
        return " ".join(parts[:-1]) if len(parts) > 1 else parts[0]
    return parts[0]


def match_one(ref: dict) -> dict:
    number = ref["number"]
    result = {
        "number": number,
        "doi_in_ref": ref.get("doi", ""),
        "title_in_ref": ref.get("title", ""),
        "year_in_ref": ref.get("year", ""),
        "status": "not_found",
        "matched_by": "",
        "pmid": "",
        "article": None,
        "notes": "",
    }

    # 层1: DOI
    if ref.get("doi"):
        ids = search_ids(f"{ref['doi']}[DOI]", limit=1)
        if ids:
            art = fetch_article(ids[0])
            if art:
                result.update(status="matched", matched_by="doi", pmid=art.get("pmid", ""), article=art)
                result["notes"] = verify_consistency(ref, art)
                return result

    # 层2: 标题精确
    title = (ref.get("title") or "").strip()
    if title:
        ids = search_ids(f'"{title}"[Title]', limit=3)
        if not ids:
            # 层3: 标题前半 + 第一作者 + 年份
            words = re.findall(r"[A-Za-z0-9\-]+", title)
            fragment = " ".join(words[:8])
            author = first_author_last(ref)
            year = ref.get("year") or ""
            q_bits = [f'"{fragment}"[Title]']
            if author:
                q_bits.append(f"{author}[Author]")
            if year:
                q_bits.append(f"{year}[DP]")
            ids = search_ids(" AND ".join(q_bits), limit=3)
            if ids:
                result["matched_by"] = "title_author_year"
            else:
                # 层4: 放宽 — 只用标题片段(引号)
                ids = search_ids(f'"{fragment}"[Title]', limit=3)
                if ids:
                    result["matched_by"] = "title_fragment"
            if not ids and author and year:
                # 层5: 不用引号(短语索引未收录时引号检索会返回0)
                ids = search_ids(f"{fragment}[Title] AND {author}[Author] AND {year}[DP]", limit=3)
                if ids:
                    result["matched_by"] = "title_words_author_year"
        else:
            result["matched_by"] = "title"

        if ids:
            # 逐个验证年份一致, 取最佳
            best = None
            for pid in ids[:3]:
                art = fetch_article(pid)
                if not art:
                    continue
                if str(art.get("year", "")) == str(ref.get("year", "")):
                    best = art
                    break
                if best is None:
                    best = art
            if best:
                result.update(status="matched", pmid=best.get("pmid", ""), article=best)
                if not result["matched_by"]:
                    result["matched_by"] = "title"
                result["notes"] = verify_consistency(ref, best)
                return result

    return result


def normalize_title(text: str) -> str:
    """归一化标题用于比较: 小写、去标点、希腊字母/符号转写。"""
    t = (text or "").strip().lower().rstrip(".")
    repl = {
        "γ": "gamma ", "α": "alpha ", "β": "beta ", "δ": "delta ", "ε": "epsilon ",
        "−": "-", "–": "-", "—": "-", "'": "", "’": "", "“": "", "”": "",
        "μ": "u ", "µ": "u ",
    }
    for k, v in repl.items():
        t = t.replace(k, v)
    t = re.sub(r"[^a-z0-9]+", " ", t)
    return t.strip()


def verify_consistency(ref: dict, art: dict) -> str:
    """检查匹配结果与原文献条目的一致性, 返回备注。"""
    issues = []
    ref_year = str(ref.get("year") or "")
    art_year = str(art.get("year") or "")
    if ref_year and art_year and ref_year != art_year:
        issues.append(f"年份不一致 ref={ref_year} pubmed={art_year} (可能为在线优先/正式刊期差异)")
    ref_doi = (ref.get("doi") or "").lower()
    art_doi = (art.get("doi") or "").lower()
    if ref_doi and art_doi and ref_doi != art_doi:
        issues.append(f"DOI不一致 ref={ref_doi} pubmed={art_doi}")
    ref_title = normalize_title(ref.get("title") or "")
    art_title = normalize_title(art.get("title") or "")
    if ref_title and art_title and ref_title != art_title:
        rw_ = ref_title.split()
        aw_ = art_title.split()
        # 找到首个分歧词位置, 显示上下文窗口
        div = next((k for k, (a, b) in enumerate(zip(rw_, aw_)) if a != b), min(len(rw_), len(aw_)))
        common_ratio = div / max(1, min(len(rw_), len(aw_)))
        if common_ratio < 0.6:
            ctx_r = " ".join(rw_[max(0, div - 2): div + 5])
            ctx_a = " ".join(aw_[max(0, div - 2): div + 5])
            issues.append(f"标题差异(第{div + 1}词起) ref=…{ctx_r}… pubmed=…{ctx_a}…")
    return "; ".join(issues)


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    refs = json.loads(IN_JSON.read_text(encoding="utf-8"))
    print(f"待匹配参考文献: {len(refs)} 条")

    results = []
    matched = 0
    t0 = time.time()
    for i, ref in enumerate(refs, 1):
        try:
            res = match_one(ref)
        except Exception as exc:  # 单条失败不中断
            res = {
                "number": ref["number"],
                "doi_in_ref": ref.get("doi", ""),
                "title_in_ref": ref.get("title", ""),
                "year_in_ref": ref.get("year", ""),
                "status": "error",
                "matched_by": "",
                "pmid": "",
                "article": None,
                "notes": str(exc)[:200],
            }
        if res["status"] == "matched":
            matched += 1
        results.append(res)
        flag = "OK " if res["status"] == "matched" else "MISS"
        print(f"[{i}/{len(refs)}] {flag} #{res['number']} via {res['matched_by'] or '-'} {res['title_in_ref'][:55]}")

        # 每 10 条落盘一次
        if i % 10 == 0:
            OUT_JSON.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")

    OUT_JSON.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    elapsed = time.time() - t0
    print(f"\n完成: 匹配 {matched}/{len(refs)}, 耗时 {elapsed:.0f}s")
    print(f"结果: {OUT_JSON}")
    misses = [r for r in results if r["status"] != "matched"]
    if misses:
        print(f"未匹配 {len(misses)} 条:")
        for r in misses:
            print(f"  #{r['number']} [{r['status']}] {r['title_in_ref'][:70]}")
    warn = [r for r in results if r["status"] == "matched" and r["notes"]]
    if warn:
        print(f"\n一致性警告 {len(warn)} 条:")
        for r in warn:
            print(f"  #{r['number']}: {r['notes']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
