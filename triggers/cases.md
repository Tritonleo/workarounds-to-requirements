# 哪一步丢掉了反例

[实验结论](README.md) · [四版 SHA 与输入](results/cases.csv) · [完整对的排名](results/funnel.csv) · [逐输入记录](results/inputs.csv) · [全部上游复核](results/upstream.csv)

## 在选例前能知道什么

三条主链均为 Markdown 往返转换。用同一软件先输出 Markdown 再转成 HTML，检查结构是否符合参考语义。目标是已经给定的改善输入。另一个独立筛查输入用于定位回归，只在评分时出示。O、B、F0、F 分别指引入前后和恢复前后。三条链目标均为 `0111`，见证均为 `1001`。四个快照无法证明其间每个提交都维持同样的表现。

| 链与覆盖来源 | 上传数 | 最后处理 UTC | 引入分支最早时间 UTC | 可用输入 | 有旧行证据的作用域 | 提取信号 |
|---|---:|---|---|---:|---:|---:|
| [Mistune 引用](https://app.codecov.io/gh/lepture/mistune/commit/9db1a4eabbafd8065d394cc11aa1fef283906ab7) | 15 | 2024-06-01 13:50:46 | 2024-08-15 21:58:36 | 21 | 2 | 0 |
| [Marko 列表](https://app.codecov.io/gh/frostming/marko/commit/5f784a4e26b4666feb0ce291cec5713cc137db8e) | 12 | 2023-09-18 00:24:34 | 2023-10-23 03:35:07 | 1 | 23 | 20 |
| [Marko 续行](https://app.codecov.io/gh/frostming/marko/commit/88e65f1f51c1e88e9e06a8f0b855200122578b28) | 15 | 2026-01-05 11:03:55 | 2026-11-11 02:44:53 | 1 | 1 | 9 |
| [补查 markdown-it-py](https://app.codecov.io/gh/executablebooks/markdown-it-py/commit/f52249e1c26c7e66c8504848f582fcd3de85ab3d) | 1 | 2023-06-01 01:47:47 | 2023-06-02 13:18:38 | 1 | 7 | 31 |
| [补查 Python-Markdown](https://app.codecov.io/gh/Python-Markdown/markdown/commit/22e89c1fc346f72218a10e392a0c3b4731912522) | 2 | 2025-11-03 19:53:05 | 2025-12-29 14:55:34 | 5 | 28 | 15 |

[历史快照](results/admission/)可查文件、行号、作用域、条件来源和输入。上传数按构建会话统计。信号数包含修改前后与相邻上下文的候选属性，不能当作独立覆盖条件数。每条链只取当时最近的合格快照。Mistune 用[历史渲染夹具](https://github.com/lepture/mistune/blob/9db1a4eabb/tests/fixtures/renderer_markdown.txt)中预期 Markdown 与输入参考语义一致的 21/22 例。Marko 当时的[测试](https://github.com/frostming/marko/blob/5f784a4e26/tests/test_basic.py)只断言整篇文档的直接与往返 HTML 归一化后相同。两次快照的文档内容相同，均为 2,558 字符。没有给拆出的任何段落记历史通过。

## 正式三条链

### Mistune 选错了保留下来的那一对

[2024-11-07 引入](https://github.com/lepture/mistune/commit/bf54ef6739) → [2026-06-28 恢复](https://github.com/lepture/mistune/commit/59c35e2b74) · [上游新增输入](https://github.com/lepture/mistune/blob/59c35e2b74/tests/test_renderers.py#L73-L84)

多行引用 m228 得到修复。独立见证为 `- > a\n<b>x</b>\n`。新代码把引用文本尾部的 `>`、空格和换行都裁掉了。HTML 闭合标签的最后一个字符也因此丢失。B 输出含 `x&lt;/b`。字符串调用 `text.rstrip("> \n")` 的隐式条件没有被提取器识别。检索与生成回退到旧规则。

历史输入 922 以 `inline html <a>text</a>` 开头。在第一行前插入引用前缀得到 742，恰好使标签结尾受裁剪影响。原例四版都正确，变体重现回归。旧截断丢掉这对，新截断把它从 72 对中的第 36 位带到 17 对中的第 16 位。最终选中的 517 和 768 仅把 `>  quote` 变成 `>>  quote`，四版全对。失败在选择，根源可追溯到触发条件缺失。后续修复新增的 5 例中 4 例出现 `1001`，另 1 例为 `0001`。

### Marko 列表内的引用定义被挤出候选池

[2023-10-23 引入](https://github.com/frostming/marko/commit/2ecf876d8b) → [2026-11-11 恢复](https://github.com/frostming/marko/commit/417a07ea35) · [上游新增输入](https://github.com/frostming/marko/blob/417a07ea35/tests/test_basic.py#L277-L291)

目标 m320 是列表与块引用的组合。独立见证 m317 为 `- a\n- b\n\n  [ref]: /url\n- d\n`。B 把一份列表拆成了两份。这个见证原本就是规范作者例 1594，也是 1,147 个候选中唯一有效的输入。旧截断留下它，成对截断分配了 19 个共享同一父例的完整对，挤掉了这条无配对的见证。选中的新子例在整篇文档里改了链接文字 `indentation` 的末尾，未改变引用定义所在容器。后续新增的 4 例中 2 例复现。

只分析成对生成会把这条记为生成失败。按整个保护池有无有效输入判定，首次损失在截断。把两种口径同时列出才能看清保留完整对的代价。八成候选扰动的 7 次失利都来自这条见证。

### Marko 的段落续行未生成有效变体

[2026-11-11 引入](https://github.com/frostming/marko/commit/a61dcf6c9d) → [2026-11-26 恢复](https://github.com/frostming/marko/commit/cf99959031) · [上游新增输入](https://github.com/frostming/marko/blob/cf99959031/tests/test_basic.py#L411-L428)

目标 m49 为 `Foo\n    ***\n`，见证为 `*x\n**\n`。B 把普通段落改成了强调。模型提取到空行、转义、缩进和块标记相关信号，最终在历史文档的 HTML 表格两行间增加一个换行。它没有构造出首行未闭合的定界符与下一行连续标记的组合。907 个候选中无有效输入。即使去掉截断也无法挽回。后续新增的 5 例中 4 例复现。本链的 O 就是前一条 Marko 链的 F。

## 补充两项，单独解释

1. [markdown-it-py 引入](https://github.com/executablebooks/markdown-it-py/commit/ba96f34dc1)与[恢复](https://github.com/executablebooks/markdown-it-py/commit/2fcca3a970)。已见提交后追加 typographer 和 replacements 配置，检验转义版权标记 `\(c)`。图片 `![x\]y][a]\n\n[a]: /u` 的替代文字从 `x]y` 变成 `xy`。同配置只有一条合格历史输入，无有效候选，池大小 667。修复版新增夹具中 2/3 在该配置下与双参考共同重现。初次调用补查入口时参数传错，修正入口后重跑，不改策略。
2. [Python-Markdown 引入](https://github.com/Python-Markdown/markdown/commit/07dfa4eb43)与[明确撤销](https://github.com/Python-Markdown/markdown/commit/9933a0a469)。正文为行内代码 x，后附同名带反引号的引用定义，B 输出字面反引号，代码标签消失。1,036 个候选中 12 个符合症状，11 个获双参考支持，截断后全丢失。F0 与 B 相同，撤销还使原目标退回失败，目标为 `0110`。[维护者讨论](https://github.com/Python-Markdown/markdown/pull/1581#issuecomment-3698466329)提及修复不完整，不能据此声称上游确认了这里发现的具体回归。

## 开发集的两次成功能解释什么

[上一轮六条链](../rules/cases.md)全部用于开发。Mistune 的历史例 `foo***bar***baz` 在第一段多加一个星号，恰好跨过模三条件。沿旧函数找到新增辅助函数后，能排到第一。markdown-it 的列表代码块在两段缩进文本之间多加一行空行，得到上轮生成但没留住的精确见证，也排在第一。另四条中两条无有效候选，一条有效对排第 51 被截，一条剩余有效例无配对而落选。开发集中的四条 markdown-it 链只有套件覆盖汇总。

[独立复核](results/audit.csv)显示三条主链的 23 个历史输入记录在来源版本和 O 上均符合参考，原样复测没有一个在 B 退步。在 Marko 两条链对全部合格历史文本穷举提取器提供的单位置编辑，分别尝试 302 和 814 次，均不能得到精确见证。Mistune 缺条件，计数为零，这项检查没有穷举回退规则。即使精确文本不可达，也可能有同症状的其他输入。新增上游例仅在事后读取和重放，采用往返与直接 HTML 比较及外部参考核对，未启动各项目的完整测试套件。
