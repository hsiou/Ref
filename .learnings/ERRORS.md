# Errors

Command failures and integration errors.

---

## [ERR-20260707-001] endnote_enl_format

**Logged**: 2026-07-07T16:00:00Z
**Priority**: high
**Status**: resolved
**Area**: backend

### Summary
EndNote .enl 文件格式识别错误，假设为 XML 实际为 SQLite

### Error
```
尝试用 XML 解析器读取 .enl 文件失败
```

### Context
- 操作：读取 EndNote 文献库
- 输入：`F:\我的坚果云\2、工作文档\文献\My_Library_20260312.enl`
- 文件头为 `SQLite format 3`，是 SQLite 数据库而非 XML

### Suggested Fix
使用 sqlite3 模块读取 .enl 文件，核心数据在 `.Data/sdb/sdb.eni`

### Resolution
- **Resolved**: 2026-07-07T16:30:00Z
- **Notes**: 改用 sqlite3 直接读取，成功提取数据

---

## [ERR-20260707-002] endnote_members_blob_byte_order

**Logged**: 2026-07-07T16:05:00Z
**Priority**: high
**Status**: resolved
**Area**: backend

### Summary
EndNote groups 表 members BLOB 字节序解析错误

### Error
```
解析出的记录 ID 全部错误（如 503316480 而非 30）
struct.unpack('>i', members_blob[4:8])[0] 返回错误值
```

### Context
- 操作：解析 EndNote 文集成员列表
- BLOB 结构：version(4B) + count(4B) + record_ids(N*4B)
- version 使用 big-endian，count 和 IDs 使用 little-endian

### Suggested Fix
```python
version = struct.unpack(">i", blob[:4])[0]   # big-endian
count = struct.unpack("<i", blob[4:8])[0]    # little-endian
rec_id = struct.unpack("<i", blob[start:end])[0]  # little-endian
```

### Resolution
- **Resolved**: 2026-07-07T16:15:00Z
- **Notes**: 修正字节序后正确解析出 30 条记录

---

## [ERR-20260707-003] zotero_api_chinese_search_500

**Logged**: 2026-07-07T16:10:00Z
**Priority**: high
**Status**: resolved
**Area**: backend

### Summary
Zotero API 搜索中文集合名称返回 HTTP 500

### Error
```
GET /users/17365633/collections?q=%E5%90%8C%E4%BA%8B&qmode=start
HTTP Error 500: Internal Server Error
```

### Context
- 操作：搜索 Zotero 集合
- 参数：`q=同事`（URL 编码后）
- Zotero API 对中文查询参数支持有限

### Suggested Fix
避免在查询参数中使用中文，改为列出所有集合后遍历查找

### Resolution
- **Resolved**: 2026-07-07T16:20:00Z
- **Notes**: 改用 `limit=100` 列出所有集合，然后 Python 端过滤

---

## [ERR-20260707-004] zotero_api_collection_array_required

**Logged**: 2026-07-07T16:12:00Z
**Priority**: high
**Status**: resolved
**Area**: backend

### Summary
Zotero API 创建集合时要求 JSON 数组格式

### Error
```
HTTP Error 400: Uploaded data must be a JSON array
```

### Context
- 操作：创建 Zotero 集合
- 发送数据：`{"name": "同事"}`（对象）
- 实际需要：`[{"name": "同事"}]`（数组）

### Suggested Fix
所有 Zotero API POST 请求体使用数组格式

### Resolution
- **Resolved**: 2026-07-07T16:18:00Z
- **Notes**: 包装为数组后成功创建

---

## [ERR-20260707-005] zotero_api_item_template_404

**Logged**: 2026-07-07T16:14:00Z
**Priority**: high
**Status**: resolved
**Area**: backend

### Summary
Zotero API 获取 item 模板端点返回 404

### Error
```
GET /users/17365633/items/new?itemType=journalArticle
HTTP Error 404: Not Found
```

