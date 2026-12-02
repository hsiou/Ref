# 部署与接口记录

## [ERR-20261019-001] legacy_pmc_oa_service

**Logged**: 2026-10-19
**Priority**: high
**Status**: resolved
**Area**: network

### Summary
旧 PMC OA Web Service 返回 404，Europe PMC 网页 PDF 返回 403；不能据此推断论文没有开放全文。

### Cause
NCBI 官方公告旧 OA Web Service 已于 2026 年 8 月停止服务。Europe PMC 网页路径在本机请求环境中被拒绝，但 EBI REST 接口正常。

### Fix
使用 Europe PMC REST 搜索、全文 XML 和 supplementaryFiles；正文 PDF 从官方 pmc-oa-opendata 云桶按 PMCID 枚举、核对元数据后下载。

### Verification
PMID 41575444 已取得正文 PDF（13 页）、全文 XML 和补充 PDF（3 页），PDF 官方 MD5 匹配。

### Metadata
- Reproducible: yes
- Related Files: epmc.py, setup-verification.json, pdf-verification.json
- Official documentation: https://pmc.ncbi.nlm.nih.gov/tools/oa-service/ ; https://pmc.ncbi.nlm.nih.gov/tools/pmcaws/

## [ERR-20261019-002] supplementary_zip_timestamps

**Logged**: 2026-10-19
**Priority**: medium
**Status**: resolved
**Area**: tools

### Summary
Europe PMC supplementaryFiles 每次请求生成不同 ZIP 时间戳，同内容压缩包的整体哈希会变化。

### Cause
两次响应的 13 个成员内容完全一致，但 13 个成员的 ZIP 时间戳不同，导致字节级比较误判为文件变化。

### Fix
核对成员名称与逐个文件的 SHA-256；仅 ZIP 元数据变化时保留已下载包，真实成员变化时继续拒绝覆盖。

### Verification
新增时间戳变化与实际内容变化两项回归检查，并重新运行真实下载。
