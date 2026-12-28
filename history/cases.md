# 四条修复链的证据

[结论](README.md) · [逐例通过记录](results/obligations.csv) · [报告核对表](results/upstream.csv) · [四版原始输出](results/runs/)

按第一父链排序。O、B 是引入前后，F0、F 是恢复前后。表内 HTML 仅为阅读把换行改为空格，原始字节串以 JSON 为准。m 编号来自 CommonMark 0.30。历史规范会重新编号，匹配依据是输入与规范化期望。时间为 UTC。每条链第一行的通过报告是唯一允许流入本轮策略的项目执行证据。后续项目报告只用于独立核对。

## D1　嵌套方括号的链接

使用 [历史报告](https://github.com/dart-lang/markdown/blob/157b8403ef065d25012b50c81311d9c262484c6d/tool/common_mark_stats.json) 与 [同期测试](https://github.com/dart-lang/markdown/blob/157b8403ef065d25012b50c81311d9c262484c6d/tool/common_mark_tests.json)，2016-03-10 02:58。引入分支可见的最早作者或提交时间为 2016-05-19 21:08。该见证在历史报告中为例 475，记录为通过。

目标 [m544](https://spec.commonmark.org/0.30/#example-544) 为 `[bar][foo\\!]\n\n[foo!]: /url\n`。独立见证 [m511](https://spec.commonmark.org/0.30/#example-511) 为 `[link [foo [bar]]](/uri)\n`。

| 快照 | 上游提交 | 目标输出 | 见证输出 |
|---|---|---|---|
| O | [`12b08114`](https://github.com/dart-lang/markdown/commit/12b0811409956c524901ac8fbb5ced3cf5196a3e) | `<p>[bar][foo\!]</p>` | `<p><a href="/uri">link [foo [bar]]</a></p>` |
| B | [`734b16f8`](https://github.com/dart-lang/markdown/commit/734b16f8ba57d36bd967c0706318b12c1700bb7f) | `<p>[bar][foo!]</p>` | `<p>[link [foo [bar]]](/uri)</p>` |
| F0 | [`f98bdbff`](https://github.com/dart-lang/markdown/commit/f98bdbff8fd61a3a54827352d6e035e9fe463822) | `<p>[bar][foo!]</p>` | `<p>[link [foo [bar]]](/uri)</p>` |
| F | [`1f7125ee`](https://github.com/dart-lang/markdown/commit/1f7125ee1cec1569547c87a8c2dbf0a52b06d4b2) | `<p>[bar][foo!]</p>` | `<p><a href="/uri">link [foo [bar]]</a></p>` |

上游恢复记录为 [例 483 · fail](https://github.com/dart-lang/markdown/blob/f98bdbff8fd61a3a54827352d6e035e9fe463822/tool/common_mark_stats.json) → [例 483 · strict](https://github.com/dart-lang/markdown/blob/1f7125ee1cec1569547c87a8c2dbf0a52b06d4b2/tool/common_mark_stats.json)。本轮实际选中的两条保护输入为 [m548](https://spec.commonmark.org/0.30/#example-548)（历史例 512） 和 [m550](https://spec.commonmark.org/0.30/#example-550)（历史例 514），四版均正确。[本链执行记录](results/runs/dart-734b16f8ba.json)

修改后，未解析的引用标签中多余的反斜杠消失。嵌套的行内链接却被当成普通文字。新池有 5 个有效例，其中两个从通过记录翻转链接标签得到。截断保住原见证。最后两次保护都指向带定义的引用形式，漏掉保留下来的行内链接。

## D2　分隔线与引用块

使用 [历史报告](https://github.com/dart-lang/markdown/blob/602ed2a27a4a45969ea425381c0e677795e89f72/tool/common_mark_stats.json) 与 [同期测试](https://github.com/dart-lang/markdown/blob/602ed2a27a4a45969ea425381c0e677795e89f72/tool/common_mark_tests.json)，2016-07-05 18:01。引入分支可见的最早作者或提交时间为 2016-07-07 01:29。该见证在历史报告中为例 209，记录为通过。

目标 [m43](https://spec.commonmark.org/0.30/#example-43) 为 `***\n---\n___\n`。独立见证 [m249](https://spec.commonmark.org/0.30/#example-249) 为 `> bar\n>\nbaz\n`。

| 快照 | 上游提交 | 目标输出 | 见证输出 |
|---|---|---|---|
| O | [`602ed2a2`](https://github.com/dart-lang/markdown/commit/602ed2a27a4a45969ea425381c0e677795e89f72) | `<h2>***</h2> <hr />` | `<blockquote> <p>bar</p></blockquote> <p>baz</p>` |
| B | [`93ca7a01`](https://github.com/dart-lang/markdown/commit/93ca7a01a27ef0c9338b1fa4ff5c2776d35e5760) | `<hr /> <hr /> <hr />` | `<blockquote> <p>bar baz</p></blockquote>` |
| F0 | [`fe889bc6`](https://github.com/dart-lang/markdown/commit/fe889bc672649a3ad1e53c0dc4a5ec7db8b36212) | `<hr /> <hr /> <hr />` | `<blockquote> <p>bar</p> <p>baz</p> </blockquote>` |
| F | [`a70b93a1`](https://github.com/dart-lang/markdown/commit/a70b93a1a004cc1da04a3e3ea59821ef8391e0d6) | `<hr /> <hr /> <hr />` | `<blockquote> <p>bar</p> </blockquote> <p>baz</p>` |

上游恢复记录为 [例 249 · fail](https://github.com/dart-lang/markdown/blob/fe889bc672649a3ad1e53c0dc4a5ec7db8b36212/tool/common_mark_stats.json) → [例 249 · strict](https://github.com/dart-lang/markdown/blob/a70b93a1a004cc1da04a3e3ea59821ef8391e0d6/tool/common_mark_stats.json)。本轮实际选中的两条保护输入为 [m46](https://spec.commonmark.org/0.30/#example-46)（历史例 14） 和 [m57](https://spec.commonmark.org/0.30/#example-57)（历史例 25），四版均正确。[本链执行记录](results/runs/dart-93ca7a01a2.json)

三行分隔符被正确识别。含空引用行的示例却把后续普通段落并进引用块。历史中的见证在异上下文排序第 165，检索只取前 12。原版生成器也没有构造出同类例。恢复前的错误形态已变成引用块内两个段落，四版匹配只能说明同一断言再度成立。

## D3　列表续行与制表符

使用 [历史报告](https://github.com/dart-lang/markdown/blob/6796a5b70d89e2832dd461f740dcac8a7a95b414/tool/common_mark_stats.json) 与 [同期测试](https://github.com/dart-lang/markdown/blob/6796a5b70d89e2832dd461f740dcac8a7a95b414/tool/common_mark_tests.json)，2016-07-08 00:52。引入分支可见的最早作者或提交时间为 2016-07-08 16:44。该见证在历史报告中为例 4，记录为通过。

目标 [m256](https://spec.commonmark.org/0.30/#example-256) 为 `- one\n\n  two\n`。独立见证 [m4](https://spec.commonmark.org/0.30/#example-4) 为 `  - foo\n\n\tbar\n`。

| 快照 | 上游提交 | 目标输出 | 见证输出 |
|---|---|---|---|
| O | [`c7d0377e`](https://github.com/dart-lang/markdown/commit/c7d0377e275977f761250ed8978c141be78a7c37) | `<ul><li>one</li></ul> <p>  two</p>` | `<ul><li> <p>foo</p> <p>bar</p></li></ul>` |
| B | [`547f9a2b`](https://github.com/dart-lang/markdown/commit/547f9a2b24da8947e5ac3348ab436def780a482e) | `<ul><li> <p>one</p> <p>two</p></li></ul>` | `<ul><li>foo</li></ul> <pre><code>bar </code></pre>` |
| F0 | [`fa0917d8`](https://github.com/dart-lang/markdown/commit/fa0917d88bd688b7d0c97e2d07cf8611deb96f77) | `<ul><li> <p>one</p> <p>two</p></li></ul>` | `<ul><li>foo</li></ul> <pre><code>bar </code></pre>` |
| F | [`add9a577`](https://github.com/dart-lang/markdown/commit/add9a577ddba14513732d6968cdc4b2bc231a155) | `<ul><li> <p>one</p> <p>two</p></li></ul>` | `<ul><li> <p>foo</p> <p>bar</p></li></ul>` |

上游恢复记录为 [例 4 · fail](https://github.com/dart-lang/markdown/blob/fa0917d88bd688b7d0c97e2d07cf8611deb96f77/tool/common_mark_stats.json) → [例 4 · loose](https://github.com/dart-lang/markdown/blob/add9a577ddba14513732d6968cdc4b2bc231a155/tool/common_mark_stats.json)。本轮实际选中的两条保护输入为 [m255](https://spec.commonmark.org/0.30/#example-255)（历史例 215） 和 [m261](https://spec.commonmark.org/0.30/#example-261)（历史例 221），四版均正确。[本链执行记录](results/runs/dart-547f9a2b24.json)

修改使列表中的两个段落正确归属同一列表项。遇到制表符时，后一个段落却被渲染为代码块。历史原例排第 29，没有被检索。新生成器对另一条成功记录翻转续行缩进，生成 `- one\n\n\ttwo\n`，与旧池中的另一条有效例一起在截断时丢失。恢复报告给出 loose，统一判据通过。

## D4　链接定义与标题

使用 [历史报告](https://github.com/dart-lang/markdown/blob/80e67ff3e81240e3dd431373222c18cc783775c3/tool/common_mark_stats.json) 与 [同期测试](https://github.com/dart-lang/markdown/blob/80e67ff3e81240e3dd431373222c18cc783775c3/tool/common_mark_tests.json)，2016-07-10 21:12。引入分支可见的最早作者或提交时间为 2016-07-11 17:02。同期测试文件里没有这条见证。

目标 [m193](https://spec.commonmark.org/0.30/#example-193) 为 `   [foo]: \n      /url  \n           'the title'  \n\n[foo]\n`。独立见证 [m216](https://spec.commonmark.org/0.30/#example-216) 为 `[foo]: /url\n===\n[foo]\n`。

| 快照 | 上游提交 | 目标输出 | 见证输出 |
|---|---|---|---|
| O | [`2725a47b`](https://github.com/dart-lang/markdown/commit/2725a47bbf0e93e32a73caca05778478326b03ac) | `<p>   [foo]:        /url<br />            'the title'  </p> <p>[foo]</p>` | `<p>=== <a href="/url">foo</a></p>` |
| B | [`2699d171`](https://github.com/dart-lang/markdown/commit/2699d17131bdc7aafcff7a9e21acf210f9015c15) | `<p><a href="/url" title="the title">foo</a></p>` | `<h1>[foo]: /url</h1> <p>[foo]</p>` |
| F0 | [`e8f84dc2`](https://github.com/dart-lang/markdown/commit/e8f84dc2987fb01bb3d0bab26dee7db197695e3e) | `<p><a href="/url" title="the title">foo</a></p>` | `<h1>[foo]: /url</h1> <p>[foo]</p>` |
| F | [`ccd3c8b0`](https://github.com/dart-lang/markdown/commit/ccd3c8b04c31b599cbbe007be0aac09d97642385) | `<p><a href="/url" title="the title">foo</a></p>` | `<p>=== <a href="/url">foo</a></p>` |

上游恢复记录为 [例 216 · fail](https://github.com/dart-lang/markdown/blob/e8f84dc2987fb01bb3d0bab26dee7db197695e3e/tool/common_mark_stats.json) → [例 216 · strict](https://github.com/dart-lang/markdown/blob/ccd3c8b04c31b599cbbe007be0aac09d97642385/tool/common_mark_stats.json)。本轮实际选中的两条保护输入为 [m211](https://spec.commonmark.org/0.30/#example-211)（历史例 173） 和 [m214](https://spec.commonmark.org/0.30/#example-214)（历史例 176），四版均正确。[本链执行记录](results/runs/dart-2699d17131.json)

多行链接定义开始生效。定义后直接跟等号行时，解析器却把定义当成标题。该见证在所用历史报告对应的测试文件中缺席，来自旧池已有的作者例。它是唯一有效例，未进入 24 席。历史成功排序无法为未记录的交互提供正证据。

## 分母与重复计数

另一条改善 m81、回归 m215 的[引入提交](https://github.com/dart-lang/markdown/commit/31441180d2949d1885582b93175b137b2dcdf5d1)与 D4 共用恢复提交，按预先规则并入 D4。四条代表链没有共用引入或恢复提交，但时间区间全部重叠。将时间重叠也视为同组，只剩一个独立区间。

[报告区间](results/cases.csv)另有 3 条。两个有历史依据的区间重用 D3 和 D4 的引入及恢复提交。另一个区间的目标变成 m49，回归仍为 m511。它的截止时间前没有符合严格时间条件的报告，按旧策略回退。三条都没有四次命中，均未并入主样本。