### Context
- 操作：获取 Zotero item 模板
- 错误端点：`/users/{id}/items/new`
- 正确端点：`/items/new`（不需要用户 ID 前缀）

### Suggested Fix
使用 `/items/new?itemType=journalArticle`（无用户 ID）

### Resolution
- **Resolved**: 2026-07-07T16:25:00Z
- **Notes**: 修正端点后成功获取模板

---

## [ERR-20260707-006] zotero_api_qmode_doikey_invalid

**Logged**: 2026-07-07T16:16:00Z
**Priority**: medium
**Status**: resolved
**Area**: backend

### Summary
Zotero API 不支持 qmode=doiKey

### Error
```
HTTP Error 400: Invalid 'qmode' value 'doiKey'
```

### Context
- 操作：搜索 DOI 去重
- 尝试使用 `qmode=doiKey` 直接匹配 DOI
- Zotero API 只支持 `everything` 和 `titleCreatorYear`

### Suggested Fix
使用 `qmode=everything`，然后在结果中手动匹配 DOI

### Resolution
- **Resolved**: 2026-07-07T16:22:00Z
- **Notes**: 改用 everything 模式后正常工作

---

## [ERR-20260707-007] endnote_author_field_delimiter

**Logged**: 2026-07-07T16:08:00Z
**Priority**: medium
**Status**: resolved
**Area**: backend

### Summary
EndNote author 字段使用 `\r` 分隔而非空格或逗号

### Error
```
作者被错误地连接为一个字符串
"Xue, Y.Liu, P.Wang, H." 而非 "Xue, Y. and Liu, P. and Wang, H."
```

### Context
- 操作：解析 EndNote 作者字段
- 实际格式：`LastName, FirstName\rLastName, FirstName\r...`
- 使用 `\r`（回车符）分隔

### Suggested Fix
按 `\r` 分割作者字段：`author_str.split("\r")`

### Resolution
- **Resolved**: 2026-07-07T16:12:00Z
- **Notes**: 修正分割符后正确解析

---

## [ERR-20260707-008] zotero_api_response_structure

**Logged**: 2026-07-07T16:20:00Z
**Priority**: medium
**Status**: resolved
**Area**: backend

### Summary
Zotero API 响应同时包含 successful 和 success 两个键

### Error
```
result["successful"] 包含完整对象
result["success"] 只包含 key
使用 result["successful"].values() 获取 key 时出错
```

### Context
- 操作：创建 Zotero 条目后获取 key
- `successful`：`{"0": {"key": "XXX", "version": 778, ...}}`
- `success`：`{"0": "XXX"}`

### Suggested Fix
优先使用 `success` 字段：`next(iter(result["success"].values()))`

### Resolution
- **Resolved**: 2026-07-07T16:28:00Z
- **Notes**: 修正后稳定获取 key

---

## [ERR-20261020-001] UTF-8 与命令引号

**Logged**: 2026-10-20T12:39:39+08:00
**Priority**: medium
**Status**: resolved
**Area**: tools

### Summary
默认 Get-Content 显示乱码；一次 Python -c 嵌套引号失败；一次 rg 路径通配符失败。

### Fix
显式 UTF-8、脚本文件和 Path.glob/-g。

### Verification
任务原文读取成功，45 篇检索脚本运行完成，报告校验通过。

### Metadata
- Related Files: outputs/neutrophils_20261020/
- Tags: zotero, literature, verification

## [ERR-20261020-002] Zotero Bridge 与界面访问

**Logged**: 2026-10-20T12:39:39+08:00
**Priority**: medium
**Status**: resolved
**Area**: tools

### Summary
插件 appDisabled=true，Bridge 返回 404；Computer Use 的 Zotero 应用授权超时。

### Fix
保留应用设置，停止 UI 操作；只读接口核实同一库后按已授权方案使用官方 API 添加分类。

### Verification
本地读取成功，分类实际写入和成员回读结果见 verification.json；没有绕过 UI 授权或直写 SQLite。

