
---

# 任务完成过程与工作日志

- **任务**: 提取 Corneal_Models_Formal_Manuscript.docx 参考文献 → PubMed 检索匹配 → 写入 Zotero 新建 AMEM 集合 → 未匹配文献单独报告
- **执行日期**: 2026-11-03（09:30–10:03）
- **执行环境**: ZCode / hsiou conda (Python 3.13.9)

## 完成标准（交付前自查）

- [x] 114 条参考文献全部从 docx 提取并解析
- [x] 全部文献经 PubMed 分层检索匹配（114/114）
- [x] Zotero 中新建顶层集合 AMEM（key: WEGTMB49）
- [x] 匹配文献全部写入 AMEM（新建 103 + 挂接已有 11 = 114，失败 0）
- [x] 未匹配文献单独报告已生成（本次为 0 条未匹配）
- [x] 归档副本 + 本日志
- [x] 错误经 self-improving-agent 分析写入 .learnings/
- [x] 交接文件 HANDOFF.md 已更新，git 快照已提交

## 执行步骤

1. **探索工作区**: 识别 pubmed-cli（pubmed.exe，含 refcheck）、reference-workflow/ref_workflow.py、
   pubmed-cli/add_to_zotero.py、zotero-mcp 等既有工具与 ZOTERO_API_KEY/ZOTERO_LIBRARY_ID 环境变量。
2. **提取参考文献**: pubmed refcheck 因缺少 docx-review 依赖不可用；改用 python-docx 自写
   scripts/amem_extract_refs.py，定位 References 标题后按编号解析，得到 114 条（111 条含 DOI）。
3. **PubMed 匹配**: scripts/amem_pubmed_match.py 分层策略——DOI 精确 → 标题精确 → 标题片段+第一作者+年份
   → 无引号标题词兜底；速率 0.4s/次。首轮 106/114，8 条因瞬时网络错误/短语索引未命中失败，
   scripts/amem_repair_misses.py 修复重试后 **114/114 全部匹配**。
4. **Zotero 写入**: scripts/amem_add_to_zotero.py 创建集合 AMEM，按 DOI/标题查重（q 小响应检索），
   已有条目用 PUT collections 属性挂接，新条目 POST 创建并回读验证集合归属。
5. **报告**: scripts/amem_build_reports.py 生成匹配清单与未匹配报告（含 3 条一致性备注：
   #80/#109 年份在线优先差异、#107 PubMed 记录疑似拼写错误 tem→stem）。

## 关键错误与修复（详见 .learnings/ERRORS.md）

1. **docx-review 未安装** → pubmed refcheck 不可用 → 改用 python-docx 自实现提取。
2. **PubMed 引号短语检索返回 0**（短语索引未收录长标题）→ 增加无引号标题词+作者+年份兜底层。
3. **瞬时网络错误只重试 429** → 6 条失败 → 重试条件放宽为全部异常+指数退避。
4. **首次 Zotero 入库卡死（最严重）**: ref_workflow 全库翻页查重每次下载 280KB chunked 响应，
   跨境链路停滞且 urllib 30s 超时不触发（字节缓慢滴灌），进程挂死 20 分钟零写入；
   py-spy 抓栈定位后重写为 q=DOI 小响应查重 + 线程级墙钟硬超时 + 官方 collections 属性挂接，
   第二次运行 530s 完成、零失败。

## 结果与验证

- Zotero 集合 AMEM = **114 条**（集合查询 Total-Results=114）
- 库总量 721 → 824（+103 新建，+11 为库中已有文献挂接）
- 抽查条目字段完整：题名、期刊、年月、DOI、PMID/PMCID（extra）、作者、AMEM 标签、集合归属
- 输出文件均位于 F:\Github\01_Projects\Ref\outputs\AMEM_20261103\

## 输出文件清单

| 文件 | 说明 |
|------|------|
| references_extracted.json | 114 条参考文献解析结果 |
| pubmed_match_results.json | PubMed 匹配结果（含文章元数据） |
| zotero_add_log.json | Zotero 写入日志（created/attached/failed） |
| AMEM_匹配文献清单.md | 逐条匹配清单 + 一致性备注 |
| AMEM_未匹配文献报告.md | 未匹配文献单独报告（本次 0 条） |
| match_run.log / zotero_add_run.log | 运行日志 |

## 遗留问题

- #80（ref 2026 vs PubMed 2025）、#109（ref 2025 vs PubMed 2024）年份差异为在线优先/正式刊期差异，
  以 PubMed 为准已入库，投稿引用时建议核对期刊正式卷期年份。
- #107 PubMed 记录标题疑为 "limbal tem cell deficiency"（缺 s），系 PubMed 侧元数据问题，不影响 DOI 匹配。
- 11 条挂接的库中已有条目未打 AMEM 标签（仅新建的 103 条带标签），如需统一可后续补标签。
