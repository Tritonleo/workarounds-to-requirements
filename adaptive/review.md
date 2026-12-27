# 历史修复核查记录

核查使用上游提交说明、受影响的模块及规范前后输出。先确定本表，再对外部任务打分。编号取自 [CommonMark 0.30](https://spec.commonmark.org/0.30/)。同一提交可能解决多个问题或引入其他偏差。表中仅列按约定分配的主章节。

正式版复查是查阅历史之后新增的敏感性分析。沿同一父链取修复之前最近和修复当时或之后最近的稳定标签（v主.次.补丁）。目标编号同时满足旧标签输出非异常、与父提交的规范化错误完全相同、新标签符合规范，才算跨发布版本复现。只用符合这组条件的编号计入正式版命中，重新取旧标签的反馈。标签指上游源码，不核实包管理器的实际分发状态。

| 修复 | 受影响模块及可观察行为 | 主章节修正例 | 稳定标签范围 | 一致复现例 |
| --- | --- | --- | --- | --- |
| [marked 2c0e47a4](https://github.com/markedjs/marked/commit/2c0e47a4ce04bd83fbb98d1d5a11304c6e8cb2ba) | Renderer 组装图片替代文本时残留内嵌格式标记 | 572, 573, 574, 575, 576, 584, 588 | v15.0.10 → v15.0.11 | 572, 573, 574, 575, 576, 584, 588 |
| [marked e071e25d](https://github.com/markedjs/marked/commit/e071e25d13cdca4472ad9b239a0668ae7d7a51e1) | rules 把不换行空格误作链接标题前的分隔 | 506 | v15.0.9 → v15.0.10 | 506 |
| [marked 72b63739](https://github.com/markedjs/marked/commit/72b63739f478bb5c0c503400fc31dc1133e2b4ce) | Tokenizer 将末尾少右括号的文本解析成链接 | 496 | v15.0.8 → v15.0.9 | 496 |
| [marked d28e4c65](https://github.com/markedjs/marked/commit/d28e4c65ea822a83049de5652cf3446a05d0c6b5) | Tokenizer 对空首行列表项中的缩进代码多保留空格 | 278 | v13.0.1 → v13.0.2 | 278 |
| [marked 7ab81850](https://github.com/markedjs/marked/commit/7ab818502ed537ab8eed22dc9cf4f7602232aa53) | Lexer 把引用结束后的代码续入引用 | 236 | v12.0.2 → v13.0.0 | 236 |
| [marked e9f0eed7](https://github.com/markedjs/marked/commit/e9f0eed707ece9e29c3bf340900d1acb42acaddd) | Tokenizer 把省略引用前缀的续行解析成下划线式标题 | 93 | v12.0.1 → v12.0.2 | 93 |
| [marked e692634f](https://github.com/markedjs/marked/commit/e692634f709245b6bbe0c8eeb0d41c168577316d) | Tokenizer 列表项开头制表符展开宽度错误 | 7 | v4.2.4 → v4.2.5 | 7 |
| [marked 4aee878a](https://github.com/markedjs/marked/commit/4aee878ac913e55941407897a8221040f8817b48) | rules 多行下划线式标题仍是段落 | 81, 82, 95 | v4.2.2 → v4.2.3 | 81, 82, 95 |
| [marked b7eea950](https://github.com/markedjs/marked/commit/b7eea9504bd73872274dbb938ae2baa7c57b6e0e) | rules 带空格或空目标的引用定义解析错误 | 195, 200 | v4.2.2 → v4.2.3 | 195, 200 |
| [marked 44a2a239](https://github.com/markedjs/marked/commit/44a2a2393c20d38da4113daffbda6a9d86092548) | Tokenizer 没有去掉引用定义和代码围栏信息中的转义 | 23, 24 | v4.2.1 → v4.2.2 | 23, 24 |
| [marked 7d196651](https://github.com/markedjs/marked/commit/7d19665167ae389bfaf272a8266de82aba231e7d) | Lexer 改变了代码内容中间的制表符 | 1, 3 | v4.0.13 → v4.0.14 | 1, 3 |
| [mistune 710077ed](https://github.com/lepture/mistune/commit/710077eddac26b530444e39981320294b6505baf) | inline_parser 把转义的强调标记保留为普通文本 | 436, 439, 448, 451 | v2.0.2 → v3.0.0 | 无 |
| [mistune 4622e4b5](https://github.com/lepture/mistune/commit/4622e4b539e0822737e9fd4b47300d269c5ba397) | block_parser 处理多行标题与引用地址错误 | 195, 196, 200, 202, 206, 213, 218 | v2.0.2 → v3.0.0 | 无 |
| [mistune 48f99c1d](https://github.com/lepture/mistune/commit/48f99c1d7ceb3e68ff6d916726012c4a12f65685) | inline_parser 对长度不同的反引号和代码空白处理错误 | 329, 330, 331, 335, 336, 337, 338, 339, 340 | v2.0.2 → v3.0.0 | 无 |
| [mistune b8d26602](https://github.com/lepture/mistune/commit/b8d266022ef0c54d6db734be1d3aa4ec0165ba5b) | inline_parser 对带标题和引用式链接处理错误 | 481, 492, 493, 505, 506, 508, 509, 541, 542, 552, 553, 554, 555, 556, 557, 558, 560, 562 | v2.0.2 → v3.0.0 | 无 |
| [mistune e803146c](https://github.com/lepture/mistune/commit/e803146cfecc6b23d7fa5466328600753b75c20e) | inline_parser 与 renderers 处理普通图片时报错 | 577, 579, 580 | v2.0.2 → v3.0.0 | 无 |
| [mistune c90174e8](https://github.com/lepture/mistune/commit/c90174e89cdfa020e9e8cc2f81b11d6c242a6273) | block_parser 重写列表后续行及嵌套段落识别 | 254, 256, 258, 259, 262, 263, 277, 286, 287, 288, 290 | v2.0.2 → v3.0.0 | 无 |
| [mistune 4890455c](https://github.com/lepture/mistune/commit/4890455cfadb180ea868038a06b0b7edd370eeec) | block_parser 把紧接文字的井号解析成标题 | 64, 70, 71, 72, 73 | v2.0.2 → v3.0.0 | 无 |
| [mistune 0f1b3d38](https://github.com/lepture/mistune/commit/0f1b3d38cd9dba65978ca81e51a1b0e3ef8d5b7b) | inline_parser 强调内遇到转义符时过早结束 | 436, 439, 448, 451, 470, 471 | v2.0.2 → v3.0.0 | 无 |
| [mistune 46cdc77f](https://github.com/lepture/mistune/commit/46cdc77f18bd75943c925ccabc55932f72fde1e7) | block_parser 紧凑列表错误吞掉嵌套引用的段落标签 | 320, 321 | v2.0.2 → v3.0.0 | 320, 321 |

Marked 11 项均复现。Mistune 多项处于 2022 年重写期间，9 项中只有 1 项复现。不同提交可能围绕同一案例反复修正，例如两次强调标记修复。仅把提交作为计数单位。一个提交所有规格输出的改善与回退均记录在 [筛选表](results/screen.csv)。