### Metadata
- Related Files: outputs/neutrophils_20261020/
- Tags: zotero, literature, verification

## [ERR-20261020-003] 全文获取与证据分级

**Logged**: 2026-10-20T12:39:39+08:00
**Priority**: medium
**Status**: resolved
**Area**: tools

### Summary
部分 PMC XML 不可得，ScienceDirect 页面返回 403。

### Fix
使用用户库中已有文本索引；确实缺全文的三篇明确降为摘要。

### Verification
22 篇纳入记录中 19 篇有全文文本，三篇缺口在筛选表及报告中逐一标明。

### Metadata
- Related Files: outputs/neutrophils_20261020/
- Tags: zotero, literature, verification

## [ERR-20261020-004] 草稿作者核对

**Logged**: 2026-10-20T12:39:39+08:00
**Priority**: medium
**Status**: resolved
**Area**: tools

### Summary
草稿中两篇作者简称凭印象误写。

### Fix
用精确 DOI 的 Europe PMC authorString 核对，改为 Volberding 与 Zhu。

### Verification
最终报告已修正并通过作者及 DOI 检查，错误未进入交付稿。

### Metadata
- Related Files: outputs/neutrophils_20261020/
- Tags: zotero, literature, verification

## [ERR-20261029-001] playwright 浏览器缺失与 CDN 下载超时

**Logged**: 2026-10-29T11:58:00+08:00
**Priority**: high
**Status**: resolved
**Area**: tools

### Summary
cnki-mcp 初始化时 Playwright 报 chromium-1243 可执行文件缺失；`playwright install chromium` 访问 cdn.playwright.dev 每次 30 秒超时失败，npmmirror 镜像直装也失败。

### Error
```
playwright._impl._errors.Error: BrowserType.launch_persistent_context: Executable doesn't exist at
C:\Users\涸思雨\AppData\Local\ms-playwright\chromium-1243\chrome-win64\chrome.exe
Error: Request to https://cdn.playwright.dev/... timed out after 30000ms
```

### Fix
用 curl 按字节区间（-r）从 storage.googleapis.com 六段并行下载 chrome-win64.zip（205 MB），解压到 ms-playwright/chromium-1243/；headless 检索所需的 chrome-headless-shell 同法四段下载到 chromium_headless_shell-1243/，并放置 INSTALLATION_COMPLETE 标记。

### Verification
有头模式打开知网标题正确；cnki-mcp 检索 exit=0 返回 12 条结果。

### Metadata
- Reproducible: yes
- Related Files: cnki-mcp/
- Tags: playwright, cnki-mcp, download, mirror

## [ERR-20261029-002] aria2.exe 在本环境静默失败

**Logged**: 2026-10-29T12:35:00+08:00
**Priority**: medium
**Status**: resolved
**Area**: tools

### Summary
`D:\program\Tools\aria2.exe` 启动后无任何输出、不产生目标文件与 .aria2 控制文件，进程存在但无下载行为；stdout 日志始终为空。

### Context
同一 URL 用 curl 可正常下载（约 100-300 KB/s）。多次重试（不同镜像、不同参数）表现一致。

### Fix
放弃 aria2，改用 curl 分段 Range 下载。后续大文件下载在本机优先用 curl -r 分段并行，不再默认 aria2。

### Metadata
- Reproducible: yes
- Tags: aria2, curl, download

## [ERR-20261029-003] 分段下载静默截断与 zip 校验不足

**Logged**: 2026-10-29T13:02:00+08:00
**Priority**: high
**Status**: resolved
**Area**: tests

### Summary
六段并行下载中 part_0、part_4 因 curl 达到 max-time 提前退出，拼接后 zip 缺 8.9 MB；但仅用 `ZipFile().namelist()` 校验（只读中央目录）误报 ZIP OK。

