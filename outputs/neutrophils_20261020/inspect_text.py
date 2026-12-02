import argparse
import json
from pathlib import Path
import re

parser = argparse.ArgumentParser()
parser.add_argument("key")
parser.add_argument("pattern")
parser.add_argument("--context", type=int, default=450)
parser.add_argument("--limit", type=int, default=12)
args = parser.parse_args()
root = Path(__file__).resolve().parent
paths = list((root / "texts").glob(args.key + "*fulltext.txt")) or list((root / "texts").glob(args.key + "*local.txt"))
if not paths:
    records = json.loads((root / "retrieval_manifest.json").read_text(encoding="utf-8"))
    print(next(r for r in records if r["key"] == args.key).get("abstract", "No text"))
    raise SystemExit()
path = max(paths, key=lambda p: p.stat().st_size)
raw = path.read_text(encoding="utf-8")
text = re.sub(r"\s+", " ", raw)
end = 0
count = 0
print("SOURCE:", path.name)
for match in re.finditer(args.pattern, text, re.I):
    start = max(0, match.start() - args.context)
    if match.start() < end:
        continue
    end = min(len(text), match.end() + args.context)
    print(f"\n[characters {start}-{end}]\n" + text[start:end])
    count += 1
    if count >= args.limit:
        break
