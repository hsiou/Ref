"""修复 pubmed_match_results.json 中未匹配/出错的条目, 并刷新一致性备注。

- status != matched 的条目: 重新执行分层匹配(含新增无引号兜底层)
- status == matched 的条目: 仅用已存 article 重新计算一致性备注(无网络)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import amem_pubmed_match as m  # noqa: E402

MATCH_JSON = Path(r"F:\Github\01_Projects\Ref\outputs\AMEM_20261103\pubmed_match_results.json")
REFS_JSON = Path(r"F:\Github\01_Projects\Ref\outputs\AMEM_20261103\references_extracted.json")


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    results = json.loads(MATCH_JSON.read_text(encoding="utf-8"))
    refs = {r["number"]: r for r in json.loads(REFS_JSON.read_text(encoding="utf-8"))}

    # 1) 刷新已匹配条目的一致性备注
    for res in results:
        if res["status"] == "matched" and res.get("article"):
            res["notes"] = m.verify_consistency(refs[res["number"]], res["article"])

    # 2) 重跑未匹配条目
    misses = [r for r in results if r["status"] != "matched"]
    print(f"待修复: {len(misses)} 条")
    for res in misses:
        ref = refs[res["number"]]
        print(f"  重试 #{res['number']} (原状态 {res['status']}): {ref['title'][:60]}")
        try:
            new = m.match_one(ref)
            if new["status"] == "matched":
                res.update(new)
                print(f"    -> OK via {res['matched_by']} PMID {res['pmid']}")
            else:
                res["status"] = new["status"]
                res["notes"] = new.get("notes") or res.get("notes") or ""
                print(f"    -> 仍为 {res['status']}")
        except Exception as exc:
            res["status"] = "error"
            res["notes"] = str(exc)[:200]
            print(f"    -> error: {str(exc)[:100]}")

    MATCH_JSON.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    matched = sum(1 for r in results if r["status"] == "matched")
    print(f"\n最终匹配: {matched}/{len(results)}")
    for r in results:
        if r["status"] != "matched":
            print(f"  MISS #{r['number']} [{r['status']}] {r['title_in_ref'][:70]}")
    warns = [r for r in results if r["status"] == "matched" and r.get("notes")]
    print(f"一致性备注: {len(warns)} 条")
    for r in warns:
        print(f"  #{r['number']}: {r['notes'][:120]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
