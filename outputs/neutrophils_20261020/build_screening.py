"""Record the human-reviewed screening decisions and source access levels."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DECISIONS = {
    "PKBA3DSC": ("exclude", "方法学相关", "比较 Gr-1 与 Ly6G 去除特异性，主要差异来自单核细胞，不是中性粒细胞亚群研究。"),
    "5CW49QD8": ("include", "亚群原始研究", "定义循环衰老 CD62L低/CXCR4高群体并验证微生物群、Mac-1 和 NET 相关功能。"),
    "S787JF2Z": ("exclude", "一般功能综述", "聚焦 MPO 酶的作用，未以可区分的中性粒细胞亚群为主要研究对象。"),
    "LBEQWIY5": ("exclude", "其他细胞机制", "主要为 PLD3/4 与树突细胞/巨噬细胞核酸感知，不能支撑中性粒细胞亚群标志物。"),
    "GYW3KHNC": ("include", "综述/框架", "专门讨论中性粒细胞异质性、免疫调节与亚群功能。"),
    "VAPP4KEC": ("exclude", "一般免疫机制", "比较吞噬与红细胞 oxycytosis，不建立中性粒细胞亚群。"),
    "5NQQ744X": ("exclude", "其他主题综述", "主线为口腔-肠道菌群与类风湿关节炎，中性粒细胞只是相关机制之一。"),
    "9QVVQ24U": ("exclude", "其他主题综述", "主线为 IL-1 家族与 NAFLD，未定义目标亚群。"),
    "9SXFLEE5": ("include", "综述/框架", "专门讨论中性粒细胞异质性的来源、表型与功能。"),
    "IGRLJW49": ("exclude", "一般功能综述", "讨论吞噬体活性物质和病原体抗氧化，不提供特定亚群的鉴定框架。"),
    "JYAK8HJ6": ("exclude", "一般功能机制", "Dok3/PP1/Card9 缺失机制改变中性粒细胞功能，未定义自然存在的功能亚群。"),
    "NC3QUV2S": ("exclude", "其他主题综述", "聚焦焦亡、坏死性凋亡与细胞因子释放，非目标亚群研究。"),
    "IVWK5PJB": ("exclude", "消退机制补充", "miR-223 支持中性粒细胞促炎症消退作用，但未给出能分离促修复中性粒细胞亚群的标志物组合；报告用于界定证据边界。"),
    "GGUPU9TL": ("exclude", "一般功能机制", "Spi1/PU.1 条件敲除揭示表观遗传调控，不足以命名独立的自然亚群。"),
    "5JVBZXLL": ("exclude", "一般功能综述", "聚焦自噬、粒细胞生成和 NET，不以功能亚群分类为主线。"),
    "CBLWMEGH": ("exclude", "其他主题综述", "跨物种胞外诱捕网综述，不用于中性粒细胞特定亚群区分。"),
    "Y5QDT3YF": ("exclude", "其他细胞机制", "聚焦银屑病角质形成细胞与 IL-17A。"),
    "FNRITK3F": ("exclude", "一般功能综述", "聚焦缺氧对脱颗粒的影响，环境反应未形成独立亚群分群依据。"),
    "8DSN4AH8": ("exclude", "其他主题综述", "聚焦结缔组织 JNK 信号、生理及修复。"),
    "224BJGGM": ("exclude", "一般功能综述", "聚焦 NET 的双面作用，NET 阳性不是稳定亚群身份。"),
    "V8KA5PS7": ("exclude", "一般迁移机制", "聚焦 ERM 蛋白与白细胞极化、迁移和黏附。"),
    "WAGN7WU2": ("exclude", "一般免疫代谢综述", "谷氨酰胺代谢综述未提供目标亚群鉴定信息。"),
    "DISGIKT3": ("exclude", "其他细胞机制", "脾脏交感神经末梢与淋巴细胞接触的形态研究，非中性粒细胞亚群。"),
    "BJBE5IP4": ("include", "功能状态原始研究", "以跨内皮迁移前后和 Piezo1/NOX4 机制区分杀菌适应状态；不作为稳定谱系亚群。"),
    "8RUJIJBH": ("exclude", "清除/修复机制", "间充质细胞通过促进角膜中性粒细胞清除改善愈合，未建立可分离功能亚群。"),
    "2QEGG633": ("include", "亚群原始研究", "人喉鳞癌 CXCR4阳性长寿命 TAN 与 CD8 T 细胞抑制，并有诱导和干预证据。"),
    "KRHQ2GIT": ("include", "综述/框架", "CXCR4 与成熟、衰老、归巢和组织定位，有助解释标志物重叠。"),
    "96XCLTQQ": ("include", "综述/框架", "全面讨论稳态与疾病中的中性粒细胞亚群、标志物和功能。"),
    "U4AFT5EN": ("include", "亚群原始研究", "人急性炎症 CD16亮/CD62L低等组合与 Mac-1/H2O2 依赖的 T 细胞抑制。"),
    "J2C394BI": ("exclude", "评论", "Immunosuppressive lung neutrophils 是针对肺中性粒细胞原始研究的评论，不作为独立原始证据重复计数。"),
    "N3X43ZQ7": ("include", "亚群原始研究", "G0-G5c 单细胞成熟框架、ISG阳性群体及蛋白验证。"),
    "FNXQXQR6": ("include", "亚群原始研究", "慢性 LCMV 感染 Pim1高/S100A9中等抑制性群体及代谢生存机制。"),
    "WT22K8V2": ("include", "综述/框架", "肿瘤内中性粒细胞功能极化、抑制/抗肿瘤状态及治疗相关性。"),
    "WXVQY7GY": ("include", "亚群原始研究", "肺相关中性粒细胞表型和 PGE2/PKA/Tgm2 抗炎适应。"),
    "EEYIFFQS": ("include", "综述/框架", "讨论保护/致病表型和微环境对中性粒细胞状态的重编程。"),
    "X4XYIFCU": ("include", "亚群原始研究", "小鼠脾 Siglec-F阳性中性粒细胞及 IL-10 介导的 T 细胞抑制。"),
    "YTKFZ2HN": ("include", "综述/框架", "讨论促消退和组织修复相关中性粒细胞可塑性，作为功能解释资料。"),
    "8GWB3M4Z": ("include", "综述/框架", "2025 共识以成熟度、组织位置和功能适应组织分类，并说明亚群命名局限。"),
    "J295YGMR": ("include", "功能状态原始研究", "CXCL12/CXCR4 昼夜节律与损伤核心重定位；属于动态状态。"),
    "76ZY8UEK": ("include", "综述/框架", "组织损伤及修复中的不同表型和功能适应，作为修复部分背景。"),
    "7PVF7C6U": ("include", "综述/框架", "以伤口愈合中中性粒细胞异质性为专门主题。"),
    "C7LZ3BY7": ("exclude", "形态学综述", "专门讨论核分叶机制及功能，未提供所需的亚群分群标志物组合。"),
    "RXL3UV4I": ("include", "功能状态原始研究", "脾 NE/β2-AR/CREB/PGE2 与 Th1 抑制；仅摘要可得，不据此虚构独特表面亚群。"),
    "NT86RKHG": ("include", "综述/框架", "骨再生 N1/N2 系统综述；仅摘要可得，作为有限背景。"),
    "3EIDRXHE": ("include", "亚群原始研究", "人骨折血肿 CD54/CD95 与 CD182 相关表型及成骨作用；当前仅核实摘要，保留为待全文复核候选。"),
}

def main():
    records = json.loads((ROOT / "retrieval_manifest.json").read_text(encoding="utf-8"))
    assert len(records) == len(DECISIONS) == 45
    output = []
    for record in records:
        decision, category, reason = DECISIONS[record["key"]]
        access = "全文文本" if record.get("local_texts") or record.get("epmc_fulltext") else "仅摘要"
        output.append({**record, "decision": decision, "category": category, "reason": reason, "access": access})
    assert len({r["doi"].lower() for r in output}) == 45
    (ROOT / "screening.json").write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8")
    selected = [r for r in output if r["decision"] == "include"]
    plan = {"parent_key": "D3DUEX2K", "parent_name": "Immunity", "source_key": "CVRG4AIK", "name": "Neutrophil subsets and functions", "item_keys": [r["key"] for r in selected], "mode": "add_membership_preserve_existing"}
    (ROOT / "collection_plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
    text = "# 文献筛选清单\n\n筛选日期：2026-10-20。实时 Zotero 来源：Immunity / Neutrophils（CVRG4AIK）。45 篇按规范 DOI 去重后仍为 45 篇。\n\n"
    text += f"纳入 {len(selected)} 篇，其中亚群原始研究 8 篇、功能状态原始研究 3 篇、综述/框架 11 篇。全文文本可得 19 篇，另 3 篇仅摘要。排除 23 篇。所有 45 篇 DOI 已与 Europe PMC 的精确 DOI 记录匹配。\n\n"
    text += "“纳入”包括与分类密切相关的功能状态及框架资料，不代表每篇都发现了新的稳定亚群。摘要可得的文献在标志物表中降级处理。\n\n"
    for label, decision in [("纳入", "include"), ("排除", "exclude")]:
        text += f"## {label}\n\n| Zotero key | 年份 | 类型 | 文献 | 阅读程度 | 判定理由 |\n|---|---|---|---|---|---|\n"
        for r in output:
            if r["decision"] == decision:
                title = r["verified_title"] or r["title"]
                text += f"| `{r['key']}` | {r.get('pubYear', '')} | {r['category']} | [{title}](https://doi.org/{r['doi']}) · [PubMed](https://pubmed.ncbi.nlm.nih.gov/{r['pmid']}/) | {r['access']} | {r['reason']} |\n"
        text += "\n"
    text += "## 元数据差异\n\nU4AFT5EN 与 N3X43ZQ7 的原 DOI 字段含多个 DOI 或正文尾词；本次以 10.1172/JCI57990、10.1038/s41590-020-0736-z 检索核实，未改动原库字段。J295YGMR 网络发表年为 2025、正式卷期年为 2026；C7LZ3BY7 也有网络发表年与正式卷期年差异，不能仅凭年份不同判为错误。J2C394BI 是评论，不能与 WXVQY7GY 算作两份独立原始实验。\n"
    (ROOT / "文献筛选清单.md").write_text(text, encoding="utf-8")
    print(json.dumps({"screened": len(output), "included": len(selected), "excluded": len(output) - len(selected), "included_fulltext": sum(r["access"] == "全文文本" for r in selected), "exact_doi_matches": sum(bool(r.get("verified_title")) for r in output)}, ensure_ascii=False))

if __name__ == "__main__":
    main()