### Fix
按每段期望字节区间计算缺口，用 curl -r 补齐缺失范围后重新拼接；校验必须同时检查：总字节数 == Content-Length、`testzip()` 全量 CRC 通过。

### Verification
补齐后总大小 205123748 与服务端一致，testzip() 返回 None，解压出 chrome.exe 可启动。

### Metadata
- Reproducible: yes
- Tags: segmented-download, zip-validation, curl


## [ERR-20261029-004] Google Scholar 本环境不可用

**Logged**: 2026-10-29T14:20:00+08:00
**Priority**: medium
**Status**: resolved
**Area**: tools

### Summary
尝试查询 Google Scholar 被引次数：直连 scholar.google.com 被拒（Google 不可达）；本机 7890 代理（HTTP/SOCKS5）首页可达但检索页持续返回"can't perform the operation now"软拦截，无头/有头浏览器与带 Cookie 重试均被拦；lanfanshu 镜像源站 520；应用内浏览器（IAB）无 Google 路由；CNKI 详情页对自动化请求返回 403。

### Context
注册表代理 127.0.0.1:20808 未启用；仅 7890 端口开放且无 9090 控制 API 无法换节点。

### Fix
改用 OpenAlex + Semantic Scholar 按 DOI 精确匹配获取被引数（两库一致），写入表格时以单元格批注标明来源与日期；两篇中文文献两库未收录且 CNKI 详情页 403，批注"未获取"。

### Verification
7 篇英文文献 OpenAlex 与 S2 引次除1篇（JACS，50 vs 41）外完全一致；表格批注核对无误。

### Metadata
- Reproducible: yes
- Related Files: outputs/citation_openalex_s2.json, scripts/fill_citations_2024.py
- Tags: google-scholar, openalex, semantic-scholar, proxy, captcha

## [ERR-20261029-005] cnki-mcp API 与同步 Playwright 冲突及详情页403

**Logged**: 2026-10-29T14:22:00+08:00
**Priority**: low
**Status**: resolved
**Area**: tools

### Summary
在同一 Python 进程里先调用 cnki_mcp client（内部 asyncio）再用同步 Playwright 抛出"Sync API inside the asyncio loop"；换独立进程后，用同一持久化 profile 无头打开 CNKI 详情页返回 403，无法读取被引次数。

### Fix
CLI 与浏览器分离为独立进程执行；CNKI 被引数放弃直接抓取，留待人工或官方渠道补充。

### Metadata
- Reproducible: yes
- Related Files: cnki-mcp/src/cnki_mcp/core/client.py
- Tags: cnki-mcp, playwright, asyncio, anti-bot

## [ERR-20261103-001] pubmed refcheck 依赖 docx-review 缺失

**Logged**: 2026-11-03T09:35:00+08:00
**Priority**: medium
**Status**: resolved
**Area**: tools

### Summary
`pubmed.exe refcheck <manuscript.docx>` 用于提取并核验 docx 参考文献，但本机未安装 docx-review，命令直接报错退出。

### Error
```
Error: docx-review is required: docx-review not found: install it or add it to PATH
```

### Fix
改用 hsiou 环境已有的 python-docx 自写 scripts/amem_extract_refs.py：定位 Heading "References" 段落，按编号正则解析 114 条（作者/标题/期刊/年份/DOI），一次通过。

### Verification
提取 114 条与正文编号连续一致；111 条含 DOI、114 条含年份；抽样核对首尾条目字段正确。

### Metadata
- Reproducible: yes
- Related Files: scripts/amem_extract_refs.py, pubmed-cli/SKILL.md
- Tags: pubmed, docx-review, python-docx, reference-extraction

## [ERR-20261103-002] PubMed 引号长标题检索返回 0（短语索引未收录）

**Logged**: 2026-11-03T09:52:00+08:00
**Priority**: medium
**Status**: resolved
**Area**: tools

### Summary
参考文献 #21（Mol Vis 2023）与 #71 的完整标题在 PubMed 实际存在，但 `"完整标题"[Title]` 与引号短语片段检索均返回 count=0；原因是长标题短语未被 PubMed 短语索引收录，带引号+字段标签时不会自动拆词。

