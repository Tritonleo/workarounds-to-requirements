# 逐链证据与漏检位置

[版本和历史截止时间](results/cases.csv) · [四次选择](results/primary.csv) · [上游新增断言](results/upstream.csv) · [全部评分输出](results/replay/)

把修改前、修改后、恢复前和恢复后的提交依次记为 O、B、F0、F。1 表示符合统一参考期望，0 表示不符合。目标要在 O、B 从 0 变 1。保护输入须呈现 1001，且 B 的偏差和独立见证至少共享一种有方向的症状。符合同一症状并不能证明根因相同，所以另报精确文本匹配。筛查面板与策略可能使用相同的公开规范文本。后续恢复与第二套参考实现提供独立验证，不能把它们都写成上游确认过的故障。

## Mistune　检索漏掉可用起点

[引入 5de41fb8](https://github.com/lepture/mistune/commit/5de41fb8e5) · [恢复 fc15c87c](https://github.com/lepture/mistune/commit/fc15c87cc7) · [上游修复 #458](https://github.com/lepture/mistune/pull/458) · [覆盖](https://app.codecov.io/gh/lepture/mistune/commit/fd00f412e26950e6deef95bc17fa09033cba5b5a) · [测试入口](https://github.com/lepture/mistune/blob/fd00f412/tests/test_commonmark.py)

- 2026-03-01 的 21 次上传早于 06-21 修改。目标 m93 处理引用内的续行和标题下划线。回归出现在强调解析。见证 `foo****bar***baz` 原应在一个字面星号之后嵌套强调和加粗。B 只保留加粗，并把多余星号分配到两边。06-26 恢复。
- [历史记录](results/audit.csv)中有 489 个合格候选。项目比较器会忽略部分标签边界换行，研究参考更严格。事后在来源快照重放仅 445 个符合研究标准，O 为 444 个。不能把差异都归因于版本漂移。原始假设和排名没有用重放结果回填。
- 8 个文件的 114 个相关作用域中 56 个有可映射的历史命中，13 个语法类别都有权重。多规则长例排到了前面。唯一能派生见证的历史起点 m415 是 `foo***bar***baz`，只差一个星号。在异上下文组由 380 升到 372。检索上限是 12，派生上限是 2。最终第二个保护例在 O 已经不符合期望。
- 上游新增的 `*a***a*` 与 `*foo***bar*` 均为 0001。它们佐证原始定界符长度参与配对的修复机制，但在 O 已经错误。该链的回归依据是派生见证的双参考一致和四版重放。

## Python-Markdown　生成缺少定界符内部条件

[引入 6f825aa7](https://github.com/Python-Markdown/markdown/commit/6f825aa753) · [恢复 6f69248c](https://github.com/Python-Markdown/markdown/commit/6f69248cc2) · [恢复版测试](https://github.com/Python-Markdown/markdown/blob/6f69248cc2/tests/test_syntax/inline/test_emphasis.py#L838-L844) · [覆盖](https://app.codecov.io/gh/Python-Markdown/markdown/commit/22e89c1fc346f72218a10e392a0c3b4731912522) · [测试入口](https://github.com/Python-Markdown/markdown/blob/22e89c1fc3/tests/test_legacy.py)

- 这是[事后扩展](https://github.com/Tritonleo/workarounds-to-requirements/commit/46e854f)。2025-11-03 的两次上传早于 2026-10-13。2 个文件有覆盖记录，52 个作用域里 34 个有命中。历史 basic 短文本中只有 5/10 通过参考一致性过滤。两条保护输入都围绕同一份横线测试，第二条只是改变了一处换行。上下文特征不同仍可能检查相同内容。
- 见证 `__a "_b"__: x` 原来保留加粗，B 当作纯文本，F0 把中间片段误判为强调，F 恢复加粗。该断言在[更早的提交](https://github.com/Python-Markdown/markdown/blob/a198bb39b2/tests/test_syntax/inline/test_emphasis.py#L834-L840)嵌在方法内部，不能认作已执行的通过记录。恢复版将其移到可发现的测试类。该版本另有[新增断言](https://github.com/Python-Markdown/markdown/blob/6f69248cc2/tests/test_syntax/inline/test_emphasis.py#L910-L916) `**a*b**: x` 也呈 1001。两条引入事件共享恢复提交，只计一条。
- 首个改善 m352 为 `a*"foo"*`。项目因兼容性[撤回标点规则](https://github.com/Python-Markdown/markdown/commit/97233efa)，目标到 F 又不满足统一期望。另取首条到 F 仍然改善的 m372 复跑，所有方法均漏检。此[敏感性检查](results/alternate.csv)用了未来信息选择目标，仅供解释。不能把项目有意保留的兼容行为直接视为缺陷。

## markdown-it　仅用套件覆盖汇总的诊断

四个历史提交的 Travis 配置均通过 Makefile 运行 Mocha，再上传 Coveralls。脚本按活动 good.txt 的原始输入和期望对齐，不用例号猜测。四份报告都没有可用的逐行明细。语法类别取成功例与生产差异的交集。下表的 4 条链都至少有一个端点参加过更早的逐提交搜索。

| 引入与恢复 | 早期构建 | 回归见证和失败位置 |
|---|---|---|
| [8cb29935](https://github.com/markdown-it/markdown-it/commit/8cb29935a3) → [86fd73fc](https://github.com/markdown-it/markdown-it/commit/86fd73fcba) | [1685792](https://coveralls.io/builds/1685792) | m215 改善了引用定义的分块。派生见证把空引用标签与标题下划线组合，B 错认出空链接。1,074 个保护候选均未复现。 |
| [b2aee1a9](https://github.com/markdown-it/markdown-it/commit/b2aee1a978) → [e5696e5b](https://github.com/markdown-it/markdown-it/commit/e5696e5b36) | [3092054](https://coveralls.io/builds/3092054) | m1 改善了制表符保留。m5 的列表代码块丢掉 bar 前两个空格。35 个有效例仅剩 m5。固定手选 I 选中了它，新方法选择了一条转义例和一条换行例。 |
| [07cfbc92](https://github.com/markdown-it/markdown-it/commit/07cfbc9264) → [1ecf143d](https://github.com/markdown-it/markdown-it/commit/1ecf143db0) | [4837820](https://coveralls.io/builds/4837820) | m280 改善空列表项。m264 在两个缩进段之间多留一行，B 把 baz 移出列表。历史起点从第 5 名升至第 2 名，精确见证成功生成，却和另一有效例一同被截掉。 |
| [18dd8e3a](https://github.com/markdown-it/markdown-it/commit/18dd8e3a71) → [c57f593b](https://github.com/markdown-it/markdown-it/commit/c57f593b23) | [7474153](https://coveralls.io/builds/7474153) | m285 修正列表与段落边界。派生见证在引用之后用 14 开始有序列表，B 把它读作引用续行。757 个候选都没命中，入选的一个保护例在 O 就不正确。 |

m5、m264 均出现在恢复版新列入的上游 good.txt，精确文本和输出可从[独立断言表](results/upstream.csv)核对。其余两条为外部派生证据。时间区间有重叠，不能当作独立同分布样本。四条都不用于评价行覆盖增益。

## 没有历史资格的样本

Mistletoe 合并后有 19 条链。所需的规范检查在这些修改前没有可确认的成功门控。例如 [2018 年的 CI](https://github.com/miyuchina/mistletoe/blob/6adfc9d/.travis.yml)执行 [make test](https://github.com/miyuchina/mistletoe/blob/6adfc9d/makefile)，只强制单元测试通过。公开的规范统计脚本不足以证实个别文档通过。没有把修改后的报告挪到前面，也没有把缺证据记成漏检。
