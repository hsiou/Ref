import json
from pathlib import Path
import re

root = Path(__file__).resolve().parent
records = json.loads((root / "screening.json").read_text(encoding="utf-8"))
report = []
pattern = r"(?i)(?:CD177|LOX.?1|low.density|N1.{0,10}N2|N2.{0,10}N1|maturation.{0,30}local|functional.{0,10}heterogeneity|repair.{0,25}phenotype|phenotype.{0,25}repair|CXCR4.{0,20}CXCR2|CXCR2.{0,20}CXCR4|subpopulations|subsets)"
for row in records:
    if row["decision"] != "include" or row["category"] != "综述/框架":
        continue
    paths = list((root / "texts").glob(row["key"] + "*fulltext.txt")) or list((root / "texts").glob(row["key"] + "*local.txt"))
    paragraphs = []
    if paths:
        path = max(paths, key=lambda p: p.stat().st_size)
        text = re.sub(r"\s+", " ", path.read_text(encoding="utf-8"))
        end = 1800
        for match in re.finditer(pattern, text):
            if match.start() < end:
                continue
            start = max(0, match.start()-170)
            end = match.end()+450
            paragraphs.append({"position": start, "text": text[start:end]})
            if len(paragraphs) == 2:
                break
        source = path.name
    else:
        source = "verified_abstract"
        paragraphs = [{"text": re.sub("<[^>]+>", "", row.get("abstract", ""))}]
    report.append({"key": row["key"], "source": source, "passages": paragraphs})
    print("\n", row["key"], row["title"], "\n", "\n".join(p["text"] for p in paragraphs))
(root / "review_passages.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
