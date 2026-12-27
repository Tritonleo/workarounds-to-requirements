# 67 项任务与复查入口

[主报告](README.md) · [全部输入](results/corpus.json) · [新旧输出](results/observations.json) · [测试轨迹](results/primary.csv)

编号链接到真实上游修复或规范适配。U 表示取自上游测试或说明，S 表示规范例，A 表示按问题描述另拟。每个编号的父版本和日期见[版本清单](results/selection.json)。

代表例一栏中，+ 表示从错到对，− 从对到错，= 两次都对，x 仍然同错，~ 两次都错但输出变化。改善只计主要求范围，退步含保护范围。后三列表示主种子下有没有同时找到改善和退步。

| 项目与修复 | 要求 | 来源 | 代表例 | 改善数 | 退步数 | 固定 I | 静态 C | 差异 D |
| --- | --- | --- | --- | ---: | ---: | --- | --- | --- |
| [PapaParse 23e1b47](https://github.com/mholt/PapaParse/commit/23e1b47f5c1ebcd4b06f696fc555563a18d6b74b) | 多字符分隔符不切开引号中的内容 | U | `a23e1b47` + | 53 | 0 | — | — | — |
| [PapaParse 47b356d](https://github.com/mholt/PapaParse/commit/47b356d6e06cdc2fc7d65c3710a2b5f7cd048b1a) | 闭引号到分隔符之间的空格不影响列边界 | U | `a47b356d` + | 1 | 0 | — | — | — |
| [PapaParse 874161a](https://github.com/mholt/PapaParse/commit/874161a23d3904b1578b10f10e4e47123e3b41aa) | 未加引号的字段中间出现引号时保留原文 | U | `a874161a` + | 1 | 0 | — | — | — |
| [PapaParse d5e2fae](https://github.com/mholt/PapaParse/commit/d5e2fae859126ef50343148b06bdee694141be63) | 首列为空且下一行被引用时保留列数 | U | `ad5e2fae` + | 1 | 0 | — | — | — |
| [PapaParse 792641e](https://github.com/mholt/PapaParse/commit/792641e36b8ceb681989cff53085463aef7b9a2b) | 按跨行一致性选择分隔符 | U | `a792641e` + | 1 | 0 | — | — | — |
| [PapaParse 96313a4](https://github.com/mholt/PapaParse/commit/96313a4356cdd51e3d7805a0cfc708b066bdf747) | 首字段含逗号时仍识别分号分列 | U | `a96313a4` = | 0 | 0 | — | — | — |
| [PapaParse 9a541b1](https://github.com/mholt/PapaParse/commit/9a541b1e56de1e5da7c41c9f0170438530436fba) | 自定义竖线引号时保留字段内换行 | U | `a9a541b1` + | 1 | 0 | — | — | — |
| [PapaParse 9bc872a](https://github.com/mholt/PapaParse/commit/9bc872a2b8879c072490312d5de44edf90c4a7a2) | 第一行引用内的换行不得改变记录分隔符 | U | `a9bc872a` + | 61 | 0 | — | — | — |
| [PapaParse 161466f](https://github.com/mholt/PapaParse/commit/161466f239860599567532dda683a903db370f02) | 引用结尾后下一行空列不丢失 | U | `a161466f` + | 1 | 0 | — | — | — |
| [PapaParse 739476e](https://github.com/mholt/PapaParse/commit/739476ecdff4b210cb85cae724dc31db2be3a8c1) | 注释行不参与推断列分隔符 | U | `a739476e` = | 0 | 2 | — | — | — |
| [PapaParse 45b0de3](https://github.com/mholt/PapaParse/commit/45b0de3499405464b0137dc3ea32abe21fa097bc) | 跳过末尾空行时维持表头映射 | U | `a45b0de3` = | 0 | 0 | — | — | — |
| [markdown-it 1cd8a51](https://github.com/markdown-it/markdown-it/commit/1cd8a5143b22967a7583bba19678900efdf72adf) | 制表符缩进的列表续行与等宽空格一致 | U | `a1cd8a51` + | 9 | 0 | — | — | — |
| [markdown-it eed156e](https://github.com/markdown-it/markdown-it/commit/eed156e9cd8f9db123e7fb227d40fff052dffac2) | 连续星号的内外强调配对 | U | `aeed156e` + | 11 | 0 | — | — | — |
| [markdown-it 28d9ad8](https://github.com/markdown-it/markdown-it/commit/28d9ad8f0c0ff055ab7eb4d8f490f9a3f1b9f87c) | 保留图片说明中的换行 | U | `a28d9ad8` ~ | 0 | 0 | — | — | — |
| [markdown-it 2290e10](https://github.com/markdown-it/markdown-it/commit/2290e109c5c6b0391f4416adc9c0b0a9b9923326) | 链接目的地中的反斜线不允许裸空格 | A | `a2290e10` + | 16 | 0 | — | — | — |
| [markdown-it fece91e](https://github.com/markdown-it/markdown-it/commit/fece91e265918209530e2a00fd8c912b25cbb492) | 长反引号后仍识别短代码段 | U | `afece91e` = | 0 | 0 | — | — | — |
| [markdown-it b3531c8](https://github.com/markdown-it/markdown-it/commit/b3531c876e4ceb72172914a752bba05084e911d4) | 维持嵌套引用的层次 | U | `ab3531c8` + | 22 | 0 | — | — | — |
| [markdown-it fa7a419](https://github.com/markdown-it/markdown-it/commit/fa7a419161cc45b5d049d86032e966ec69d14c8a) | 超过三格的列表标记应成为续行 | S | `m312` + | 29 | 0 | — | — | — |
| [markdown-it e519e6a](https://github.com/markdown-it/markdown-it/commit/e519e6ac198221ace43685360647a3fce666df81) | 三个分隔符成组时保留嵌套强调 | S | `m415` + | 18 | 0 | — | — | — |
| [markdown-it 7997fda](https://github.com/markdown-it/markdown-it/commit/7997fdadcd43c979d747140e64a7f2e72b9c4abe) | 代码段内换行和空白标准化 | S | `m335` + | 61 | 1 | — | — | — |
| [markdown-it 254b776](https://github.com/markdown-it/markdown-it/commit/254b776beb0b94bc1e133e3971e00f2a2f0171c6) | 波浪号围栏支持包含波浪号的说明 | A | `a254b776` + | 30 | 0 | — | — | — |
| [markdown-it f872cbc](https://github.com/markdown-it/markdown-it/commit/f872cbc31ec71b9dc3cbaacd486c81f46ad841a6) | 尖括号内的链接地址可以含空格 | S | `m488` + | 17 | 0 | — | — | — |
| [markdown-it a733ffa](https://github.com/markdown-it/markdown-it/commit/a733ffa8b6a8d929a53ed31078fef6f07f32a7f2) | 列表引用在续行后正确终止 | U | `aa733ffa` + | 21 | 0 | — | — | — |
| [markdown-it c57f593](https://github.com/markdown-it/markdown-it/commit/c57f593b2395df0e12c1d7fb8c9cebb3f3920ff3) | 下一条有序列表终止引用 | U | `ac57f593` + | 20 | 0 | — | — | — |
| [markdown-it f0e7e56](https://github.com/markdown-it/markdown-it/commit/f0e7e562ea9e141ad208fbc15eb85fbd3fec2c95) | 缩进列表中的引用不吞掉围栏代码 | U | `af0e7e56` + | 21 | 0 | — | — | — |
| [markdown-it 7a053ef](https://github.com/markdown-it/markdown-it/commit/7a053ef4c5e94a8c28bc815c1db9e929a6075c98) | 引用内部的制表符按当前位置展开 | S | `m6` + | 18 | 0 | — | — | — |
| [markdown-it 18dd8e3](https://github.com/markdown-it/markdown-it/commit/18dd8e3a717870fd0ba1874ff90799e3de4c1b72) | 空列表项不能截断段落 | S | `m285` + | 23 | 0 | — | — | — |
| [markdown-it 1ecf143](https://github.com/markdown-it/markdown-it/commit/1ecf143db02b67656d00441b0ec0be6f3315e94e) | 井号与制表符构成标题 | S | `m10` + | 15 | 0 | — | — | — |
| [markdown-it e5696e5](https://github.com/markdown-it/markdown-it/commit/e5696e5b363b909d6fab016b2f05ff361b317624) | 代码块中制表符与列表缩进分开处理 | S | `m5` + | 16 | 3 | — | — | 是 |
| [markdown-it 07cfbc9](https://github.com/markdown-it/markdown-it/commit/07cfbc92647b6d5e4754aa713df903249ca62565) | 保留列表后缩进续行的结构 | U | `a07cfbc9` = | 8 | 9 | — | — | — |
| [markdown-it 637c776](https://github.com/markdown-it/markdown-it/commit/637c776ec591c6f9a5e8358fc437b50f3e1f395b) | 跨行的下划线式标题应保留内联格式 | S | `m81` + | 39 | 0 | — | — | — |
| [markdown-it b2aee1a](https://github.com/markdown-it/markdown-it/commit/b2aee1a9789c74e5eba16ac71d6a7b256fc61067) | 缩进以外的制表符保持原值 | S | `m1` + | 38 | 24 | 是 | — | — |
| [markdown-it 909f79e](https://github.com/markdown-it/markdown-it/commit/909f79e62ebbe10416d5b63027e11e2284aa0036) | 有序列表的序号宽度有上限 | S | `m266` + | 14 | 0 | — | — | — |
| [markdown-it 954e156](https://github.com/markdown-it/markdown-it/commit/954e15684854338f716b8d8bdab86c1ed7e4c51f) | 允许从零开始编号 | S | `m267` + | 11 | 0 | — | — | — |
| [markdown-it 86fd73f](https://github.com/markdown-it/markdown-it/commit/86fd73fcbabd6a18fba3a7bdbf9997cad49e99cb) | 空引用标签不能生成链接 | S | `m550` + | 27 | 0 | — | — | — |
| [markdown-it d292f72](https://github.com/markdown-it/markdown-it/commit/d292f72b692b67f7e5d2c062939cfcd01ceb73aa) | 缩进不足时分开引用 | U | `ad292f72` + | 17 | 0 | — | — | — |
| [markdown-it 25fea50](https://github.com/markdown-it/markdown-it/commit/25fea504f64057e6ca461819d73a2de29766b054) | 长串强调分隔符的配对 | S | `m416` = | 14 | 0 | — | — | — |
| [commonmark.js df3ea1e](https://github.com/commonmark/commonmark.js/commit/df3ea1e80d98fce5ad7c72505f9230faa6f23492) | 引用内的空行不应使外层列表松散 | U | `adf3ea1e` + | 14 | 0 | — | — | — |
| [commonmark.js 4874cb4](https://github.com/commonmark/commonmark.js/commit/4874cb4498588beaff3663f08779428f48d7a408) | 围栏末尾允许制表符 | A | `a4874cb4` + | 17 | 0 | — | — | — |
| [commonmark.js fd28e37](https://github.com/commonmark/commonmark.js/commit/fd28e37ffe159458c3891252b5444f4db77a15a9) | 合并引用标签中的每组连续空白 | A | `afd28e37` + | 24 | 0 | — | — | — |
| [commonmark.js e708628](https://github.com/commonmark/commonmark.js/commit/e7086288263901be6a89367dd1b2fd476b771f59) | 改进强调分隔符配对并避免再次破坏内嵌强调 | A | `ae708628` + | 11 | 0 | — | — | — |
| [commonmark.js 10ed0d0](https://github.com/commonmark/commonmark.js/commit/10ed0d0281d8c68ca88205f38539f3007591cec4) | 修正嵌套星号序列的强调 | A | `a10ed0d0` + | 11 | 0 | — | — | — |
| [commonmark.js 3c1ef74](https://github.com/commonmark/commonmark.js/commit/3c1ef743a036915e2fab180af44edfd45a8053ad) | 标签中的反斜线和换行按相同规则匹配 | A | `a3c1ef74` + | 24 | 0 | — | — | — |
| [commonmark.js 7bf19e8](https://github.com/commonmark/commonmark.js/commit/7bf19e83b9779b7a92a903deb4782833206d4801) | 不平衡括号不能充当完整链接 | S | `m496` = | 0 | 0 | — | — | — |
| [commonmark.js 993bbe3](https://github.com/commonmark/commonmark.js/commit/993bbe335931af847460effa99b2411eb643577d) | 引用定义后的标题只包含标题文本 | S | `m215` + | 23 | 0 | — | — | — |
| [commonmark.js 5a8b529](https://github.com/commonmark/commonmark.js/commit/5a8b5297c2432537ce13a6510a726140ab93c20e) | 代码跨度内部的连续空格应保留 | S | `m337` = | 7 | 0 | — | — | — |
| [commonmark.js 039020a](https://github.com/commonmark/commonmark.js/commit/039020a54360bcc4e9718140860fc6742354f235) | 引用定义允许空目的地 | S | `m200` + | 23 | 0 | — | — | — |
| [commonmark.js 04e141b](https://github.com/commonmark/commonmark.js/commit/04e141b349e927808311fec0c380b087140f32b9) | 三倍长度的内部分隔符可以配对 | S | `m415` + | 18 | 0 | — | — | — |
| [commonmark.js d9a6650](https://github.com/commonmark/commonmark.js/commit/d9a6650617afcee24e6f6cc6fc891b3c5dafbc9c) | 多行行内代码换行归一化 | S | `m335` + | 57 | 0 | — | — | — |
| [commonmark.js a536979](https://github.com/commonmark/commonmark.js/commit/a5369799312cf69871b79467039036550f32a5d8) | 尖括号内允许地址含空格 | S | `m488` + | 17 | 0 | — | — | — |
| [commonmark.js 691fc67](https://github.com/commonmark/commonmark.js/commit/691fc671591b51b4fc46983e1f00fafd2db414e3) | 四格以上缩进不能直接续成同级列表 | S | `m312` + | 29 | 0 | — | — | — |
| [commonmark.js 9e7df3e](https://github.com/commonmark/commonmark.js/commit/9e7df3eab6b6712e46dc00554f6c441dc74ad2e1) | 标题下划线后允许制表符 | A | `a9e7df3e` + | 14 | 0 | — | — | — |
| [commonmark.js d2cb993](https://github.com/commonmark/commonmark.js/commit/d2cb993cb84584b1161b7223c941ac4e94fe9579) | 空项不打断段落 | S | `m285` + | 18 | 0 | — | — | — |
| [commonmark.js ee96bee](https://github.com/commonmark/commonmark.js/commit/ee96bee32df5f8e261ff3bbeda9991b1cbcf2192) | 非一开头的序号不应切断段落 | S | `m304` + | 30 | 0 | — | — | — |
| [commonmark.js d9e01bf](https://github.com/commonmark/commonmark.js/commit/d9e01bf85a307db219a7868c8c18c76d35bb2e4b) | 制表符分隔标题与分割线 | S | `m10` + | 20 | 0 | — | — | — |
| [commonmark.js fd21a0a](https://github.com/commonmark/commonmark.js/commit/fd21a0a3140ba67e43879e57963ab6d14222f51c) | 强调和加粗嵌套时分隔符要完整匹配 | S | `m415` ~ | 28 | 1 | — | — | — |
| [commonmark.js 018bb6c](https://github.com/commonmark/commonmark.js/commit/018bb6cdd029cee0066162648d8f0f3a49b7ad2e) | 嵌套容器内的制表符按列展开 | S | `m6` + | 20 | 13 | — | — | — |
| [commonmark.js 000d15d](https://github.com/commonmark/commonmark.js/commit/000d15df01099ff9ecd92451830083ba3f901218) | 保留未被缩进消耗的制表符宽度 | S | `m7` ~ | 5 | 1 | — | — | — |
| [commonmark.js b46bfd7](https://github.com/commonmark/commonmark.js/commit/b46bfd7a9a42015968e231cb16a4a634bd6e85be) | 制表符缩进保持子列表层次 | S | `m9` + | 10 | 5 | — | — | — |
| [commonmark.js 9da99db](https://github.com/commonmark/commonmark.js/commit/9da99db2da6248bc34a51ec225605a81ea3e1a7a) | 空列表项后的空行应分隔段落 | S | `m280` = | 0 | 1 | — | — | — |
| [commonmark.js d0bf571](https://github.com/commonmark/commonmark.js/commit/d0bf5713bd3ff1a618fd855fbe50127140a0fbe4) | 多行下划线式标题保留内联结构 | S | `m81` + | 39 | 0 | — | — | — |
| [commonmark.js f3b7f16](https://github.com/commonmark/commonmark.js/commit/f3b7f162a71a25558fd3d848ef40e1d3aac0c990) | 多个空行后的文本不归入空列表项 | A | `af3b7f16` = | 6 | 0 | — | — | — |
| [commonmark.js f83a793](https://github.com/commonmark/commonmark.js/commit/f83a793320d783b75337ad6f59f579f3491a02c7) | 行首独立列表标记和后续块的解析 | S | `m278` = | 0 | 0 | — | — | — |
| [commonmark.js 2018dad](https://github.com/commonmark/commonmark.js/commit/2018dad189c8b6bc8bc86535988dd4b354e91b06) | 强调与链接相邻时保持正确嵌套 | S | `m472` = | 0 | 0 | — | — | — |
| [commonmark.js b21e975](https://github.com/commonmark/commonmark.js/commit/b21e975eb1ceeecb83258755e26539f9ea813a23) | 允许引用标签中反斜线转义 | S | `m549` + | 23 | 0 | — | — | — |
| [commonmark.js 0c53a6a](https://github.com/commonmark/commonmark.js/commit/0c53a6ae812507a12b70404e24d393ab65509c7d) | 四格缩进的列表标记保持段落连续 | S | `m312` − | 0 | 22 | — | — | — |
| [commonmark.js 0b40889](https://github.com/commonmark/commonmark.js/commit/0b40889a85806097f06ccc8961d334da323c2ca4) | 单词内部的下划线保留为文字 | S | `m359` = | 28 | 0 | — | — | — |
