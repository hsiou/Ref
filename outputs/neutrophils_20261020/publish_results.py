"""Apply the reviewed additive collection plan, verify, then publish artifacts."""
import argparse
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import shutil
import time
import urllib.error
import urllib.parse
import urllib.request

from verify_artifacts import verify

ROOT = Path(__file__).resolve().parent
WORKSPACE = ROOT.parents[1]
VAULT = Path(r"F:\我的坚果云\Writing")
DEST = VAULT / "wiki" / "200｜科研工作" / "202｜论文阅读与思考" / "中性粒细胞亚群整理_2026-10-20"
SOURCE_TASK = VAULT / "wiki" / "900｜material" / "Codex_Next.md"
ARCHIVE = VAULT / "wiki" / "900｜material" / "archive" / "command"
MEMORY = Path.home() / ".codex" / "memories" / "neutrophil-literature-lessons.md"
PLAN = json.loads((ROOT / "collection_plan.json").read_text(encoding="utf-8"))
LIBRARY_ID = os.environ.get("ZOTERO_LIBRARY_ID")
API_KEY = os.environ.get("ZOTERO_API_KEY")
BASE = f"https://api.zotero.org/users/{LIBRARY_ID}"
LOCAL = "http://127.0.0.1:23119/api/users/0"

def save(name, value):
    (ROOT / name).write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")

def request(url, method="GET", payload=None, version=None):
    headers = {"Zotero-API-Version": "3", "Content-Type": "application/json"}
    if url.startswith(BASE):
        headers["Zotero-API-Key"] = API_KEY
    if version is not None:
        headers["If-Unmodified-Since-Version"] = str(version)
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(url, headers=headers, data=data, method=method)
    with urllib.request.urlopen(req, timeout=30) as resp:
        raw = resp.read()
        return json.loads(raw.decode("utf-8")) if raw else None

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def append_once(path, marker, text):
    existing = path.read_text(encoding="utf-8") if path.exists() else ""
    if marker not in existing:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as output:
            output.write("\n" + text.strip() + "\n")

