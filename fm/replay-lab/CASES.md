# 七个 PR 的澄清证据和验收边界

[主报告](README.md) · [全部提交及时间](data/history.json) · [答案编码](data/answers.json) · [原始输出](data/raw.json) · [判定明细](results/contracts.csv)

入选的公开 PR 均有可定位的评审提交和后续需求选择，且能用小型离线用例执行。Click [#1489](https://github.com/pallets/click/pull/1489) 和 [#2271](https://github.com/pallets/click/pull/2271) 讨论充分，但可取得的提交链被重写，无法确认早期评审的原快照，未计入。没有随机抽样，也没有覆盖所有候选 PR。

时间均为 UTC。每组第一条链接指向含 commit ID 的评审。最后版取 PR 分支合并前的最后一次提交，合并时间只用于核对讨论先后。基线取这次修改之前的代码。#1173 和 #1457 的评审提交之前已经有同一 PR 的改动，基线向前追至这些改动之前。旧版和最后版统一按最终范围打分，只检验能否识别行为变化。问题的措辞和约束由研究者回顾性构造。1 的方向按历史选择命名，策略对两个答案一视同仁。回放模拟在决策时取得答复，历史讨论并不保证能在当时即时获得答复。

## [pallets/jinja #1663](https://github.com/pallets/jinja/pull/1663)

[评审 2022-05-02](https://github.com/pallets/jinja/pull/1663#pullrequestreview-959026856) · [候选 b8f7482](https://github.com/pallets/jinja/commit/b8f7482ea736abfd3ae5569723817345492cc132) · [最后版 227edfd](https://github.com/pallets/jinja/commit/227edfd372f174fdae1ff74972de6a532af6c76e) · [修改前 b08cd4b](https://github.com/pallets/jinja/commit/b08cd4bc64bb980df86ed2876978ae5735572280)

**问题**　找不到模板时，搜索路径应直接写进消息，还是仅作为异常属性供调用方读取？

[仅提供属性的提议](https://github.com/pallets/jinja/pull/1663#issuecomment-1115368660)得到作者回应。随后[维护者](https://github.com/pallets/jinja/pull/1663#issuecomment-2556222514)明确不希望给通用异常添加专用属性，接受详细消息。编码 1 表示消息中包含各目录且没有额外属性，0 表示仅通过属性提供目录。两个方案都要求 `TemplateNotFound.name` 保持原模板名。这条保留要求取自旧行为，属于研究者补充的兼容性约束。

测正常加载、单目录和双目录缺失。早期版把整句消息当模板名传入，两个备选方案都失败。[最后提交的测试](https://github.com/pallets/jinja/blob/227edfd372f174fdae1ff74972de6a532af6c76e/tests/test_loader.py#L189)覆盖单复数路径消息，回放也验证了异常名。无论问题怎么答，初版都判退。

## [python-babel/babel #1105](https://github.com/python-babel/babel/pull/1105)

[评审 2024-07-25](https://github.com/python-babel/babel/pull/1105#pullrequestreview-2198814916) · [候选 3a4466f](https://github.com/python-babel/babel/commit/3a4466f6249436cbaebb25562ee8c0dbbb5fa725) · [最后版 f9f15fa](https://github.com/python-babel/babel/commit/f9f15fa39d16f3be1a2b9be44666a0202f9abd3f) · [修改前 2f87363](https://github.com/python-babel/babel/commit/2f87363410f3c904e107e85ca10b9f84902db93f)

**问题**　带空白的文件名写入 PO 文件时要加 Unicode 分隔符，读回时是否也必须恢复原文件名？

[评审要求考虑读入与往返](https://github.com/python-babel/babel/pull/1105#pullrequestreview-2198814916)，[作者确认并补上读入逻辑](https://github.com/python-babel/babel/pull/1105#issuecomment-2251958351)。1 表示包含读入义务，0 仅要求写出。两组文件名分别包含一个空格、一个制表符。为区分写端和读端，读入使用手写的正确夹具。另做完整写后读诊断，未给规划器新增免费信息。

[上游测试](https://github.com/python-babel/babel/blob/f9f15fa39d16f3be1a2b9be44666a0202f9abd3f/tests/messages/test_pofile.py#L858)检查带空格文件名。主分析对制表符也要求逐字符保真，这是比“包上分隔符”更强的解释。早期版不识别分隔符，最后版能读手写夹具，但真实往返把 `a\tb.py` 变成 `a      b.py`。这是针对该快照的检查结果。维护者未明确表态制表符能否展开。因此另算宽松口径，允许写出时空白展开，保持读入要求不变。

## [python-babel/babel #1173](https://github.com/python-babel/babel/pull/1173)

[评审 2025-01-16](https://github.com/python-babel/babel/pull/1173#pullrequestreview-2557143175) · [候选 22e39d0](https://github.com/python-babel/babel/commit/22e39d0fe58084ed08129f9931f357aa3403e48c) · [最后版 56ef7c7](https://github.com/python-babel/babel/commit/56ef7c7f578a904917464c187e399abb762bd5e3) · [修改前 0c1091c](https://github.com/python-babel/babel/commit/0c1091c9de9543e30bc4b845eb10b5bf84516d7b)

**问题**　按优先级尝试多个环境变量时，是否应跳过空字符串？是否应跳过 `None`？

评审分别提出[空键](https://github.com/python-babel/babel/pull/1173#discussion_r1919109686)和 [None](https://github.com/python-babel/babel/pull/1173#discussion_r1919112070)，作者分别[答复一](https://github.com/python-babel/babel/pull/1173#discussion_r1933347691)、[答复二](https://github.com/python-babel/babel/pull/1173#discussion_r1933347790)，采用跳过假值的规则。[最后版测试](https://github.com/python-babel/babel/blob/56ef7c7f578a904917464c187e399abb762bd5e3/tests/test_core.py#L283)也覆盖了混合列表。两个 1 分别要求不查询对应键并继续正确回退，0 表示该输入不在检查范围。把两条评论拆成两个二元问题可能高估交互成本，另做一次答完的比较。

测首选项、普通回退、空键和空值。空键在本机可能仍得到正确的地区，所以用委托给真实 `os.getenv` 的记录函数观察访问序列。这是需要可观测内部调用的约束。若只检查返回值，空键这一项不足以作同样判断。

## [more-itertools/more-itertools #855](https://github.com/more-itertools/more-itertools/pull/855)

[评审 2024-06-11](https://github.com/more-itertools/more-itertools/pull/855#pullrequestreview-2111290896) · [候选 6675c74](https://github.com/more-itertools/more-itertools/commit/6675c748ceec46aa24ba9caa30308bdb320e2ab7) · [最后版 cbb0518](https://github.com/more-itertools/more-itertools/commit/cbb051842cc2165e87e267d38f6c61a8a13415da) · [修改前 7e46c39](https://github.com/more-itertools/more-itertools/commit/7e46c39ea5d73b80f36ef2faf266e10108029b02)

**问题**　样本不足时，说明默认返回较短结果是否已经足够，还是要另提供严格模式？

[评审明确列出两种做法](https://github.com/more-itertools/more-itertools/pull/855#discussion_r1635385244)，[作者确认加入严格模式](https://github.com/more-itertools/more-itertools/pull/855#issuecomment-2163373939)。1 要求严格模式下输入不足抛 `ValueError`，0 不要求新增选项。两种都检查负数样本量和短输入默认行为。严格模式测无权重和有权重两种调用，后者是对同一选项的范围推广。[上游检查](https://github.com/more-itertools/more-itertools/blob/cbb051842cc2165e87e267d38f6c61a8a13415da/tests/test_more.py#L4164)支持对异常类型的编码。

使用固定随机种子，比较排序后的元素，仅验证范围和异常。初版对 `strict` 抛参数不支持的 `TypeError`。修改前版本负数也可能碰巧得到 `ValueError`，据此不能推出其内部已经有显式校验。

## [more-itertools/more-itertools #1040](https://github.com/more-itertools/more-itertools/pull/1040)

[评审 2025-08-01](https://github.com/more-itertools/more-itertools/pull/1040#pullrequestreview-3080374619) · [候选 5c8336c](https://github.com/more-itertools/more-itertools/commit/5c8336c5f3a7cbc07fd1d1d4a85cd1d833218bfd) · [最后版 262fcaf](https://github.com/more-itertools/more-itertools/commit/262fcaf3085a9f4af4e8120bc9c6e9aeab947f7c) · [修改前 306aa37](https://github.com/more-itertools/more-itertools/commit/306aa37b5134096822d221741eab9da08d8779ef)

**问题**　非正窗口是否要作为无效参数拒绝？关键字是否沿用 `iterable`，还是改用 `data`？

[评审建议拒绝非正窗口](https://github.com/more-itertools/more-itertools/pull/1040#discussion_r2248774175)，[最终测试](https://github.com/more-itertools/more-itertools/blob/262fcaf3085a9f4af4e8120bc9c6e9aeab947f7c/tests/test_recipes.py#L1513)给出了 `ValueError`。作者有关[提前检查参数类型](https://github.com/more-itertools/more-itertools/pull/1040#discussion_r2248772986)的解释涉及浮点数，不能独立证明零窗口应该抛哪种异常。第二问取自 PR 正文的开放问题，[维护者倾向维持原名](https://github.com/more-itertools/more-itertools/pull/1040#issuecomment-3148486406)，最后实现仍用 `iterable`。这是偏好加实现的联合证据，弱于直接承诺。

测累计中位数、滑动中位数、零长度和两个关键字调用。根据签名适配窗口参数 `window` 或 `maxlen`。第一位 1 要求零窗口输入产生 `ValueError`，0 不约束该输入。第二位 1 要求支持 `iterable`，0 要求支持 `data`，均不禁止别名。初版零长度在消费迭代器时抛 `IndexError`。未测所有负数及延迟抛错时机。

## [python-attrs/attrs #1417](https://github.com/python-attrs/attrs/pull/1417)

[评审 2025-03-12](https://github.com/python-attrs/attrs/pull/1417#pullrequestreview-2679227356) · [候选 f0beb60](https://github.com/python-attrs/attrs/commit/f0beb60f55b00837c7500f5462c4a8417ea639e4) · [最后版 017f9a9](https://github.com/python-attrs/attrs/commit/017f9a984fab30fdf5774e966d481d4f49d07573) · [修改前 19943b7](https://github.com/python-attrs/attrs/commit/19943b775d40c018e844f2cb1728442f58112a3b)

**问题**　字段变换函数返回生成器应能工作，其他迭代器也需要支持吗？

评审[建议推广到迭代器](https://github.com/python-attrs/attrs/pull/1417#discussion_r1991917949)，维护者[采纳统一转成元组](https://github.com/python-attrs/attrs/pull/1417#discussion_r1992039716)，[最后实现](https://github.com/python-attrs/attrs/blob/017f9a984fab30fdf5774e966d481d4f49d07573/src/attr/_make.py#L450)相符。将实现决定解释为更广泛的行为要求属于研究推断。1 增加 `map` 和普通迭代器两项，0 只检查生成器和原有列表返回方式。

同一个字段变换分别返回四种容器，实际创建类并用关键字赋值。早期版仅将生成器物化，其他一次性迭代器仍会被耗尽，构造函数不再接收 `x`。用有限两项验证扩展范围，不能据此承诺任意迭代器均正常。

## [python-attrs/attrs #1457](https://github.com/python-attrs/attrs/pull/1457)

[评审 2025-08-02](https://github.com/python-attrs/attrs/pull/1457#pullrequestreview-3080958055) · [候选 d19e543](https://github.com/python-attrs/attrs/commit/d19e54336ea222f2543ef562d7795a73d65994de) · [最后版 cc4517d](https://github.com/python-attrs/attrs/commit/cc4517dcc4017059e1d8bb38de713c23dec9727d) · [修改前 199cd54](https://github.com/python-attrs/attrs/commit/199cd548e11197147b9e7438e13c11c621b7b173)

**问题**　调整 `kw_only` 后，某个旧子类会在定义时失败。Hypothesis 和 Airflow 是否各自可以接受这一变化？

[维护者给出具体继承代码并点名两个使用方](https://github.com/python-attrs/attrs/pull/1457#pullrequestreview-3080958055)。[Hypothesis 的回应](https://github.com/python-attrs/attrs/pull/1457#issuecomment-3146677758)认为兼容性影响很小，[Airflow 的回应](https://github.com/python-attrs/attrs/pull/1457#issuecomment-3149312747)表示可接受，必要时会修改自身代码。分别编码为 1。同一位为 0 表示该方仍要求旧例可用。仅当双方都接受时才豁免。该合取规则是本实验构造的决策规则，两方没有代表全部用户作出正式批准。

测显式字段覆盖、继承来的位置参数、`force_kw_only` 迁移选项及评审给出的旧写法。早期和最后版本都通过前三项，旧写法定义子类时抛 `ValueError`。若两方中任一方要求保留就应判退。这是本组中最贴近真实下游澄清的一例，也是一例交错策略成本更高的情况。
