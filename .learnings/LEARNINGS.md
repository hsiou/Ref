# Learnings

Corrections, insights, and knowledge gaps captured during development.

**Categories**: correction | insight | knowledge_gap | best_practice

---

## [LRN-20260707-001] knowledge_gap

**Logged**: 2026-07-07T16:00:00Z
**Priority**: high
**Status**: resolved
**Area**: backend

### Summary
EndNote .enl 文件是 SQLite 数据库而非 XML

### Details
- .enl 文件头为 `SQLite format 3`
- 核心数据在 `.Data/sdb/sdb.eni`（14.2 MB）
- 包含 refs、groups、misc 等表
- groups 表存储文集定义，members BLOB 存储成员 ID

### Suggested Action
读取 EndNote 数据库时直接使用 sqlite3，无需导出 XML

### Metadata
- Source: error
- Related Files: `endnote_to_zotero.py`
- Tags: endnote, sqlite, database

---

## [LRN-20260707-002] insight

**Logged**: 2026-07-07T16:05:00Z
**Priority**: high
**Status**: resolved
**Area**: backend

### Summary
混合字节序在二进制格式中很常见

### Details
- EndNote members BLOB 使用混合字节序：
  - version: big-endian (0x00000002 = 2)
  - count: little-endian (0x1e000000 = 30)
  - record IDs: little-endian
- 必须逐字段验证字节序，不能假设统一

### Suggested Action
处理二进制数据时，先用已知值测试字节序

### Metadata
- Source: error
- Related Files: `endnote_to_zotero.py`
- Tags: binary, byte-order, struct

---

## [LRN-20260707-003] knowledge_gap

**Logged**: 2026-07-07T16:10:00Z
**Priority**: high
**Status**: resolved
**Area**: backend

### Summary
Zotero API 对中文查询参数支持有限

### Details
- `qmode=start` 搜索中文返回 500 错误
- URL 编码后仍失败
- 只能通过列出所有集合后遍历查找

### Suggested Action
避免在 Zotero API 查询参数中使用中文

### Metadata
- Source: error
- Related Files: `endnote_to_zotero.py`
- Tags: zotero, api, chinese, unicode

---

## [LRN-20260707-004] best_practice

**Logged**: 2026-07-07T16:15:00Z
**Priority**: medium
**Status**: resolved
**Area**: backend

### Summary
Zotero API POST 请求体必须是 JSON 数组

### Details
- 创建集合/条目时，请求体必须是数组格式
- `[{"name": "xxx"}]` 而非 `{"name": "xxx"}`
- 即使只创建一个对象也要用数组

### Suggested Action
统一使用数组格式包装 Zotero API POST 数据

### Metadata
- Source: error
- Related Files: `endnote_to_zotero.py`
- Tags: zotero, api, json, array

---

## [LRN-20260707-005] knowledge_gap

**Logged**: 2026-07-07T16:20:00Z
**Priority**: medium
**Status**: resolved
**Area**: backend

### Summary
Zotero API 端点路径不一致

### Details
- 获取 item 模板：`/items/new`（无用户 ID）
- 其他操作：`/users/{id}/items`（需要用户 ID）
- 必须查阅官方文档确认端点

### Suggested Action
记录常用 Zotero API 端点，避免猜测

### Metadata
- Source: error
- Related Files: `endnote_to_zotero.py`
- Tags: zotero, api, endpoint

---

## [LRN-20260707-006] insight

**Logged**: 2026-07-07T16:25:00Z
**Priority**: medium
**Status**: resolved
**Area**: backend

### Summary
空错误信息可能是异常被吞掉

### Details
- 使用 `except Exception as e` 捕获异常
- `str(e)` 返回空字符串
- 需要更细致的异常处理和调试输出

### Suggested Action
在异常处理中打印异常类型和完整信息

### Metadata
- Source: error
- Related Files: `endnote_to_zotero.py`
- Tags: error-handling, debugging

---

## [LRN-20260707-007] best_practice

**Logged**: 2026-07-07T16:30:00Z
**Priority**: medium
**Status**: resolved
**Area**: config

### Summary
setx 设置的环境变量需要重启终端

### Details
- `setx` 设置的变量存储在注册表
- 当前 shell 会话不会自动加载
- 需要 `export` 或重启终端

### Suggested Action
在脚本中显式设置环境变量，或从配置文件读取

### Metadata
- Source: error
- Related Files: `endnote_to_zotero.py`
- Tags: environment, windows, shell

---

## [LRN-20260709-001] knowledge_gap

**Logged**: 2026-07-09T17:30:00Z
**Priority**: medium
**Status**: resolved
**Area**: backend

### Summary
部分期刊不使用传统issue编号，导致PubMed查询缺少issue信息

### Details
- Scientific Reports、Frontiers in Immunology、Experimental Eye Research等期刊使用文章编号(Article Number)代替传统页码
- 这些期刊不分配传统的issue号
- PubMed数据库中本身就没有这些论文的issue信息
- 这是期刊的正常出版格式，不是数据采集错误

