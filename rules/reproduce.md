# 复现路径

## 离线核算

从仓库根目录用 Python 3.12 运行，不需要联网或下载被测项目。

```bash
python3 -E -B rules/check.py
```

[入口](check.py)核验[摘要](evidence.sha256)及前几轮依赖，执行 11 项边界测试。重算每个快照的通过与可比较位图差异、合并和历史时点资格，从保存的参考查询重建 16 种阶段组合及对照，逐项比对实际选例、评分和 64 次扰动。再复算历史及上游验证表、完整历史起点的派生可达性统计与替代目标。离线模式读取已保存的源码分析、双参考输出和逐起点派生摘要。它不重新编译项目或验证在线服务现状。

## 从源码重放

在一次性 Linux x86-64 环境中准备 Git、curl、GCC、CMake、JDK 17、Node 24、npm 和 CPython 3.12。实验使用 Python 3.12.14、Node 24.22.3。新建一个空目录，命令在 rules 目录运行。上游旧版本会在本地运行，请使用独立环境。

```bash
cd rules
bash rebuild.sh "$(mktemp -d)"
```

[脚本](rebuild.sh)用锁定 SHA 获取 8 个项目、cmark 与 MD4C。Python 和 Node 依赖沿用[上轮](../semantic/reproduce.md)，另固定 Eclipse 编译器及早期标点正则的散列。按归档上传记录及 PR 快照，重建测试成员、双参考面板、主线、正式版及 PR 筛查、逐链依赖图和所有选例，最后逐文件比较。已验证使用留存的原项目版本树和筛查位图重建面板、成员和依赖，重跑入选链及其上游断言和对照。没有从零重拉所有上游历史并重编全部筛查窗口。仓库强推、旧对象消失、平台和超时都可能影响完整重建。

- [源码范围](core.py)按第一父链定位。Marko 和 Mistletoe 对单个输入限制 0.10 秒 CPU，超时或异常记缺失。Marko 有 2 个变更完全没有可比较结果。JS 使用锁定的 commonmark 入口。Java 按类建模，JavaScript 按模块和命名函数近似定位，Python 用 AST。调用关系为同文件的名称匹配，未做动态分派消歧。
- [主线筛查](scan_rules.py)以每个独立参考输入一个比特保存 valid 和 passed，最低位为面板第一行。只在两边都有效时计改善或退步。[正式版](releases.py)限五个 Codecov 项目的第一父链相邻稳定标签，排除跨越范围外核心改动和已有主案例的区间。相同入口且生产目录树完全相同时才复用旧结果。PR 头清单按[设计](design.md)冻结，[重放](drafts.py)核对父提交与分支最早时间。每个 PR 只和自身配对。若需要复查筛选过程，可在各项目克隆内用 `git fetch --no-tags origin "+refs/pull/*/head:refs/screen/pr/*"` 取得公开 PR 头，再从 rules 目录运行 `python3 -B freeze_drafts.py WORK DEST mistune marko markdown-it-py commonmark-java markdown`。[筛选器](freeze_drafts.py)从 2022-07-15 起查找提交，在当次获取的引用上重建了相同的 58 条清单。此后 PR 头可能移动。
- [时间记录](uploads.py)和 [Coveralls](cover.py)分别归档公开历史，不保存账号信息和完整日志。Codecov 的 0、1、2 分别为命中、未命中、部分命中，按文件 totals 核对。重建只复用 traces 中的 lines，源码图重新计算。需要核对在线服务时，可在结果副本上运行 `python3 -B sample.py WORK COPY --online`，其中 WORK 为构建目录、COPY 为 results 副本。接口过期或无法核对时缺失仍是缺失。
- [历史成员](records.py)与[关联](sample.py)只用早于改变的通过和覆盖证据。修改本身只允许生产代码差异。筛查目标及章节为给定条件。后续新增断言仅用于筛查或评分。外部期望由 cmark 提供，候选的 MD4C 一致性另作[事后复核](audit_rules.py)。
- [收集与计分](evaluate_rules.py)先锁定选例，再批量执行 O 和 B。每个方法独立占四次成对检查，重复输入也按该方法各自计费。只有在线选择结束后才执行四版全集审计。平局种子与非预留池八成扰动从存档评分，不再联网。上限 24，受保护人工例始终在池内。

## 结果索引

| 文件 | 可核查的内容 |
|---|---|
| [screen](results/screen.csv) 和 [cases](results/cases.csv) | 各层分母、端点 SHA、截止时间、历史来源、早期逐提交复用 |
| [traces](results/traces/) 与 [replay](results/replay/) | 原始行号、作用域映射、权重依据，选例顺序、真实执行和离线重放 |
| [retrieval](results/retrieval.csv) 和 [reach](results/reach.csv) | 精确见证能否直接检索，若对所有历史输入做同样翻转，哪些起点可达 |
| [stages](results/stages.csv)、[inputs](results/inputs.csv) 和 [primary](results/primary.csv) | 全部阶段互换，完整方法的候选去向及各方法的四个输入编号 |
| [summary](results/summary.csv)、[stability](results/stability.csv) 和 [trials](results/trials.csv) | 分组结果、相对最强对照的差、各种子选择。both-unseen 是主线子集，不另累加 |
| [audit](results/audit.csv)、[upstream](results/upstream.csv)、[alternate](results/alternate.csv) | 来源与 O 的差异、恢复版新出现的字面断言、换用持续改善目标后的结果 |

[数据出处与许可](results/NOTICE.md)列出公开样例的来源。上游断言表以文本首次出现为准，移动到可运行测试类的旧文本另见[案例说明](cases.md)。
