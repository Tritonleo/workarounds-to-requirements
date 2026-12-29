# 有历史依据的保护输入为什么仍会漏检

[四版证据](results/chains.csv) · [历史支持情况](results/support.csv) · [事后核验](results/audit.csv) · [来源与编辑](results/origins.csv) · [完整执行记录](results/observations/)

目标和独立见证分别经 cmark 与 MD4C 确认期望，并由引入前 O、引入后 B、恢复前 F0、恢复后 F 的真实版本核验。三条新链均得到 0111 和 1001。上游断言用于解释修复机制，不将相似文本当作精确证据。

## Marko · 主线 · 代码片段与链接地址

[引入](https://github.com/frostming/marko/commit/2124192950)修复了链接文字中代码片段里的左方括号干扰配对的问题。[恢复](https://github.com/frostming/marko/commit/6d28d24619)让地址在反斜杠后的空白处结束。[修复新增测试](https://github.com/frostming/marko/blob/6d28d24619/tests/test_basic.py#L336-L351)单独展示地址规则。

目标为 ``[x`[`](u)``。将地址改为 ``x\ y`` 后，这串文字本应保持普通文本和行内代码。B 将其错误地变成了链接，F 再次保留普通文本。这一组合需要同时处理标签中的代码、方括号和地址中反斜杠后的空格。

[早期套件](https://app.codecov.io/gh/frostming/marko/commit/88e65f1f51c1e88e9e06a8f0b855200122578b28)只对整篇文档做往返一致性断言，不能把其中的子串都算作通过记录。系统选中整篇原例和带代码的图片组合，后者使用了空地址。两个都保持正确。973 条候选均未击中该组合。普通解析入口也发现同一对变更，未重复计分。

## Python-Markdown · 定向补查 · 条件注释被删除

[变更](https://github.com/Python-Markdown/markdown/commit/f9253495f5)后 `a <!-- b` 能完整保留文字。表格中的特殊注释却从输出消失，[后续修复](https://github.com/Python-Markdown/markdown/commit/c4386475a6)恢复该内容。维护者[新增的 #1590 测试](https://github.com/Python-Markdown/markdown/blob/c4386475a6/tests/test_syntax/blocks/test_html_blocks.py#L1710-L1737)也包含表格和条件注释。已知这个方向后才补找目标。484 个双参考目标里 81 个符合四版要求。

[旧套件](https://app.codecov.io/gh/Python-Markdown/markdown/commit/22e89c1fc346f72218a10e392a0c3b4731912522)中十个原始条目有五个通过公共参考过滤。开发集学到的空尖括号与引用定义偏好把两个保护位都给了空地址输入。组合模板没有构造出表格内的条件注释，596 条候选均漏检。另一条强调解析变更 `97233efa` 虽然找到目标，旧覆盖行却无法对齐到修改作用域，未执行策略或计入分母。

## Mistune · 正式版本 · 图片替代文本改善，标题中的反斜杠丢失

先在单次修改 [85eb54ff](https://github.com/lepture/mistune/commit/85eb54ff) 到 [ecd435a](https://github.com/lepture/mistune/commit/ecd435a) 找到 8 条会恢复的退步。1,176 个补充标题输入都没有提供保持改善的往返目标。保持首个见证不动，另在 [v3.2.0 至 v3.2.1](https://github.com/lepture/mistune/compare/v3.2.0...v3.2.1) 和 [v3.3.2 至 v3.3.3](https://github.com/lepture/mistune/compare/v3.3.2...v3.3.3) 重放。图片替代文本中的 & 原本重复编码，升级后正确。另一条含反斜杠结尾标题的链接在 B 变成了普通文本，后续恢复。[上游断言](https://github.com/lepture/mistune/blob/ecd435a/tests/test_renderers.py#L61-L72)覆盖标题重排。正式版本内含多处修改。

[更早的历史记录](https://app.codecov.io/gh/lepture/mistune/commit/df23edd60b43b639d2e6760ef9dd3d618aa11c21)有 21 个合格父例。最终选择了普通链接和空地址图片组合。链接目的地址与可选标题在模板中被过度简化，979 条候选均漏检。

## 对开发例的回看

Marko 已知的相邻列表故障由不同文本的组合例击中。Mistune 旧例通过其他章节的规范 m493 精确命中。Python-Markdown 旧例已经生成 15 条同方向反例，截断留下 3 条，四次选择仍然没有选中。三者都参与过手动设计。六个案例中没有任何一个满足证据充分阈值。即使所有判定碰巧都和原例池未命中一致，也无法证明判别能力。
