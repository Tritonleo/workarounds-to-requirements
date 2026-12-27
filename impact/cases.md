# 九项改动的外部证据

[报告](README.md) · [锁定的四版本记录](results/external.json) · [逐条观察](results/observations.json) · [版本标签](results/release_check.csv)

四列依次为改动的第一父版本、改动提交、后续恢复前的第一父版本及恢复提交。1 表示库返回真，0 表示返回假。目标在前两列由错变对。回归见证在四列依次为对、错、错、对。上游案例中的预期有时存在版本差异，见主报告。

## node-semver 044c54c · 包含预发布版本时仍排除下一主版本的候选版

同项目有两份测试。从引入到恢复相隔 203 次第一父链提交。目标来源 [node-semver L81](https://github.com/npm/node-semver/blob/044c54cc7c10cacc2c87a7e0fd57c0166c6c6c62/test/fixtures/range-exclude.js#L81)，回归来源 [node-semver L82](https://github.com/npm/node-semver/blob/046da7f527cc72a482b5dea8cb59392be65bf186/test/fixtures/range-exclude.js#L82)。

| 输入 | 期望 | [77c95e3](https://github.com/npm/node-semver/commit/77c95e3dcfafad310c03285586c1ee883007717d) | [044c54c](https://github.com/npm/node-semver/commit/044c54cc7c10cacc2c87a7e0fd57c0166c6c6c62) | [efafcf8](https://github.com/npm/node-semver/commit/efafcf8d029faa3d1ab74b5ec98d620112af859d) | [046da7f](https://github.com/npm/node-semver/commit/046da7f527cc72a482b5dea8cb59392be65bf186) |
| --- | ---: | ---: | ---: | ---: | ---: |
| 目标 `^1.0.0 :: 2.0.0-rc1` | 0 | 1 | 0 | 0 | 0 |
| 回归 `^0.0.3 :: 0.0.3-alpha` | 0 | 0 | 1 | 1 | 0 |

保护池共 88 条。其中 4 条符合四版本条件，截断后保留 0 条。LG 未命中。

## picomatch 1ae477e · 父目录中的星号不能匹配隐藏文件

跨项目参考。从引入到恢复相隔 2 次第一父链提交。目标来源 [picomatch L25](https://github.com/micromatch/picomatch/blob/13625592983b64505f58b3237153396bd77a9bc0/test/dotfiles.js#L25)，回归来源 [minimatch L293](https://github.com/isaacs/minimatch/blob/7ed71cdc1fbb656f1a423f9586596ba2aa862fef/test/patterns.js#L293)。

| 输入 | 期望 | [4fb33fd](https://github.com/micromatch/picomatch/commit/4fb33fd5d4cb7c5e724bb7ed4628ea074204b02c) | [1ae477e](https://github.com/micromatch/picomatch/commit/1ae477e762c47e6dcd55352a08b6bd44116c6150) | [1362559](https://github.com/micromatch/picomatch/commit/13625592983b64505f58b3237153396bd77a9bc0) | [e1c3f8e](https://github.com/micromatch/picomatch/commit/e1c3f8ea838e143ed28e4855e48467582b32acd6) |
| --- | ---: | ---: | ---: | ---: | ---: |
| 目标 `../*.js :: ../.test.js` | 0 | 1 | 0 | 0 | 0 |
| 回归 `.x/**/* :: .x/a/` | 1 | 1 | 0 | 0 | 1 |

保护池共 173 条。其中 0 条符合四版本条件，截断后保留 0 条。LG 未命中。

## picomatch 2282df0 · 否定后缀要排除完整词干

首例重建。从引入到恢复相隔 92 次第一父链提交。目标来源 重建，回归来源 [picomatch L66](https://github.com/micromatch/picomatch/blob/56083efda08c68b5123ba29c55a9f22e0d830b51/test/extglobs.js#L66)。

| 输入 | 期望 | [77bd2d0](https://github.com/micromatch/picomatch/commit/77bd2d05830b10e8bac557beeb54d201fb007f2c) | [2282df0](https://github.com/micromatch/picomatch/commit/2282df0dc76a1424f36efdce2d4daf757d96cf36) | [360b12f](https://github.com/micromatch/picomatch/commit/360b12f1eb8b04131c4a074c93032cc6d9ff0cd3) | [56083ef](https://github.com/micromatch/picomatch/commit/56083efda08c68b5123ba29c55a9f22e0d830b51) |
| --- | ---: | ---: | ---: | ---: | ---: |
| 目标 `**/!(*.x).js :: /a.x.js` | 0 | 1 | 0 | 0 | 0 |
| 回归 `**/!(*.d).ts :: /file.d.something.ts` | 1 | 1 | 0 | 0 | 1 |

保护池共 209 条。其中 12 条符合四版本条件，截断后保留 1 条。LG 第 2 步命中。

## minimatch 297b6c1 · 忽略模式开头的当前目录前缀

跨项目参考。从引入到恢复相隔 5 次第一父链提交。目标来源 [picomatch L356](https://github.com/micromatch/picomatch/blob/2677de28e030197ecdc73eebe88d0e761b1056c3/test/stars.js#L356)，回归来源 [picomatch L37](https://github.com/micromatch/picomatch/blob/2677de28e030197ecdc73eebe88d0e761b1056c3/test/non-globs.js#L37)。

| 输入 | 期望 | [01ec3c0](https://github.com/isaacs/minimatch/commit/01ec3c0a48e25263a759f870fdb825c97445bbfb) | [297b6c1](https://github.com/isaacs/minimatch/commit/297b6c1a01f2410b3ba1ebed14ba222d0c3c1033) | [9130c18](https://github.com/isaacs/minimatch/commit/9130c1880391b9416630b050f31f4c0d114e228a) | [fd0b3ab](https://github.com/isaacs/minimatch/commit/fd0b3ab9cbc5bf1aff1c99f1f46e413c2b3340da) |
| --- | ---: | ---: | ---: | ---: | ---: |
| 目标 `./* :: ab` | 1 | 0 | 1 | 1 | 0 |
| 回归 `. :: .` | 1 | 1 | 0 | 0 | 1 |

保护池共 141 条。其中 1 条符合四版本条件，截断后保留 0 条。LG 未命中。

## picomatch 2f75242 · 双星号允许目录本身和下级路径

同项目有两份测试。从引入到恢复相隔 40 次第一父链提交。目标来源 [picomatch L203](https://github.com/micromatch/picomatch/blob/2f75242aa5220e2b0c759cf4ef65036643afeecd/test/globstars.js#L203)，回归来源 [picomatch L277](https://github.com/micromatch/picomatch/blob/197671d3df3023b32665b073e71edeec334cc1cb/test/extglobs.js#L277)。

| 输入 | 期望 | [90e2be1](https://github.com/micromatch/picomatch/commit/90e2be152342624963f7ff54143fdff592717507) | [2f75242](https://github.com/micromatch/picomatch/commit/2f75242aa5220e2b0c759cf4ef65036643afeecd) | [3d37569](https://github.com/micromatch/picomatch/commit/3d3756988d50b42138eb38b17ea0b8bb7a9945d3) | [197671d](https://github.com/micromatch/picomatch/commit/197671d3df3023b32665b073e71edeec334cc1cb) |
| --- | ---: | ---: | ---: | ---: | ---: |
| 目标 `a/** :: a` | 1 | 0 | 1 | 1 | 1 |
| 回归 `+(a)?(b) :: aa` | 1 | 1 | 0 | 0 | 1 |

保护池共 151 条。其中 4 条符合四版本条件，截断后保留 0 条。LG 未命中。

## picomatch 56083ef · 词干内部出现标记时仍应匹配

同项目有两份测试。从引入到恢复相隔 8 次第一父链提交。目标来源 [picomatch L61](https://github.com/micromatch/picomatch/blob/56083efda08c68b5123ba29c55a9f22e0d830b51/test/extglobs.js#L61)，回归来源 [picomatch L75](https://github.com/micromatch/picomatch/blob/9f241efedc15a21bcec1edafd43ee773ceb4bc35/test/extglobs.js#L75)。

| 输入 | 期望 | [360b12f](https://github.com/micromatch/picomatch/commit/360b12f1eb8b04131c4a074c93032cc6d9ff0cd3) | [56083ef](https://github.com/micromatch/picomatch/commit/56083efda08c68b5123ba29c55a9f22e0d830b51) | [719d348](https://github.com/micromatch/picomatch/commit/719d348d8a01cf23c6c10568191c1ad5a3fc33e3) | [9f241ef](https://github.com/micromatch/picomatch/commit/9f241efedc15a21bcec1edafd43ee773ceb4bc35) |
| --- | ---: | ---: | ---: | ---: | ---: |
| 目标 `/!(*.d).ts :: /file.d.something.ts` | 1 | 0 | 1 | 1 | 1 |
| 回归 `/!(*.d).{ts,tsx} :: /file.d.ts` | 0 | 0 | 1 | 1 | 0 |

保护池共 282 条。其中 3 条符合四版本条件，截断后保留 2 条。LG 第 4 步命中。

## minimatch b378dc8 · 正确处理可选分支里的否定子模式

同项目有两份测试。从引入到恢复相隔 52 次第一父链提交。目标来源 [minimatch L462](https://github.com/isaacs/minimatch/blob/b378dc8828212ddf31bdf0dc0d3b8ac2a53d9550/test/patterns.js#L462)，回归来源 [minimatch L584](https://github.com/isaacs/minimatch/blob/7ed71cdc1fbb656f1a423f9586596ba2aa862fef/test/patterns.js#L584)。

| 输入 | 期望 | [8b073a1](https://github.com/isaacs/minimatch/commit/8b073a1a877c76faccf9ff58a7148762847af590) | [b378dc8](https://github.com/isaacs/minimatch/commit/b378dc8828212ddf31bdf0dc0d3b8ac2a53d9550) | [30efec4](https://github.com/isaacs/minimatch/commit/30efec42d19c8214d4aecf0c58b4cc4631cd5a94) | [7ed71cd](https://github.com/isaacs/minimatch/commit/7ed71cdc1fbb656f1a423f9586596ba2aa862fef) |
| --- | ---: | ---: | ---: | ---: | ---: |
| 目标 `?(x-!(y)\|z) :: x-a` | 1 | 0 | 1 | 1 | 1 |
| 回归 `@(foo)* :: foo` | 1 | 1 | 0 | 0 | 1 |

保护池共 145 条。其中 4 条符合四版本条件，截断后保留 0 条。LG 未命中。

## picomatch e1c3f8e · 以字面文件名结束时拒绝尾斜杠

存在预期冲突。从引入到恢复相隔 2 次第一父链提交。目标来源 [picomatch L251](https://github.com/micromatch/picomatch/blob/e1c3f8ea838e143ed28e4855e48467582b32acd6/test/slashes-posix.js#L251)，回归来源 [picomatch L352](https://github.com/micromatch/picomatch/blob/2677de28e030197ecdc73eebe88d0e761b1056c3/test/extglobs.js#L352)。

| 输入 | 期望 | [1362559](https://github.com/micromatch/picomatch/commit/13625592983b64505f58b3237153396bd77a9bc0) | [e1c3f8e](https://github.com/micromatch/picomatch/commit/e1c3f8ea838e143ed28e4855e48467582b32acd6) | [77bd2d0](https://github.com/micromatch/picomatch/commit/77bd2d05830b10e8bac557beeb54d201fb007f2c) | [2282df0](https://github.com/micromatch/picomatch/commit/2282df0dc76a1424f36efdce2d4daf757d96cf36) |
| --- | ---: | ---: | ---: | ---: | ---: |
| 目标 `**/a :: a/` | 0 | 1 | 0 | 0 | 0 |
| 回归 `a/!(b*) :: a/b/c` | 0 | 0 | 1 | 1 | 0 |

保护池共 151 条。其中 1 条符合四版本条件，截断后保留 0 条。LG 未命中。

## minimatch f35d0b8 · 显式点号分支能匹配隐藏文件

同项目有两份测试。从引入到恢复相隔 3 次第一父链提交。目标来源 [minimatch L329](https://github.com/isaacs/minimatch/blob/f35d0b8244d96eada702d83319aa44565e35f297/test/patterns.js#L329)，回归来源 [minimatch L341](https://github.com/isaacs/minimatch/blob/35b00bab62b27a137ba27c83f9041a366e364b0e/test/patterns.js#L341)。

| 输入 | 期望 | [1029391](https://github.com/isaacs/minimatch/commit/102939138c7c6ffefc46df9dfaee45cf2e455b97) | [f35d0b8](https://github.com/isaacs/minimatch/commit/f35d0b8244d96eada702d83319aa44565e35f297) | [9ddf1df](https://github.com/isaacs/minimatch/commit/9ddf1df5d987988378a9e557a26f96011d673b8a) | [35b00ba](https://github.com/isaacs/minimatch/commit/35b00bab62b27a137ba27c83f9041a366e364b0e) |
| --- | ---: | ---: | ---: | ---: | ---: |
| 目标 `@(*\|.*) :: .a` | 1 | 0 | 1 | 1 | 1 |
| 回归 `@(a\|a[)])b :: a)b` | 1 | 1 | 0 | 0 | 1 |

保护池共 143 条。其中 0 条符合四版本条件，截断后保留 0 条。LG 未命中。
