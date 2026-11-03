"""从 Corneal_Models_Formal_Manuscript.docx 提取参考文献列表。

输出: outputs/AMEM_20261103/references_extracted.json
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from docx import Document

DOCX = Path(
    r"F:\我的坚果云\2、工作文档\写作\AMEM_Submission_Package_20261102_Siyu_He"
    r"\01_Upload_Files\Corneal_Models_Formal_Manuscript.docx"
)
OUT_DIR = Path(r"F:\Github\01_Projects\Ref\outputs\AMEM_20261103")
OUT_JSON = OUT_DIR / "references_extracted.json"

DOI_RE = re.compile(r"doi:\s*(10\.\S+)", re.IGNORECASE)
YEAR_RE = re.compile(r"\b(19|20)\d{2}\b")
NUM_PREFIX_RE = re.compile(r"^(\d+)\.\s+")


def clean_doi(raw: str) -> str:
    doi = raw.strip().rstrip(".;,")
    return doi.lower()


def split_reference(text: str) -> dict:
    """拆分一条编号参考文献。"""
    m = NUM_PREFIX_RE.match(text)
    number = int(m.group(1)) if m else None
    body = text[m.end():] if m else text

    doi = ""
    dm = DOI_RE.search(body)
    if dm:
        doi = clean_doi(dm.group(1))
        body_wo_doi = body[: dm.start()].strip()
    else:
        body_wo_doi = body.rstrip()

    # 年份: 期刊卷期模式如 "N Engl J Med. 2010;363(2):147-155."
    year = ""
    ym = re.search(r"\.\s*((?:19|20)\d{2})\s*;", body_wo_doi)
    if ym:
        year = ym.group(1)
        head = body_wo_doi[: ym.start()]
    else:
        years = re.findall(r"\b(?:19|20)\d{2}\b", body_wo_doi)
        year = years[-1] if years else ""
        head = body_wo_doi

    # head = "Authors. Title. Journal"  (可能缺句号)
    # 作者段: 第一个 ". " 之前; 标题: 之后到 ". " 再之后为期刊(若有)
    parts = re.split(r"\.\s+", head)
    authors = parts[0] if parts else ""
    title = ""
    journal = ""
    if len(parts) >= 3:
        # 找出哪一段是标题: 通常是最长且不含 "et al" 结尾的段
        # 常规: authors, title, journal
        title = parts[1]
        journal = ". ".join(parts[2:]).strip()
    elif len(parts) == 2:
        # 无法区分标题与期刊时, 整段当作标题(后续 PubMed 标题搜索会兜底)
        title = parts[1]
    return {
        "number": number,
        "raw": text,
        "authors": authors,
        "title": title,
        "journal": journal,
        "year": year,
        "doi": doi,
    }


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    doc = Document(str(DOCX))

    start = None
    for i, para in enumerate(doc.paragraphs):
        if para.text.strip() == "References" and (para.style or "").name.startswith("Heading"):
            start = i
            break
    if start is None:
        print("ERROR: 未找到 References 标题", file=sys.stderr)
        return 1

    refs = []
    for para in doc.paragraphs[start + 1:]:
        text = para.text.strip()
        if not text:
            continue
        if not NUM_PREFIX_RE.match(text):
            # 参考文献区内的非编号段落(续行或说明), 附到上一条
            if refs:
                refs[-1]["raw"] += " " + text
            continue
        refs.append(split_reference(text))

    # 重新解析被续行拼接的条目
    refs = [split_reference(r["raw"]) for r in refs]

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(refs, f, ensure_ascii=False, indent=2)

    with_doi = sum(1 for r in refs if r["doi"])
    with_year = sum(1 for r in refs if r["year"])
    print(f"提取参考文献: {len(refs)} 条")
    print(f"含 DOI: {with_doi} 条, 含年份: {with_year} 条")
    print(f"已保存: {OUT_JSON}")
    # 抽样检查
    for r in refs[:3] + refs[-2:]:
        print(f"  [{r['number']}] doi={r['doi'] or '-'} year={r['year'] or '-'} title={r['title'][:60]!r}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
