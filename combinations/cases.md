# 每条修复链的上游证据

[实验结论](README.md) · [计分规则](design.md) · [来源及许可](results/NOTICE.md)

O、B 表示改动前后，F0、F 表示后续恢复前后。目标应在 O 错、B 对，独立保护见证应依次对、错、错、对。比较规范化结构，原始渲染以转义字符串展示。相邻修复允许 B 等于 F0。每条链用同一个输入和预期贯穿各快照。四个观测点不能证明中间每版均错，兼容性偏差也不代表维护者承认缺陷。

† 表示目标或见证用到先前归档的变体，仅纳入扩展分析。样例链接指向规范、各版本的原始行或生成变体的来源文件。首次失败按新流程计算。标签和单次提交两种口径会重复覆盖同一历史，不合并计数。

## 提交链

| 项目 | O | B | F0 | F | 目标 | 保护见证 | 首次失败 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| markdown2 | [8d50892b](https://github.com/trentm/python-markdown2/commit/8d50892bb041d3179d37ad8aca1ffaa92eea3648) | [9a88ce16](https://github.com/trentm/python-markdown2/commit/9a88ce16a96cf55c835f252ec9763c9ca9763ecd) | [a30892f6](https://github.com/trentm/python-markdown2/commit/a30892f649ab9a7b0175a9968c106de81474fe2d) | [c87a78c0](https://github.com/trentm/python-markdown2/commit/c87a78c0277a41e6e813bece0c3c87181fa53210) | [m412](https://spec.commonmark.org/0.30/#example-412) | [m429](https://spec.commonmark.org/0.30/#example-429) | 截断 |
| marked | [0a7cc9ec](https://github.com/markedjs/marked/commit/0a7cc9ec6fd13b43102435e4bf7fb39156055eec) | [d53f2069](https://github.com/markedjs/marked/commit/d53f20690fa141870bccab64b0d74dfe141462f7) | [9afd4f15](https://github.com/markedjs/marked/commit/9afd4f15fe582930c66cc2781b3fb783376a187a) | [6657cec9](https://github.com/markedjs/marked/commit/6657cec9578a073983ec7b946d710db70e0dc730) | [m513](https://spec.commonmark.org/0.30/#example-513) | [m514](https://spec.commonmark.org/0.30/#example-514) | 截断 |
| marked | [49b7eaca](https://github.com/markedjs/marked/commit/49b7eaca76d14ccd91f87decc11bbe213a6e0af4) | [a37bd643](https://github.com/markedjs/marked/commit/a37bd643f05bf95ff18cafa2b06e7d741d2e2157) | [4dce02d1](https://github.com/markedjs/marked/commit/4dce02d12e19074cfc6fe89df536e600770fde63) | [fb488272](https://github.com/markedjs/marked/commit/fb48827236ed3a43e611d2adb3c070ca3f55ed8e) | [m447](https://spec.commonmark.org/0.30/#example-447) | [m375](https://spec.commonmark.org/0.30/#example-375) | 截断 |
| marked | [900e50e2](https://github.com/markedjs/marked/commit/900e50e22a9a8165e6de4df6a91265343fd584d9) | [3a4f7a5d](https://github.com/markedjs/marked/commit/3a4f7a5dae661f0844cb7b07e8667b5666ffc83e) | [f9388f1a](https://github.com/markedjs/marked/commit/f9388f1a45dd59bc609ee5d9c389965f95ec6f50) | [0a57e47d](https://github.com/markedjs/marked/commit/0a57e47d11792a208bca2320c0c2843ed8feacfc) | [m17](https://spec.commonmark.org/0.30/#example-17) | [m138](https://spec.commonmark.org/0.30/#example-138) | 生成 |
| marked | [33b444c3](https://github.com/markedjs/marked/commit/33b444c3601505d5a739fab3afe6815e4c7da0bf) | [6b0416d1](https://github.com/markedjs/marked/commit/6b0416d10910702f73da9cb6bb3d4c8dcb7dead7) | [06ec83d9](https://github.com/markedjs/marked/commit/06ec83d92a2aee46a77431117581421e6607a3c0) | [be20b5f9](https://github.com/markedjs/marked/commit/be20b5f95362ac3052900314b434ecbe7cab354c) | [m49](https://spec.commonmark.org/0.30/#example-49) | [m436](https://spec.commonmark.org/0.30/#example-436) | 生成 |
| marked | [da67561a](https://github.com/markedjs/marked/commit/da67561a4fa04d670de8ecde2e157acb708ef0bf) | [a908d08e](https://github.com/markedjs/marked/commit/a908d08e9e9f459a2eea6a7c2de642ffb7e265ba) | [654d83d0](https://github.com/markedjs/marked/commit/654d83d0293374f3c353e3e5bc41cbcdbdf0795e) | [656c3e4a](https://github.com/markedjs/marked/commit/656c3e4aba6a00eb3664ff7e829878ed9222c339) | [0.27.1#L7277](https://github.com/commonmark/cmark/blob/0.27.1/test/spec.txt#L7277) | [m491](https://spec.commonmark.org/0.30/#example-491) | 截断 |
| showdown | [062e4659](https://github.com/showdownjs/showdown/commit/062e465902dce5d65a0c9624501654f7bea2b1d1) | [e4c43ea4](https://github.com/showdownjs/showdown/commit/e4c43ea433a1f01add8123cedbd23f2b503cc7e9) | [e4c43ea4](https://github.com/showdownjs/showdown/commit/e4c43ea433a1f01add8123cedbd23f2b503cc7e9) | [a4f05d46](https://github.com/showdownjs/showdown/commit/a4f05d4693d10591e8560ad2ff296c8f9237f39e) | [m413](https://spec.commonmark.org/0.30/#example-413) | [m365](https://spec.commonmark.org/0.30/#example-365) | 截断 |
| showdown | [3172e068](https://github.com/showdownjs/showdown/commit/3172e068518d78b398006866734758701ac97f00) | [7f43b79b](https://github.com/showdownjs/showdown/commit/7f43b79b33993be8e37210e9a834ce19e4e3c056) | [32aa9e6d](https://github.com/showdownjs/showdown/commit/32aa9e6d2d84eb2c9b9d6b1d6718526f225aa82b) | [62c26620](https://github.com/showdownjs/showdown/commit/62c2662040dffb3040b49dc2b9a9bb91ddec80fa) | [m91](https://spec.commonmark.org/0.30/#example-91) | [m638](https://spec.commonmark.org/0.30/#example-638) | 生成 |
| showdown | [230f4434](https://github.com/showdownjs/showdown/commit/230f443442a6173a10def707c4a2b263d1c1595c) | [30aa18c0](https://github.com/showdownjs/showdown/commit/30aa18c003d41a309ac61edfbc5428af650f1646) | [798bbe67](https://github.com/showdownjs/showdown/commit/798bbe675108e28f1357fb4145b21db9dec83e5f) | [d3ebff7e](https://github.com/showdownjs/showdown/commit/d3ebff7ef0cde5abfc3874463946d5297fc82e78) | [m485](https://spec.commonmark.org/0.30/#example-485) | [m484](https://spec.commonmark.org/0.30/#example-484) | 截断 |
| showdown | [6ded499b](https://github.com/showdownjs/showdown/commit/6ded499b91d743f5ba67bbb1fcd80832462d9fbe) | [e24d06e2](https://github.com/showdownjs/showdown/commit/e24d06e265ba9639e7f4ae2b369f72391f8cab36) | [e5cab1e9](https://github.com/showdownjs/showdown/commit/e5cab1e9a5dcea2bb3cbf888863fa7e65ab37edf) | [d1a8d163](https://github.com/showdownjs/showdown/commit/d1a8d16344b855ea2f37677ee8a9e0cc2c597ea4) | [m546](https://spec.commonmark.org/0.30/#example-546) | [m207](https://spec.commonmark.org/0.30/#example-207) | 截断 |
| commonmark-java † | [d4d3814f](https://github.com/commonmark/commonmark-java/commit/d4d3814ff7b9918078af3f994de6721ee9c8aaca) | [9a615070](https://github.com/commonmark/commonmark-java/commit/9a615070cfbb5feb3b033b32c6030ee04c3b846d) | [abe7269c](https://github.com/commonmark/commonmark-java/commit/abe7269c43d3da8eae61b7557cf80940be2cee05) | [ba53b357](https://github.com/commonmark/commonmark-java/commit/ba53b3576b3c537ecf615313360cf0780014c973) | [m10](https://spec.commonmark.org/0.30/#example-10) | [m415.double1](../paired-search/results/corpus.json) | 生成 |
| commonmark-java † | [cffd26ba](https://github.com/commonmark/commonmark-java/commit/cffd26bac01bb0e9a7a46c7622cf220d2711b53e) | [c44a2230](https://github.com/commonmark/commonmark-java/commit/c44a22309769e7239205c8db3f61d122de4e675b) | [0418c831](https://github.com/commonmark/commonmark-java/commit/0418c83192c0f24f94d9401b7cf54083eda5ece2) | [353278c9](https://github.com/commonmark/commonmark-java/commit/353278c9f05cd15bcc8ae017c9cec9a5a8ecf1ab) | [m22.tab](../paired-search/results/corpus.json) | [m638.tail](../paired-search/results/corpus.json) | 生成 |
| goldmark † | [2f8abf59](https://github.com/yuin/goldmark/commit/2f8abf594962b05013b525de9e1bbd6be4de5b9f) | [f5dcbd82](https://github.com/yuin/goldmark/commit/f5dcbd8208bbb39c485eea03c749741fd672abb1) | [0283c9c5](https://github.com/yuin/goldmark/commit/0283c9c543c968fb0648c7eb0b38addbb7c92916) | [907eb998](https://github.com/yuin/goldmark/commit/907eb998359943d57fc0dd77f83a84f4bb431573) | [m2.indent](../paired-search/results/corpus.json) | [m127.shift](../paired-search/results/corpus.json) | 生成 |

合并共享提交后，以下引入版本未重复计数。

- marked [be20b5f95](https://github.com/markedjs/marked/commit/be20b5f95362ac3052900314b434ecbe7cab354c)，恢复提交 [dddf9ae72](https://github.com/markedjs/marked/commit/dddf9ae72ca6af0fb1cd85edc38f17f7b3e75c35)

### 提交的实际输出

#### markdown2 · 9a88ce16a

```text
目标 m412 "***foo** bar*\n"
预期 "<p><em><strong>foo</strong> bar</em></p>\n"
O  "<p><strong><em>foo</strong> bar</em></p>\n"
B  "<p><em><strong>foo</strong> bar</em></p>\n"
F0 "<p><em><strong>foo</strong> bar</em></p>\n"
F  "<p><em><strong>foo</strong> bar</em></p>\n"
见证 m429 "***foo* bar**\n"
预期 "<p><strong><em>foo</em> bar</strong></p>\n"
O  "<p><strong><em>foo</em> bar</strong></p>\n"
B  "<p>*<strong>foo* bar</strong></p>\n"
F0 "<p>*<strong>foo* bar</strong></p>\n"
F  "<p><strong><em>foo</em> bar</strong></p>\n"
第二次 "a * foo bar*\n"
第四次 "foo bar\n"
```

#### marked · d53f20690

```text
目标 m513 "[link [bar](/uri)\n"
预期 "<p>[link <a href=\"/uri\">bar</a></p>\n"
O  "<p><a href=\"/uri\">link [bar</a></p>\n"
B  "<p>[link <a href=\"/uri\">bar</a></p>\n"
F0 "<p>[link <a href=\"/uri\">bar</a></p>\n"
F  "<p>[link <a href=\"/uri\">bar</a></p>\n"
见证 m514 "[link \\[bar](/uri)\n"
预期 "<p><a href=\"/uri\">link [bar</a></p>\n"
O  "<p><a href=\"/uri\">link [bar</a></p>\n"
B  "<p>[link [bar](/uri)</p>\n"
F0 "<p>[link [bar](/uri)</p>\n"
F  "<p><a href=\"/uri\">link [bar</a></p>\n"
第二次 "[link](foo(and(bar ))))\n"
第四次 "link](/uri \"title\")\n  "
```

#### marked · a37bd643f

```text
目标 m447 "foo ___\n"
预期 "<p>foo ___</p>\n"
O  "<p>foo <em>_</em></p>\n"
B  "<p>foo ___</p>\n"
F0 "<p>foo ___</p>\n"
F  "<p>foo ___</p>\n"
见证 m375 "_foo_bar_baz_\n"
预期 "<p><em>foo_bar_baz</em></p>\n"
O  "<p><em>foo_bar_baz</em></p>\n"
B  "<p>_foo_bar<em>baz</em></p>\n"
F0 "<p><em>foo</em>bar_baz_</p>\n"
F  "<p><em>foo_bar_baz</em></p>\n"
第二次 "foo***bar***baz\n"
第四次 "- *foo bar*\n    \n"
```

#### marked · 3a4f7a5da

```text
目标 m17 "`` \\[\\` ``\n"
预期 "<p><code>\\[\\`</code></p>\n"
O  "<p><code>\\[\\` </code></p>\n"
B  "<p><code>\\[\\`</code></p>\n"
F0 "<p><code>\\[\\`</code></p>\n"
F  "<p><code>\\[\\`</code></p>\n"
见证 m138 "``` ```\naaa\n"
预期 "<p><code> </code>\naaa</p>\n"
O  "<p><code> </code>\naaa</p>\n"
B  "<p><code></code>\naaa</p>\n"
F0 "<p><code></code>\naaa</p>\n"
F  "<p><code> </code>\naaa</p>\n"
第二次 "``\t\\[\\```\n"
第四次 "\\!\\\"\\#\\$\\%\\&\\'\\(\\)\\*\\+\\,\\-\\.\\/\\:\\;\\<\\=\\>\\?\\@\\[\\\\\\]\\^\\_\\`\\{\\|\\}\\~\n "
```

#### marked · 6b0416d10

```text
目标 m49 "Foo\n    ***\n"
预期 "<p>Foo\n***</p>\n"
O  "<p>Foo</p>\n<pre><code>***\n</code></pre>"
B  "<p>Foo\n    ***</p>\n"
F0 "<p>Foo\n    ***</p>\n"
F  "<p>Foo\n    ***</p>\n"
见证 m436 "foo *\\**\n"
预期 "<p>foo <em>*</em></p>\n"
O  "<p>foo <em>*</em></p>\n"
B  "<p>foo ***</p>\n"
F0 "<p>foo ***</p>\n"
F  "<p>foo <em>*</em></p>\n"
第二次 "___\n---\n ***\n"
第四次 "    \\***b\n"
```

#### marked · a908d08e9

```text
目标 0.27.1#L7277 "[link](foo(and\\(bar\\)))\n"
预期 "<p><a href=\"foo(and(bar))\">link</a></p>\n"
O  "<p>[link](foo(and(bar)))</p>\n"
B  "<p><a href=\"foo(and(bar))\">link</a></p>\n"
F0 "<p><a href=\"foo(and(bar))\">link</a></p>\n"
F  "<p><a href=\"foo(and(bar))\">link</a></p>\n"
见证 m491 "[a](<b)c>)\n"
预期 "<p><a href=\"b)c\">a</a></p>\n"
O  "<p><a href=\"b)c\">a</a></p>\n"
B  "<p><a href=\"%3Cb\">a</a>c&gt;)</p>\n"
F0 "<p><a href=\"%3Cb\">a</a>c&gt;)</p>\n"
F  "<p><a href=\"b)c\">a</a></p>\n"
第二次 "\\[link](foo(and\\(bar\\))\n"
第四次 "[\n ]\n\n[\n ]: /uri\n"
```

#### showdown · e4c43ea43

```text
目标 m413 "*foo **bar***\n"
预期 "<p><em>foo <strong>bar</strong></em></p>\n"
O  "<p><em>foo <strong>bar</em></strong></p>"
B  "<p><em>foo <strong>bar</strong></em></p>"
F0 "<p><em>foo <strong>bar</strong></em></p>"
F  "<p><em>foo <strong>bar</strong></em></p>"
见证 m365 "*foo bar *\n"
预期 "<p>*foo bar *</p>\n"
O  "<p>*foo bar *</p>"
B  "<p><em>foo bar </em></p>"
F0 "<p><em>foo bar </em></p>"
F  "<p>*foo bar *</p>"
第二次 "a * foo bar*\n"
第四次 "foo bar\n"
```

#### showdown · 7f43b79b3

```text
目标 m91 "`Foo\n----\n`\n\n<a title=\"a lot\n---\nof dashes\"/>\n"
预期 "<h2>`Foo</h2>\n<p>`</p>\n<h2>&lt;a title=&quot;a lot</h2>\n<p>of dashes&quot;/&gt;</p>\n"
O  "<h2>`Foo</h2>\n<p>`</p>\n<h2><a title=\"a lot</h2>\n<p>of dashes\"/></p>"
B  "<h2>`Foo</h2>\n<p>`</p>\n<h2>&lt;a title=\"a lot</h2>\n<p>of dashes\"/&gt;</p>"
F0 "<h2>`Foo</h2>\n<p>`</p>\n<h2>&lt;a title=\"a lot</h2>\n<p>of dashes\"/&gt;</p>"
F  "<h2>`Foo</h2>\n<p>`</p>\n<h2>&lt;a title=&quot;a lot</h2>\n<p>of dashes&quot;/&gt;</p>"
见证 m638 "*foo  \nbar*\n"
预期 "<p><em>foo<br />\nbar</em></p>\n"
O  "<p><em>foo<br />\nbar</em></p>"
B  "<p><em>foo  \nbar</em></p>"
F0 "<p><em>foo  \nbar</em></p>"
F  "<p><em>foo<br />\nbar</em></p>"
第二次 "    `Foo\n    ----\n    `\n    \n    <a title=\"a lot\n    ---\n    of dashes\"/>b\n"
第四次 "  Foo bar\nbaz\t\n====\n"
```

#### showdown · 30aa18c00

```text
目标 m485 "[link](<>)\n"
预期 "<p><a href=\"\">link</a></p>\n"
O  "<p>[link](&lt;&gt;)</p>"
B  "<p><a href=\"\">link</a></p>"
F0 "<p><a href=\"\">link</a></p>"
F  "<p><a href=\"\">link</a></p>"
见证 m484 "[link]()\n"
预期 "<p><a href=\"\">link</a></p>\n"
O  "<p><a href=\"\">link</a></p>"
B  "<p>[link]()</p>"
F0 "<p>[link]()</p>"
F  "<p><a href=\"\">link</a></p>"
第二次 "[link](<>\\\n"
第四次 "    [link](foo(and(bar)))\n    \n"
```

#### showdown · e24d06e26

```text
目标 m546 "[foo][ref[bar]]\n\n[ref[bar]]: /uri\n"
预期 "<p>[foo][ref[bar]]</p>\n<p>[ref[bar]]: /uri</p>\n"
O  "<p>[foo][ref[bar]]</p>"
B  "<p>[foo][ref[bar]]</p>\n<p>[ref[bar]]: /uri</p>"
F0 "<p>[foo][ref[bar]]</p>\n<p>[ref[bar]]: /uri</p>"
F  "<p>[foo][ref[bar]]</p>\n<p>[ref[bar]]: /uri</p>"
见证 m207 "[foo]: /url\n"
预期 ""
O  ""
B  "<p>[foo]: /url</p>"
F0 "<p>[foo]: /url</p>"
F  ""
第二次 "*[foo*][ref]\n\n[ref]: /uri\n"
第四次 "-\t[link](foo(and(bar)))\n"
```

#### commonmark-java · 9a615070c

```text
目标 m10 "#\tFoo\n"
预期 "<h1>Foo</h1>\n"
O  "<p>#\tFoo</p>\n"
B  "<h1>Foo</h1>\n"
F0 "<h1>Foo</h1>\n"
F  "<h1>Foo</h1>\n"
见证 m415.double1 "foo***bar****baz\n"
预期 "<p>foo<em><strong>bar</strong></em>*baz</p>\n"
O  "<p>foo<em><strong>bar</strong></em>*baz</p>\n"
B  "<p>foo*<strong>bar</strong>**baz</p>\n"
F0 "<p>foo*<strong>bar</strong>**baz</p>\n"
F  "<p>foo<em><strong>bar</strong></em>*baz</p>\n"
第二次 "\tfoo\tbaz\t\tbim\n"
第四次 "   \\- foo\n   \n   \t\tbar\n"
```

#### commonmark-java · c44a22309

```text
目标 m22.tab "[foo](/bar\\*\t\"ti\\*tle\")\n"
预期 "<p><a href=\"/bar*\" title=\"ti*tle\">foo</a></p>\n"
O  "<p>[foo](/bar*\t&quot;ti*tle&quot;)</p>\n"
B  "<p><a href=\"/bar*\" title=\"ti*tle\">foo</a></p>\n"
F0 "<p><a href=\"/bar*\" title=\"ti*tle\">foo</a></p>\n"
F  "<p><a href=\"/bar*\" title=\"ti*tle\">foo</a></p>\n"
见证 m638.tail "*foo  \nbar*\nq\n"
预期 "<p><em>foo<br />\nbar</em>\nq</p>\n"
O  "<p><em>foo<br />\nbar</em>\nq</p>\n"
B  "<p><em>foo<br />\nbar</em><br />\nq</p>\n"
F0 "<p><em>foo<br />\nbar</em><br />\nq</p>\n"
F  "<p><em>foo<br />\nbar</em>\nq</p>\n"
第二次 " foo](/bar\\*\t\"ti\\*tle\")\n"
第四次 "   \\\\*emphasis*\n   \n"
```

#### goldmark · f5dcbd820

```text
目标 m2.indent "      \tfoo\tbaz\t\tbim\n"
预期 "<pre><code>  \tfoo\tbaz\t\tbim\n</code></pre>\n"
O  "<pre><code>    foo\tbaz\t\tbim\n</code></pre>\n"
B  "<pre><code>  \tfoo\tbaz\t\tbim\n</code></pre>\n"
F0 "<pre><code>  \tfoo\tbaz\t\tbim\n</code></pre>\n"
F  "<pre><code>  \tfoo\tbaz\t\tbim\n</code></pre>\n"
见证 m127.shift "   `````\n\n```\naaa\n"
预期 "<pre><code>\n```\naaa\n</code></pre>\n"
O  "<pre><code>\n```\naaa\n</code></pre>\n"
B  "<pre><code>\n\naaa\n</code></pre>\n"
F0 "<pre><code>\n\naaa\n</code></pre>\n"
F  "<pre><code>\n```\naaa\n</code></pre>\n"
第二次 "   p\n   \tfoo\tbaz\t\tbim\n"
第四次 "- - foo\n  \n  bar\n"
```

## 正式版本复查

| 项目 | O | B | F0 | F | 目标 | 保护见证 | 首次失败 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| markdown2 | [2.4.6](https://github.com/trentm/python-markdown2/commit/d2b6a198ec49a340991a310b5e09ea226b923b05) | [2.4.7](https://github.com/trentm/python-markdown2/commit/b1e37a1675a3c7a5e1e3d8f6f6ef3feadfed418d) | [2.5.5](https://github.com/trentm/python-markdown2/commit/150454e3ba02caa3994d19cb5a8344fc92f3ce13) | [2.5.6](https://github.com/trentm/python-markdown2/commit/601effaed103ad0bcb4c4a3e34223a83205284d7) | [m325](https://spec.commonmark.org/0.30/#example-325) | [m299](https://spec.commonmark.org/0.30/#example-299) | 生成 |
| marked | [v0.2.9](https://github.com/markedjs/marked/commit/df8640cd366e67525ffb45b5552f50d8078d909c) | [v0.2.10](https://github.com/markedjs/marked/commit/0d27d58f16e3aa478cbc89a9a304e592e2862c5a) | [v0.3.19](https://github.com/markedjs/marked/commit/5d1baa4d7ca55b27cb08029ac785e98b6378fcf0) | [0.4.0](https://github.com/markedjs/marked/commit/78db8fb774afa651c87fdb09af2a0160e4f4619f) | [m88](https://spec.commonmark.org/0.30/#example-88) | [m10](https://spec.commonmark.org/0.30/#example-10) | 命中 |
| marked | [v0.3.3](https://github.com/markedjs/marked/commit/2b5802f258c5e23e48366f2377fbb4c807f47658) | [v0.3.4](https://github.com/markedjs/marked/commit/cb4981c553d8ee22953f5eacca989e65a821c764) | [v0.5.1](https://github.com/markedjs/marked/commit/f1ddca7febad16eb7861af0a7135989df0eb8e80) | [v0.5.2](https://github.com/markedjs/marked/commit/97be813c267b3d60a1bcef6f0b7ffa6014abc230) | [m447](https://spec.commonmark.org/0.30/#example-447) | [m375](https://spec.commonmark.org/0.30/#example-375) | 截断 |
| marked | [v0.3.7](https://github.com/markedjs/marked/commit/39fbc8aedb3e17e0b098cf753492402614bd6b3e) | [0.3.9](https://github.com/markedjs/marked/commit/3a4f7a5dae661f0844cb7b07e8667b5666ffc83e) | [v1.0.0](https://github.com/markedjs/marked/commit/178794768c094ce1956078f01c28a69e415f9bc4) | [v1.1.0](https://github.com/markedjs/marked/commit/8cfa29ccd2a2759e8e60fe0d8d6df8c022beda4e) | [m17](https://spec.commonmark.org/0.30/#example-17) | [m138](https://spec.commonmark.org/0.30/#example-138) | 生成 |
| marked | [0.3.9](https://github.com/markedjs/marked/commit/3a4f7a5dae661f0844cb7b07e8667b5666ffc83e) | [v0.3.12](https://github.com/markedjs/marked/commit/1dc772bb94815a1e9364c8a143cc303002aefe4f) | [v0.3.12](https://github.com/markedjs/marked/commit/1dc772bb94815a1e9364c8a143cc303002aefe4f) | [0.3.14](https://github.com/markedjs/marked/commit/f663cb4c10ed7476def538af9d1bdd708d50d3ba) | [m514](https://spec.commonmark.org/0.30/#example-514) | [m213](https://spec.commonmark.org/0.30/#example-213) | 生成 |
| marked | [v0.6.0](https://github.com/markedjs/marked/commit/88a856137646c183196ce96632c290d78ab27ee0) | [v0.6.1](https://github.com/markedjs/marked/commit/c679e5edb5e5b8adc609928853ef980f06baaf18) | [v1.2.5](https://github.com/markedjs/marked/commit/4ec889bb45c68b1fb370ad2619fd198b1da8a0a7) | [v1.2.6](https://github.com/markedjs/marked/commit/75212191aa4c32d007407b68d6f53a62bac93cf2) | [0.27.1#L7277](https://github.com/commonmark/cmark/blob/0.27.1/test/spec.txt#L7277) | [m491](https://spec.commonmark.org/0.30/#example-491) | 截断 |
| showdown | [1.5.3](https://github.com/showdownjs/showdown/commit/a06a40cd518bb610966db4c413525b5ca98a549d) | [1.5.4](https://github.com/showdownjs/showdown/commit/60a9467e3d20397836f4cd63827fcc2bee071532) | [1.5.5](https://github.com/showdownjs/showdown/commit/94419ac225a46a57982bcac3f6a366b32c915409) | [1.6.0](https://github.com/showdownjs/showdown/commit/b6513fadb9f666e69543c53fcb1f6ad2b4da6cee) | [m47](https://spec.commonmark.org/0.30/#example-47) | [m636](https://spec.commonmark.org/0.30/#example-636) | 生成 |
| showdown | [1.6.2](https://github.com/showdownjs/showdown/commit/fd014747a129739a21a56efe64d8e35333628dec) | [1.6.3](https://github.com/showdownjs/showdown/commit/ab54933b16cf80f1f961ff645bde282cc49da0ab) | [1.6.3](https://github.com/showdownjs/showdown/commit/ab54933b16cf80f1f961ff645bde282cc49da0ab) | [1.6.4](https://github.com/showdownjs/showdown/commit/072973ab8b027b86fb54bc6eb59850dc80f42b3a) | [m207](https://spec.commonmark.org/0.30/#example-207) | [m642](https://spec.commonmark.org/0.30/#example-642) | 生成 |

合并共享提交后，以下引入版本未重复计数。

- marked [f663cb4c1](https://github.com/markedjs/marked/commit/f663cb4c10ed7476def538af9d1bdd708d50d3ba)，恢复提交 [f1ddca7fe](https://github.com/markedjs/marked/commit/f1ddca7febad16eb7861af0a7135989df0eb8e80)
- marked [78db8fb77](https://github.com/markedjs/marked/commit/78db8fb774afa651c87fdb09af2a0160e4f4619f)，恢复提交 [1ad8e69e9](https://github.com/markedjs/marked/commit/1ad8e69e9b959d0be03e6a345767daad28993f5d)

### 标签之间能否定位具体改动

按提交筛查记录查找每个版本区间内改变同一断言的提交。一个发布版中的两种行为变化可以由不同提交引起。未定位表示区间内没有可用的单次差异记录。

| 项目 | 变更版 | 目标改善 | 保护退步 | 后续恢复 |
| --- | --- | --- | --- | --- |
| markdown2 | 2.4.7 | [499f7331](https://github.com/trentm/python-markdown2/commit/499f7331e13cedcc5f0b581f2fd720d0e19e95b2) | [499f7331](https://github.com/trentm/python-markdown2/commit/499f7331e13cedcc5f0b581f2fd720d0e19e95b2) | 未定位 |
| marked | v0.2.10 | [3d64a857](https://github.com/markedjs/marked/commit/3d64a8573401c1d9ba42b9296aa81b7131c0e82f) | [3b2d4bde](https://github.com/markedjs/marked/commit/3b2d4bdef6390986c0f3f2e41588c1b983e87145) | [8804676f](https://github.com/markedjs/marked/commit/8804676f985ec3caa6950b1c106e55c03e40ea2f) |
| marked | v0.3.4 | [a37bd643](https://github.com/markedjs/marked/commit/a37bd643f05bf95ff18cafa2b06e7d741d2e2157) | [a37bd643](https://github.com/markedjs/marked/commit/a37bd643f05bf95ff18cafa2b06e7d741d2e2157) | [fb488272](https://github.com/markedjs/marked/commit/fb48827236ed3a43e611d2adb3c070ca3f55ed8e) |
| marked | 0.3.9 | [3a4f7a5d](https://github.com/markedjs/marked/commit/3a4f7a5dae661f0844cb7b07e8667b5666ffc83e) | [3a4f7a5d](https://github.com/markedjs/marked/commit/3a4f7a5dae661f0844cb7b07e8667b5666ffc83e) | [0a57e47d](https://github.com/markedjs/marked/commit/0a57e47d11792a208bca2320c0c2843ed8feacfc) |
| marked | v0.3.12 | [6657cec9](https://github.com/markedjs/marked/commit/6657cec9578a073983ec7b946d710db70e0dc730) | [1036093b](https://github.com/markedjs/marked/commit/1036093b645eba9873f93d6ab945ca4b847428b5) | [a59837f5](https://github.com/markedjs/marked/commit/a59837f586caba7e5f3e7b8bf90b6fb937c1a908) |
| marked | v0.6.1 | [a908d08e](https://github.com/markedjs/marked/commit/a908d08e9e9f459a2eea6a7c2de642ffb7e265ba) | [a908d08e](https://github.com/markedjs/marked/commit/a908d08e9e9f459a2eea6a7c2de642ffb7e265ba) | [656c3e4a](https://github.com/markedjs/marked/commit/656c3e4aba6a00eb3664ff7e829878ed9222c339) |
| showdown | 1.5.4 | [113f5f64](https://github.com/showdownjs/showdown/commit/113f5f64b12a011ee2658e0cdba15a556dd557aa) | [ed4c33fe](https://github.com/showdownjs/showdown/commit/ed4c33fe4e58a1a62934cd54ba7d4adebf7ac49b) | [b1c458a7](https://github.com/showdownjs/showdown/commit/b1c458a7621f18636d83788a592c14d1a637979d) |
| showdown | 1.6.3 | [54bf7447](https://github.com/showdownjs/showdown/commit/54bf74472a7fb138dc6783078cfc1f4ef1fcb337) | [062e4659](https://github.com/showdownjs/showdown/commit/062e465902dce5d65a0c9624501654f7bea2b1d1) | [7f43b79b](https://github.com/showdownjs/showdown/commit/7f43b79b33993be8e37210e9a834ce19e4e3c056) |

### 标签的实际输出

#### markdown2 · b1e37a167

```text
目标 m325 "* foo\n  * bar\n\n  baz\n"
预期 "<ul>\n<li>\n<p>foo</p>\n<ul>\n<li>bar</li>\n</ul>\n<p>baz</p>\n</li>\n</ul>\n"
O  "<ul>\n<li><p>foo</p>\n\n<ul>\n<li>bar</li>\n</ul>\n\n<p><p>baz</p></li>\n</ul></p>\n"
B  "<ul>\n<li><p>foo</p>\n\n<ul>\n<li>bar</li>\n</ul>\n\n<p>baz</p></li>\n</ul>\n"
F0 "<ul>\n<li><p>foo</p>\n\n<ul>\n<li>bar</li>\n</ul>\n\n<p>baz</p></li>\n</ul>\n"
F  "<ul>\n<li><p>foo</p>\n\n<ul>\n<li>bar</li>\n</ul>\n\n<p>baz</p></li>\n</ul>\n"
见证 m299 "1. - 2. foo\n"
预期 "<ol>\n<li>\n<ul>\n<li>\n<ol start=\"2\">\n<li>foo</li>\n</ol>\n</li>\n</ul>\n</li>\n</ol>\n"
O  "<ol>\n<li><ul>\n<li><ol start=\"2\">\n<li>foo</li>\n</ol></li>\n</ul></li>\n</ol>\n"
B  "<ol>\n<li><ul>\n<li><ol start=\"2\">\n<li>foo</li>\n</ol></li>\n\n<p></ul></li>\n</ol></p>\n"
F0 "<ol>\n<li><ul>\n<li><ol start=\"2\">\n<li>foo</li>\n</ol></li>\n\n<p></ul></li>\n</ol></p>\n"
F  "<ol>\n<li><ul>\n<li><ol start=\"2\">\n<li>foo</li>\n</ol></li>\n</ul></li>\n</ol>\n"
第二次 " foo\n  *b bar\n\n  baz\n"
第四次 "1.\tfoo\n2. bar\n3 baz\n"
```

#### marked · 0d27d58f1

```text
目标 m88 "Foo\n= =\n\nFoo\n--- -\n"
预期 "<p>Foo\n= =</p>\n<p>Foo</p>\n<hr />\n"
O  "<p>Foo\n= =</p>\n<h2>Foo</h2>\n<p>-</p>\n"
B  "<p>Foo\n= =</p>\n<p>Foo</p>\n<hr>\n"
F0 "<p>Foo\n= =</p>\n<p>Foo</p>\n<hr>\n"
F  "<p>Foo\n= =</p>\n<p>Foo</p>\n<hr>\n"
见证 m10 "#\tFoo\n"
预期 "<h1>Foo</h1>\n"
O  "<h1>Foo</h1>\n"
B  "<h1 id=\"foo\">Foo</h1>\n"
F0 "<h1 id=\"foo\">Foo</h1>\n"
F  "<h1>Foo</h1>\n"
第二次 "Foo *bar*\n=========\n\nFoo *bar*\n---------\n"
第四次 "  Foo bar\nbaz\t\n====\n"
```

#### marked · cb4981c55

```text
目标 m447 "foo ___\n"
预期 "<p>foo ___</p>\n"
O  "<p>foo <em>_</em></p>\n"
B  "<p>foo ___</p>\n"
F0 "<p>foo ___</p>\n"
F  "<p>foo ___</p>\n"
见证 m375 "_foo_bar_baz_\n"
预期 "<p><em>foo_bar_baz</em></p>\n"
O  "<p><em>foo_bar_baz</em></p>\n"
B  "<p>_foo_bar<em>baz</em></p>\n"
F0 "<p><em>foo</em>bar_baz_</p>\n"
F  "<p><em>foo_bar_baz</em></p>\n"
第二次 "foo***bar***baz\n"
第四次 "- *foo bar*\n    \n"
```

#### marked · 3a4f7a5da

```text
目标 m17 "`` \\[\\` ``\n"
预期 "<p><code>\\[\\`</code></p>\n"
O  "<p><code>\\[\\` </code></p>\n"
B  "<p><code>\\[\\`</code></p>\n"
F0 "<p><code>\\[\\`</code></p>\n"
F  "<p><code>\\[\\`</code></p>\n"
见证 m138 "``` ```\naaa\n"
预期 "<p><code> </code>\naaa</p>\n"
O  "<p><code> </code>\naaa</p>\n"
B  "<p><code></code>\naaa</p>\n"
F0 "<p><code></code>\naaa</p>\n"
F  "<p><code> </code>\naaa</p>\n"
第二次 "``\t\\[\\```\n"
第四次 "\\!\\\"\\#\\$\\%\\&\\'\\(\\)\\*\\+\\,\\-\\.\\/\\:\\;\\<\\=\\>\\?\\@\\[\\\\\\]\\^\\_\\`\\{\\|\\}\\~\n "
```

#### marked · 1dc772bb9

```text
目标 m514 "[link \\[bar](/uri)\n"
预期 "<p><a href=\"/uri\">link [bar</a></p>\n"
O  "<p>[link [bar](/uri)</p>\n"
B  "<p><a href=\"/uri\">link [bar</a></p>\n"
F0 "<p><a href=\"/uri\">link [bar</a></p>\n"
F  "<p><a href=\"/uri\">link [bar</a></p>\n"
见证 m213 "Foo\n[bar]: /baz\n\n[bar]\n"
预期 "<p>Foo\n[bar]: /baz</p>\n<p>[bar]</p>\n"
O  "<p>Foo\n[bar]: /baz</p>\n<p>[bar]</p>\n"
B  "<p>Foo</p>\n<p><a href=\"/baz\">bar</a></p>\n"
F0 "<p>Foo</p>\n<p><a href=\"/baz\">bar</a></p>\n"
F  "<p>Foo\n[bar]: /baz</p>\n<p>[bar]</p>\n"
第二次 " link \\[bar](/uri)\n"
第四次 "- [link](/uri \"title\")\n    \n"
```

#### marked · c679e5edb

```text
目标 0.27.1#L7277 "[link](foo(and\\(bar\\)))\n"
预期 "<p><a href=\"foo(and(bar))\">link</a></p>\n"
O  "<p>[link](foo(and(bar)))</p>\n"
B  "<p><a href=\"foo(and(bar))\">link</a></p>\n"
F0 "<p><a href=\"foo(and(bar))\">link</a></p>\n"
F  "<p><a href=\"foo(and(bar))\">link</a></p>\n"
见证 m491 "[a](<b)c>)\n"
预期 "<p><a href=\"b)c\">a</a></p>\n"
O  "<p><a href=\"b)c\">a</a></p>\n"
B  "<p><a href=\"%3Cb\">a</a>c&gt;)</p>\n"
F0 "<p><a href=\"%3Cb\">a</a>c&gt;)</p>\n"
F  "<p><a href=\"b)c\">a</a></p>\n"
第二次 "\\[link](foo(and\\(bar\\))\n"
第四次 "[\n ]\n\n[\n ]: /uri\n"
```

#### showdown · 60a9467e3

```text
目标 m47 " ***\n  ***\n   ***\n"
预期 "<hr />\n<hr />\n<hr />\n"
O  "<hr />\n<p><strong>*\n   *</strong></p>"
B  "<hr />\n<hr />\n<hr />"
F0 "<hr />\n<hr />\n<hr />"
F  "<hr />\n<hr />\n<hr />"
见证 m636 "foo  \n     bar\n"
预期 "<p>foo<br />\nbar</p>\n"
O  "<p>foo<br />\n     bar</p>"
B  "<p>foo  \n     bar</p>"
F0 "<p>foo  \n     bar</p>"
F  "<p>foo<br />\n     bar</p>"
第二次 "    ***\n"
第四次 "    \\***\n  "
```

#### showdown · ab54933b1

```text
目标 m207 "[foo]: /url\n"
预期 ""
O  "<p></p>"
B  ""
F0 ""
F  ""
见证 m642 "<a href=\"foo  \nbar\">\n"
预期 "<p><a href=\"foo  \nbar\"></p>\n"
O  "<p><a href=\"foo  \nbar\"></p>"
B  "<p><a href=\"foo<br />\nbar\"></p>"
F0 "<p><a href=\"foo<br />\nbar\"></p>"
F  "<p><a href=\"foo  \nbar\"></p>"
第二次 "[foo]: /url \"title\"\n\n[foo]\n"
第四次 "- [foo]: /url \"title\"\n  \n  [foo\n"
```
