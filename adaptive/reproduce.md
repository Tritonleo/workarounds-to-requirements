# 复核与复现

[主结果](README.md) · [样本来源和许可证](results/NOTICE.md) · [上游修复](review.md)

## 1. 离线复算

在仓库根目录执行。只使用 Python 标准库，建议 CPython 3.12.14。无需 GitHub 账号、模型或历史软件环境。

```bash
python3 tools/verify.py
```

此命令检查输入摘要、规范化差异、任务分配、单元测试、逐次选例、稳定版复查、统计和图，并验证归档的主种子 A 在线路径。它不会现场运行历史软件。要额外复核前两轮公开表单的输入统计，可加 `--forms /path/to/forms.zip`。

快速查看单个上游修复的每一步。脚本按任务导出旧版与新版规范化后的等价结果。若输出与规范等价，用规范示例代替，可能与渲染的原始空白不同。

```bash
cd adaptive
python3 - <<'PY'
from analyze import decisions
from cases import examples_by_id
from study import experiments
examples = examples_by_id()
t = next(t for t in experiments() if t['case']=='d28e4c65' and t['cohort']=='commit')
for arm in ('H','F','C','A'):
    print(arm, decisions(t,arm,0))
for k in t['targets']:
    print(k, examples[k]['markdown'], t['before'][k], examples[k]['html'])
PY
```

## 2. 从历史代码重建外部观察

另在一个空白、无凭证、可丢弃的环境执行以下命令。会运行两项目历史代码，输入仅使用固定排版样例。Git 获取与依赖安装完成后，实际回放可以断网。Python 3.12.14、typing_extensions 4.16.0、Node.js 24.22.3、npm 11.19.1、esbuild 0.25.12、Git、curl。运行用本地源码，不运行项目构建脚本。

以下命令从仓库根目录开始，在同一 Bash 会话完成。如果另用已有工作区，WORK 应位于仓库之外。重放输出另存，不覆盖归档。

```bash
set -eu
WORK=$(mktemp -d)
OUT="$WORK/replayed"
python3 -m venv "$WORK/env"
PY="$WORK/env/bin/python"
python3 -E -S tools/dependency_sandbox.py install --python "$PY" --no-deps typing_extensions==4.16.0
git clone --no-checkout https://github.com/markedjs/marked.git "$WORK/marked"
git clone --no-checkout https://github.com/lepture/mistune.git "$WORK/mistune"
curl -fsSL https://spec.commonmark.org/0.30/spec.json -o "$WORK/spec.json"
npm install --prefix "$WORK" --cache "$WORK/cache" --no-audit --no-fund --ignore-scripts --save-exact esbuild@0.25.12
cd adaptive
"$PY" -E -S - "$WORK/spec.json" <<'PY'
from corpus import examples
from cases import examples_by_id
import sys
assert examples(sys.argv[1]) == examples_by_id()
PY
"$PY" -E -S replay.py "$WORK" "$OUT"
cmp "$OUT/screen.csv" results/screen.csv
cmp "$OUT/deltas.json" results/deltas.json
"$PY" -E -S releases.py "$WORK" "$OUT/releases.json"
cmp "$OUT/releases.json" results/releases.json
"$PY" -E -S online.py "$WORK" "$OUT/online.json"
cmp "$OUT/online.json" results/online.json
"$PY" -E -S analyze.py --check
"$PY" -E -S diagnostics.py --check
"$PY" -E -S test_study.py
```

安装器只在沙箱外下载 wheel，安装在断网沙箱中完成。控制脚本以 `-S` 启动，依赖只会由已有的历史源码沙箱加载，因此 wheel 中的启动钩子不能先在宿主进程运行。

