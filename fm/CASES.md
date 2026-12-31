# 案例核查记录

[分析结论](README.md) · [代码与模型对应](PROOFS.md) · [源码版本和 SHA-256](sources.csv)

2026-12-31。定向选择可读到修改、后续政策和构建或验证信息的开源事件。用 GitHub 的 issue 和 PR 检索，线索包括最低 API 版本、legacy server、Volta 和 manywheel timeout。按事件列举同一项目内的正反证据。样本为目的性选取，同一项目内的事件相关。所有澄清时机比较均为事后反事实。没有声称维护者实际接受了问答，也没有拿迟到的反馈模拟上线前可用的预测。

## 证据强度先拆开看

| 事件 | 能确认的时间顺序 | 重测成本的直接证据 | 缺口 |
|---|---|---|---|
| Moby 1.44 回调至 1.40 | 先合并限制，多个下游受阻，随后回调 | 恢复 PR 涉及多个集成套件，同项目有约 20 分钟的 Windows BuildKit 验证记录 | 无本次各 API 探针的独立成本或预算，旧版本全套测试缺失 |
| VS Code 1.86 | 正式版触发用户反馈，事后确认兼容期延长 12 个月 | 恢复工作单要求新旧环境和四种接入方式，发布清单另列 5 类 Linux Server 及通常 24 小时的候选观察期 | 观察期有豁免，不能解释成单次重跑 24 小时 |
| PyTorch 2.8 Volta | 当前构建已经删去目标，经讨论重新纳入部分包 | 上游实际试编超过发布大小上限，需另订测试计划 | 体积上限不等于测试时长，缺该轮重跑计时 |
| PyTorch 2.13 CUDA 12.9 | 旧目标漏配，经失败修复，下一次构建超时后决定保留目标并延长超时 | **同一发布链**的任务 280 分钟被取消，作者估计首次约 3 小时，其余各约 18 分钟 | 支持 12.9 原本已定。迟到的是超时后如何取舍，未证事前有多套同等有效需求 |

没有一条同时证明**最终政策只能迟到、提前回答可靠、单点重跑昂贵、且不能事后补测**。这些证据不足以归因实际节省了多少机器时或人工时间。没有取得早期 PR 的可用 Actions 计时明细，所引分钟数来自对应上游记录。

## M　Moby / Docker Engine

