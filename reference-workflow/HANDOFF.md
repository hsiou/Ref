# Reference Workflow Handoff

## Completed

- Built `pubmed-cli` into `F:\GitHub\01_Projects\Ref\pubmed-cli\bin\pubmed.exe`.
- Wrote Zotero user environment variables for API, library ID, local mode, SQLite path, and Word DLL path.
- Enabled Zotero local API by setting `extensions.zotero.httpServer.localAPI.enabled=true`; original `prefs.js` was backed up with a `codex-backup` suffix.
- Added `ref_workflow.py`, a lightweight PubMed-to-Zotero workflow.
- Added unit tests covering identifier detection, DOI normalization, PubMed-to-Zotero mapping, DOI duplicate detection, Windows-safe JSON output, batch reference extraction, PubMed-only summaries, and PMID fallback duplicate detection.
- Added batch input support for UTF-8 Markdown/text files containing PubMed links or DOIs.
- Added `--pubmed-only` mode so reference authenticity can be checked before Zotero reads/writes.
- Fixed duplicate detection for no-DOI records: empty DOI no longer matches, and PMID is used as a fallback.
- Verified Zotero Web API read access and item template access.
- Verified PubMed DOI lookup and fetch with DOI `10.1038/nature12373`.
- Verified Web API write to Zotero and fixed duplicate detection after a test exposed a real problem.
- Verified Zotero local API now returns local library items.
- Verified `zotero-word-mcp` can insert native citation and bibliography fields into a temporary Word document.
- Verified Zotero Word Refresh resolves placeholders into real citation and bibliography text after local API was enabled.
- Verified the provided manual-reference manuscript copy has 54 Zotero-native fields recognized by the official Word integration DLL.
- Verified the provided no-Zotero-field manuscript copy starts with 0 recognized fields.
- Inserted a Zotero citation and bibliography into a manuscript copy with `zotero-word-mcp`; Zotero Refresh resolved both placeholders.
- Exported the tested manuscript copy to PDF through Word and confirmed the inserted citation text and DOI appear in the visible output.
- Configured `endnote-mcp` with the provided EndNote XML export and PDF directory.
- Indexed 3,568 EndNote references in metadata-only mode; 1,454 records have PDF attachments available for optional full-text indexing.
- Fixed `endnote-mcp` config read/write to use UTF-8 so Windows Chinese paths work.
- Created `endnote_to_zotero.py` script for migrating EndNote collections to Zotero.
- Created `utils/` module with `EndNoteReader`, `ZoteroClient`, and `BibTeXConverter` classes.
- Successfully migrated "文集/李志杰教授" (30 records) to Zotero "同事/李志杰" collection.
- Successfully migrated "真菌免疫" (3 records) to Zotero "同事/真菌免疫" collection as verification test.
- Documented 10 technical errors in `docs/endnote_migration_errors.md`.
- Logged 8 errors and 7 learnings in `.learnings/` directory using self-improvement skill.
- 2026-11-03 AMEM 手稿文献入库（`Zcode_Next 3.md` 任务）:
  - 用 python-docx 从 `Corneal_Models_Formal_Manuscript.docx` 提取 114 条参考文献（`scripts/amem_extract_refs.py`）。
  - PubMed 分层匹配（DOI→标题→标题词+作者+年份，`scripts/amem_pubmed_match.py` + `scripts/amem_repair_misses.py`）：**114/114 全部匹配**。
  - Zotero 新建顶层集合 `AMEM`（key `WEGTMB49`），写入 114 条：新建 103 + 挂接库中已有 11，失败 0（`scripts/amem_add_to_zotero.py`，530s）。
  - 报告：`outputs/AMEM_20261103/AMEM_匹配文献清单.md`、`AMEM_未匹配文献报告.md`（0 条未匹配）。
  - 归档：`900｜material/archive/command/Complete_20261103 1003_AMEM文献匹配与入库.md`。
  - 新增教训：ref_workflow 全库翻页查重在跨境链路 chunked 停滞挂死（见 `.learnings/ERR-20261103-004`、`LRN-20261103-001`）；Zotero 查重一律用 q=DOI 小响应 + 线程级硬超时。

## Current Known Test Artifacts

- Zotero test items were created with tags `_MCP-test-to-delete`, `codex-workflow-test`, and `codex-manuscript-test`.
- These can be found in Zotero by tag and moved to Trash after inspection.
- Temporary Word smoke-test documents were created under `artifacts/`; this folder is ignored by Git.
- Current manuscript test artifacts:
  - `F:\GitHub\01_Projects\Ref\reference-workflow\artifacts\word\no_refs_working_copy.docx`
  - `F:\GitHub\01_Projects\Ref\reference-workflow\artifacts\word\manual_refs_comparison_copy.docx`
  - `F:\GitHub\01_Projects\Ref\reference-workflow\artifacts\word\no_refs_working_copy.pdf`