- [screen.py](screen.py) 固定两个项目的提交上界，按第一父链、提交者日期、源码路径和标题正则筛选。标题筛选会漏掉描述不明确的修复。264 条记录中 105 条未匹配、22 条按排除词略过、137 条实际运行。历史源码和标签身份在 [screen.csv](results/screen.csv) 与 [releases.json](results/releases.json) 可查。若远端标签发生变化，使用归档的标签 SHA 核对。
- [replay.py](replay.py) 临时提取程序源码。Marked 直接打包 src/marked 的 JS 或 TS 入口，关闭 GFM、标题 ID 和邮箱混淆。Mistune 每份样例新建无插件渲染器、escape 为 False。旧版调试打印与结果分流。逐文档抛异常时用 JSON null 表示，框架、构建和批量失败单独处理。最终没有无法运行的提交对。未在浏览器展示或执行 HTML。
- [markup.py](markup.py) 以标准库 HTMLParser 比较标签、排序的属性和文本，解码字符引用，忽略空元素闭合写法和一般文本中的可折叠空白。代码空格、不换行空格及标记结构保留。属于限定范围的规范比较，未实现完整浏览器语义。
- 共执行 242 个唯一历史快照 × 543 个输入。每个快照存结果差异的 SHA-256，对有目标改进的提交保留可审计的规范化差异映射。映射保留偏差的原始 HTML 或 null，通过项省略。摘要按整数样例号排序序列化。18 个不同稳定标签另行核查。稳定版观察只用于复查，不修改主样本。对已计分案例，现场复跑 A 的 32 个任务、每项四次，逐条接收旧版反馈后才选下一条。四条均选完再批量执行新版。完整版本筛选、稳定标签和在线核对均复跑一致。
- 测试预算是每个策略每项旧版四次。新版仅供事后核验。若将核验也计入，共四对、八次渲染。没有把离线大规模筛选成本当作在线成本。并未控制配置工时、输入长度和墙钟时间。

## 3. 重跑表单开发集

延续上一节的 WORK、PY、OUT 和 adaptive 目录。Linux 需 Tk、xvfb-run、xauth。原环境与 [上一轮说明](../counterexamples/reproduce.md) 相同。

```bash
curl -fL 'https://zenodo.org/api/records/14292103/files/workarounds-in-software-forms.zip/content' -o "$WORK/forms.zip"
python3 -E -S ../tools/dependency_sandbox.py install --python "$PY" --requirement ../forms/requirements.txt
python3 -E -S ../tools/dependency_sandbox.py run --readable "$WORK/env" \
  --readable "$WORK/forms.zip" --writable "$OUT" --xvfb -- \
  "$PY" forms_collect.py "$WORK/forms.zip" "$OUT/forms.json"
cmp "$OUT/forms.json" results/forms.json
```

[forms_collect.py](forms_collect.py) 运行原表单与上一轮相同的九条路径。每个 0 或 1 对应 [space](../counterexamples/generate.py) 枚举顺序下该路径一次测试的通过或失败。一次包含首次录入及可执行的后续修改与重选。程序无法重选时停止该条。诊断和原始判定不同即报错。没有收录用户数据。

## 4. 审计文件

| 记录 | 解释 |
| --- | --- |
| [摘要](evidence.sha256) · [规范子集](results/examples.json) · [原始差异](results/deltas.json) | 输入、运行脚本和原始证据。筛选表 old 与 new 可定位对应的输出差异。transitions 与 regressions 分列修正与退步，不等于提交修改的所有行为 |
| [主种子](results/primary.csv) · [完整轨迹](results/trials.csv) | case 为短提交号。cohort 区分提交与稳定版。target 是计入检出的编号，ids 是顺序，responses 中 1 为旧版与规范有偏差，incidental 是有偏差却不属于目标的编号。first 为首次检出位置或 0。b1 到 b4 为累计命中 |
| [主表](results/summary.csv) · [分种子](results/curves.csv) | A_wins 和 A_losses 从 A 视角成对计数。any_error 为看见任一偏差的任务数，incidental_only 为只有非目标偏差的任务数。A_better、A_equal、A_worse 逐种子比较总分 |
| [反馈差异](results/feedback.csv) · [在线原始记录](results/online.json) | diverge 为首次分歧位置，gain 是真实反馈相对全通过反馈的目标命中变化。在线记录另含原始新旧输出 |
| [固定起点轨迹](results/anchored.csv) · [起点汇总](results/anchor_summary.csv) | 事后将打乱后的首条与 F 的首条交换，保持总预算四条。相同种子不代表相同输入，使用同一节的任务共享平局顺序 |
| [回退](results/regressions.csv) · [表单](results/forms.csv) | 回退表 found 与 both 统计查出回退、同时查出回退和目标的种子数。表单 ids 从 0 开始，responses 为当次九条路径失败数，G 是前轮固定生成器 |

程序在未加 Python 优化标志下运行，验证使用断言。脚本重建数据和 SVG，PDF 是独立排版的结果摘要。
