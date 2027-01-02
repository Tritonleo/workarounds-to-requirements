# 从用户绕行到可验证的软件需求

**FM 论文工作稿**　[英文全文与附录](fm/paper/paper.pdf) · [主线与复现](fm/paper/README.md) · [审稿风险和缺失实验](fm/paper/REVIEW.zh.md) · [LaTeX](fm/paper/main.tex)

**FM 第十轮**　[多个测试共用构建产物时，问几次才够？](fm/shared-cost/README.md) · [反例与修正保证](fm/shared-cost/THEORY.md) · [三组实际构建](fm/shared-cost/CASES.md) · [论文取舍](fm/shared-cost/PRIOR.md)

**FM 第九轮**　[多问用户一次，够不够？](fm/slack/README.md) · [两个门槛与近似保证](fm/slack/THEORY.md) · [Lean 证明](fm/slack/proof/Audit.lean) · [创新性与查重](fm/slack/PRIOR.md)

**FM 第八轮**　[为了少问用户，究竟要多测多少？](fm/info-bound/README.md) · [联合下界与任意成本曲线](fm/info-bound/THEORY.md) · [Lean 证明](fm/info-bound/proof/Audit.lean) · [查重与定位](fm/info-bound/PRIOR.md)

**FM 第七轮**　[什么时候先测试，什么时候问用户？](fm/replay-lab/README.md) · [七个真实 PR](fm/replay-lab/CASES.md) · [算法与适用范围](fm/replay-lab/DESIGN.md) · [逐步回放](fm/replay-lab/results/paths.csv)

**FM 第六轮**　[多次询问能省多少验证成本？](fm/multi/README.md) · [任意询问次数的紧上界](fm/multi/THEORY.md) · [Lean 证明](fm/multi/proof/) · [反例与创新性](fm/multi/PRIOR.md)

**FM 第五轮**　[一次需求澄清应该何时问？](fm/chain/README.md) · [任意长度和价格下的充要条件与紧界](fm/chain/THEORY.md) · [Lean 证明](fm/chain/proof/) · [反例与创新性](fm/chain/PRIOR.md)

**FM 第四轮**　[允许付费补测后，什么时候值得提前验证？](fm/recourse/README.md) · [临界条件与最优策略](fm/recourse/THEORY.md) · [七行反例的 Lean 证明](fm/recourse/proof/Bridge.lean) · [创新性与适用范围](fm/recourse/PRIOR.md)

**FM 第三轮**　[支持范围变更与真实重测成本](fm/field/README.md) · [案例](fm/field/CASES.md) · [文献查重](fm/field/PRIOR.md) · [Lean 机械化证明](fm/field/PROOFS.md)

**FM 第二轮**　[多维偏序、需求变化与测试共享成本](fm/multidim/README.md) · [严格推广与反例](fm/multidim/THEORY.md) · [ESLint、Pixelmatch 与 Stylelint](fm/multidim/CASES.md)

