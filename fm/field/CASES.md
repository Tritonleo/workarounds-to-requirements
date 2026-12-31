# 真实修改、历史证据和失败分析

[结果摘要](README.md) · [固定版本和运行 ID](data/sources.json) · [配置投影](results/matrix.csv) · [计时](data/local.csv)

## 怎样选例

本轮定向寻找有包级支持声明、能读到修改前后矩阵、可核对公开议题和合并要求、有耗时较长的整套 CI 且能在本地复现部分上游测试的项目。主要样本为三个 Python 科学计算项目的最低支持版本变动。另加入同一项目的一次扩张，作为“只看安装门槛”的反例。它们受共同上游生态影响，不能当作四个独立项目。没有预注册、盲选或访谈。

只选每条链一个指定工作流。CI 用成功作业起止时刻之差，跳过的作业没有计入。合并请求所标的最终 head 与运行的 head 标识一致，合并后再次核对元数据和工作流文件字节。Actions 的拉取请求事件可能检出临时合并树，本地用明确的 base 和 head 源码。不能保证两个环境逐字相同。项目有不同分支，变更时刻和产品发布时间须分开。

| 变更和证据 | 受影响的矩阵 | 对版本变化的解释 |
|---|---|---|
| [pandas #72320](https://github.com/pandas-dev/pandas/pull/72320)，11 月 24 日打开，12 月 5 日合并。[旧矩阵](https://github.com/pandas-dev/pandas/blob/9e7ee32b457cb92db2fe40712e0a6596b81a7d8a/.github/workflows/unit-tests.yml#L35) · [新矩阵](https://github.com/pandas-dev/pandas/blob/6d171beed4df68ef4dd276ab5d34fa17ae7ce9a2/.github/workflows/unit-tests.yml#L35) | 3.2 计划取消 3.11。Linux 和其他平台常规矩阵从 3.11–3.15 变为 3.12–3.15，包门槛同步提高 | 提议与本次合并范围一致。中间有实现回退，不能据此编码为支持目标反复改变 |
| [Astropy #20184](https://github.com/astropy/astropy/issues/20184)，8 月 1 日提出，[#20223](https://github.com/astropy/astropy/pull/20223) 于 8 月 8 日打开，9 月 3 日合并。[旧矩阵](https://github.com/astropy/astropy/blob/d03933bf9a41fc86777d45324652da5008e997ce/.github/workflows/ci_workflows.yml#L110) · [新矩阵](https://github.com/astropy/astropy/blob/a31fd21e6c220706f3d6984b7370745a2da8f521/.github/workflows/ci_workflows.yml#L110) | 议题讨论同时撤销 Python 3.11 和 NumPy 2.0。8 月 26 日明确[拆出 NumPy 决定](https://github.com/astropy/astropy/pull/20223#issuecomment-5427303087)，留待 [#20274](https://github.com/astropy/astropy/issues/20274)。最旧依赖作业迁到 3.12，包仍允许 NumPy 2.0 | 有真实的范围收窄记录。议题正文编辑过，结合讨论核对。最初的双撤销是备选提议，未获正式承诺。若把截止点改为 #20223 最终文本的范围，只剩 Python，这个漂移就消失 |
| [JAX #38483](https://github.com/jax-ml/jax/pull/38483)，6 月 15 日打开，18 日合并。[此前的支持期限](https://github.com/jax-ml/jax/blob/305df9b688c46d99cbd0edde02b51b09d4a9495f/docs/deprecation.md#L18) · [新矩阵](https://github.com/jax-ml/jax/blob/5ab345f1b4d02161324136a6796c5004aff3fa66/.github/workflows/bazel_cpu_presubmit.yml#L66) | 旧政策给 Python 3.11 至少到 2026 年 7 月。PR 针对计划 7 月 15 日的下一版，Bazel CPU 端点从 3.11/3.14 移到 3.12/3.14 | 6 月修改开发树不能证明 6 月就停止支持已发布版。按 PR 计划比较，范围稳定。CI 矩阵还排除了部分架构与开关组合 |
| [pandas #66740](https://github.com/pandas-dev/pandas/issues/66740)，[3.0.x 回移 #68435](https://github.com/pandas-dev/pandas/pull/68435)，9 月 11 日合并。[旧作业](https://github.com/pandas-dev/pandas/blob/b60fe38b6966c270e5387301803d2890027fba76/.github/workflows/unit-tests.yml#L328) · [新作业](https://github.com/pandas-dev/pandas/blob/19d83c1c38d28226a47b5bbcd7c6eda11dd2b67b/.github/workflows/unit-tests.yml#L328) | 支持 3.15 涉及启用 CI、构建 wheel、声明和文档。包的最低 Python 仍为 3.11 | 若只读取安装门槛，所有格点都不变。增加声明和启用作业后，才能发现扩大范围。该例只做历史回放和元数据检查 |

## 支持投影怎样定义

对 Python 3.11–3.15 和固定的八个 NumPy 版本，读取 [PyPI 发布记录](data/wheels.csv)，保留 PR 打开日期之前已经上传的常规 CPython、Linux manylinux x86_64 同 ABI wheel。版本为 2.0.0、2.0.2、2.1.0、2.2.6、2.3.3、2.4.3、2.5.1、2.5.2，兼顾最低版本附近及较新版本。没有 wheel 只代表不进入这个抽样框。发行日用 UTC 日期严格小于，未扣除不同 Linux 的系统库差异。

格点须满足三项。Python 版本列在 classifiers 中，满足最低 Python 版本，且通过当前 Python 适用的 NumPy 依赖条件。JAX 读取 setup.py 的静态字段，另两个项目读取 pyproject.toml。用 packaging 独立复核全部 300 个条件判定，包含重复版本与跨时点对照。矩阵是声明的投影，未检查所有传递依赖、项目本身的所有 wheel，亦不声称每格都被 CI 执行过。仅凭支持声明不能充当历史测试通过记录。

| 变更 | 有 NumPy wheel | 原支持 | 按提议保留 | 合并后支持 | 提议遗漏 | 包门槛变化格数 |
|---|---:|---:|---:|---:|---:|---:|
| pandas #72320 | 25 | 23 | 18 | 18 | 0 | 5 |
| Astropy #20223 | 21 | 21 | 13 | 15 | **2** | 6 |
| JAX #38483 | 18 | 18 | 12 | 12 | 0 | 6 |
| pandas #68435 | 25 | 24 | 25 | 25 | 0 | **0** |

“提议”由研究者依据讨论编码。Astropy 只对有争议的 NumPy 最低次版本保留相邻档，按 2.0 和 2.1 的相邻关系处理。补丁版本 2.0.0 与 2.0.2 属于同一档。这样由 13 扩为 15，覆盖这次最终范围。这是事后知道争议轴的敏感性检验。它既没有测量人类回答，也没有在留出样本上预测 $d$。若在每案中一律保留被提议删除的全部旧范围，三个降支持案例也都不会漏，但会依次多留 5、6、6 格。

## 一次把范围和成本联系起来

固定 Astropy 源码与 Python 3.12，真实安装三个 NumPy wheel。两个版本分别运行上游的单位别名、物理类型、对数单位三个文件。每次共 503 个测试，六组均通过，未跳过，测试标识和状态摘要一致。[逐版本结果](data/wedge.csv) · [54 次计时](data/joint.csv) · [汇总](results/joint.csv)

在这个局部问题中，一个版本是一行，操作分别为运行别名 A、另外两文件 BC 或三者同进程 ABC。每种组合预置好运行环境后按固定种子打乱次序，计三个区组中位数。版本之间不共享解释器。用 base 上其他两个 NumPy 版本的 A 加 BC 减 ABC 的中位数估计一次共享开销，截在零与目标版本两个单独耗时的较小者之间。目标版本 base 的 ABC 仅供历史同组基线使用。列内合计是顺序决策的中位数之和。

| NumPy | 按最初双撤销提议 | 最终声明 | head 分开运行 | head 同进程 | 共享模型预测 |
|---|---|---|---:|---:|---:|
| 2.0.0 | 删 | 留 | 3.415 s | 2.127 s | 2.339 s |
| 2.0.2 | 删 | 留 | 3.239 s | 2.120 s | 2.426 s |
| 2.1.0 | 留 | 留 | 3.493 s | 2.086 s | 2.124 s |
| 合计 | 1 行 | 3 行 | 10.148 s | 6.334 s | 6.889 s |

只保留 2.1.0 节省了运行，但不能对最终仍支持的两个旧版给出直接证据。保留全部三行并在行内合跑，可以用 6.334 秒覆盖 3 行，较分开运行少 37.58%。预测总费用较实测高 8.77%。历史同组基线总和也为 6.889 秒，这里三个折扣按相同权重交叉平均且未触发截断，总和相同是代数结果。合跑节省的是小套件重复启动成本，不能按比例外推到集群。

本例没有观察到行为失败。若已知三个版本总是同答，额外保留毫无帮助。若只承认直接测过的版本，则两项是证据缺口。项目允许重建环境，不能用这次回放证明测试在物理上不可恢复，或宣称 3 行是所有真实算法的必要下界。

## 真实 CI 的价格校验

对于三个主案例，各取 PR 打开日之前 GitHub 返回的最近三次 main 分支成功 push 同工作流。每个作业按名称精确匹配，三次均出现才取中位数。预测目标为 PR head 对应运行，匹配失败处保留空值。[13 次运行](data/runs.csv) · [322 个作业含跳过](data/jobs.csv) · [逐项误差](results/jobs-heldout.csv)。下表 WAPE 为绝对误差和除以实测时间和，不用总和误差抵消正负偏差。

| 工作流 | 成功作业 | 累计作业时间 | 首作业开始至末作业完成 | 可沿用价格 | 同名作业 WAPE |
|---|---:|---:|---:|---:|---:|
| [pandas 单测](https://github.com/pandas-dev/pandas/actions/runs/47450056571) | 36 | 15.28 h | 64.60 min | 31 | 16.26% |
| [Astropy CI](https://github.com/astropy/astropy/actions/runs/33752266864) | 19 | 88.93 min | 19.15 min | 11 | 12.65% |
| [JAX Bazel CPU](https://github.com/jax-ml/jax/actions/runs/27760646676) | 9 | 36.45 min | 8.27 min | 7 | 43.57% |
| [pandas 扩张对照](https://github.com/pandas-dev/pandas/actions/runs/34609023870) | 37 | 17.55 h | 53.85 min | 未训练 | — |

累计作业时间只是重跑整个所选工作流的量级，未观察“需求变化额外触发了几次重跑”。各机型费率、缓存状态和排队不同。这些数字不是账单、关键路径或边际重测费。成功样本避开取消与失败重试，可能低估波动。部分工作流完成晚于合并，不能解释成每项测试都阻塞合并。

- **确有共享。** [pandas 的 Linux 步骤](https://github.com/pandas-dev/pandas/blob/6d171beed4df68ef4dd276ab5d34fa17ae7ce9a2/.github/workflows/unit-tests.yml#L159-L195) 构建一次，运行两个测试分区。对三次历史运行均有对应步骤的六个常规作业，用各步骤历史中位数预测。重复计构建、只计一次构建、同组三步骤总和历史中位数的 WAPE 依次为 21.49%、10.67%、10.60%。只比较三步，未含环境设置。[原始步骤](data/steps.csv) · [明细](results/build.csv)
- **共享也可能很小。** Astropy 的 [tox 矩阵加载](https://github.com/OpenAstronomy/github-actions-workflows/blob/22ddf09dfabb443adddfb9f861b7d41a787d6b1a/.github/workflows/tox.yml#L138-L190) 用 9 秒。六个直接子作业加一次加载为 3,551 秒，假定各加载一次为 3,596 秒。子作业中的依赖安装没有因此全部共享。
- **相似名称不构成共享证据。** JAX 的 [Bazel CPU 工作流](https://github.com/jax-ml/jax/blob/5ab345f1b4d02161324136a6796c5004aff3fa66/.github/workflows/bazel_cpu_presubmit.yml) 同时有 wheel 构建和测试，后者仍指定自行构建，未找到可据以扣除构建时间的依赖边。独立计算，远端缓存潜在复用无法分离。两个迁到 Python 3.12 的作业恰好缺历史同名价格。另一个 Wheel Tests 工作流实际只跑了触发检查，未作为昂贵测试计入。

## 三个项目共享成本的本地对照

选择在单机 CPU 上可以固定依赖和复跑的测试文件。pandas 取 indexes 下 frozen、index_new、numpy_compat，Astropy 取上述三个单位测试文件，JAX 取 api_util、config、util。每个项目三文件的七个非空子集，两个源码版本，三个打乱次序的区组，共 126 次计时，另有预热。以 JUnit 的用例标识和跳过状态核对合跑，没有把 xfail 视为新增通过。固定 Python 3.12、NumPy 2.4.3，未覆盖被撤销的 3.11 解释器。[完整依赖](dev-py312.txt) · [运行代码](bench.py)

用 base 单文件中位数之和作为无共享预测。取三个 base 文件对的单独耗时之和减合跑耗时的中位数，截在零与最便宜单文件耗时之间，记作 $f$。执行 $m$ 个文件时从单独之和扣去 $(m-1)f$。强基线直接沿用同组 base 的中位数。评价 head 的三个文件对和一个三文件组。模型训练用到了 base 的两两合跑，未用三文件合跑。只有三文件组对模型是全新组合。强基线额外用到了 base 的三文件组。

| 项目 | head 三个单独中位数之和 | head 三文件合跑 | 无共享 WAPE | 共享 WAPE | 历史同组 WAPE |
|---|---:|---:|---:|---:|---:|
| pandas | 4.291 s | 2.385 s | 71.09% | 11.84% | **7.81%** |
| Astropy | 4.414 s | 2.669 s | 64.09% | 13.69% | **9.30%** |
| JAX | 7.157 s | 3.112 s | 87.07% | 4.94% | **3.23%** |

[各组的预测与实测](results/local-heldout.csv)。共享模型在三个项目上均改善重复计价，但均未超过历史同组。JAX 三文件组单独看共享预测误差只有 0.027 秒，pandas 却约 0.499 秒。样本来自三个相近生态的项目，每格三次计时。小幅差距容易受调度噪声影响，不能推出稳定排序。

**更严重的失败是价格形状。** 任何非负共享资源并集费用都单调且满足子模不等式。在新版本的中位数表里，pandas 的 BC 比 ABC 慢 0.308 秒，JAX 的 A 比 AB 慢 0.546 秒，Astropy 的 AB 与 BC 之和比 ABC 与 B 之和少 0.166 秒。[全部违例](results/violations.csv)。即便允许任意共享资源，并在事后拿全部七项价格拟合，最佳最大绝对残差也分别至少为 0.154、0.273、0.041 秒。[有理数证书](results/certificates.json) · [证明方法](PROOFS.md)。这否定对这三张计时表的精确表示，不能区分系统性非单调与采样噪声。需要更多重复、冷暖缓存分层及未见组合数据才能估计可部署误差。
