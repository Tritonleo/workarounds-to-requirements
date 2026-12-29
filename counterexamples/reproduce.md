# 复核、重跑与数据字典

[分析](README.md) · [执行前设计](plan.md) · [代码版本](https://github.com/Tritonleo/workarounds-to-requirements/commit/6b1ccea)

## 从归档输出复算

在仓库根目录运行下列命令。仅需 Python 3.11 以上版本和标准库，不下载外部数据或执行第三方表单。

```bash
python3 tools/verify.py
```

其中 [analyze.py](analyze.py) 重建所有诊断套件和提示散列，复核重复输入的一致性并重算结果。[test_checks.py](test_checks.py) 覆盖最优边际增益、单点编辑不变量、CSV 结构、旁损和判分。[figure.py](figure.py) 从预算表重建图。如果有原始 ZIP，可将绝对路径传给 `python3 tools/verify.py --forms "$ZIP"`，同时复核剔除相同输入值的结果。完整 GUI 重跑需另用以下步骤。

## 1. 原始程序与隔离环境

来源为 MohammadAmin Zaheri，*Workarounds in Software Forms*，2024，[Zenodo 14292103](https://doi.org/10.5281/zenodo.14292103)，[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。检查了 instructions/5_REG.pdf 第 2、3、6 条和 instructions/1_TA.pdf 至 3_TA.pdf 第 2、3、9 条。原说明的必填项及允许修改的操作与本轮约束见[约定](plan.md)。原附件、人员资料、参与者填表记录、原始成绩行、模型权重和推理服务日志均未放入 Git。合成输入可能与公开数值相同。

执行档案中的第三方程序前先核对整个 ZIP 的 SHA-256。使用隔离的普通用户测试环境。临时目录仅隔离运行文件，不能替代系统沙箱。本轮使用 Debian 13、Python 3.12.14、Tk 9.0.4、Xvfb 21.1.16。系统需有 Tk、venv、xauth、xvfb-run。下列命令使用 shell 变量，后续各步在同一终端执行。

```bash
set -eu
WORK=$(mktemp -d)
ZIP="$WORK/forms.zip"
OUT="$WORK/replay"
curl -fL 'https://zenodo.org/api/records/14292103/files/workarounds-in-software-forms.zip/content' -o "$ZIP"
python3 -m venv "$WORK/venv"
PY="$WORK/venv/bin/python"
python3 -E -S tools/dependency_sandbox.py install --python "$PY" --requirement forms/requirements.txt
mkdir "$OUT"
for task in probe sensitivity; do
  python3 -E -S tools/dependency_sandbox.py run --readable "$WORK/venv" --readable "$ZIP" \
    --writable "$OUT" --xvfb -- \
    "$PY" "counterexamples/$task.py" "$ZIP" "$OUT"
done
for domain in REG TA; do
  python3 -E -S tools/dependency_sandbox.py run --readable "$WORK/venv" --readable "$ZIP" \
    --writable "$OUT" --xvfb -- \
    "$PY" counterexamples/reference.py "$ZIP" "$OUT" "$domain"
done
python3 -E -S tools/dependency_sandbox.py run --readable "$WORK/venv" --readable "$ZIP" \
  --writable "$OUT" --xvfb -- \
  "$PY" counterexamples/validate.py "$ZIP" "$OUT"
python3 counterexamples/analyze.py "$OUT" --archive "$ZIP" --gui-only
python3 counterexamples/hindsight.py "$OUT"
for file in REG.json TA.json probes.json ties.json reference.csv disjoint.csv curves.csv order.csv witnesses.csv hindsight.json; do
  cmp "$OUT/$file" "counterexamples/results/$file"
done
```

依赖仅以 wheel 下载，随后在断网沙箱中安装；所有会加载虚拟环境 site-packages 的 GUI 进程也由同一沙箱启动。缺少受信任的 Bubblewrap 时不会退回宿主进程。

[variants.py](variants.py) 从校验后的存档读取 code/reg.py、ta1.py、ta2.py、ta3.py 和 common/CTkSpinbox.py。统一跳过 Linux Tk 不支持的 SVG 窗口图标，改由重放器驱动事件循环，并从固定存档加载控件类。每条路径启动独立 Tk 实例，每个测试重置记录。通过控件写入、按钮 invoke 和列表选取调用真实回调。未模拟逐键输入、人的操作时间、最终提交或重启后的导入。界面重选直接读内存，另以 CSV 读取原程序写盘的输出，要求两者都正确。

- REG 只改变主题和过敏标志。其他值固定为测试 ID、保留域邮箱、Fish、4 分、固定提醒日、2 次往届参会。主题按菜单顺序映射为 0 MDE、1 AI4SE、2 SE4AI、3 Empirical SE、4 Software Testing。只用菜单的方案选择首项。键入路径使用可编辑控件内部的文本框，分隔符为竖线或逗号。修订路径在 CSV 中正确引用含逗号字段。
- TA 只重放 Q1、Q2、Q3、Total Grade，标志为需关注。固定学号，反馈和附件留空。加分通过总分减分项之和校验，未另存独立字段。修订路径将第三版控件上限调至 105，用文本保留空值。原版滑块无法表示空值，缺席时保持默认值。原数字框整串插入非法值会留下空框，保存为 None。再次选择触发原版 int(None) 时，只在核实错误类型及文件中存在 None 后记作应用回读失败，并停止该条轨迹。其他未预期异常直接抛出。
- [play.py](play.py) 的第二步只改一个标志，或把主题换成列表中最小的未选编号，或把 Q2 和总分各加 1（已达 26 或 105 时各减 1）。原说明没有要求这种特定改法。更新时其余值必须保持。成绩缺席行只切换标志。
- [reference.py](reference.py) 按文件名字典序和文件内行序给 390 条输入编号，按固定目标比较原始控件值与 CSV 单元格。公开输入仅用作参照，选择器不读公开 CSV。完全相同的起始目标值和操作在同路径上执行一次，再映射回相应行。没有假设重复行是独立需求。

## 2. 盲判与成本

使用上轮 [llama.cpp b13721 与 Q4_K_M 权重](../forms/reproduce.md)。SERVER 指向本地 llama-server，WEIGHTS 为包含[指定文件](../pilot/models.json)的目录。两模型先校验权重，分别运行，结果写入新目录。

```bash
for model in qwen ministral; do
  python3 counterexamples/infer.py "$SERVER" "$WEIGHTS" "$model" "$OUT" --probe "$OUT/probes.json"
done
python3 counterexamples/analyze.py "$OUT" --archive "$ZIP"
```

模型用 CPU 四线程、单槽、上下文 2048、温度 0、种子 20261227、输出上限 8 词元。通过回环地址发送单轮消息，复用相同前缀。原运行并行收集诊断与全量参照，先用 probe.py --brief 中的 F、R0、G 证据推理，再核对与完整 probes.json 生成的提示列表逐条一致。无须用 --brief 重跑。完全相同的提示共用一个模型回答，计分按路径展开。硬件、前缀缓存和推理库差异可能影响输出。日志用 `期望 > 实测` 表示，斜线分隔值，竖线后是标志，空位为下划线。文件与界面不同时分别展示，结构错误标为 ERR。两种判定方法共享相同的规范化表示，诊断端有手写的目标和解析器。

查看所有提示时可使用以下命令。去掉 [:1] 可打印全部。

```bash
(cd counterexamples && python3 -c 'import messages,json; print(list(messages.requests(json.load(open("results/probes.json"))))[:1])')
```

## 3. 结果导航

| 文件 | 内容 |
| --- | --- |
| [REG.json](results/REG.json)、[TA.json](results/TA.json) | 公开输入的分组、去重数和各路径异常。键为行号与动作，值为阶段、文件或界面、出错字段，未列出的适用轨迹通过 |
| [reference.csv](results/reference.csv) | 每条路径在全部输入及各子集上的失败行数、失败操作数、仅在更新时失败的操作数和回读异常数 |
| [disjoint.csv](results/disjoint.csv) | 对所有方法统一剔除 F、G、R0 中出现过的起始值后，剩余行、失败行和路径标签变化 |
| [probes.json](results/probes.json)、[ties.json](results/ties.json) | 生成的合成轨迹、用例索引和实测结果。后者为事后平局顺序扰动 |
| [witnesses.csv](results/witnesses.csv) | 首个反例，所在阶段和观测，是否在四次首次保存中已能检出 |
| [curves.csv](results/curves.csv)、[order.csv](results/order.csv) | 每个预算下的检出、误拒和漏检项，以及事后枚举套件内部所有前缀集合的结果 |
| [qwen.jsonl](results/qwen.jsonl)、[ministral.jsonl](results/ministral.jsonl)、[cost.csv](results/cost.csv) | 提示散列、未经修改的短答、停止原因、词元和耗时。运行时间含前缀复用和其他任务并行开销 |
| [decisions.csv](results/decisions.csv) | 每条路径和映射下的判定。ref_bad 是全量路径不合格，witnessed 是有可见反例，reject 是实际否决。空判定代表无效。answer 去除首尾空白，内部换行等按 JSON 转义，原始回答见对应 JSONL |
| [metrics.csv](results/metrics.csv)、[relaxed.csv](results/relaxed.csv) | 严格与宽松计分。both 汇总两次标签互换，flips 统计同一记录交换标签后判定改变的路径数。missed 与 false_reject 包括相应类别上的无效输出。reading_error 比较可见证据，unsupported_reject 统计没有可见反例仍拒绝的次数 |
| [hindsight.json](results/hindsight.json) | 看过所有测试结果后的最小覆盖。按已检出路径集合做动态规划，枚举能达到每种覆盖的最少轨迹数。仅用于分析预算瓶颈 |
