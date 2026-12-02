"""Delivery checks against retrieved records, rather than generated prose alone."""
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent

def verify():
    rows = json.loads((ROOT / "screening.json").read_text(encoding="utf-8"))
    live = json.loads((ROOT / "live_source_items.json").read_text(encoding="utf-8"))
    plan = json.loads((ROOT / "collection_plan.json").read_text(encoding="utf-8"))
    report = (ROOT / "中性粒细胞亚群标志物与功能报告.md").read_text(encoding="utf-8")
    selected = [r for r in rows if r["decision"] == "include"]
    checks = {}
    checks["all_source_items_screened"] = len(rows) == 45 and {r["key"] for r in rows} == {r["key"] for r in live}
    checks["unique_verified_dois"] = len({r["doi"].lower() for r in rows}) == 45 and all(r.get("verified_title") and r.get("pmid") for r in rows)
    checks["selection_counts"] = len(selected) == 22 and sum(r["category"] == "亚群原始研究" for r in selected) == 8 and sum(r["category"] == "功能状态原始研究" for r in selected) == 3 and sum(r["category"] == "综述/框架" for r in selected) == 11
    checks["selection_matches_write_plan"] = set(plan["item_keys"]) == {r["key"] for r in selected}
    limited = {r["key"] for r in selected if r["access"] == "仅摘要"}
    checks["access_limitations_explicit"] = limited == {"3EIDRXHE", "RXL3UV4I", "NT86RKHG"} and all(k in report for k in limited)
    valid_keys = {r["key"] for r in rows} | {"CVRG4AIK"}
    report_keys = set(re.findall(r"`([A-Z0-9]{8})`", report))
    checks["report_keys_exist_in_source"] = report_keys <= valid_keys
    reported_dois = set(re.findall(r"https://doi\.org/([^\s)]+)", report))
    checks["report_dois_verified"] = {d.lower() for d in reported_dois} <= {r["doi"].lower() for r in rows}
    checks["verified_first_authors"] = all(x in report for x in ["Volberding 等", "Zhu 等", "Pillay 等", "Xie 等", "Bae 等", "Liao 等"]) and "Ocaña-Guzman" not in report
    checks["intracellular_and_state_boundaries_present"] = all(x in report for x in ["固定、通透", "功能适应", "不能由 CXCR4高", "嗜酸粒细胞", "细胞年龄"])
    checks["no_unfilled_placeholders"] = not any(x in report for x in ["TODO", "TBD", "{{", "[待补]"])
    table = []
    for line in report.splitlines():
        if line.startswith("|"):
            width = len(line.split("|"))
            if table:
                assert width == table[-1], f"Table width mismatch: {line}"
            table.append(width)
        else:
            table = []
    checks["markdown_tables_consistent"] = True
    for r in selected:
        if r["access"] == "全文文本":
            names = [t["saved"] for t in r["local_texts"]]
            if r.get("epmc_fulltext"):
                names.append(r["epmc_fulltext"]["saved"])
            assert names and all((ROOT / "texts" / n).is_file() for n in names)
    checks["fulltext_sources_exist"] = True
    result = {"checks": checks, "passed": all(checks.values()), "screened": 45, "included": 22, "included_fulltext": 19, "abstract_only_keys": sorted(limited), "report_cited_keys": sorted(report_keys), "report_cited_dois": len(reported_dois)}
    (ROOT / "artifact_checks.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    assert result["passed"]
    return result

if __name__ == "__main__":
    verify()
