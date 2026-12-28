# 复现和数据说明

## 离线复核

从仓库根目录运行以下命令。使用 CPython 3.12 标准库即可，无需上游仓库或在线覆盖服务。

```bash
python3 -E -B triggers/check.py
```

[检查器](check.py)核对本轮和前置依赖的[文件摘要](evidence.sha256)，执行 12 项单元与数据测试。从筛查位图重新计算可比较变化和修复链，复查时间与证据门槛。利用存档的生产代码分析、历史成员、参考输出和版本观测，重新生成候选、截断和选择，核对每个方法的四个实际输入及其结果。重算分组、扰动、上游复核、逐链排名和全部阶段互换表。离线模式不会下载源码或重新执行被测软件。

## 从真实版本执行

实验环境使用 Linux、CPython 3.12、Git、curl、GCC、CMake、JDK 17、Node 24 和 npm。旧软件会在本地实际执行，请使用一次性独立环境。传入一个空目录，路径不要用符号链接。源码版本范围由[上轮项目清单](../rules/core.py)锁定。

```bash
cd triggers
bash rebuild.sh "$(mktemp -d)"
```

[脚本](rebuild.sh)获取五个筛查项目、开发集 markdown-it 及 cmark 和 MD4C，重建面板，执行筛查、补充对照、历史关联、成对选择与评分。沿用[历史账本](../rules/results/)和存档行号，避免把今天的结果当作过去的证据。若已有这些项目和构建，且只想重跑入选链，可设置 WORK 为绝对构建路径，先在 triggers 目录执行以下命令。

```bash
out=$(mktemp -d)
cp -r results/admission results/*-screen.json "$out/"
python3 -B panel.py "$WORK" "$out"
python3 -B extra.py "$WORK" "$out"
python3 -B admit.py "$WORK" "$out"
python3 -B observe.py "$WORK" "$out"
python3 -B corroborate.py "$out" "$WORK"
python3 -B score.py "$out"
python3 -B effects.py "$out"
diff -qr results "$out" --exclude=NOTICE.md --exclude='*-LICENSE.txt'
```

本轮用真实版本完成初次筛查，并用留存源码、已编译依赖与首轮位图重跑入选链。重建面板、历史资格、源码分析、全部选例、版本结果与上游复核后，逐文件比对一致。尚未从空目录重新下载所有依赖再做第二次完整筛查。旧对象可用性、时间限制和外部服务变化可能影响重建。重新查询 Codecov 可在结果副本上执行 `python3 -B admit.py "$WORK" "$out" --online`。开发集沿用原存档。在线记录过期时不要以后来的覆盖替代。

## 怎样核查材料

| 环节 | 输入、输出和口径 |
|---|---|
| [登记](design.md)与[筛查](sweep.py) | [panel.json](results/panel.json) 为独立参考面板。各项目的 screen.json 以十六进制位图保存有效与通过状态，最低位对应第一例。只在两侧可比较时认定改变。[窗口统计](results/screen.csv)按项目与入口计数 |
| [补充](extra.py) | typographer 为项目配置，revert 为整体撤销。均是主筛查后追加的诊断。恢复输入选择和四版结果在两个 extra.json 中 |
| [历史关联](admit.py) | [链表](results/cases.csv)含版本、历史 SHA、截止秒、会话数、证据层级与参考成本。[admission](results/admission/)含合格输入、覆盖行、产物文件标识、静态图、提取信号与来源。覆盖编码 0 命中、1 未命中、2 部分命中。脚本校验构建状态与上传时间 |
| [提取条件](predicates.py)与[派生](pairs.py) | [检索](results/retrieval.csv)按上下文记录父例，[配对](results/pairs.csv)记录父子编号、位置、变换、通过位和保留情况。回退操作可能没有局部坐标。长文本在 CSV 中缩略 |
| [执行](observe.py) | [实际四例](results/primary.csv)按链和输入编号连接[输入表](results/inputs.csv)。[压缩观测](results/observations/)解压即 JSON。selected 为有序四例，live 按方法名排序拼接的 O/B 输出，ref 为参考查询，data 为全池四版重放，independent 为 MD4C 输出。所有观测只当作文本 |
| [评分](score.py) | [逐链去向](results/funnel.csv)的有效输入栏是输入编号，名次从 1 起，空白代表不存在。[阶段表](results/stages.csv)中 valid 计全池有效输入，generated 计至少有一个的链，pair_valid 只计完整有效对。unlimited 只绕过截断，最终仍限四个输入 |
| [互换](effects.py) | [合计](results/effects.csv)按组和配置聚合。[单阶段替换](results/factorial.csv)固定其余三位，gain / loss 记录相对关闭时上升或下降的次数，net 为差值之和。每条链贡献八次比较 |
| [复核](corroborate.py) | [历史核对](results/audit.csv)、[上游用例](results/upstream.csv)和[原始输出](results/independent.json)。上游输入与源码行定位在 F。native 对往返任务逐版比较直接与往返 HTML 字符串，对补充配置核查默认入口与新增预期。match 使用外部参考，dual 检查第二参考一致 |
| [汇总](results/summary.csv) | absolute 限有固定预期的主链，omit 按项目剔除。[种子输入](results/seeds.csv)与[稳定性](results/stability.csv)重用全池观测，margin 为新方法与登记中最强对照的命中数之差 |

链表中 reference 是所有方法共享缓存内不同参考输入数，audit 是事后四版重放的不同输入数。主链各为 1,204 至 2,776 和 1,017 至 2,074。每种受控配置单列额外历史派生的 queries，按输入去重，可能与已缓存输入重叠。共同基础语料、历史资格、筛查和事后评分均不占四个被测输入名额。见[来源与许可](results/NOTICE.md)。