## Remaining

- `endnote-mcp` metadata indexing works. PDF full-text indexing was intentionally skipped because the library has 1,486 PDFs and full extraction can take much longer.
- `S_neutrophils.md` contains 8 PubMed URLs that were all verified through PubMed. Two other list entries use PMC/Nature links rather than direct PubMed links, so they are not picked up by the current PubMed-link extractor.
- `zotero-word-mcp` commands should set `PYTHONIOENCODING=utf-8` on Windows; otherwise printing field payloads can fail on GBK console encoding.
- The dedicated DOCX renderer could not run because LibreOffice/`soffice` is not installed or not on PATH. Word's own PDF export was used for visible-output verification.
- EndNote XML contains duplicate DOI records. Use PubMed/Zotero as the authority when deciding what to insert, and treat EndNote as a supplemental search source.
- `ref_workflow.find_existing_zotero_item` 的全库翻页路径在跨境链路易挂死（chunked 停滞 + urllib 超时不触发），新脚本勿直接复用；参考 `scripts/amem_add_to_zotero.py` 的 q=DOI 查重 + 线程硬超时写法。`pubmed-cli/bin/pubmed.exe` 路径不存在（实际在 `pubmed-cli/pubmed.exe`），`ref_workflow.DEFAULT_PUBMED_BIN` 需用 `--pubmed-bin` 覆盖。
- AMEM 集合中 11 条挂接的已有条目没有 `AMEM` 标签（仅 103 条新建条目带标签），如需按标签检索需补打。
- AMEM 有 3 条元数据备注：#80/#109 年份在线优先与正式刊期差 1 年、#107 PubMed 记录标题疑似缺字母（tem vs stem），见匹配清单。

## Useful Local Files

- Workflow repo: `F:\GitHub\01_Projects\Ref\reference-workflow`
- Source task file: `F:\我的坚果云\Writing\wiki\900｜material\Codex_Next.md`
- Test reference list: `F:\我的坚果云\Writing\wiki\200｜科研工作\202｜论文阅读与思考\S_neutrophils.md`
- EndNote XML export: `F:\Download\My_Library_20250814.xml`
- EndNote config: `C:\Users\Administrator\AppData\Roaming\endnote-mcp\config.yaml`
- EndNote database: `C:\Users\Administrator\AppData\Roaming\endnote-mcp\library.db`
- Zotero prefs backup: search for `prefs.js.codex-backup-*` in `C:\Users\Administrator\AppData\Roaming\Zotero\Zotero\Profiles\uza5zk8q.default`
- EndNote SQLite database: `F:\我的坚果云\2、工作文档\文献\My_Library_20260312.Data\sdb\sdb.eni`
- EndNote→Zotero migration script: `F:\GitHub\01_Projects\Ref\reference-workflow\endnote_to_zotero.py`
- Utility modules: `F:\GitHub\01_Projects\Ref\reference-workflow\utils\`
- Error documentation: `F:\GitHub\01_Projects\Ref\reference-workflow\docs\endnote_migration_errors.md`
- Learnings log: `F:\GitHub\01_Projects\Ref\.learnings\`
- AMEM 任务输出（2026-11-03）: `F:\Github\01_Projects\Ref\outputs\AMEM_20261103\`
- AMEM 任务脚本: `F:\Github\01_Projects\Ref\scripts\amem_*.py`（extract_refs / pubmed_match / repair_misses / add_to_zotero / build_reports）
- AMEM 任务源文档: `F:\我的坚果云\2、工作文档\写作\AMEM_Submission_Package_20261102_Siyu_He\01_Upload_Files\Corneal_Models_Formal_Manuscript.docx`
- AMEM 任务归档: `F:\我的坚果云\Writing\wiki\900｜material\archive\command\Complete_20261103 1003_AMEM文献匹配与入库.md`

## Latest Verified Commands

```powershell
& 'C:\ProgramData\anaconda3\envs\hsiou\python.exe' -m unittest discover -s tests -v

$env:PYTHONIOENCODING='utf-8'
& 'C:\ProgramData\anaconda3\envs\hsiou\python.exe' .\ref_workflow.py `
  --from-file 'F:\我的坚果云\Writing\wiki\200｜科研工作\202｜论文阅读与思考\S_neutrophils.md' `
  --pubmed-only --limit 8

& 'C:\ProgramData\anaconda3\envs\hsiou\Scripts\endnote-mcp.exe' status
```