**FM 研究分支**　[需求晚确认时，哪些兼容性测试必须留下？](fm/README.md) · [四段上游记录](fm/CASES.md) · [程序语义与证明](fm/PROOFS.md) · [回到主线展望](https://github.com/Tritonleo/workarounds-to-requirements/blob/main/docs/outlook.md)

**Paper 2B · Workarounds to Requirements**　|　目标会议 ICSE / FSE　|　三类表单与十二轮开源软件实验

> 用户不得不绕路时，什么证据足以支持新增一个功能？

用户在宽表末尾新建一列，又立刻删除。只看操作，模型可能建议“一键增删列”。补上操作前后的状态，才知道用户是在让被截断的列标题重新显示。能恢复目标仍然不够，开发者还需要判断应该推荐现有用法、修复故障、增加功能，还是先向用户求证。

**研究主线**　固定任务和必要约束，比较现有软件的不同用法、候选修复以及候选新功能。用独立验收测试排除不能解决问题的建议。若多个目标都能解释同一行为，记录缺失的证据，必要时只追问一次。

[课题与证据](docs/research-series.md) · [论文主线](docs/research-plan.md) · [历史证据与跨章检索](scope/README.md) · [位置关联与预算分配](placement/README.md) · [触发条件与成对测试](triggers/README.md) · [修改规则依赖](rules/README.md) · [历史通过记录](history/README.md) · [需求语义边界](semantic/README.md) · [必要条件组合](combinations/README.md) · [必要条件与全局规则](impact/README.md) · [保护要求与反例生成](preserve/README.md) · [修改采纳决策](acceptance/README.md) · [验证修复与发现回归](paired-search/README.md) · [组合覆盖与反馈搜索](adaptive/README.md) · [人事表单](forms/README.md) · [会议注册与成绩录入](counterexamples/README.md) · [实验协议](docs/protocol.md) · [预实验逐题记录](pilot/evaluation/cases.md) · [文献笔记](literature/reading-notes.md)

**最新结果**　[历史输入足够吗？](scope/README.md) 三条开发链命中两条。新链分主线、定向和版本升级各一条，各方法都没找到回归。七轮可做阶段分析的 80 条计分记录涉及 51 对不同的引入与恢复提交，详见[跨轮核对](docs/research-series.md)。

## 目前有什么证据

| 材料 | 观察 | 边界 |
| --- | --- | --- |
| [12 例预实验](pilot/Paper2B-pilot.pdf) | 原摘要组中，Qwen3 4B 和 Ministral 3 8B 分别完整命中 5/12、7/12。6 条功能增强候选中仅命中 1/6、2/6 | 评分对象是目标恢复。输入来自公开 Issue 的中文改写，单一 AI 评阅，不能据此估计真实用户准确率 |
| [33 篇文献调研](literature/report.md) | Anochimie 已能从变通提出功能请求或故障报告。流程挖掘也已有反事实干预分析 | 18 篇选读全文，15 篇依据摘要。调研不能证明全球首创 |
| [公开表单的字段复算](literature/forms_check.json) | 70 条三号码输入中，去掉标签后 70 条都能保留号码及顺序，0 条能逐字保留原文 | 只模拟 38 字符截断规则，没有验证 GUI、持久化、用户偏好或使用成本 |
| [人事表单配对实验](forms/README.md) | 6 条路径各跑 390 条输入。紧凑写法能手工改号，附件能保留原文。5 项设定中只有按第二槽查改需要新增能力 | 一个任务族，要求由研究者设定。两款模型共 288 次单选，未达到误报、有效召回和覆盖的联合判据 |
| [两种 Markdown 解析器的历史修复](adaptive/README.md) | 每项四次测试，主种子下组合加反馈检出 12/20，规范原序 9/20，预先挑选 10/20 | 静态组合也检出 12 项。32 个种子仅 13 次超过预选，稳定版本复查 12 项中 11 项来自 Marked |
| [需求与新旧版本差异](paired-search/README.md) | 50 项代表例由错变对，36 项仍有同类输入失败。差异搜索发现其中 8 项，漏掉 28 项 | 正式版本保留两类变化的 6 项中，差异搜索 0/6，固定套件 1/6。对照包含公开手写例和助手预选例，未招募测试者 |
| [修改采纳决策](acceptance/README.md) | 43 项中，动态方案正确接受 29 项、正确拒绝 7 项、误接受 4 项、暂缓 3 项。32 个种子下与固定配额自动方案的最终判断完全相同 | 3 个项目都处理 TOML。35 项正式版本复查仅对应 14 个版本对。手写对照使用既有输入，未招募独立测试人员 |
| [保护要求与反例生成](preserve/README.md) | 上轮 4 项 TOML 漏检均生成同类失败，其中 3 项有保护回归。新软件中，日期多一个点和小数删除全部数字的反例在保护排序中排第 8 和第 12，均落在两个名额之外 | 已知漏检仅作开发诊断。新实验依赖结构化目标和领域规则。仅看额外验收发现回归的两项，生成器与等量背景池各命中 1 项 |
| [必要条件与全局规则](impact/README.md) | 9 项中，完整候选有 7 项能揭示回归，截断后剩 2 项，新方法两项均选中。去掉截断仍只选中这 2 项 | 两条都是与上游见证同方向且共同恢复的变体。若要求逐字一致，全部方法零命中。5 项直接证据中命中 1 项，未招募独立测试者 |
| [必要条件组合](combinations/README.md) | 组合编辑让有效例从 13 个增至 37 个，新增全部来自同一条链。新截断规则在相同完整池上将平均二元覆盖从 36.49% 提到 69.94%，仍保有反例的链从 1 条减到 0 条 | 完整池缺 3 条链。截断后选择器无有效例可选。取消截断后两种选择器也都漏掉 7 条可达链。按统一排版契约判断兼容性，未核实维护者意图 |
| [需求语义边界](semantic/README.md) | 最小翻转增加 24 个有效保护输入，覆盖的链数仍为 6/8。新旧截断各保住 4 条链，同一新池中旧选择器命中 3 条，新选择器 1 条 | 唯一命中在恢复时失去目标改善。先过滤旧版不通过的候选可命中 3 条，每链额外需要 22 次旧版执行 |
| [历史通过与跨上下文选择](history/README.md) | 有效例从 5 个增至 8 个，可达链仍为 3/4。截断保住 1 条，四次命中 0 条 | 历史证据来自项目测试。4 条链来自同一项目，时间区间重叠 |
| [修改规则与分阶段检验](rules/README.md) | 在一条列表链上，能生成见证的历史起点从第 5 升至第 2，精确见证仍被截断删去 | 有历史行覆盖的两条链分属主分析与事后补查。未达到稳定性判据 |
| [条件提取与成对测试](triggers/README.md) | 新链中有反例的候选池占 2/3，截断后余 1/3，四例命中 0/3。三条链各有后续上游用例支持 | 两个项目均为 Markdown 往返任务。Marko 的历史证据仅支持整篇相对等价 |
| [位置关联与分配](placement/README.md) | 三条新链均在完整候选池阶段漏检。开发集里固定成对与固定分开各检出一条，自适应分配检出两条 | 主线仅一条。两项补查包括提议中的恢复和已知部分结果的 PR 修订 |
| [历史证据与跨章检索](scope/README.md) | 开发集新增 54 个有效输入。三条新链 384 个组合输入和 72 个检索例均未命中 | 六条均判证据不足，无法衡量识别充分证据的能力。主线仅一条 |

**表单开发集**　[会议注册与成绩录入](counterexamples/README.md)各有 9 条路径，每条路径最多给 4 个测试。程序断言固定时，自动选例检出 11/14 条问题路径，人工选例检出 13/14 条，双方均保留 4 条合格路径。自动选例更早找到一些问题，最终漏掉两个需要特定组合或精确上限才能触发的故障，另有一个故障双方都漏掉。详见[报告](counterexamples/Paper2B-counterexamples.pdf)与[预算曲线](counterexamples/results/budget.svg)。

**核心假设尚未得到支持。** 执行可以推翻具体的实现承诺，但把观察结果交给模型，未能稳定减少不必要的新增建议。另一个反例更能说明测试设计的重要性。两版程序首次保存和查询表现相同，修改第二号后，第三号在正常版 70/70 保持原值，在故障版 0/70 保持原值。详见[三页报告](forms/Paper2B-forms.pdf)与[逐题对照图](forms/results/choices.svg)。

## 下一步先做什么

在新的任务上测量原版核验、改动核验与一次追问各自的收益。将历史链用统一版本重放，记录最早的漏检位置，在新项目检验证据充分性的判据。见[可分别检验的课题](docs/research-series.md)。

## 复核现有结果

Python 3.11 或更高版本，无需第三方依赖。下列命令在临时目录重建预实验汇总，并复核表单实验的请求摘要、逐题评分、历史修复的逐步选例、统计表、图与本地链接。默认离线运行，无需模型权重。

```bash
python3 tools/verify.py
```

可选地传入 [Zenodo 原始存档](https://doi.org/10.5281/zenodo.14292103)，同时复算原始字段统计和剔除重复起始值的结果。实际执行表单和模型请参阅[人事表单](forms/reproduce.md)及[会议和成绩表单](counterexamples/reproduce.md)的复现说明。

从上游源码实际重放时，脚本会强制通过 Linux Bubblewrap 启动历史实现：源码与运行时只读挂载，网络、进程、IPC、用户和挂载命名空间相互隔离，环境变量采用允许列表，并限制系统调用、CPU、内存、进程和文件。宿主机缺少由 root 拥有且不可写的 `bwrap` 时会直接停止，不会退回普通子进程；GUI 重放另需 `/usr/bin/xvfb-run`。下载与克隆仍由各复现脚本在沙箱外按原有固定版本步骤完成。

```bash
python3 tools/verify.py --forms /path/to/workarounds-in-software-forms.zip
```

| 目录 | 阅读入口 |
| --- | --- |
| [scope](scope/) | [三条新链](scope/cases.md)、[五阶段互换](scope/results/factorial.csv)、[证据支持](scope/results/support.csv)、[复现说明](scope/reproduce.md) |
| [placement](placement/) | [逐链证据](placement/cases.md)、[四页报告](placement/Paper2B-placement.pdf)、[四阶段互换](placement/results/effects.csv)、[事后上限](placement/results/ceiling.csv)、[复现说明](placement/reproduce.md) |
| [triggers](triggers/) | [逐链证据](triggers/cases.md)、[四页报告](triggers/Paper2B-triggers.pdf)、[成对去向](triggers/results/funnel.csv)、[阶段互换](triggers/results/factorial.csv)、[复现说明](triggers/reproduce.md) |
| [rules](rules/) | [逐链证据](rules/cases.md)、[四页报告](rules/Paper2B-rules.pdf)、[四阶段互换](rules/results/stages.csv)、[历史起点](rules/results/reach.csv)、[复现说明](rules/reproduce.md) |
| [history](history/) | [四条修复链](history/cases.md)、[四页报告](history/Paper2B-history.pdf)、[历史证据审计](history/results/audit.csv)、[复现说明](history/reproduce.md) |
| [semantic](semantic/) | [八条新链](semantic/cases.md)、[四页报告](semantic/Paper2B-semantic.pdf)、[分阶段对比](semantic/results/stages.csv)、[旧版通过情况](semantic/results/eligibility.csv)、[复现说明](semantic/reproduce.md) |
| [combinations](combinations/) | [独立证据](combinations/cases.md)、[四页报告](combinations/Paper2B-combinations.pdf)、[三阶段消融](combinations/results/stages.csv)、[正式版本复核](combinations/results/releases/summary.csv)、[复现说明](combinations/reproduce.md) |
| [impact](impact/) | [九项外部证据](impact/cases.md)、[四页报告](impact/Paper2B-impact.pdf)、[三阶段分析](impact/results/stages.csv)、[平局敏感性](impact/results/stability.csv)、[复现说明](impact/reproduce.md) |
| [preserve](preserve/) | [65 项改动](preserve/cases.md)、[四页报告](preserve/Paper2B-preserve.pdf)、[生成对比](preserve/results/generation.csv)、[选例对比](preserve/results/selection.csv)、[复现说明](preserve/reproduce.md) |
| [acceptance](acceptance/) | [43 项逐一复查](acceptance/cases.md)、[四页报告](acceptance/Paper2B-acceptance.pdf)、[等预算比较](acceptance/results/summary.csv)、[反例可见性](acceptance/results/exposure.csv)、[复现说明](acceptance/reproduce.md) |
| [paired-search](paired-search/) | [67 项历史改动](paired-search/cases.md)、[四页报告](paired-search/Paper2B-paired-search.pdf)、[等预算比较](paired-search/results/summary.csv)、[稳定版本复查](paired-search/results/stable_cases.csv)、[复现说明](paired-search/reproduce.md) |
| [adaptive](adaptive/) | [20 个历史修复](adaptive/review.md)、[四页报告](adaptive/Paper2B-adaptive.pdf)、[搜索记录](adaptive/results/primary.csv)、[复核](adaptive/reproduce.md) |
| [counterexamples](counterexamples/) | [反例实验](counterexamples/README.md)、[设计](counterexamples/plan.md)、[复现说明](counterexamples/reproduce.md)、[首个反例](counterexamples/results/witnesses.csv) |
| [forms](forms/) | [结果](forms/README.md)、[实验约定](forms/design.md)、[复现说明](forms/reproduce.md)、[逐题记录](forms/results/decisions.csv) |
| [docs](docs/) | [选题与贡献边界](docs/research-plan.md)、[配对实验草案](docs/protocol.md) |
| [pilot](pilot/) | [复现说明](pilot/README.md)、[评分规则](pilot/evaluation/rubric.md)、[原始推理记录](pilot/run/)、[评分明细](pilot/evaluation/scored.csv) |
| [literature](literature/) | [调研报告 PDF](literature/Paper2B-literature.pdf)、[证据矩阵](literature/evidence.csv)、[BibTeX](literature/Paper2B.bib)、[检索记录](literature/queries.csv)、[数据来源](literature/README.md) |

本仓库只收录本课题的研究笔记、报告、实验输入、模型输出、评分及脚本。第三方论文、表单程序、参与者原始记录和模型权重通过来源链接获取。引用原研究请使用文献题录。
