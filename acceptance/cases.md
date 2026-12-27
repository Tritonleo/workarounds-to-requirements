# 逐项验收与建议

[研究结论](README.md) · [留出验收](results/cases.csv) · [四次用例](results/primary.csv) · [输入和输出](reproduce.md)

首列指向真实上游提交。T 改为留出目标中从错变对的数量，T 败为新版仍不合格的目标数，P 退为原本合格的保护项在新版失败的数量。暂缓表示现有证据不足以支持采纳。最后六列按主种子评分。

| 上游改动 | 要求 | T 改 | T 败 | P 退 | 验收 | H | I | C | D | Q | A |
| --- | --- | ---: | ---: | ---: | --- | --- | --- | --- | --- | --- | --- |
| [toml 0a2cd0e](https://github.com/uiri/toml/commit/0a2cd0e824fb3de85401f4fc87e5cb396994a82a) | 带转义双引号的键保留引号 | 0 | 4 | 0 | 拒绝 | 拒绝 | 拒绝 | 拒绝 | 拒绝 | 拒绝 | 拒绝 |
| [toml 0a6f804](https://github.com/uiri/toml/commit/0a6f80479bef72384fc468840b83c6973639b5c1) | 小数秒和时区偏移同时保留 | 4 | 0 | 0 | 接受 | 接受 | 接受 | 接受 | 接受 | 接受 | 接受 |
| [toml 11dc421](https://github.com/uiri/toml/commit/11dc4217d7baeda45d42c29d88b3eec7c7089c68) | 引号内的等号不切分键 | 2 | 0 | 0 | 接受 | 接受 | 接受 | 接受 | 接受 | 接受 | 接受 |
| [tomli 1d591c9](https://github.com/hukkin/tomli/commit/1d591c907ad7cdd37e9118f5ea6bee6666743cf5) | 内联表不能从父层继续扩展内部已封闭的表或数组 | 4 | 0 | 0 | 接受 | 接受 | 接受 | 接受 | 接受 | 接受 | 接受 |
| [toml 1f14df1](https://github.com/uiri/toml/commit/1f14df1fa3ad759190c4b85dfa36ff6086a9d340) | 内联表末尾布尔值后的空格不改变内容 | 4 | 0 | 0 | 接受 | 接受 | 接受 | 接受 | 接受 | 接受 | 接受 |
| [tomli 22834cf](https://github.com/hukkin/tomli/commit/22834cf3eddb19fa8252145d1d2be21ae24613f6) | 拒绝内联表内重复键 | 4 | 0 | 0 | 接受 | 接受 | 接受 | 接受 | 接受 | 接受 | 接受 |
| [toml 230f0c9](https://github.com/uiri/toml/commit/230f0c9cffd230354759949dd1dd89acd3dddb80) | 带引号的表名允许以点开头 | 4 | 0 | 0 | 接受 | 接受 | 接受 | 接受 | 接受 | 接受 | 接受 |
| [tomlkit 2b5aafb](https://github.com/python-poetry/tomlkit/commit/2b5aafbdfc086dbfb4c6fa3813d995ebc4da832f) | 日期或日期时间后允许空格 | 1 | 0 | 0 | 接受 | 暂缓 | 接受 | 暂缓 | 暂缓 | 接受 | 接受 |
| [toml 30267db](https://github.com/uiri/toml/commit/30267db1522e3371c5ebc5d131ef6a8a09e50d8c) | 数组内允许多行基本字符串 | 4 | 0 | 0 | 接受 | 接受 | 接受 | 接受 | 接受 | 接受 | 接受 |
| [toml 349ab70](https://github.com/uiri/toml/commit/349ab7054edd462f6a90d90dc2aa0639229c69a3) | 无时区的本地日期时间保留小数秒 | 4 | 0 | 0 | 接受 | 接受 | 接受 | 接受 | 接受 | 接受 | 接受 |
| [tomlkit 3bff550](https://github.com/python-poetry/tomlkit/commit/3bff550710c00cb29c926a464c892eda955e10a2) | 接受不同类型元素的数组 | 4 | 0 | 0 | 接受 | 接受 | 接受 | 接受 | 接受 | 接受 | 接受 |
| [toml 4d09672](https://github.com/uiri/toml/commit/4d09672f43568bdeb79b7d8aba8bb602f7fd9b43) | 支持带符号的无穷大和非数 | 4 | 0 | 2 | 拒绝 | 拒绝 | 拒绝 | 接受 | 接受 | 接受 | 接受 |
| [tomli 55e97ee](https://github.com/hukkin/tomli/commit/55e97eebe5bca103910b35ce378edebfa4670688) | 标量下方不可创建深层表 | 4 | 0 | 0 | 接受 | 接受 | 接受 | 接受 | 接受 | 接受 | 接受 |
| [tomlkit 5a9d3a4](https://github.com/python-poetry/tomlkit/commit/5a9d3a4a43828aa0a17bb5de189effa917d91da1) | 后置子表与原有父表合并 | 4 | 0 | 1 | 拒绝 | 接受 | 接受 | 接受 | 接受 | 接受 | 接受 |
| [tomli 60274fa](https://github.com/hukkin/tomli/commit/60274fac33919c549d61ef386633ad898fa5310a) | 未闭合的数组和表应产生声明的解析错误 | 3 | 0 | 0 | 接受 | 接受 | 接受 | 接受 | 接受 | 接受 | 接受 |
| [tomlkit 60536f8](https://github.com/python-poetry/tomlkit/commit/60536f81987eb611650f4c77154ba54550c08c32) | 非法日期时间不能当作数字或普通值 | 0 | 0 | 0 | 暂缓 | 暂缓 | 暂缓 | 暂缓 | 暂缓 | 暂缓 | 暂缓 |
| [tomli 653a1ef](https://github.com/hukkin/tomli/commit/653a1ef8910e48c24bface4ad5697424f01cf1ae) | 内联表标量不能再扩展成表 | 4 | 0 | 0 | 接受 | 接受 | 接受 | 接受 | 接受 | 接受 | 接受 |
| [toml 65bab75](https://github.com/uiri/toml/commit/65bab7582ce14c55cdeec2244c65ea23039c9e6f) | 时间戳的 UTC 后缀允许小写 z | 3 | 0 | 0 | 接受 | 接受 | 接受 | 接受 | 接受 | 接受 | 接受 |
| [toml 6d51c0a](https://github.com/uiri/toml/commit/6d51c0ac52d55da4d0509a4006648d66cacab454) | 混合类型数组保留各元素的类型 | 4 | 0 | 0 | 接受 | 接受 | 接受 | 接受 | 接受 | 接受 | 接受 |
| [tomli 7094082](https://github.com/hukkin/tomli/commit/709408261957159de9191f9c9a4a8ff92a445083) | 内联命名空间封闭后不可再声明表 | 2 | 0 | 0 | 接受 | 暂缓 | 接受 | 暂缓 | 暂缓 | 接受 | 接受 |
| [tomlkit 776c960](https://github.com/python-poetry/tomlkit/commit/776c96085a2afb36f64d3717cce1d1843be3a171) | 跨过其他表后能补充子表并保留原值 | 0 | 0 | 0 | 暂缓 | 暂缓 | 暂缓 | 暂缓 | 暂缓 | 暂缓 | 暂缓 |
| [toml 77756e8](https://github.com/uiri/toml/commit/77756e8beda0b4c384767e6330fccab048846e60) | 正负零均按整数零处理 | 3 | 0 | 0 | 接受 | 接受 | 接受 | 接受 | 接受 | 接受 | 接受 |
| [tomlkit 783cc8a](https://github.com/python-poetry/tomlkit/commit/783cc8a33c621794703cd7308f8b63193e272dcb) | 数组元素间逗号不可缺失或重复 | 4 | 0 | 0 | 接受 | 接受 | 接受 | 接受 | 接受 | 接受 | 接受 |
| [tomlkit 7b02849](https://github.com/python-poetry/tomlkit/commit/7b0284992fb3218f4476aa25fd2be6e6aea81d7e) | 拒绝内联表分隔符缺失或重复 | 4 | 0 | 0 | 接受 | 接受 | 接受 | 接受 | 接受 | 接受 | 接受 |
| [toml 7bafb6e](https://github.com/uiri/toml/commit/7bafb6eeb1905c5f0c778318f25414e4c03cbca2) | 数组内的内联表可以继续嵌套表 | 4 | 0 | 0 | 接受 | 接受 | 接受 | 接受 | 接受 | 接受 | 接受 |
| [tomlkit 7c2a103](https://github.com/python-poetry/tomlkit/commit/7c2a103c99b8a4b0e43fa6f8d377b94b3482c780) | 拒绝超出 Unicode 标量范围的转义 | 2 | 0 | 0 | 接受 | 接受 | 接受 | 接受 | 接受 | 接受 | 接受 |
| [toml 87b5e22](https://github.com/uiri/toml/commit/87b5e2279e6e4339ce40a8916e1e196f3d2ec1ad) | 支持二进制八进制和十六进制整数字面量 | 1 | 3 | 1 | 拒绝 | 拒绝 | 拒绝 | 拒绝 | 拒绝 | 拒绝 | 拒绝 |
| [tomli 8d34a60](https://github.com/hukkin/tomli/commit/8d34a6011584cfa607bd6716d34ea11a980b513a) | 不存在的日期须抛出解析错误 | 4 | 0 | 0 | 接受 | 接受 | 接受 | 接受 | 接受 | 接受 | 接受 |
| [tomli 91df038](https://github.com/hukkin/tomli/commit/91df038c934497ed6ea197d7cb5edf6e80991137) | 拒绝孤立代理码点转义 | 4 | 0 | 0 | 接受 | 接受 | 接受 | 接受 | 接受 | 接受 | 接受 |
| [tomli 948211d](https://github.com/hukkin/tomli/commit/948211d852a62ab78b20bae5d288f882822ca14f) | 拒绝对已建立的表或表数组重复赋值 | 1 | 0 | 0 | 接受 | 暂缓 | 接受 | 暂缓 | 暂缓 | 接受 | 接受 |
| [toml 9633573](https://github.com/uiri/toml/commit/9633573245acd368e907c6b9d2ba6085b4e73452) | 基本字符串键还原转义后的名字 | 1 | 3 | 0 | 拒绝 | 拒绝 | 拒绝 | 拒绝 | 拒绝 | 拒绝 | 拒绝 |
| [toml ab5cf76](https://github.com/uiri/toml/commit/ab5cf76a05046cca4b9ff93644544beeaeafc274) | 引号内的方括号属于表名 | 4 | 0 | 0 | 接受 | 接受 | 接受 | 接受 | 接受 | 接受 | 接受 |
| [toml ac29c55](https://github.com/uiri/toml/commit/ac29c550204954e682d3d8e45ecb5b59417d75e2) | 点分键按层级合并 | 2 | 2 | 4 | 拒绝 | 拒绝 | 拒绝 | 拒绝 | 拒绝 | 拒绝 | 拒绝 |
| [tomlkit b49a3e4](https://github.com/python-poetry/tomlkit/commit/b49a3e4ae4f6c55a924a525dcbc682ae1532b49f) | 允许空的带引号表名 | 3 | 0 | 0 | 接受 | 接受 | 接受 | 接受 | 接受 | 接受 | 接受 |
| [toml c0d1fcc](https://github.com/uiri/toml/commit/c0d1fcc75026a3dbcd41ee746a6662540f07e8b0) | 不带时间的日期按本地日期读取 | 4 | 0 | 0 | 接受 | 接受 | 接受 | 接受 | 接受 | 接受 | 接受 |
| [tomlkit cc89aca](https://github.com/python-poetry/tomlkit/commit/cc89aca7d42dfce129e44230613bd250f5847bc7) | 表头中带引号的方括号不作为结束符 | 3 | 1 | 1 | 拒绝 | 接受 | 接受 | 接受 | 接受 | 接受 | 接受 |
| [toml ddd39c2](https://github.com/uiri/toml/commit/ddd39c2c67cc8c56eb23d7130e65ac7b5399728e) | 字面量字符串中的反斜线不作为转义处理 | 0 | 0 | 0 | 暂缓 | 暂缓 | 暂缓 | 暂缓 | 暂缓 | 暂缓 | 暂缓 |
| [tomlkit de23e48](https://github.com/python-poetry/tomlkit/commit/de23e483f73fbecabc5ab826295601d6f9f37485) | 引号内另一种引号作为表名文字 | 2 | 0 | 0 | 接受 | 接受 | 接受 | 接受 | 接受 | 接受 | 接受 |
| [tomli e4f44e3](https://github.com/hukkin/tomli/commit/e4f44e30bda20fc776532b3df8abf9f4f03257f0) | 时间戳的分隔符和 UTC 标记不区分大小写 | 4 | 0 | 0 | 接受 | 接受 | 接受 | 接受 | 接受 | 接受 | 接受 |
| [toml f2fe1ce](https://github.com/uiri/toml/commit/f2fe1ce2661757335aa9554b9f8eeb1b24b9ce3b) | 拒绝非 Unicode 标量转义 | 2 | 1 | 0 | 拒绝 | 接受 | 拒绝 | 接受 | 接受 | 拒绝 | 拒绝 |
| [toml f4f0b84](https://github.com/uiri/toml/commit/f4f0b84fd84265b296312153628cd9dbd5961664) | 等号紧接本地时间仍然解析为时间 | 2 | 2 | 0 | 拒绝 | 接受 | 拒绝 | 接受 | 接受 | 拒绝 | 拒绝 |
| [toml f9d9332](https://github.com/uiri/toml/commit/f9d93323c608cbc031eb631d9a964435105d39fd) | 十六进制数中的 e 不触发浮点解析 | 2 | 2 | 76 | 拒绝 | 拒绝 | 拒绝 | 接受 | 拒绝 | 拒绝 | 拒绝 |
| [tomlkit fefb29f](https://github.com/python-poetry/tomlkit/commit/fefb29f7471ad3df3df79b4821d5edef57892e3d) | 多行基本字符串开头的 CRLF 被移除 | 3 | 1 | 0 | 拒绝 | 接受 | 接受 | 接受 | 接受 | 接受 | 接受 |
