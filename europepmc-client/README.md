# Europe PMC 本地下载工具

部署日期：2026-10-19。Europe PMC REST API 是由 EMBL-EBI 托管的远程服务，无需在本机启动 API 服务器或申请密钥。本目录安装了 pyEuropePMC 3.1.0，并提供适合本机使用的命令入口。

独立环境由 `D:\program\anaconda\envs\hsiou\python.exe` 创建，Python 3.13.9。依赖安装在本目录 `.venv` 中。

## 使用

在 PowerShell 中可从任意目录运行：

```powershell
# 检查客户端和接口
& 'F:\Github\01_Projects\Ref\europepmc-client\epmc.cmd' doctor

# 只检索开放获取论文，不自动下载
& 'F:\Github\01_Projects\Ref\europepmc-client\epmc.cmd' search '(neutrophil AND ocular) AND OPEN_ACCESS:y AND FIRST_PDATE:[2026-01-01 TO 2026-10-19]' --limit 10

# 按 PMID 下载正文 PDF、全文 XML 和补充材料
& 'F:\Github\01_Projects\Ref\europepmc-client\epmc.cmd' download 41575444

# PMCID 和 DOI 也可以，可同时提供多个确定的标识符
& 'F:\Github\01_Projects\Ref\europepmc-client\epmc.cmd' download PMC12856354 10.1038/s41598-026-38010-y --out 'F:\Github\outputs\EuropePMC下载'

# 明确只下载正文
& 'F:\Github\01_Projects\Ref\europepmc-client\epmc.cmd' download 41575444 --no-si
```

根据本次用户选择，`config.json` 中 `include_supplementary` 默认设为 `true`。默认下载目录是本目录下的 `downloads`；每篇论文按 PMCID 建立子目录。该默认仅作用于本工具。

`search --out 路径.json` 可保存检索元数据。检索限制 1–1000 条，不会把关键词检索结果自动全部下载。下载只处理明确提供的 PMID、PMCID 或 DOI。

## 文件与来源

- `PMC编号.pdf`：正文 PDF，来自官方 PMC Cloud 开放获取数据集。
- `PMC编号.xml`：全文 JATS XML，来自 Europe PMC REST API 的 `fullTextXML`。
- `PMC编号_supplementary.zip`：Europe PMC 的 `supplementaryFiles` 文件包。此官方接口返回的包也可能包含正文插图，不应将其中所有图片都认作补充材料。
- `SupportingInformation`：当 JATS 明确标有补充材料链接时，从上述包中提取对应文件。
- `metadata.json`、`cloud-metadata.json`：论文元数据与授权信息。
- `manifest.json`：下载状态、文件来源、大小、SHA-256、PDF 页数及失败原因。

PDF 验证文件头和页数，XML 验证正文结构及可用的 PMCID，ZIP 校验完整性；PMC Cloud 提供 MD5 时进一步比对。已有同名文件内容不一致时保留原文件，需改用新的输出目录。

全部预期文件成功时退出码为 0；部分文件缺失或某篇失败时退出码为 2，可查看每篇的 manifest。元数据未标记开放获取时不下载。记录显示没有补充文件时会标为 `not_listed_in_europepmc`，而不是伪报下载成功。

## 已验证的样例

PMID `41575444`，PMCID `PMC12856354`，DOI `10.1167/tvst.15.1.29`：

**Neutrophil Extracellular Trap Components Are Present in the Aqueous Humor of Glaucoma Patients**。

- 正文 PDF：3,056,308 字节，13 页，提取文本可匹配论文题目。
- 全文 XML：113,080 字节，包含正文。
- 官方补充文件包：917,518 字节，完整性校验通过。
- 包内明确的补充 PDF：`tvst-15-1-29_s001.pdf`，3 页。
- 样例许可：CC BY-NC-ND；请保留每篇论文自身的许可信息。

## 已处理的接口变化

本机 Europe PMC 网页 PDF 入口返回 HTTP 403，但 EBI REST 搜索、XML 与补充材料接口可用。PDF 通过 NCBI 官方 PMC Cloud 获取，不依赖浏览器登录。

NCBI 已在 2026 年 8 月停用旧的 PMC OA Web Service 和旧分发路径，因此不使用网上旧教程的 `oa.fcgi` 下载逻辑。PDF 先枚举指定 PMCID 的官方云文件，再读取授权、版本和 PDF 地址，不假定每篇一定存在版本 1。存在多个版本时优先正式发表版本；同类型版本按版本号排序，来源版本保留在 cloud-metadata 中。

安装的 pyEuropePMC 包也提供 MCP 入口，但本次没有修改 Codex 的全局配置；本工具可直接从命令行调用。没有后台服务需要持续运行。

## 维护

```powershell
& 'F:\Github\01_Projects\Ref\europepmc-client\.venv\Scripts\python.exe' -m pip check
& 'F:\Github\01_Projects\Ref\europepmc-client\.venv\Scripts\python.exe' -m unittest discover -s 'F:\Github\01_Projects\Ref\europepmc-client' -v
```

`requirements.txt` 为直接依赖；`requirements.lock.txt` 保存本次完整依赖版本。

## 官方与客户端文档

- [Europe PMC REST API](https://europepmc.org/RestfulWebService)
- [Europe PMC 开放获取子集](https://europepmc.org/downloads/openaccess)
- [PMC 官方云下载说明](https://pmc.ncbi.nlm.nih.gov/tools/pmcaws/)
- [PMC OA Web Service 停用公告](https://pmc.ncbi.nlm.nih.gov/tools/oa-service/)
- [pyEuropePMC 客户端](https://github.com/JonasHeinickeBio/pyEuropePMC)