1. [#51186](https://github.com/moby/moby/pull/51186) 于 2025-10-16 合并。默认最低 API 由 1.24 升至 1.44，允许以配置调整。作者明确提及旧版本兼容代码大多未经测试，且低版本为尽力支持。
2. 下列六条来自不同项目或产品的实际问题报告均早于恢复提案。按版本去重，每个版本取一个可核对的例子。它们是旧客户端需求线索，不能据此认定每个问题均由同一个代码提交单独导致。选取时已知道结果，未估计版本流行度。
3. 2026-02-19 创建、02-27 合并的 [#52067](https://github.com/moby/moby/pull/52067) 将最低版本回调至 1.40，并补充响应内容和旧版兼容逻辑。回调后六点中 1.24 和 1.32 仍被拒绝。没有证据证明这六份报告直接促成了回调。

| 下游用户或系统 | 首次报告 UTC | 版本 | 改成 1.40 后的门槛重放 |
|---|---|---|---|
| [GNS3/gns3-server #2574](https://github.com/GNS3/gns3-server/issues/2574) | 2025-11-15 | 1.24 | 仍拒绝 |
| [testcontainers/testcontainers-java #11210](https://github.com/testcontainers/testcontainers-java/issues/11210) | 2025-11-11 | 1.32 | 仍拒绝 |
| [mirromutth/mysql-action #34](https://github.com/mirromutth/mysql-action/issues/34) | 2026-02-13 | 1.40 | 放行 |
| [tilt-dev/tilt #6648](https://github.com/tilt-dev/tilt/issues/6648) | 2025-12-01 | 1.41 | 放行 |
| [docker/compose #13389](https://github.com/docker/compose/issues/13389) | 2025-11-21 | 1.42 | 放行 |
| [docker/for-win #14997](https://github.com/docker/for-win/issues/14997) | 2025-12-10 | 1.43 | 放行 |

**真实任务。** Testcontainers 的 PostgreSQL 测试、Tilt demo、MySQL Action 和 Docker Desktop 已有 Kubernetes 环境启动展示了不同上下文。恢复 PR 包含集成测试更新或跳过。旁证 [#50823](https://github.com/moby/moby/pull/50823) 提到 Windows BuildKit 测试正常一次约 20 分钟，与本次中间件测试不同。不能乘六作为节省估计。另有下游通过改客户配置恢复工作，见 [Testcontainers 反馈](https://github.com/testcontainers/testcontainers-java/issues/11210#issuecomment-3516038265)。

**执行。** 对 [修改前](https://github.com/moby/moby/tree/79c6247281ea7424c04933726a759002dae027a7)、[提高后](https://github.com/moby/moby/tree/c5abafb459c02aac6b65d7c63b464d030642d2ca)、[回调后](https://github.com/moby/moby/tree/52dc67c0df94e8a27ae0f1f943e6dfa5021f3fdc) 的原版 Go 版本中间件和比较实现，分别传入上游初始化默认值以及 21 种合法构造参数。每种跑 1.23 至 1.54 共 32 个显式请求版本，合计 2,112 行。每个默认值在显式配置里还会出现一次。以进入后续 Go 处理器为通过。配置常量和上下文键用最小桩接入，未启动 Docker 服务，未运行容器。

**结论的反例。** [回调的镜像列表代码](https://github.com/moby/moby/blob/52dc67c0df94e8a27ae0f1f943e6dfa5021f3fdc/daemon/server/router/image/image_routes.go#L534-L544) 给旧版附加 `VirtualSize` 字段。脚本比对前后代码确认这项变化。单纯下调门槛并不保证字段契约。该检查只做源码核对，不能算一次端到端用例。六份报告的角色限于定点验证，版本下限问答的可用性仍是假设。

## V　VS Code 旧 Linux 兼容期

- [#203375](https://github.com/microsoft/vscode/issues/203375) 在 2024-01-24 就提出旧系统顾虑，故不能说发布后才发现需求。2024-02-02 [#204177](https://github.com/microsoft/vscode/issues/204177) 反馈 1.86 在大学超级计算环境影响用户。团队在 [02-05 的决定](https://github.com/microsoft/vscode/issues/203375#issuecomment-1927893504) 中确认额外允许连接 12 个月。
- [#204344](https://github.com/microsoft/vscode/issues/204344) 列出 WSL、SSH、Codespaces 和 Containers 的新旧系统核验，以及横幅与对话框要求。[1.86 恢复发布清单](https://github.com/microsoft/vscode/issues/202950) 记录平台验证和通常 24 小时观察期。该时长约束候选发布，无法证明跑一个环境要 24 小时。[#206790](https://github.com/microsoft/vscode/issues/206790) 另记载新旧两套服务器门槛。核验的历史点与后来的双产物方案须分开。
- 重放 [1.85.2](https://github.com/microsoft/vscode/blob/8b3775030ed1a69b13e4f4c628c612102e30a681/resources/server/bin/code-server-linux.sh)、[1.86.0](https://github.com/microsoft/vscode/blob/f5442d1f9fcdc7ce89a34c6e52a11ba44e47b423/resources/server/bin/helpers/check-requirements-linux.sh#L66-L121)、[1.86.1](https://github.com/microsoft/vscode/blob/31c37ee8f63491495ac49e43b8544550fbae4533/resources/server/bin/helpers/check-requirements-linux.sh#L117-L121) 的启动包装器及适用的检查脚本。在 x86_64 上用固定的模拟系统文件和库发现结果测试正常 GNU 路径，节点入口是只输出标记的桩。g 为 glibc 2.g 的次版本，x 为 libstdc++.so.6.0.x 的文件名末项。g 取 17、23、27、28、31、35，x 取 19、22、24、25、26、30。36 个交叉点是可控输入，未实际安装这些发行版。
- 1.85.2 全部到达入口。1.86.0 的 27 个点以 99 退出，另 9 个到达入口。1.86.1 的 36 个点都到达入口，27 个仍出现依赖诊断。若以诊断文本代替入口判据，恢复效果会被抹掉。上游 [#204186](https://github.com/microsoft/vscode/issues/204186) 和 [#204635](https://github.com/microsoft/vscode/pull/204635) 进一步表明按文件名判断与实际符号检测需要区分。不能把这 108 行当成 108 次真实连接或二进制兼容性结论。

## P　PyTorch 两条发布链

### P1　Volta 支持范围

[2025-07-03 的讨论](https://github.com/pytorch/pytorch/issues/157517) 明列保留旧架构或更偏向新架构的两个方案。[评论](https://github.com/pytorch/pytorch/issues/157517#issuecomment-3032693636) 说明旧架构在现有 CUDA 12.8 构建中已删除且没有测试，重新加入需要测试方案。[次日试编记录](https://github.com/pytorch/pytorch/issues/157517#issuecomment-3036289834) 称全量方案超过当时 PyPI 文件大小限制。2025-07-11 合并的 [#157968](https://github.com/pytorch/pytorch/pull/157968) 为 12.8 和 12.9 部分 Linux 产物加回 Volta。后来 [#172351](https://github.com/pytorch/pytorch/issues/172351) 又讨论 2.11 删除 Volta 的依赖原因。

只运行 x86_64 下的 Bash 架构分派片段。比较 [PR 基线](https://github.com/pytorch/pytorch/blob/d1d97caf15c3ae67c3aa8e6ddd21dbee0ebef839/.ci/manywheel/build_cuda.sh#L56-L75)、[合并后](https://github.com/pytorch/pytorch/blob/fd227e52082ae1217b6dbbf4bc64b9d9da49525e/.ci/manywheel/build_cuda.sh#L56-L76)、[2.8.0](https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/.ci/manywheel/build_cuda.sh#L56-L76) 和 [2.11.0](https://github.com/pytorch/pytorch/blob/70d99e998b4955e0049d13a98d77ae1b14db1f45/.ci/manywheel/build_cuda.sh#L107-L126)，每个版本取 12.6、12.8、12.9 及两种包，共 24 行。只观察显式目标编号，忽略 +PTX 后缀和空项。12.9 libtorch 的单独覆盖使它没有随 wheel 加回 7.0，且仍缺 8.6。12.8 wheel 从 2.8 到 2.11 只在旧列表中失去 7.0。两种情况都不能据此推断实机能否运行。

P-wheels 取 2.8 CUDA 12.6 的七个目标为旧集合，考察维持它或改成两种 12.8 构建的投影。取保护下限为 5.0、7.0、7.5，来自讨论与折中结果。投影忽略 10.0、12.0 等新增目标，因此不检验是否达成新目标。P-mixed 再引入 12.9 libtorch 的反事实替代，P-extra 则允许每个旧目标作下限。用户是否真的愿意换 CUDA 或包类型未经核实。只有 P-version 比较相同 CUDA、平台、包形态的两个版本。

### P2　CUDA 12.9 发布构建超时

- [#188443](https://github.com/pytorch/pytorch/pull/188443) 于 2026-06-29 合并。2.13 分支重构时漏掉 12.9 项，恢复已有目标。此处兼容要求已知。
- [#188551](https://github.com/pytorch/pytorch/pull/188551) 于次日合并。作者报告[实际任务](https://github.com/pytorch/pytorch/actions/runs/28392838558/job/84124039474)在 280 分钟限制附近被终止，决定保留 Blackwell，延长上限。约三小时首次构建和每个复用构建约 18 分钟均来自作者描述。400 分钟为新上限，无法据此估计实际重测时长或节省时间。
- 对三个提交运行 [torch_cuda_arch_list](https://github.com/pytorch/pytorch/blob/0bdbc268e08fba9debac8f35a8a12e9c008ec0fd/.ci/manywheel/build_env_setup.py#L72-L112) 的原函数体和两张原表。每个取四种 CUDA 及两架构共 24 行。12.9 先在两架构均报 UNKNOWN，随后分别得到 6 和 4 个目标。加长时限的提交没有改变这八种组合的目标输出，[工作流](https://github.com/pytorch/pytorch/blob/7986b068032abf5e22ea51fe7fea63ef5bcaf3b1/.github/workflows/generated-linux-binary-manywheel-nightly.yml#L228-L238) 的对应时限从 280 改为 400。没有重编 CUDA。
- 这是观测模型失配的案例。整张架构表一次可读，编译又跨架构和多个 Python wheel 共享。按一个架构一次独立、等价的昂贵测试收费会误估成本。P2 不计入下限模型的成功样本。

## 可证伪的下一步

找一个在产物生成前只能选少量设备、能独立取得早期和最终签字支持矩阵、按设备记录调度与重复开销的发布团队。事前登记最迟可换设备的时刻，保留失败的迁移、没有发生政策变化的发布和允许廉价补测的对照。对同一版本比较源码直接判定、一次取全表、固定选例、仅晚询问、早询问及允许一次最终补测，使用真实成本和明确判定覆盖率。若早期无回答、观察天然成批，或重测只需读取配置，应终止“单点早问降低实际成本”的主张。
