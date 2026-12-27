# 上游改动和可达反例

[主报告](README.md) · [原始输入和输出](reproduce.md) · [逐条回归](results/witnesses.csv)

目标首例的 + 为改善，= 为两版都对，x 为同错，~ 为不同错误，− 为回退。B、G、U 是等候选数的三组，H 和 I 是固定套件。各数字为测试到的保护回归输入条数。额外验收没有提供给选择器。末列只计事后未截断的生成空间。

| 提交 | 目标 | 首例 | B | G | U | H | I | 额外验收 | 未截断 |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [inflection 03b137c](https://github.com/jpvanhal/inflection/commit/03b137cfab11b7c0fdd2ea2fa33584344812c2d8) | potato → potatoes | + | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [validator.js 044159d](https://github.com/validatorjs/validator.js/commit/044159d7b80aadef0c4b7aba7a4ea0e72a2eaa50) | 宽松模式接受布尔别名 | + | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [pluralize 057282a](https://github.com/blakeembrey/pluralize/commit/057282a48bf6c518facf9fb95fa219e998bf681b) | emphases → emphasis | + | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [validator.js 0836777](https://github.com/validatorjs/validator.js/commit/083677779164d753d8c16278be1f68920c4debac) | 年份之前不能有负号 | = | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [pluralize 0a94077](https://github.com/blakeembrey/pluralize/commit/0a9407718092a44abb8e67400ba2371c56576434) | mud → mud | + | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [validator.js 12b27a2](https://github.com/validatorjs/validator.js/commit/12b27a28f4044e5ab1bdfaf231d7bf5e24581858) | 区间内仍须符合指定长度 | + | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [pluralize 13dcc34](https://github.com/blakeembrey/pluralize/commit/13dcc34b4a18410fd2703eab830f152b852de80d) | ponies → pony | + | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [inflection 1969b3a](https://github.com/jpvanhal/inflection/commit/1969b3a06a9ff06d023863e388cf8af01978d297) | passerby → passersby | + | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [validator.js 1a802e2](https://github.com/validatorjs/validator.js/commit/1a802e2a0d3e78d3494139bfb32c4da739c97f96) | 默认接受前导零 | + | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [pluralize 2630dd7](https://github.com/blakeembrey/pluralize/commit/2630dd7bd2f612ce4cf18d2ce4211c477da61ff5) | aircraft → aircraft | + | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [pluralize 2827aa6](https://github.com/blakeembrey/pluralize/commit/2827aa673361f3d63d255e3d2ef0d31a82265d29) | callus → calluses | + | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [validator.js 2866bb1](https://github.com/validatorjs/validator.js/commit/2866bb164b14d7023e4dabbd69cb9591ecb4a114) | 允许时间包含秒 | + | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [pluralize 2a58035](https://github.com/blakeembrey/pluralize/commit/2a58035f234ade972ff37f3bfc3c7a84ef67343a) | police → police | + | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [validator.js 2b70821](https://github.com/validatorjs/validator.js/commit/2b708217d9892789264834a257e0f1696f5c7f80) | 逗号小数按数值下限判断 | = | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [pluralize 2b7f3e3](https://github.com/blakeembrey/pluralize/commit/2b7f3e34cde0f7c788a7aae2c8ebfdf09f10edda) | echo → echoes | + | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [pluralize 34064dd](https://github.com/blakeembrey/pluralize/commit/34064dd18e052b235961cf06bd979fab448a9405) | octopus → octopuses | + | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [pluralize 350b309](https://github.com/blakeembrey/pluralize/commit/350b309b228079f11d1b10315ab8c6287a48d956) | groupies → groupie | + | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [pluralize 36f03cd](https://github.com/blakeembrey/pluralize/commit/36f03cd2d573fa6d23e12e1529fa4627e2af74b4) | canvas → canvases | + | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [pluralize 3c8e30c](https://github.com/blakeembrey/pluralize/commit/3c8e30c28ae10fc382bd83fa171f319692d6313e) | garbage → garbage | + | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [pluralize 40e3a83](https://github.com/blakeembrey/pluralize/commit/40e3a839827c45032d44a82f32f9afa60ee8020f) | index → indices | = | 0 | 0 | 0 | 0 | 0 | 5 | 10 |
| [validator.js 47f3492](https://github.com/validatorjs/validator.js/commit/47f3492976f3a24c52d337db2e0dc59b46ca7e90) | 经纬度括号须成对 | + | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [validator.js 55ae11e](https://github.com/validatorjs/validator.js/commit/55ae11e0c6fd3b102f3d54b6ddbe97f7ff800554) | 孤立正负号不是浮点数 | + | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [pluralize 57ddea0](https://github.com/blakeembrey/pluralize/commit/57ddea02ee4faccbd96ef97d24e36f9b8056099d) | wildlife → wildlife | + | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [pluralize 5940c9f](https://github.com/blakeembrey/pluralize/commit/5940c9f7da2360d1104e9f52a1890365b55cfaa8) | firmware → firmware | + | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [pluralize 5a4a0aa](https://github.com/blakeembrey/pluralize/commit/5a4a0aaa03fa3a733f0f2db89e98cf4ab28e4f03) | anime → anime | + | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [pluralize 5df6cca](https://github.com/blakeembrey/pluralize/commit/5df6ccabf53bb9e4eac1a5e7e14cec1800bd85da) | giraffe → giraffes | = | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [inflection 619d29f](https://github.com/jpvanhal/inflection/commit/619d29fa4c1b163441f7928fb5b06628f37fa9f1) | human → humans | + | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [validator.js 6531047](https://github.com/validatorjs/validator.js/commit/6531047996ba27bec06ae02da456ff412a82e06f) | 要求颜色有井号 | + | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [pluralize 6ea6c3d](https://github.com/blakeembrey/pluralize/commit/6ea6c3deaa2fab5a9a231d30695e3882a7c08f60) | is → are | + | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [pluralize 782732d](https://github.com/blakeembrey/pluralize/commit/782732ddbcf1297105d389c89b09b939a5b3a2c5) | carnivorous → carnivorous | = | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [pluralize 7ec8e1e](https://github.com/blakeembrey/pluralize/commit/7ec8e1ec54bae95d99cdef8256857fd3d73dc068) | has → have | + | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [pluralize 86f29d6](https://github.com/blakeembrey/pluralize/commit/86f29d630f071f0e382cb516b2ee70c9129e5605) | analytics → analytics | + | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [pluralize 88df830](https://github.com/blakeembrey/pluralize/commit/88df8302b5991e2d2207ab19d376de7735f742a2) | only → only | + | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [pluralize 8a989b7](https://github.com/blakeembrey/pluralize/commit/8a989b7dbe9ff145201be5af360c0694eadab5ff) | surprises → surprise | + | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [pluralize 8bbbc48](https://github.com/blakeembrey/pluralize/commit/8bbbc4880eac1767dee29fbb5d35d347f7985c50) | audio → audio | + | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [pluralize 8e4d1f7](https://github.com/blakeembrey/pluralize/commit/8e4d1f79d0e4e8a8cca41c73bcfd5f35fc421bf3) | was → were | + | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [pluralize 94ac6fe](https://github.com/blakeembrey/pluralize/commit/94ac6fec5f3b82be7079923a0c6cca030dea8c2e) | enterprises → enterprise | + | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [pluralize 98501f9](https://github.com/blakeembrey/pluralize/commit/98501f9b131766a8a93f63d6ab00303dd4451f6e) | roof → roofs | + | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [pluralize 9ed8331](https://github.com/blakeembrey/pluralize/commit/9ed8331faa333ec9b8cc5a47e97eb56c01eaacf0) | you → you | + | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [validator.js a18d57d](https://github.com/validatorjs/validator.js/commit/a18d57d9139d2c8952d2f8316a03a6f54b7fa714) | 允许两位小数透明度 | + | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [pluralize abb3991](https://github.com/blakeembrey/pluralize/commit/abb399111aedd1d62dd418d7e0217d85f5bf22c9) | cookies → cookie | + | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [validator.js acdebd6](https://github.com/validatorjs/validator.js/commit/acdebd613824cfaafc3a1a53cd59837068f37011) | 空上下界不限制整数 | + | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [validator.js b0d49bd](https://github.com/validatorjs/validator.js/commit/b0d49bd8aa91e7be58693cf99731d1b910614bd4) | 支持点分隔的月日年 | + | 0 | 1 | 0 | 0 | 0 | 0 | 1 |
| [validator.js b2a999d](https://github.com/validatorjs/validator.js/commit/b2a999d7c2ab7c437a27cfe8c07d05b3200fcb86) | 百分比颜色不能带额外尾缀 | = | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [pluralize b2b4f12](https://github.com/blakeembrey/pluralize/commit/b2b4f12740eba55a0554eae01a60e3129ab633ff) | passerby → passersby | + | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [validator.js b34a335](https://github.com/validatorjs/validator.js/commit/b34a33581ca03bf29f097bd5381824537d33aa33) | 端口不允许多余的前导零 | + | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [pluralize bed7687](https://github.com/blakeembrey/pluralize/commit/bed768771d02ac728167a98ac51f7eba93918185) | software → software | + | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [pluralize c05a6ce](https://github.com/blakeembrey/pluralize/commit/c05a6ce15e2cd7772e2c80b4655d53a5b7e1a6e8) | mail → mail | + | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [pluralize c46c6af](https://github.com/blakeembrey/pluralize/commit/c46c6af6998a11c92212feea004f67cb2e76124c) | databases → database | + | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [pluralize c5de013](https://github.com/blakeembrey/pluralize/commit/c5de013786fd865fce52d54d02f1d590d2581110) | personnel → personnel | + | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [pluralize c87dead](https://github.com/blakeembrey/pluralize/commit/c87dead69fb3edab5bc2f52f92b9f6a4c80d752b) | bureau → bureaus | = | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [validator.js c94bfde](https://github.com/validatorjs/validator.js/commit/c94bfdec7150c3b9d204e74d3b49e6afb6a2c263) | 拒绝混用日期分隔符 | + | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [validator.js cd92fb3](https://github.com/validatorjs/validator.js/commit/cd92fb3e8e70109e35a564ce633ebe893c444df9) | 带正负号的纯小数合法 | + | 2 | 1 | 0 | 0 | 2 | 1 | 1 |
| [validator.js d457eca](https://github.com/validatorjs/validator.js/commit/d457ecaf55b0f3d8bd379d82757425d0d13dd382) | 变体选择符不额外计数 | = | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [pluralize d4f87f1](https://github.com/blakeembrey/pluralize/commit/d4f87f186023a59c978cc9d3cd238df0054a2ec9) | pokemon → pokemon | + | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [pluralize d5d28cc](https://github.com/blakeembrey/pluralize/commit/d5d28cc4a71db5d3fcae7c4b87275ec1194802dd) | abuses → abuse | + | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [pluralize de7b35e](https://github.com/blakeembrey/pluralize/commit/de7b35e700caccfb4e74923d98ab9b40006eda04) | christmas → christmases | + | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [pluralize e43bf69](https://github.com/blakeembrey/pluralize/commit/e43bf69dcbfc186f26fc7abdf730c8daa1df0eb0) | captives → captive | = | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [validator.js e7f0363](https://github.com/validatorjs/validator.js/commit/e7f03635c42110cca1044f3485cce009be60052d) | 显式允许前导零 | + | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [validator.js eb787ef](https://github.com/validatorjs/validator.js/commit/eb787efd54a7086a529c0352771c35071ee97f78) | 允许带透明度的颜色 | + | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [pluralize ed57765](https://github.com/blakeembrey/pluralize/commit/ed577654b1903d6172db80c63fdc3d8999bd8a04) | tennis → tennis | + | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [pluralize f663b1d](https://github.com/blakeembrey/pluralize/commit/f663b1dd7f9fa2ee13998302b8b17162a181f09a) | whiskey → whiskeys | + | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [validator.js f81d857](https://github.com/validatorjs/validator.js/commit/f81d85702b06ba1e0a624d4d345cacdde46ed3e0) | 选项允许颜色分量周围有空格 | + | 0 | 0 | 0 | 0 | 0 | 0 | 1 |
| [validator.js fc31e6e](https://github.com/validatorjs/validator.js/commit/fc31e6e7dccf9af4876bbb0062d0cc0e46f6cb3a) | 拒绝带多余分量的日期 | = | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| [validator.js ff56dcf](https://github.com/validatorjs/validator.js/commit/ff56dcf5ad16abc4127528eafae559ac716863fb) | 日期缺少分量时返回假 | + | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