### Suggested Action
1. 在数据验证脚本中添加期刊白名单，跳过对这些期刊的issue验证
2. 或者在JSON中添加issue_note字段标注期刊格式
3. 不要尝试从其他来源补充这些期刊的issue信息

### Metadata
- Source: conversation
- Related Files: `pubmed-cli/li_zhijie_papers.json`
- Tags: pubmed, journal, issue, article-number, data-validation
- See Also: LRN-20260707-001

---

## [LRN-20261020-001] 实时分类与亚群证据分级

**Logged**: 2026-10-20T12:39:39+08:00
**Priority**: high
**Status**: promoted
**Area**: workflow

### Summary
运行中的 Zotero 以实时 API 复核来源；中性粒细胞标志物必须与物种、组织、成熟度和实测功能配套。

### Lesson
数据库快照不能独立决定分类位置。全文、摘要、综述和原始实验分别标记；胞内标志物不能当作活细胞表面分选方案；作者不能凭记忆填写。

### Evidence
45 篇实时来源与初始候选 key 一致，筛选 22 篇；报告及分类成员检查通过，详见 outputs/neutrophils_20261020/verification.json。

### Metadata
- Source: verification
- Tags: zotero, realtime-api, neutrophils, evidence

## [LRN-20261029-001] best_practice

**Logged**: 2026-10-29T13:10:00+08:00
**Priority**: medium
**Status**: pending
**Area**: tests

### Summary
从集合（set）解包配对（`for tl, tf in targets.items()` 中 value 用集合）顺序不确定，导致作者匹配脚本漏判。

### Details
作者核验初版把姓名目标写成 `{'zhang','hongmin'}` 集合再解包，Python 集合迭代顺序随机，比较方向反了，27 篇里 12 篇误判为未匹配。改用元组常量 `('zhang','hongmin')` 后全部正确。

### Suggested Action
需要成对语义的固定组合一律用 tuple/list，不用 set 解包；核对类脚本先用已知样本做冒烟验证。

### Metadata
- Source: error
- Tags: python, set-order, data-validation
- See Also: ERR-20261029-003

## [LRN-20261029-002] knowledge_gap

**Logged**: 2026-10-29T14:00:00+08:00
**Priority**: medium
**Status**: pending
**Area**: infra

### Summary
cnki-mcp 检索链路依赖 Playwright headless shell；ensure_login 以 headless=True 启动，只装有头 chromium 仍会失败。

### Details
auth.py 的 ensure_login 固定 headless=True，需要 chromium_headless_shell-1243；而交互式 login() 用有头模式。两个组件缺一不可。

### Suggested Action
本机 Playwright 升级后需同时补 chromium 与 chromium_headless_shell 两个目录；下载可用 ERR-20261029-001 的分段 Range 方法。

### Metadata
- Source: error
- Related Files: cnki-mcp/src/cnki_mcp/core/auth.py
- Tags: playwright, cnki-mcp, headless

## [LRN-20261103-001] best_practice

**Logged**: 2026-11-03T10:05:00+08:00
**Priority**: high
**Status**: pending
**Area**: tools

### Summary
跨境 API（Zotero/NCBI）调用中，大响应 chunked 读可能停滞且 urllib 每操作超时不触发（字节滴灌 < 超时阈值），需线程级墙钟硬超时；查重类操作优先用 q= 小响应检索而非全库翻页。

### Details
ref_workflow 全库翻页（280KB/页 × 16 请求/条目）在跨境链路挂死 20 分钟，py-spy 抓栈确认卡在 _read_chunked；改为 q=DOI（1.2s、KB 级响应）后单条查重从 ~110s 降到 ~1.2s。Zotero qmode=everything 实测可检索 DOI 字段。

### Suggested Action
对易停滞链路的 HTTP 客户端统一包"线程 join(墙钟超时)+放弃重试"模式；Zotero 查重永远优先 q=DOI/q=标题，全库翻页仅作最后兜底且必须分页限流。

### Metadata
- Source: error
- Related Files: scripts/amem_add_to_zotero.py
- Tags: zotero-api, hard-timeout, chunked-stall, performance
- See Also: ERR-20261103-004

## [LRN-20261103-002] knowledge_gap

**Logged**: 2026-11-03T10:06:00+08:00
**Priority**: medium
**Status**: pending
**Area**: tools

### Summary
PubMed 带引号的长标题短语检索在短语索引未收录时返回 0，即使标题与 PubMed 记录逐字一致；无引号词组+字段标签才走 AND 拆词逻辑。

### Details
`"完整长标题"[Title]` count=0，但同一 PMID 用无引号词组或 作者+年份+期刊 组合立即命中。文献核验的标题层必须准备"引号精确→引号片段→无引号词组+作者+年份"三级兜底。

### Suggested Action
所有基于 PubMed 的文献匹配工具标题层默认带无引号兜底；对返回 0 的条目先用 作者[Author]+年份[DP]+期刊[Journal] 交叉验证再判 not_found。

### Metadata
- Source: error
- Related Files: scripts/amem_pubmed_match.py
- Tags: pubmed, phrase-index, search-strategy, reference-verification
- See Also: ERR-20261103-002
