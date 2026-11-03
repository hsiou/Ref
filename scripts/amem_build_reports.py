"""生成 AMEM 匹配清单与未匹配文献报告。

输入: references_extracted.json, pubmed_match_results.json, zotero_add_log.json
输出:
  outputs/AMEM_20261103/AMEM_匹配文献清单.md
  outputs/AMEM_20261103/AMEM_未匹配文献报告.md
"""
from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path

OUT_DIR = Path(r"F:\Github\01_Projects\Ref\outputs\AMEM_20261103")
REFS_JSON = OUT_DIR / "references_extracted.json"
MATCH_JSON = OUT_DIR / "pubmed_match_results.json"
ZOT_LOG = OUT_DIR / "zotero_add_log.json"
MATCHED_MD = OUT_DIR / "AMEM_匹配文献清单.md"
UNMATCHED_MD = OUT_DIR / "AMEM_未匹配文献报告.md"


def load(path: Path, default):
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return default


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    refs = load(REFS_JSON, [])
    matches = load(MATCH_JSON, [])
    zlog = load(ZOT_LOG, {})

    by_num = {m["number"]: m for m in matches}
    matched = [m for m in matches if m["status"] == "matched"]
    unmatched = [m for m in matches if m["status"] != "matched"]
    warned = [m for m in matched if m.get("notes")]

    now = datetime.now().strftime("%Y-%m-%d %H:%M")

    # ── 匹配清单 ──
    lines = [
        "# AMEM 手稿参考文献 — PubMed 匹配清单",
        "",
        f"- 生成时间: {now}",
        f"- 来源文档: `Corneal_Models_Formal_Manuscript.docx`",
        f"- 参考文献总数: **{len(refs)}**",
        f"- PubMed 匹配成功: **{len(matched)}**",
        f"- 未匹配: **{len(unmatched)}**",
        f"- Zotero 目标集合: `AMEM`",
    ]
    if zlog:
        lines += [
            "",
            "## Zotero 写入结果",
            "",
            f"- 新建条目: {len(zlog.get('created', []))}",
            f"- 库中已有 → 挂接到 AMEM: {len(zlog.get('attached') or zlog.get('attached_existing', []))}",
            f"- 本就在 AMEM 集合: {len(zlog.get('already') or zlog.get('already_in_collection', []))}",
            f"- 失败: {len(zlog.get('failed', []))}",
        ]
    lines += ["", "## 逐条匹配结果", "", "| # | PMID | 匹配方式 | 年份 | 标题 | 备注 |", "|---|------|----------|------|------|------|"]
    for m in sorted(matches, key=lambda x: x["number"] or 0):
        if m["status"] != "matched":
            continue
        art = m.get("article") or {}
        title = (art.get("title") or m.get("title_in_ref") or "").replace("|", "/")
        note = m.get("notes") or ""
        lines.append(
            f"| {m['number']} | {m.get('pmid','')} | {m.get('matched_by','')} | "
            f"{art.get('year','')} | {title[:90]} | {note} |"
        )
    if warned:
        lines += ["", "## 一致性警告（匹配成功但与原文条目有差异）", ""]
        for m in warned:
            lines.append(f"- #{m['number']}: {m['notes']}")
    MATCHED_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"已写出: {MATCHED_MD}")

    # ── 未匹配报告 ──
    ref_by_num = {r["number"]: r for r in refs}
    ulines = [
        "# AMEM 手稿参考文献 — PubMed 未匹配报告",
        "",
        f"- 生成时间: {now}",
        f"- 来源文档: `Corneal_Models_Formal_Manuscript.docx`",
        f"- 参考文献总数: {len(refs)}；PubMed 未匹配: **{len(unmatched)}**",
        "",
        "## 说明",
        "",
        "匹配采用分层策略：DOI 精确检索 → 标题精确检索 → 标题片段+第一作者+年份 → 标题片段放宽。",
        "以下条目在以上全部层级均未在 PubMed 中检索到，或检索出错。未匹配不代表文献不存在，",
        "可能原因包括：非 PubMed 收录期刊、文献类型不在 PubMed 范围（如书籍/网页/预印本）、",
        "或原文条目信息（标题/期刊/年份）与 PubMed 记录存在出入。",
        "",
    ]
    if unmatched:
        ulines += ["## 未匹配条目明细", ""]
        for m in sorted(unmatched, key=lambda x: x["number"] or 0):
            r = ref_by_num.get(m["number"], {})
            ulines += [
                f"### #{m['number']}（状态: {m['status']}）",
                "",
                f"- 原文条目: {r.get('raw', m.get('title_in_ref',''))}",
                f"- 标题: {m.get('title_in_ref','')}",
                f"- 作者: {r.get('authors','')}",
                f"- 期刊: {r.get('journal','')} ({m.get('year_in_ref','')})",
                f"- DOI: {m.get('doi_in_ref') or '（无）'}",
                f"- 错误/备注: {m.get('notes') or '（无）'}",
                "",
            ]
    else:
        ulines += ["**全部参考文献均已在 PubMed 中匹配成功，无未匹配条目。**", ""]

    ulines += [
        "## 建议后续动作",
        "",
        "1. 对未匹配条目，可用标题在 PubMed 网页端人工复核；",
        "2. 若确认不在 PubMed，检查是否为 Scopus/Web of Science 专属收录期刊；",
        "3. 若为预印本/书籍章节，按对应文献类型手工录入 Zotero `AMEM` 集合。",
        "",
    ]
    UNMATCHED_MD.write_text("\n".join(ulines) + "\n", encoding="utf-8")
    print(f"已写出: {UNMATCHED_MD}")
    print(f"匹配 {len(matched)}/{len(matches)}，未匹配 {len(unmatched)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