### Error
```
search '"Corneal epithelial basement membrane ... wound healing"[Title]' -> count: 0
（同一 PMID 37287640 用无引号词组检索立即命中）
```

### Fix
匹配脚本增加第 5 层兜底：无引号标题词（前 8 词）[Title] AND 第一作者[Author] AND 年份[DP]；scripts/amem_repair_misses.py 重跑后 #21、#71 均命中。

### Verification
修复后 114/114 全部匹配，无引号兜底层命中 2 条（title_words_author_year）。

### Metadata
- Reproducible: yes
- Related Files: scripts/amem_pubmed_match.py, scripts/amem_repair_misses.py
- Tags: pubmed, eutils, phrase-index, search-strategy

## [ERR-20261103-003] PubMed 瞬时网络失败仅重试 429 导致 6 条匹配中断

**Logged**: 2026-11-03T09:55:00+08:00
**Priority**: medium
**Status**: resolved
**Area**: tools

### Summary
首轮匹配中 #22、#29、#63、#73、#76、#87 报 `search request failed: executing request: Get "https://eutils...` —— 连接级瞬时失败；原重试逻辑仅在 stderr 含 "429" 时重试，其余直接抛错记为 error。

### Error
```
pubmed search "..."[Title] AND ... --limit 3 failed: Error: search failed:
search request failed: executing request: Get "https://eutils.ncbi.nlm.nih.gov/...": ...
```

### Fix
pubmed() 重试条件放宽为所有 TimeoutExpired/CalledProcessError，最多 4 次、线性退避（2s/4s/6s）；repair 脚本重跑后 6 条全部恢复（5 条 DOI 层、1 条标题层）。

### Verification
最终 114/114 匹配，error 条目清零。

### Metadata
- Reproducible: yes
- Related Files: scripts/amem_pubmed_match.py
- Tags: pubmed, eutils, retry, transient-failure

## [ERR-20261103-004] Zotero 全库翻页查重在跨境链路停滞导致入库进程挂死

**Logged**: 2026-11-03T10:00:00+08:00
**Priority**: high
**Status**: resolved
**Area**: tools

### Summary
首次运行 amem_add_to_zotero.py 复用 ref_workflow.find_existing_zotero_item：q=DOI 命中为 0 后对 721 条库全库翻页（8 页 × 280KB chunked JSON/次，DOI+PMID 两轮）。跨境链路下大响应 chunked 读中途停滞，字节缓慢滴灌使 urllib 30s socket 超时永不触发，进程挂死 20 分钟零写入。

### Error
```
py-spy dump --pid 16244:
  SSLSocket.read → HTTPResponse._read_chunked → zotero_request (ref_workflow.py:168)
  → _find_existing_zotero_item (ref_workflow.py:235)   # 线程 idle, CPU 0.4s/20min
```

### Fix
重写 amem_add_to_zotero.py：
1. 查重改为 q=DOI / q=标题 小响应检索（实测 qmode=everything 可检索 DOI 字段，1.2s/次），彻底去掉全库翻页；
2. 所有请求包线程级 40s 墙钟硬超时，停滞连接放弃线程重试（MAX_RETRY=3）；
3. 挂接集合改用官方方式 PUT 更新条目 collections 属性（带 If-Unmodified-Since-Version）；
4. 创建后回读验证集合归属（防 zotero-mcp #235 的 collections 偶发不生效）。

### Verification
第二次运行 530.5s 完成：新建 103 + 挂接 11 = 114、失败 0；集合 Total-Results=114，库 721→824；无一次硬超时触发。

### Metadata
- Reproducible: yes
- Related Files: scripts/amem_add_to_zotero.py, reference-workflow/ref_workflow.py
- Tags: zotero-api, chunked-stall, hard-timeout, py-spy, cross-border-network