def apply():
    assert LIBRARY_ID and API_KEY
    original_task = SOURCE_TASK.read_bytes()
    original_task_hash = sha(SOURCE_TASK)
    expected_source = {r["key"] for r in json.loads((ROOT / "live_source_items.json").read_text(encoding="utf-8"))}
    local_source = request(LOCAL + f"/collections/{PLAN['source_key']}/items/top?limit=100")
    remote_source = request(BASE + f"/collections/{PLAN['source_key']}/items/top?limit=100")
    assert {r["key"] for r in local_source} == expected_source == {r["key"] for r in remote_source}, "Source membership changed: re-screen before writing"
    assert all(str(r["library"]["id"]) == str(LIBRARY_ID) for r in local_source), "Local and remote libraries differ"
    assert set(PLAN["item_keys"]) <= expected_source
    collections = request(BASE + "/collections?limit=100")
    matches = [r for r in collections if r["data"]["name"] == PLAN["name"] and r["data"].get("parentCollection") == PLAN["parent_key"]]
    assert len(matches) <= 1
    created = not matches
    if matches:
        collection_key = matches[0]["key"]
    else:
        result = request(BASE + "/collections", "POST", [{"name": PLAN["name"], "parentCollection": PLAN["parent_key"]}])
        save("collection_create_response.json", result)
        assert not result.get("failed"), result
        collection_key = next(iter(result["success"].values()))
    save("collection_target.json", {"key": collection_key, "created": created, **PLAN})
    print("Collection:", collection_key, flush=True)
    before = []
    for key in PLAN["item_keys"]:
        current = request(BASE + "/items/" + key)
        before.append({"key": key, "version": current["version"], "collections": current["data"].get("collections", [])})
    save("item_collections_before.json", before)
    for index, row in enumerate(before, start=1):
        key = row["key"]
        if collection_key in row["collections"]:
            continue
        memberships = [*row["collections"], collection_key]
        try:
            request(BASE + "/items/" + key, "PATCH", {"collections": memberships}, row["version"])
        except urllib.error.HTTPError as exc:
            if exc.code != 412:
                raise
            fresh = request(BASE + "/items/" + key)
            memberships = list(dict.fromkeys([*fresh["data"].get("collections", []), collection_key]))
            request(BASE + "/items/" + key, "PATCH", {"collections": memberships}, fresh["version"])
        print(f"Added {index}/{len(before)}: {key}", flush=True)
    target = request(BASE + "/collections/" + collection_key)
    target_items = request(BASE + f"/collections/{collection_key}/items/top?limit=100")
    target_keys = {r["key"] for r in target_items}
    assert set(PLAN["item_keys"]) <= target_keys
    if created:
        assert target_keys == set(PLAN["item_keys"])
    assert target["data"]["parentCollection"] == PLAN["parent_key"]
    by_key = {r["key"]: r for r in target_items}
    assert all(set(r["collections"]) <= set(by_key[r["key"]]["data"]["collections"]) for r in before)
    after_source = request(BASE + f"/collections/{PLAN['source_key']}/items/top?limit=100")
    assert {r["key"] for r in after_source} == expected_source
    local_keys = set()
    for attempt in range(10):
        try:
            local_items = request(LOCAL + f"/collections/{collection_key}/items/top?limit=100")
            local_keys = {r["key"] for r in local_items}
            if set(PLAN["item_keys"]) <= local_keys:
                break
        except urllib.error.HTTPError as exc:
            if exc.code != 404:
                raise
        if attempt < 9:
            time.sleep(4)
    result = {"collection_key": collection_key, "collection_name": PLAN["name"], "parent_key": PLAN["parent_key"], "created": created, "remote_verified_count": len(target_keys), "remote_keys": sorted(target_keys), "source_count_preserved": len(expected_source), "old_memberships_preserved": True, "local_sync_verified": set(PLAN["item_keys"]) <= local_keys, "local_verified_count": len(local_keys), "artifact_checks_passed": True}
    save("verification.json", result)
    print("Collection verified. Local sync:", result["local_sync_verified"], flush=True)
    stamp = datetime.now().astimezone()
    completion_text = "\n## 实际写入及验证结果\n\n" + f"- 完成时间：{stamp.isoformat(timespec='seconds')}。\n- Zotero 分类：Immunity / {PLAN['name']}，key `{collection_key}`。\n- 已回读核对同步库分类：{len(target_keys)} 篇，计划成员全部存在。\n- 原目标分类仍为 {len(expected_source)} 篇，既有分类关联全部保留。\n- 桌面本地同步核对：{'已验证 22 篇全部可见' if result['local_sync_verified'] else '尚未在本地实时 API 看到全部成员，需要 Zotero 完成同步'}。\n- 报告文件、引用、筛选计数和表格检查均通过；三篇全文阅读缺口已明确披露。\n"
    log_path = ROOT / "工作日志.md"
    log = log_path.read_text(encoding="utf-8")
    if "## 实际写入及验证结果" not in log:
        log_path.write_text(log + completion_text, encoding="utf-8")
    for name, marker, contents in learning_entries(stamp):
        append_once(WORKSPACE / ".learnings" / name, marker, contents)
    memory_text = """# Zotero 文献整理与标志物报告经验

- Windows 读取中文任务、知识库和 JSON 时显式使用 UTF-8；多行或嵌套引号的研究脚本写成 .py 文件后执行。
- Zotero 运行时，先用本地实时 API 核实分类层级与成员；初始 SQLite 快照与实时状态不一致时不要据此移动分类。
- CLI Bridge 已安装不代表可用。检查插件 active/appDisabled 和 HTTP 端点，避免向运行中的 Zotero 数据库直接写入。
- 优先本地能力。确需使用已授权的同步库接口时，先比较用户库 ID、分类 key 和完整成员 key 集合；仅添加关联、保留旧关联、使用版本条件，并同时检查远端与本地同步结果。用户明确限定本地时不得擅自改走云端。
- 作者、DOI 和年份从权威元数据核对。作者不能凭印象补写；网络发表年与正式卷期年可以不同。
- 中性粒细胞报告区分成熟度、位置、功能状态。CXCR4、CD62L、Siglec-F 等均依赖背景；IFIT1/PIM1/S100A9/TGM2 的胞内验证与活细胞分选分开；有功能机制不等于有可分选独立亚群。
- 全文不可得时明确标为摘要证据，不补写分选阈值和未读的补充方法。
"""
    append_once(MEMORY, "# Zotero 文献整理与标志物报告经验", memory_text)
    DEST.mkdir(parents=True, exist_ok=True)
    names = ["中性粒细胞亚群标志物与功能报告.md", "文献筛选清单.md", "工作日志.md", "任务计划与文件映射.md", "screening.json", "verification.json", "artifact_checks.json"]
    for name in names:
        destination = DEST / name
        if destination.exists() and sha(destination) != sha(ROOT / name):
            raise RuntimeError(f"A different destination file already exists: {destination}")
        shutil.copy2(ROOT / name, destination)
        assert sha(ROOT / name) == sha(destination)
    ARCHIVE.mkdir(parents=True, exist_ok=True)
    archive_path = ARCHIVE / ("Complete_" + stamp.strftime("%Y-%m-%d %H-%M-%S") + "_中性粒细胞亚群整理.md")
    assert not archive_path.exists()
    archived = original_task.decode("utf-8-sig").rstrip() + "\n\n---\n\n" + log_path.read_text(encoding="utf-8")
    archived += "\n## 知识库成果\n\n- [中性粒细胞亚群标志物与功能报告](" + str(DEST / names[0]).replace("\\", "/") + ")\n- [文献筛选清单](" + str(DEST / names[1]).replace("\\", "/") + ")\n"
    appended = archived[len(original_task.decode("utf-8-sig").rstrip()):]
    archive_path.write_bytes(original_task + appended.encode("utf-8"))
    assert archive_path.read_bytes().startswith(original_task)
    assert sha(SOURCE_TASK) == original_task_hash
    result.update({"report_path": str(DEST / names[0]), "screening_path": str(DEST / names[1]), "archive_path": str(archive_path), "copied_files_verified": names, "original_task_unchanged": True, "memory_path": str(MEMORY), "completed_at": stamp.isoformat(timespec="seconds")})
    save("verification.json", result)
    shutil.copy2(ROOT / "verification.json", DEST / "verification.json")
    print(json.dumps(result, ensure_ascii=False, indent=2), flush=True)

