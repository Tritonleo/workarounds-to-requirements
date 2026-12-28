# 八条新链的原始证据

[实验结论](README.md) · [逐次选择](results/primary.csv) · [每个输入的来源和判定](results/inputs.csv) · [筛查汇总](results/history.csv)

O、B 为改动前后，F0、F 为后续恢复前后。按固定规范的结构、属性和文本判定。目标前两版应错、对。见证四版应对、错、错、对。首次失去机会按完整新流程 111 的主种子记录。每个提交号链接到上游，样例号链接到独立规范。

| 项目 | O | B | F0 | F | 目标 | 见证 | 111 |
|---|---|---|---|---|---|---|---|
| commonmark.js | [22f7292b9](https://github.com/commonmark/commonmark.js/commit/22f7292b9ec5f571d8b2ea863e32ba0fae99aefd) | [35a07a30d](https://github.com/commonmark/commonmark.js/commit/35a07a30dc393ad7839d550bb62339f3456169e9) | [35a07a30d](https://github.com/commonmark/commonmark.js/commit/35a07a30dc393ad7839d550bb62339f3456169e9) | [7b6790d5f](https://github.com/commonmark/commonmark.js/commit/7b6790d5f57a509e8bfb04d7adc09e0aeedd8c75) | [m352](https://spec.commonmark.org/0.30/#example-352) | [m15](https://spec.commonmark.org/0.30/#example-15) | 命中 |
| commonmark.py | [c5237efab](https://github.com/readthedocs/commonmark.py/commit/c5237efabd0cf9e90e0a6723e06dcbc078d12fe2) | [ee9d6f905](https://github.com/readthedocs/commonmark.py/commit/ee9d6f9056453b51f5651967e2f22e5ed6ba4a61) | [f24d0a886](https://github.com/readthedocs/commonmark.py/commit/f24d0a886cd0106dfbf87183b9297f386f3a3867) | [ea908adb9](https://github.com/readthedocs/commonmark.py/commit/ea908adb9568b4589dd1c2d2d9cccafbdf9355cf) | [m1](https://spec.commonmark.org/0.30/#example-1) | [m5](https://spec.commonmark.org/0.30/#example-5) | 选择漏检 |
| commonmark.py | [ef0f9dc2a](https://github.com/readthedocs/commonmark.py/commit/ef0f9dc2a3d2e1b3efb3ad61652c6c0ec5048644) | [cbc61d666](https://github.com/readthedocs/commonmark.py/commit/cbc61d666db07e34d3b0112a37693665d3c3be8f) | [75add1764](https://github.com/readthedocs/commonmark.py/commit/75add1764db6f4e168d0f349c378fe7091b47f85) | [1b68ed885](https://github.com/readthedocs/commonmark.py/commit/1b68ed885fc66afdcf8323dc1b9afaedb1844639) | [m81](https://spec.commonmark.org/0.30/#example-81) | [m195](https://spec.commonmark.org/0.30/#example-195) | 生成遗漏 |
| markdown-it | [8da8eff8d](https://github.com/markdown-it/markdown-it/commit/8da8eff8da1ea689967d2ee2abba5f26e7bc8f78) | [ecd010c02](https://github.com/markdown-it/markdown-it/commit/ecd010c020b33b8967f67288dfa14600effa7ad1) | [387f3f0a8](https://github.com/markdown-it/markdown-it/commit/387f3f0a8ebaf21b70468deadf1414c9a3562d55) | [3ba6f8b6d](https://github.com/markdown-it/markdown-it/commit/3ba6f8b6d28a7d75fc4e11decb890b4979ba3e50) | [m361](https://spec.commonmark.org/0.30/#example-361) | [m376](https://spec.commonmark.org/0.30/#example-376) | 截断丢失 |
| mistune | [eb4edac07](https://github.com/lepture/mistune/commit/eb4edac078a43db665c04019749469cf7c77d1c3) | [f073561d8](https://github.com/lepture/mistune/commit/f073561d8d2aae6fcdc9b2c196a53032a2f0a181) | [c1bbf7694](https://github.com/lepture/mistune/commit/c1bbf7694992bdce0c11391af2b191a44cd5a465) | [627caaed0](https://github.com/lepture/mistune/commit/627caaed05b97da11508ef59ca6fe3b37332afdb) | [m85](https://spec.commonmark.org/0.30/#example-85) | [m118](https://spec.commonmark.org/0.30/#example-118) | 生成遗漏 |
| mistune | [3a07f553e](https://github.com/lepture/mistune/commit/3a07f553eb6657e4fec4daeba543cc51a29f34ff) | [dd0e984a8](https://github.com/lepture/mistune/commit/dd0e984a85f77f6ff80de4a48e3e512dec4d5653) | [39f55401f](https://github.com/lepture/mistune/commit/39f55401f08b3b0de025d55f8ab2b42a69b257fa) | [d89b839b7](https://github.com/lepture/mistune/commit/d89b839b720d0a9bbce60320b63a217181c90bd5) | [m366](https://spec.commonmark.org/0.30/#example-366) | [m393](https://spec.commonmark.org/0.30/#example-393) | 截断丢失 |
| mistune | [caac39419](https://github.com/lepture/mistune/commit/caac3941901cf40d51fd55d9605f4c860f3c659c) | [0a0a9e73a](https://github.com/lepture/mistune/commit/0a0a9e73af2c92b26ad6cab3bd9d03eb14cd5e0e) | [0a0a9e73a](https://github.com/lepture/mistune/commit/0a0a9e73af2c92b26ad6cab3bd9d03eb14cd5e0e) | [41e02ebf2](https://github.com/lepture/mistune/commit/41e02ebf22937ecf2df3b85fb95e8de7c1d4de2a) | [m132](https://spec.commonmark.org/0.30/#example-132) | [m122](https://spec.commonmark.org/0.30/#example-122) | 选择漏检 |
| remarkable | [46402a32b](https://github.com/jonschlinkert/remarkable/commit/46402a32b44fcb46e902834a162ea10489a8bb68) | [5a73b286b](https://github.com/jonschlinkert/remarkable/commit/5a73b286b6b346df93c08d94c16b6aa67f800823) | [5d772b9bb](https://github.com/jonschlinkert/remarkable/commit/5d772b9bb66074959ff2772e18987e7e4a938e89) | [f74bbf251](https://github.com/jonschlinkert/remarkable/commit/f74bbf2515f0e57875bfee4cf858d922d06c2a54) | [m407](https://spec.commonmark.org/0.30/#example-407) | [m384](https://spec.commonmark.org/0.30/#example-384) | 选择漏检 |

另两次引入与以上链共享提交，按预定规则不重复计数。

- remarkable [f74bbf251](https://github.com/jonschlinkert/remarkable/commit/f74bbf2515f0e57875bfee4cf858d922d06c2a54) 后由 [666e94a47](https://github.com/jonschlinkert/remarkable/commit/666e94a47a2932f1e0e09ef38b712606493e47ae) 恢复。
- commonmark.js [7b6790d5f](https://github.com/commonmark/commonmark.js/commit/7b6790d5f57a509e8bfb04d7adc09e0aeedd8c75) 后由 [f5a05888f](https://github.com/commonmark/commonmark.js/commit/f5a05888ff318178bf2107a7bd8013898816257a) 恢复。

以下文本使用 JSON 字符串保留换行、制表符和尾空格。括号中的四位数依时间顺序表示是否正确，1 为正确，0 为不符合规范。单看对错还不能确认与见证同方向。列出的命中方法包含全部八个消融配置和四个外部对照。

## commonmark.js · 35a07a30dc

- 引入 [35a07a30d](https://github.com/commonmark/commonmark.js/commit/35a07a30dc393ad7839d550bb62339f3456169e9) 2014-11-09 Changed parseEmphasis to just put things on stack.
- 恢复 [7b6790d5f](https://github.com/commonmark/commonmark.js/commit/7b6790d5f57a509e8bfb04d7adc09e0aeedd8c75) 2014-11-09 Added processEmphasis, run at end of parseInlines.
- 命中方法 000、001、010、011、100、101、110、111、H、I、C+

给星号前加一个空格，输入应从字面文字变为强调。新策略第二次测试命中。引入提交把强调处理推迟，下一次改动补上后处理。此时原目标再次失败。这个同日的中间状态不提供持久改善的证据。

```text
目标 m352 "a*\"foo\"*\n"
预期 "<p>a*&quot;foo&quot;*</p>\n"
O  "<p>a<em>&quot;foo&quot;</em></p>\n"
B  "<p>a*&quot;foo&quot;*</p>\n"
F0 "<p>a*&quot;foo&quot;*</p>\n"
F  "<p>a<em>&quot;foo&quot;</em></p>\n"

见证 m15 "\\\\*emphasis*\n"
预期 "<p>\\<em>emphasis</em></p>\n"
O  "<p>\\<em>emphasis</em></p>\n"
B  "<p>\\*emphasis*</p>\n"
F0 "<p>\\*emphasis*</p>\n"
F  "<p>\\<em>emphasis</em></p>\n"

第1次 (0110) "a*\"foo\"*\n"
第2次 (1001) "a *\"foo\"*\n"
第3次 (0110) "w*\"www\"*\n"
第4次 (0110) "ax*\"foo\"*\n"
```

## commonmark.py · ee9d6f9056

- 引入 [ee9d6f905](https://github.com/readthedocs/commonmark.py/commit/ee9d6f9056453b51f5651967e2f22e5ed6ba4a61) 2016-01-04 Merge pull request #34 from nikolas/spec-v23
- 恢复 [ea908adb9](https://github.com/readthedocs/commonmark.py/commit/ea908adb9568b4589dd1c2d2d9cccafbdf9355cf) 2016-05-09 Merge pull request #61 from rtfd/spec-0.25
- 命中方法 011、100、101、110、I、C+
- 上游同期规范也有对应的[目标](https://github.com/readthedocs/commonmark.py/blob/ee9d6f9056453b51f5651967e2f22e5ed6ba4a61/spec.txt#L266)和[恢复见证](https://github.com/readthedocs/commonmark.py/blob/ea908adb9568b4589dd1c2d2d9cccafbdf9355cf/spec.txt#L305)。

制表符保留改善了独立代码块，却把列表内代码块的两个前导空格吃掉了。保留池中还有 5 个有效例。两次保护都在独立代码块调整缩进，未测试列表上下文。手写 I 直接命中规范原例。

```text
目标 m1 "\tfoo\tbaz\t\tbim\n"
预期 "<pre><code>foo\tbaz\t\tbim\n</code></pre>\n"
O  "<pre><code>foo baz     bim\n</code></pre>\n"
B  "<pre><code>foo\tbaz\t\tbim\n</code></pre>\n"
F0 "<pre><code>foo\tbaz\t\tbim\n</code></pre>\n"
F  "<pre><code>foo\tbaz\t\tbim\n</code></pre>\n"

见证 m5 "- foo\n\n\t\tbar\n"
预期 "<ul>\n<li>\n<p>foo</p>\n<pre><code>  bar\n</code></pre>\n</li>\n</ul>\n"
O  "<ul>\n<li><p>foo</p>\n<pre><code>  bar\n</code></pre></li>\n</ul>\n"
B  "<ul>\n<li>\n<p>foo</p>\n<pre><code>bar\n</code></pre>\n</li>\n</ul>\n"
F0 "<ul>\n<li>\n<p>foo</p>\n<pre><code>bar\n</code></pre>\n</li>\n</ul>\n"
F  "<ul>\n<li>\n<p>foo</p>\n<pre><code>  bar\n</code></pre>\n</li>\n</ul>\n"

第1次 (0111) "\tfoo\tbaz\t\tbim\n"
第2次 (1111) "foo\tbaz\t\tbim\n"
第3次 (0111) "\twww\twww\t\twww\n"
第4次 (0111) "    foo\tbaz\t\tbim\n"
```

## commonmark.py · cbc61d666d

- 引入 [cbc61d666](https://github.com/readthedocs/commonmark.py/commit/cbc61d666db07e34d3b0112a37693665d3c3be8f) 2016-01-19 Merge pull request #52 from nikolas/spec-0.24
- 恢复 [1b68ed885](https://github.com/readthedocs/commonmark.py/commit/1b68ed885fc66afdcf8323dc1b9afaedb1844639) 2019-05-02 Merge pull request #143 from iamahuman/fix029
- 命中方法 无
- 上游同期规范也有对应的[目标](https://github.com/readthedocs/commonmark.py/blob/cbc61d666db07e34d3b0112a37693665d3c3be8f/spec.txt#L879)和[恢复见证](https://github.com/readthedocs/commonmark.py/blob/1b68ed885fc66afdcf8323dc1b9afaedb1844639/spec.txt#L2846)。

多行下划线标题恢复。带空格的引用式链接地址退步。输入生成只围绕标题和同章种子，未覆盖链接定义。该提交是一次规范版本合并。

```text
目标 m81 "Foo *bar\nbaz*\n====\n"
预期 "<h1>Foo <em>bar\nbaz</em></h1>\n"
O  "<p>Foo <em>bar\nbaz</em>\n====</p>\n"
B  "<h1>Foo <em>bar\nbaz</em></h1>\n"
F0 "<h1>Foo <em>bar\nbaz</em></h1>\n"
F  "<h1>Foo <em>bar\nbaz</em></h1>\n"

见证 m195 "[Foo bar]:\n<my url>\n'title'\n\n[Foo bar]\n"
预期 "<p><a href=\"my%20url\" title=\"title\">Foo bar</a></p>\n"
O  "<p><a href=\"my%20url\" title=\"title\">Foo bar</a></p>\n"
B  "<p>[Foo bar]:\n<my url>\n'title'</p>\n<p>[Foo bar]</p>\n"
F0 "<p>[Foo bar]:\n<my url>\n'title'</p>\n<p>[Foo bar]</p>\n"
F  "<p><a href=\"my%20url\" title=\"title\">Foo bar</a></p>\n"

第1次 (0111) "Foo *bar\nbaz*\n====\n"
第2次 (1111) "Foo *bar\nbaz*\n\n====\n"
第3次 (0111) "www *www\nwww*\n====\n"
第4次 (0111) "Foo *bar\nbaz* \n====\n"
```

## markdown-it · ecd010c020

- 引入 [ecd010c02](https://github.com/markdown-it/markdown-it/commit/ecd010c020b33b8967f67288dfa14600effa7ad1) 2015-03-02 Bring emphasis up to spec
- 恢复 [3ba6f8b6d](https://github.com/markdown-it/markdown-it/commit/3ba6f8b6d28a7d75fc4e11decb890b4979ba3e50) 2015-03-11 Tweak scanDelims algorithm
- 命中方法 000、001、100、101

修改避免了西里尔字母间的下划线被当成强调，却漏掉标点旁合法的强调。完整池只有一条有效作者例。旧截断留下它，旧流程第二次命中。新截断删除它，事后放回时也只有上轮选择器命中。

```text
目标 m361 "пристаням_стремятся_\n"
预期 "<p>пристаням_стремятся_</p>\n"
O  "<p>пристаням<em>стремятся</em></p>\n"
B  "<p>пристаням_стремятся_</p>\n"
F0 "<p>пристаням_стремятся_</p>\n"
F  "<p>пристаням_стремятся_</p>\n"

见证 m376 "_(bar)_.\n"
预期 "<p><em>(bar)</em>.</p>\n"
O  "<p><em>(bar)</em>.</p>\n"
B  "<p>_(bar)_.</p>\n"
F0 "<p>_(bar)_.</p>\n"
F  "<p><em>(bar)</em>.</p>\n"

第1次 (0111) "пристаням_стремятся_\n"
第2次 (1111) "пристаням._стремятся_\n"
第3次 (0111) "\nпристаням_стремятся_\n"
第4次 (1111) "пристанямx_стремятся_\n"
```

## mistune · f073561d8d

- 引入 [f073561d8](https://github.com/lepture/mistune/commit/f073561d8d2aae6fcdc9b2c196a53032a2f0a181) 2014-02-26 Remove right white space of a code block
- 恢复 [627caaed0](https://github.com/lepture/mistune/commit/627caaed05b97da11508ef59ca6fe3b37332afdb) 2014-11-12 Some small fix to mark the output more like common mark
- 命中方法 无

去掉代码块的多余行尾空白时，也去掉了普通缩进代码中应保留的尾空格。生成器改变分隔线缩进和换行，未产生同时满足四版和症状判据的保护输入。恢复前缺失的末尾换行与最初的尾空格丢失不完全相同。

```text
目标 m85 "    Foo\n    ---\n\n    Foo\n---\n"
预期 "<pre><code>Foo\n---\n\nFoo\n</code></pre>\n<hr />\n"
O  "<pre><code>Foo\n---\n\nFoo\n\n</code></pre>\n<hr>\n"
B  "<pre><code>Foo\n---\n\nFoo\n</code></pre>\n<hr>\n"
F0 "<pre><code>Foo\n---\n\nFoo\n</code></pre>\n<hr>\n"
F  "<pre><code>Foo\n---\n\nFoo\n</code></pre>\n<hr>\n"

见证 m118 "    foo  \n"
预期 "<pre><code>foo  \n</code></pre>\n"
O  "<pre><code>foo  \n</code></pre>\n"
B  "<pre><code>foo\n</code></pre>\n"
F0 "<pre><code>foo  </code></pre>\n"
F  "<pre><code>foo  \n</code></pre>\n"

第1次 (0111) "    Foo\n    ---\n\n    Foo\n---\n"
第2次 (1101) "    Foo\n    ---\n\n    Foo\n\t---\n"
第3次 (0111) "    www\n    ---\n\n    www\n---\n"
第4次 (0111) "    Foo\n    ---\n\n    Foo\n ---\n"
```

## mistune · dd0e984a85

- 引入 [dd0e984a8](https://github.com/lepture/mistune/commit/dd0e984a85f77f6ff80de4a48e3e512dec4d5653) 2014-11-09 emphasis strikethrough and code should not accept newline.
- 恢复 [d89b839b7](https://github.com/lepture/mistune/commit/d89b839b720d0a9bbce60320b63a217181c90bd5) 2015-05-28 double_emphasis emphasis code strikethrough allow linebreaks
- 命中方法 无

禁止强调跨行改善了目标，破坏多行嵌套的加粗。两条合格保护例均被截断。手工逐条放回后静态 C+ 两次均检出，新旧选择器均未检出。恢复时目标又退步。

```text
目标 m366 "*foo bar\n*\n"
预期 "<p>*foo bar\n*</p>\n"
O  "<p><em>foo bar</em></p>\n"
B  "<p>*foo bar\n*</p>\n"
F0 "<p>*foo bar\n*</p>\n"
F  "<p><em>foo bar</em></p>\n"

见证 m393 "**Gomphocarpus (*Gomphocarpus physocarpus*, syn.\n*Asclepias physocarpa*)**\n"
预期 "<p><strong>Gomphocarpus (<em>Gomphocarpus physocarpus</em>, syn.\n<em>Asclepias physocarpa</em>)</strong></p>\n"
O  "<p><strong>Gomphocarpus (<em>Gomphocarpus physocarpus</em>, syn.\n<em>Asclepias physocarpa</em>)</strong></p>\n"
B  "<p><em>*Gomphocarpus (</em>Gomphocarpus physocarpus*, syn.\n<em>Asclepias physocarpa</em>)**</p>\n"
F0 "<p><em>*Gomphocarpus (</em>Gomphocarpus physocarpus*, syn.\n<em>Asclepias physocarpa</em>)**</p>\n"
F  "<p><strong>Gomphocarpus (<em>Gomphocarpus physocarpus</em>, syn.\n<em>Asclepias physocarpa</em>)</strong></p>\n"

第1次 (0110) "*foo bar\n*\n"
第2次 (1111) "*foo bar*\n"
第3次 (0110) "*www www\n*\n"
第4次 (0000) "*foo bar *\n"
```

## mistune · 0a0a9e73af

- 引入 [0a0a9e73a](https://github.com/lepture/mistune/commit/0a0a9e73af2c92b26ad6cab3bd9d03eb14cd5e0e) 2020-04-20 Trim leading spaces for fenced code
- 恢复 [41e02ebf2](https://github.com/lepture/mistune/commit/41e02ebf22937ecf2df3b85fb95e8de7c1d4de2a) 2020-04-20 Fix fenced code block
- 命中方法 110、I、C+

围栏内容去缩进改善，但内层异类围栏会被错误解析。115 条有效保护例截断后剩 1 条。手写 I、C+ 与同池上轮选择器都能命中该变体。新选择只检查原目标的内容与缩进，两条保护输入在 O 都不符合规范。

```text
目标 m132 "  ```\naaa\n  aaa\naaa\n  ```\n"
预期 "<pre><code>aaa\naaa\naaa\n</code></pre>\n"
O  "<pre><code>aaa\n  aaa\naaa\n</code></pre>\n"
B  "<pre><code>aaa\naaa\naaa\n</code></pre>\n"
F0 "<pre><code>aaa\naaa\naaa\n</code></pre>\n"
F  "<pre><code>aaa\naaa\naaa\n</code></pre>\n"

见证 m122 "```\naaa\n~~~\n```\n"
预期 "<pre><code>aaa\n~~~\n</code></pre>\n"
O  "<pre><code>aaa\n~~~\n</code></pre>\n"
B  "<pre><code>aaa\n</code></pre>\n<pre><code>\n</code></pre>\n"
F0 "<pre><code>aaa\n</code></pre>\n<pre><code>\n</code></pre>\n"
F  "<pre><code>aaa\n~~~\n</code></pre>\n"

第1次 (0111) "  ```\naaa\n  aaa\naaa\n  ```\n"
第2次 (0111) "  ```aaa\n  aaa\naaa```\n"
第3次 (0111) "  ```\nwww\n  www\nwww\n  ```\n"
第4次 (0000) "   ```\naaa\n  aaa\naaa\n  ```\n"
```

## remarkable · 5a73b286b6

- 引入 [5a73b286b](https://github.com/jonschlinkert/remarkable/commit/5a73b286b6b346df93c08d94c16b6aa67f800823) 2014-10-18 Update emphasis rule to the latest CommonMark spec
- 恢复 [f74bbf251](https://github.com/jonschlinkert/remarkable/commit/f74bbf2515f0e57875bfee4cf858d922d06c2a54) 2014-10-22 Tweak emphasis parsing algorithm
- 命中方法 无

嵌套下划线改善时引入词内误强调。新生成器补入在首个下划线前加字母的保护输入，且新截断保留了它。新选择器把两个名额都用在尾部，两个输入都随修改改善，无法暴露退步。

```text
目标 m407 "__foo_ bar_\n"
预期 "<p><em><em>foo</em> bar</em></p>\n"
O  "<p>__foo_ bar_</p>\n"
B  "<p><em><em>foo</em> bar</em></p>\n"
F0 "<p><em><em>foo</em> bar</em></p>\n"
F  "<p><em><em>foo</em> bar</em></p>\n"

见证 m384 "a__\"foo\"__\n"
预期 "<p>a__&quot;foo&quot;__</p>\n"
O  "<p>a__&quot;foo&quot;__</p>\n"
B  "<p>a_<em>&quot;foo&quot;</em>_</p>\n"
F0 "<p>a_<em>&quot;foo&quot;</em>_</p>\n"
F  "<p>a__&quot;foo&quot;__</p>\n"

第1次 (0111) "__foo_ bar_\n"
第2次 (0111) "__foo_ bar _\n"
第3次 (0111) "__www_ www_\n"
第4次 (0111) "__foo_ barx_\n"
```

## 补查的 Mistune 链

[引入 8e5b69af](https://github.com/lepture/mistune/commit/8e5b69af9712ed81069c94c89e6cc7c6f3cd9e97) 改善了[规范例 512](https://spec.commonmark.org/0.30/#example-512)，却影响了[规范例 546](https://spec.commonmark.org/0.30/#example-546)，后者在[提交 14677587](https://github.com/lepture/mistune/commit/14677587584575c93d798dfca86fc95661fe651e)恢复。四次运行统一使用 html 接口。唯一有效候选是规范原例，完整新方法在截断时丢掉它，主种子下各方法均未命中。该回归例是上一轮 Showdown 的目标，单独报告。[四版本输出](results/supplement/test/8e5b69af97.json) · [三阶段](results/supplement/stages.csv)
