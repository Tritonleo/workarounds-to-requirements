# 复现实验

[结果](README.md) · [冻结设计](design.md) · [案例](cases.md) · [许可与上游](results/NOTICE.md)

## 离线重算

从完整仓库根目录开始，使用 Python 3.11 及以上和标准库，保留断言。

```bash
cd history
python3 -B check.py
```

[check.py](check.py)验证三轮存档摘要，运行时间边界、缺结果、旧策略一致性等 10 项测试。随后用归档位图重新确定改善、退步、恢复与合并，按历史记录重建候选和四例决策，逐字节比较分析表与诊断表。上游报告摘录 upstream.csv 在离线模式中验证摘要和关键约束。此模式不访问网络、无需历史项目或 SDK。仓库根目录的 `python3 tools/verify.py` 也包含本轮。

## 独立重放

在不含凭据的 Linux x86-64 环境中运行，依赖 Git、Bash、curl、tar、unzip、sha256sum、Make、GCC、CMake、Python、Node。实验使用 Python 3.12.14、CMake 3.31.6、Node 24.22.3。会下载多个旧版 SDK 并运行公开软件，请使用隔离的临时环境。

```bash
cd history
work=$(mktemp -d)
bash rebuild.sh "$work"
```

[重建脚本](rebuild.sh)从上游克隆项目，检出 cmark 提交 a8da5a2f252b96eca60ae8bada1a9ba059a38401，下载并校验 [Dart SDK 和依赖](downloads.sha256)。若已有这六个压缩包，按清单的相对路径保存，可将缓存目录作为第二个参数。最终对照 results 做目录比较。已在另一目录用全新源码及校验后的缓存压缩包复跑。重建使用保存的精简 CI 快照，GitHub 会清理旧任务，重新查询不一定得到相同记录。可用 `python3 -B joblog.py "$work" "$work/requery"` 另存当前状态。

### 数据从哪里来

1. [joblog.py](joblog.py) 固定第一父链起点与终点。Dart Markdown 为 2016 至 2025 年，Marked 与 Mistune 为 2025 年末的基点之后至 2026 年。首个基点只作参照。CI 仅保留时间、任务名称、状态、公开链接和提交标识。
2. [ledger.py](ledger.py) 检索已提交的逐例报告或对应成功任务。在同一 SHA 读取测试，先核对原文和期望，再保留通过条目。*-passes.json 的 hits 从 [作者例顺序](../semantic/shared.py)的零起索引映射至当时的例号，blobs 是来源文件的 Git 对象。策略只得到输入、规范期望和章节。历史报告的提交时间是仓库可见性的代理，无法证明用户曾执行这些操作。
3. [archive.py](archive.py) 和 [census.py](census.py) 从 Git 存档提取代码。Dart 按语言要求选 SDK 1.24.3、2.19.6 或 3.6.2，调用 markdownToHtml。Marked 以 Node 原生 TypeScript 转换运行非 GFM 入口。Mistune 以当时测试的渲染入口运行。项目 JSON 中的 valid 和 passed 为十六进制位图，最低位是首例。筛查不用策略输出。
4. [runstudy.py](runstudy.py) 先生成并确定 13 组四例决策，分别在 O、B 批量执行，接着才把指定见证及遮蔽诊断加入四版重放。runs 文件的 selected 是实际顺序，live 按方法名排序拼接，data 为逐输入的 O、B、F0、F 输出，ref 是 cmark 返回值。每次批量执行的两版输出必须与离线重放一致。扰动与敏感性分析只读已经录下的结果。
5. [analyze.py](analyze.py) 用相同决策逻辑与[上轮评分](../semantic/measure.py)重建表格。[diagnostics_history.py](diagnostics_history.py) 在事后核对来源时及 O 的一致性，按每次只放回一个有效例测试选择器。[corroborate.py](corroborate.py) 从同一项目另取引入前与恢复周围的测试状态。后两项的结果不参与选例。

### 快速查表

| 记录 | 字段与用途 |
|---|---|
| [screening](results/screening.csv) 和 [cases](results/cases.csv) | 项目分母与四个 SHA。direct 为主集，reports 是报告区间，cold-reports 表示缺少合格的更早报告 |
| [inputs](results/inputs.csv) | 按 chain 和 id 定位。parent 是历史起点，logged 只标原始成功记录，cap 为进入新 24 席，match 按四快照顺序，问号表示异常 |
| [primary](results/primary.csv) 和 [summary](results/summary.csv) | steps 为四个输入编号，hit 为联合命中，two 为 O/B 退步，exact 为精确见证，old_ok 为保护例在 O 正确 |
| [stages](results/stages.csv) | 三位方法名依次对应生成、截断、选择。0 调用旧规则，1 调用本轮规则。generated、kept、hit 以链为单位 |
| [trials](results/trials.csv)、[stability](results/stability.csv)、[matched](results/matched.csv) | 前两表为平局重排和八成保留扰动。等量表固定保留手写对照与新增候选，旧池余项按种子无放回抽取 |
| [obligations](results/obligations.csv) 和 [audit](results/audit.csv) | 每个历史通过例与每链汇总。snapshot 是按研究判据回放其来源提交的结果，不能给策略作先验 |
| [inject](results/inject.csv) 和 [upstream](results/upstream.csv) | 把反例单个放回的事后诊断，与上游测试文件的例号和恢复状态 |

状态 `1001` 表示四次对错序列满足回归并恢复。评分还要求与指定见证共享有方向的症状。cases 表中的 stale 字段仅统计候选池中有通过记录但 O 未通过的个数，原因需结合来源快照判断。本轮材料不包含未发生回归的对照修改。
