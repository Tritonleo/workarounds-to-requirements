# 复核与重跑

[分析报告](README.md) · [执行前约定](design.md) · [上轮模型](../pilot/models.json)

## 1. 离线复核

以下命令在仓库根目录执行，使用 Python 3.11 以上版本。默认复核只用标准库，不执行外部程序、不下载模型。

```bash
python3 forms/score.py --check
python3 forms/audit.py --check
python3 forms/figure.py --check
python3 forms/test_score.py
```

[score.py](score.py) 校验文件摘要，检查每条输入与每个候选配对、每个请求提示的 SHA-256，重新计算五张表。[audit.py](audit.py) 复算事后矛盾检查，[figure.py](figure.py) 从逐题记录重建对照图。[test_score.py](test_score.py) 检查镜像信息隔离、缺失与重复记录、拒答分母和共同决策集。逐题提示可这样重建，例如镜像顺序 m1 的配对执行组、精确查询题。

```bash
(cd forms && python3 -c 'import tasks,json; print(tasks.prompt("m1","C","S",json.load(open("results/probe.json"))))')
```

## 2. 从公共程序重放

**数据与许可**　MohammadAmin Zaheri, *Workarounds in Software Forms*, 2024，[Zenodo 14292103](https://doi.org/10.5281/zenodo.14292103)，[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。仓库保留脚本和派生检查结果。原程序、原始数据、日志与模型权重均不随仓库发布。下列命令会执行经过存档散列校验的第三方 Python 程序，建议在隔离测试环境中以普通用户运行。临时目录仅隔离数据文件，不能替代系统沙箱。

环境为 Debian 13 x86-64、Python 3.12.14、Tk 9.0.4、Xvfb 21.1.16，需安装 Tk、Xvfb、xauth 和 venv。若已下载存档，可跳过 curl 并设置 ZIP 为对应文件的绝对路径。

```bash
set -eu
WORK=$(mktemp -d)
ZIP="$WORK/forms.zip"
curl -fL 'https://zenodo.org/api/records/14292103/files/workarounds-in-software-forms.zip/content' -o "$ZIP"
python3 -m venv "$WORK/venv"
PY="$WORK/venv/bin/python"
python3 -E -S tools/dependency_sandbox.py install --python "$PY" --requirement forms/requirements.txt
mkdir "$WORK/out"
for mode in smoke probe replay; do
  python3 -E -S tools/dependency_sandbox.py run --readable "$WORK/venv" --readable "$ZIP" \
    --writable "$WORK/out" --xvfb -- \
    "$PY" forms/replay.py "$ZIP" "$WORK/out" "$mode"
done
python3 -E -S tools/dependency_sandbox.py run --readable "$WORK/venv" --readable "$ZIP" \
  --writable "$WORK/out" --xvfb -- \
  "$PY" forms/stress.py "$ZIP" "$WORK/out"
for name in probe replay stress; do
  cmp "forms/results/$name.json" "$WORK/out/$name.json"
done
```

依赖工具只在沙箱外下载二进制 wheel，不安装或导入；安装断网完成，首次启动虚拟环境也在同一强制沙箱内。缺少受信任的 Bubblewrap 时命令直接停止。

[replay.py](replay.py) 只使用固定版本的 code/hr.py、主题资源和 data/HR 输入。源文件路径按字典序排列，各文件内保持行序，合并后从 1 开始编号。公开仓库不含电话号码或参与者级填写内容。

- 各路径启动独立 Tk 窗体并使用临时目录。所有版本都跳过 Linux Tk 不支持的 SVG 窗口图标，由脚本驱动事件循环。通过 CTkEntry 的写入、按钮 invoke、列表选取进入原有回调。没有模拟人的逐键操作、选择耗时或屏幕阅读。原版 38 字符追踪回调、保存、查看、文件复制和写盘逻辑保留。附件走本地复制，替代文件选择框与成功提示，删除源文件后读取关联文件。未验证 HR 收件或跨机器共享。
- 固定 ID、日期、职位、设施、工时与颜色。每次另置一条旧记录，把目标第二号放进其首号，检查能否区分槽位并防止改错对象。每个样本独立重置记录集。旧记录完好只说明本轮小夹具无旁损，不能证明历史库迁移安全。
- 原版的 View 直接读内存。先核对同会话列表原文和回填，再用测试程序解析真实输出文件、恢复记录列表并重新选择。只解析本例无逗号、无换行的字段。随后编辑、再次写盘并复查。原版没有启动时导入，实验未声称跨重启可用。单号码做写入回读回归，不测编辑。缺少专用查询入口时 S 不通过，人工定位并替换仍可通过 E。
- wide 只把 max_chars 从 38 调到 128。[slots.py](slots.py) 在原表单增加两个控件和第二槽精确查询，继续使用原文件格式。三号码按固定标签序列化，View 列表逐字核对，编辑时分三个框。lossy 复用同一实现，故意只保存第一槽。事后 [stress.py](stress.py) 对另一份正常三槽实现仅在更新时把第三号误写为第二号。两者均为人工注入。
- [probe.json](results/probe.json) 只含合成三号码的首次保存、回读和查询摘要。观察中的字符数取自输出文件，完整号码数来自回填控件，附件长度来自复制文件，命中数来自查询显示。模型看不到编辑后的结果。公开输入的独立检查保存在 [replay.json](results/replay.json)，包含输入序号、路径、号码数量和布尔判定。changed_on_save 比较写入完毕时的控件与保存后回读的控件，因此不会捕捉录入时已经发生的截断。

## 3. 重新调用模型

使用与[上轮](../pilot/README.md)相同的 llama.cpp b13721（9835ebd03）和两份 Q4_K_M 文件。将 SERVER 和 WEIGHTS 设为本地 llama-server 可执行文件和权重目录的绝对路径。运行前按[清单](../pilot/models.json)验证权重。继续使用上一步的 WORK 目录。

```bash
for model in qwen ministral; do
  python3 forms/infer.py "$SERVER" "$WEIGHTS" "$model" "$WORK/out" --probe "$WORK/out/probe.json"
done
python3 forms/score.py "$WORK/out"
```

[infer.py](infer.py) 使用回环地址、单槽、4 CPU 线程、2048 上下文、温度 0、种子 20261227、最多生成 8 词元。每次仅发送一条用户消息，复用完全相同的前缀缓存，不传前题回答。任务由 [tasks.py](tasks.py) 生成。每份 JSONL 包含原始回答、结束原因、用量、墙钟耗时和提示摘要。使用不同硬件、浮点实现或缓存调度时结果可能变化。重跑请用新目录，以免覆盖本轮证据。

## 4. 表格字段

| 文件 | 读法 |
| --- | --- |
| [matrix.csv](results/matrix.csv) | 五种验收分别通过的三号码行数，单号逐字回读、初次保存非电话字段和旁路记录检查、保存前后控件变化计数 |
| [decisions.csv](results/decisions.csv) | 每题的展示顺序、组别、原选项、实际方案、是否明确决策、改动层级、所需最低层级、是否合格及是否最小。0、1、2 分别为原有、参数修改、三槽。U 不计成败 |
| [metrics.csv](results/metrics.csv) | injected 含故障候选，clean 去掉故障候选。slot 只计三槽为新增，change 把调整上限也算改动。fp/neg 与 tp/pos 分别给出误报与有效召回。feasible、minimal 用全部明确需求题作分母。可另用 decided 作分母看有决策时的通过率 |
| [paired.csv](results/paired.csv) | 每行将 C 与 baseline 配对。gain 是原先错而 C 对，loss 相反。all 含拒答，common 只含两边均给出明确方案的题 |
| [cost.csv](results/cost.csv) | 各模型和条件的调用数、输入词元总数及其中复用数、生成词元、累计请求耗时和截断数。含 U，未含权重加载和 GUI。缓存和调用顺序影响用时，不做速度排名 |
| [audit.csv](results/audit.csv) | 事后检查。blocked_old 和 blocked_modified 分别统计原版、改动路径中和合成观察直接冲突的选择。retained 是只撤回、不重选后保留的建议数。另列误撤、保留错误和改动过度 |
