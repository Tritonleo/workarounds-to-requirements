# 复现语义边界实验

[实验与分析](README.md) · [选择前方案](design.md) · [输入来源](results/NOTICE.md) · [逐链记录](cases.md)

## 离线验证

从完整仓库根目录开始，Python 3.11 及以上，仅用标准库，不要禁用断言。

```bash
cd semantic
python3 -B check.py
```

[校验程序](check.py)检查本轮和上轮的 SHA-256 清单、运行 10 个单元测试，从历史快照的逐例位图重建改善、退步、后续恢复及链的合并。然后用归档的参考渲染重建生成池、边界、截断和选择，逐文件检查所有统计表，包括开发集、补查和事后诊断。它不会联网或运行历史实现。也可从仓库根目录用 `python3 tools/verify.py` 一并复查以前各轮。

## 从上游源码重建新链

在 Linux x86-64 的无凭据隔离环境中运行。需要 Git、Bash、Make、GCC、CMake、Python 和 pip、uv、Node、npm。实验使用 Python 3.12.14、CMake 3.31.6、Node 24.22.3 和 npm 11.19.1。用 uv 将 Python 3.8.20 放进临时目录。两组 npm 依赖锁定版本，禁用安装脚本。Python 依赖见 [requirements.txt](requirements.txt)；重建脚本只在宿主侧下载 wheel，再在断网的强制沙箱内安装，后续导入仍经过同一沙箱。运行旧软件存在环境差异，HTML 一律只做字符串处理。

```bash
cd semantic
work=$(mktemp -d)
bash rebuild.sh "$work"
```

[脚本](rebuild.sh)克隆八个项目和 cmark，固定参考提交 a8da5a2f252b96eca60ae8bada1a9ba059a38401。生成结果在 `$work/out`，末尾与 results 逐文件比较。默认读取上一轮开发集的增量存档。若要用历史版本重新执行开发集新增的输入，先按[上一轮说明](../combinations/reproduce.md)构建这些快照，再传入构建根目录作为第二个参数。

```bash
work=$(mktemp -d)
bash rebuild.sh "$work" "$previous_build"
```

本次从空目录重建新项目，开发增量回放复用了已编译的上轮版本。主实验重建期间增加了补查文件，首次目录比较只缺新增文件。随后在同一重建目录运行补查，全部数据文件与存档逐字节一致。主实验、补查及比较已合并进上述脚本。

## 分步检查

- [sources.py](sources.py) 固定上下界 SHA、路径和排除规则。Mistune、commonmark.py 使用 Python 3.8，markdown-it-py 使用 3.12，Python-Markdown 和 Marko 在 2023 年切换，四个版本必须在同一解释器下比较。每个快照只提取所需源码，在单独子进程渲染。每批限时 12 秒。JS 使用 Node 文件读取权限，Remarkable 与 markdown-it 使用 commonmark 预设，公共库使用其核心接口。
- [screening.py](screening.py) 复用[作者例](../combinations/results/fixtures.json)中的 spec 与 archive-spec，按数组顺序重编号。每个项目 JSON 的 values 以运行时和版本号索引，valid 和 passed 十六进制数第 i 位分别表示该例有可读输出及输出正确。只有两个 valid 位均为 1 才比较。同一版本的部分缺失按输入剔除，不把异常计作退步。history 中 up、down 是改善与退步下标，compared 为可比输入数。
- 初轮 Python 适配缺少历史依赖，另有调试信息混入输出。补齐依赖并分流后重跑受影响项目。最终 1,597 个主筛快照中，24 个 commonmark.js 批次超时，5 个快照导入失败，另 11 个没有有效输出。损失按变更计也恰为 40。不同机器可能改变超时数量，先比较 [history.csv](results/history.csv)。
- [capture.py](capture.py) 对每条新链生成完整池，加入独立见证，在 O、B、F0、F 运行。test 目录的 event 是版本与样例索引，ref 为参考查询，data 为四版输出，selected 与 live 是完整新方法的四个入选输入与单独重跑的两版结果。dev 只存上轮未覆盖的渲染、查询及本轮单独重跑，用上轮 runs 文件补齐完整池。八条新链的评分池没有缺失值。
- [measure.py](measure.py) 的主比较见 [primary.csv](results/primary.csv)，group 为 test、dev、extra、release，对应八条新链、十条开发主链、三条开发扩展链、八条开发版本链。三位方法编号依次是生成、截断、选择，电子表格读取时保留前导零。steps 用 chain 和 id 对应 [inputs.csv](results/inputs.csv)，text 是 JSON 编码。match 依时间排列，问号为缺失，same 还核对四版状态及症状。K10 代表 G1 K0 后保留。[edges.csv](results/edges.csv) 保存位置、替换前后片段、距离、类别翻转和优先级依据，seed 为 0 表示目标，为 1、2 表示两条预选例。
- [stages.csv](results/stages.csv) 的 generated、kept、hit 是链级布尔量，valid 与 kept_valid 是有效例个数。uncapped 为取消截断后的选择。matched 按旧池大小重抽，预留最小干预及手写例。trials 记录 3,584 条四步轨迹，stability 比较每批命中链总数。summary 分口径汇总，fresh 排除与开发链指定目标或见证相同的文本，interval 合并同项目重叠时间区间，target_F 要求恢复时目标仍正确。
- [diagnostics.py](diagnostics.py) 记录保护例旧版正确性、是否编辑同一位置及完整旧语料文本复用。old-pass-only 先检查全部保留输入，额外成本栏不为零。rescue 只在截断丢掉全部有效例时，将其逐条放回保留池末位。这两种操作均在计分后诊断。
- [restore.py](restore.py) 在主实验后为 3 个 markdown-it 快照补充 unicode-7.0.0，为 10 个 Mistune 快照使用当时公开的 html 接口。patch 文件只覆盖原缺失值，主表不改写。新增代表链在四个版本统一调用 html，独立存于 [supplement](results/supplement/)。用 `python3 -B restore.py results` 可离线重算。
