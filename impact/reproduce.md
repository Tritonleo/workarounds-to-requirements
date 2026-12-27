# 重放九项有恢复证据的改动

[实验结果](README.md) · [证据入口](cases.md) · [事前方案](plan.md) · [实施细节](measurement.md) · [用例来源及许可](results/NOTICE.md)

## 离线核验

从仓库根目录运行。仅需 CPython 标准库，测试环境为 3.12.14，保留默认断言。全库离线检查用 `python3 tools/verify.py`。

```bash
cd impact
python3 -B evaluate.py --check
python3 -B test_impact.py
```

检查[证据摘要](evidence.sha256)，从原始布尔输出复算 7,488 条轨迹和 32 组重抽，逐字节比较所有 CSV 及案例页。`evaluate.py` 不加 `--check` 会重建衍生表。单元测试检查四时点证据、目标和保护的区别、期望方向、预算前缀、手写输入保留、局部与全局排序及三阶段归因。离线过程不会下载或运行上游库。

## 从源码复跑

需 Bash、Git、Python 3.12、Node.js 24 和 npm。实测 Node.js 24.22.3、npm 11.19.1、esbuild 0.25.12。会联网下载并执行第三方历史源码，建议用干净的临时环境。固定[依赖版本](package-lock.json)以隔离库本身的变化，未模拟每次提交当时的操作系统和完整依赖树。

```bash
set -eu
cd impact
W=$(mktemp -d)
OUT="$W/check"
mkdir "$OUT"
cp package.json package-lock.json "$W/"
npm ci --prefix "$W" --cache "$W/cache" --ignore-scripts --no-audit --no-fund
for r in micromatch/picomatch isaacs/minimatch npm/node-semver
do
  git clone --quiet --no-checkout "https://github.com/$r.git" "$W/$(basename "$r")"
done
python3 -B screen.py "$W" "$OUT"
python3 -B confirm.py "$W" "$OUT"
python3 -B generate.py "$W" "$OUT"
for f in screen external tasks
do
  cmp "$OUT/$f.json" "results/$f.json"
done
python3 -B replay.py "$W" "$OUT"
python3 -B releases.py "$W" "$OUT"
for f in live observations releases
do
  cmp "$OUT/$f.json" "results/$f.json"
done
python3 -B evaluate.py --check
python3 -B test_impact.py
```

[筛查](screen.py)从指定提交区间取第一父链上触及指定库文件的改动。picomatch 从 `2dcf16f` 后至 `2677de2`，minimatch 从 `20b4b56` 后至 `7ed71cd`，node-semver 从 `ce969d1` 后至 `9c8692a`。末端的路径模式测试表和版本范围纳入与排除表只用于筛查。分别处理 5,141、5,514、215 行，包含重复断言和两库之间的交叉检查。只比较可正常返回布尔值的前后变化，按每条退步断言寻找下一个恢复点。筛查记录中 `matches` 的编号是构造后断言表的零起始索引。核验指定证据时用[逐项记录](external.py)指向具体测试行。[确认程序](confirm.py)检查引用、版本顺序和四次输出，未对中间所有提交逐一验证连续性。

[生成](generate.py)按[任务卡](goals.py)从早期快照抽取手写例，和[条件与模板](domain.py)的有限构造合并。没有把后续验收表作为候选来源。部分输入在筛查阶段也曾运行，领域假设可能受已知问题影响。`replay.py` 和 `releases.py` 读取已冻结的仓库内输入，故先比较新生成文件。用 `git archive` 抽取库文件，esbuild 打包，Node 子进程执行。每个请求复制选项，Linux 路径约定，UTC。LG 主种子在主池上额外逐次启动进程，只运行所选请求的新旧两版。全量结果按任务分别执行四个快照，供独立评分。

[发布标签复核](releases.py)在第一父链上按纯三段数值标签取修改前最近和纳入修改的首个正式版本。minimatch 向后多看紧接 `7ed71cd` 的版本提交 `5b83372`。标签对可能重叠，结果按原任务复核。新临时目录使用干净克隆和 `npm ci` 重跑，六份 JSON 与主档逐字节一致。

## 一眼查看两次命中

在 `impact` 目录运行。

```bash
python3 -B - <<'PY'
from versions import load
from evaluate import classify
from selectors_four import Trial,visible
tasks,hist,raw=map(load,['tasks','external','observations'])
for c in ('2282df0','56083ef'):
    t=tasks[c]
    signs,hits,exact,_=classify(t,hist[c],raw[c])
    plan=Trial(visible(t))
    print(c,'external',hist[c]['witness'])
    for arm in ('I','C','N','LG'):
        trace=plan.run(arm,signs.__getitem__)
        print(arm,trace)
        for k in trace.keys() & hits:
            print(k,raw[c][k],'exact',k in exact)
PY
```

## 数据字典

| 文件 | 内容 |
| --- | --- |
| [screen.json](results/screen.json) 与 [external.json](results/external.json) | 筛查改动、四个完整提交号、日期和测试源码行。`t` 和 `w` 是实际返回值，顺序为 O、B、F0、F。`group=same` 是五项直接证据 |
| [tasks.json](results/tasks.json) | `rows` 含输入、期望和特征。`source` 可同时包含历史和合成来源。`ranked` 是原始优先级顺序，`guards` 是保留手写例和操作代表后的 24 条。`hand/fixed` 是 H/I |
| [observations.json](results/observations.json) 与 [live.json](results/live.json) | 每个输入的四个实际布尔结果，以及 LG 额外逐步执行的输入与 O/B 返回值 |
| [cases.csv](results/cases.csv) 与 [witnesses.csv](results/witnesses.csv) | 逐项来源和各方法首次命中步号。0 表示未命中。见证表包含所有 O 对 B 错的 P，`confirmed` 表示同方向且 F0 错 F 对，`exact` 还要求与指定见证的模式、输入都相同 |
| [stages.csv](results/stages.csv) 与 [primary.csv](results/primary.csv) | 首次丢失阶段、主池种子 0 的选择顺序。`+` 旧错新对，`-` 旧对新错，`=` 都对，`x` 同错。`two`、`confirmed`、`exact` 各自为首次命中的步号 |
| [trials.csv](results/trials.csv)、[summary.csv](results/summary.csv)、[stability.csv](results/stability.csv) | 全轨迹、预算 1 至 4 次的逐种子汇总与敏感性。`cap/full/release` 是主池、不截断及通过外部复核的标签任务。`joint` 按任务计，首例均观察到改善。`literal` 是精确命中数 |
| [resample.csv](results/resample.csv) | 事后重抽候选，选择器平局固定为 0。每行是一项改动和一次重抽。保留两套手写保护例的并集，按相同种子从其余候选中无放回补齐 24 条。各列为 0 或 1 |
| [releases.json](results/releases.json) 与 [release_check.csv](results/release_check.csv) | 按四个正式版本重放每个输入的输出与外部证据复查。`eligible` 要求 t 在前两版改善且 w 满足完整轨迹 |
