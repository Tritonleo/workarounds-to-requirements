# 从用户绕行到可验证的软件需求

**Paper 2B · Workarounds to Requirements**　|　目标会议 ICSE / FSE　|　当前阶段为方法设计

> 用户不得不绕路时，什么证据足以支持新增一个功能？

用户在宽表末尾新建一列，又立刻删除。只看操作，模型可能建议“一键增删列”。补上操作前后的状态，才知道用户是在让被截断的列标题重新显示。能恢复目标仍然不够，开发者还需要判断应该推荐现有用法、修复故障、增加功能，还是先向用户求证。

**研究主线**　固定任务和必要约束，比较现有软件的不同用法、候选修复以及候选新功能。用独立验收测试排除不能解决问题的建议。若多个目标都能解释同一行为，记录缺失的证据，必要时只追问一次。

[论文主线](docs/research-plan.md) · [下一轮实验设计](docs/protocol.md) · [预实验逐题记录](pilot/evaluation/cases.md) · [文献笔记](literature/reading-notes.md)

## 目前有什么证据

| 材料 | 观察 | 边界 |
| --- | --- | --- |
| [12 例预实验](pilot/Paper2B-pilot.pdf) | 原摘要组中，Qwen3 4B 和 Ministral 3 8B 分别完整命中 5/12、7/12。6 条功能增强候选中仅命中 1/6、2/6 | 评分对象是目标恢复。输入来自公开 Issue 的中文改写，单一 AI 评阅，不能据此估计真实用户准确率 |
| [33 篇文献调研](literature/report.md) | Anochimie 已能从变通提出功能请求或故障报告。流程挖掘也已有反事实干预分析 | 18 篇选读全文，15 篇依据摘要。调研不能证明全球首创 |
| [公开表单的字段复算](literature/forms_check.json) | 70 条三号码输入中，去掉标签后 70 条都能保留号码及顺序，0 条能逐字保留原文 | 只模拟 38 字符截断规则，没有验证 GUI、持久化、用户偏好或使用成本 |

**尚待验证的假设**　控制候选方案和预算后，引入配对执行证据可以减少误报新功能，同时维持对真正功能缺口的识别能力。仓库当前没有报告这项实验的结果。

## 下一步先做什么

用公开人事表单做最小验证。固定三号码输入，分别测试原版、紧凑写法、放宽长度上限和多值字段。对每条路径检查能否保留号码、标签和独立编辑能力。引入一个看似有效却破坏约束的改动，检验系统能否撤回错误建议。见[实验设计与失败判据](docs/protocol.md)。

## 复核现有结果

Python 3.11 或更高版本，无需第三方依赖。下列命令在临时目录重建预实验汇总，并检查文献、引用和文件一致性。默认离线运行，无需模型权重。

```bash
python3 tools/verify.py
```

可选地传入 [Zenodo 原始存档](https://doi.org/10.5281/zenodo.14292103)，同时复算表单统计。

```bash
python3 tools/verify.py --forms /path/to/workarounds-in-software-forms.zip
```

| 目录 | 阅读入口 |
| --- | --- |
| [docs](docs/) | [选题与贡献边界](docs/research-plan.md)、[配对实验草案](docs/protocol.md) |
| [pilot](pilot/) | [复现说明](pilot/README.md)、[评分规则](pilot/evaluation/rubric.md)、[原始推理记录](pilot/run/)、[评分明细](pilot/evaluation/scored.csv) |
| [literature](literature/) | [调研报告 PDF](literature/Paper2B-literature.pdf)、[证据矩阵](literature/evidence.csv)、[BibTeX](literature/Paper2B.bib)、[检索记录](literature/queries.csv)、[数据来源](literature/README.md) |

本仓库只收录本课题的研究笔记、报告、实验输入、模型输出、评分及脚本。第三方论文、表单程序、参与者原始记录和模型权重通过来源链接获取。引用原研究请使用文献题录。