def learning_entries(stamp):
    date = stamp.isoformat(timespec="seconds")
    records = [
        ("ERRORS.md", "ERR-20261020-001", "UTF-8 与命令引号", "默认 Get-Content 显示乱码；一次 Python -c 嵌套引号失败；一次 rg 路径通配符失败。", "显式 UTF-8、脚本文件和 Path.glob/-g。", "任务原文读取成功，45 篇检索脚本运行完成，报告校验通过。"),
        ("ERRORS.md", "ERR-20261020-002", "Zotero Bridge 与界面访问", "插件 appDisabled=true，Bridge 返回 404；Computer Use 的 Zotero 应用授权超时。", "保留应用设置，停止 UI 操作；只读接口核实同一库后按已授权方案使用官方 API 添加分类。", "本地读取成功，分类实际写入和成员回读结果见 verification.json；没有绕过 UI 授权或直写 SQLite。"),
        ("ERRORS.md", "ERR-20261020-003", "全文获取与证据分级", "部分 PMC XML 不可得，ScienceDirect 页面返回 403。", "使用用户库中已有文本索引；确实缺全文的三篇明确降为摘要。", "22 篇纳入记录中 19 篇有全文文本，三篇缺口在筛选表及报告中逐一标明。"),
        ("ERRORS.md", "ERR-20261020-004", "草稿作者核对", "草稿中两篇作者简称凭印象误写。", "用精确 DOI 的 Europe PMC authorString 核对，改为 Volberding 与 Zhu。", "最终报告已修正并通过作者及 DOI 检查，错误未进入交付稿。"),
    ]
    for filename, marker, title, summary, fix, verification in records:
        yield filename, marker, f"## [{marker}] {title}\n\n**Logged**: {date}\n**Priority**: medium\n**Status**: resolved\n**Area**: tools\n\n### Summary\n{summary}\n\n### Fix\n{fix}\n\n### Verification\n{verification}\n\n### Metadata\n- Related Files: outputs/neutrophils_20261020/\n- Tags: zotero, literature, verification\n"
    marker = "LRN-20261020-001"
    yield "LEARNINGS.md", marker, f"## [{marker}] 实时分类与亚群证据分级\n\n**Logged**: {date}\n**Priority**: high\n**Status**: promoted\n**Area**: workflow\n\n### Summary\n运行中的 Zotero 以实时 API 复核来源；中性粒细胞标志物必须与物种、组织、成熟度和实测功能配套。\n\n### Lesson\n数据库快照不能独立决定分类位置。全文、摘要、综述和原始实验分别标记；胞内标志物不能当作活细胞表面分选方案；作者不能凭记忆填写。\n\n### Evidence\n45 篇实时来源与初始候选 key 一致，筛选 22 篇；报告及分类成员检查通过，详见 outputs/neutrophils_20261020/verification.json。\n\n### Metadata\n- Source: verification\n- Tags: zotero, realtime-api, neutrophils, evidence\n"

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    verify()
    if args.apply:
        apply()
    else:
        print(json.dumps({"mode": "review_only", "collection_plan": PLAN, "report_destination": str(DEST), "archive_directory": str(ARCHIVE), "memory_file": str(MEMORY)}, ensure_ascii=False, indent=2))
