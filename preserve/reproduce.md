# 复现保护要求推断与反例选择

[主报告](README.md) · [冻结方案](plan.md) · [上游链接](cases.md) · [归属和许可](results/NOTICE.md)

## 离线复算

从仓库根目录开始。标准库即可，实测 CPython 3.12.14，保留断言。全库检查用 `python3 tools/verify.py`。

```bash
cd preserve
python3 -B evaluate.py --check
python3 -B test_preserve.py
```

第一条 Python 命令核验[哈希清单](evidence.sha256)，从缓存重选 65 × 14 × 32 条轨迹，逐字节核对各张 CSV 与案例索引，另将新选择器主种子的 260 个逐次请求和批量执行核对。去掉 `--check` 可重建衍生表。单元测试覆盖保护条件、未用过的数字与词形、固定上限、访问范围、预算前缀、发布版复查和开发例。

## 实际重跑上游版本

以下命令从仓库根目录开始，使用 Git、Bash、Node.js 24.22.3、npm、esbuild 0.25.12 和 CPython 3.12.14。需访问 GitHub 与 npm。命令在新目录保留复跑结果供比对。会执行第三方历史代码，建议在隔离的临时环境中运行。历史库不运行自己的安装脚本或测试程序。

```bash
set -eu
W=$(mktemp -d)
OUT="$W/check"
for r in blakeembrey/pluralize jpvanhal/inflection validatorjs/validator.js uiri/toml python-poetry/tomlkit
do
  git clone -q --no-checkout "https://github.com/$r.git" "$W/$(basename "$r")"
done
npm install --prefix "$W" --no-audit --no-fund --ignore-scripts --save-exact esbuild@0.25.12
cd preserve
python3 -B generate.py "$W" "$OUT"
python3 -B known.py "$OUT"
for f in tasks known_inputs
do
  cmp "$OUT/$f.json" "results/$f.json"
done
python3 -B replay.py "$W" "$OUT" --known
python3 -B replay.py "$W" "$OUT"
python3 -B replay.py "$W" "$OUT" --live
python3 -B probe.py "$W" "$OUT"
for f in known_pairs pairs live untrimmed history
do
  cmp "$OUT/$f.json" "results/$f.json"
done
python3 -B evaluate.py --check
python3 -B test_preserve.py
```

- [生成](generate.py)从[固定版本](cards.py)抽取词形对和字段测试表。按首个 SHA-256 字节划分可用词典和留出材料。字段按合同检查可用的字面量，另取部分网格作为背景。I 的两条原表例可从全表选入。额外验收移除可见请求。请求去重限同一操作、选项和任务，跨提交同一输入可重复。U 是确定性散列顺序，仅一份对照样本。
- [历史执行](replay.py)使用仓库内已冻结的任务和输入。先用 `cmp` 检查重新生成的文件相同。用 `git archive` 获取每项第一父提交和实际提交中的库文件。JS 运行器给每个请求复制选项，Python 子进程从导出的模块加载。时区 UTC。`--live` 对合并池的 N 按每次选择各自启动两个进程。其余策略每次只能从回调取得所选输入的配对符号。比较预算按调用次数，不按 CPU 耗时。
- [事后诊断](probe.py)重跑未截断候选并检查与主实验重合的输入、期望和两版观察值。针对主实验出现保护回退的三项，沿固定快照的第一父链找改动前和包含改动的相邻正式版本，补查后续提交、父提交及固定快照。只复查列明的输入。版本对包含其他改动，不能单独用于归因。
- 在另一临时目录重新生成并实际执行，七份 JSON 逐字节一致。离线复算与重新执行历史版本是两种不同的检查。

## 看一条反例和它的选例轨迹

在 `preserve` 目录中运行。结果中 `False` 是字段校验正常拒绝，`{'exception':'TypeError'}` 单独表示抛出异常。

```bash
python3 -B - <<'PY'
from generate import load
from replay import sign
from selectors_new import Comparison
tasks, raw = load('tasks'), load('pairs')
for c,k in [('cd92fb3','-.'),('b0d49bd','01.15.2020.')]:
    t = tasks[c]
    def observe(i):
        expected = t['rows'][i]['want']
        return sign(expected,*raw[c].get(i,[expected,expected]))
    print(c,repr(k),t['rows'][k]['want'],raw[c][k],observe(k))
    for arm in ('H','I','C','D','A','N'):
        print(arm,Comparison(t,'all').select(arm,observe))
PY
```

## 数据字典

| 文件 | 如何读 |
| --- | --- |
| [tasks.json](results/tasks.json) | 按提交短号索引。`sha` 和 `parent` 为完整提交。`targets` 首条为 `anchor`。`B/G/U` 是各保护候选序列，`hand/fixed` 对应 H/I。`rows` 只存可见值和特征。`audit` 只存额外验收的输入与期望。`available` 是 G 和 U 截断前的空间大小 |
| [pairs.json](results/pairs.json) | 仅为至少一版不符合要求的请求保存 `[旧输出,新输出]`。在任务已列明的请求中，缺项表示两版都等于期望。任务以外的输入没有观测。`live.json` 按实际顺序完整保存 N 的种子 0 逐步输入和两版输出 |
| [cases.csv](results/cases.csv) 与 [witnesses.csv](results/witnesses.csv) | 首例状态、目标改善数、各池回归输入数，以及十条回归的原输入、期望与观察值。`written` 仅表示可在抽取的上游表中匹配。`origin` 描述生成途径，可与公开原例重合 |
| [generation.csv](results/generation.csv) | `opportunities` 为各组中发现过保护回退的提交数，`reachable` 为本池能触发的提交数。`missed_by_B` 是 B 完全未命中的提交数中本池命中的部分。`new_loss_inputs` 按输入计数。`old_pass` 为满足保护前提的输入数。`opposite` 仅对字段期望翻转有意义。`external_loss` 指该提交额外验收至少一次回退 |
| [trials.csv](results/trials.csv) 和 [primary.csv](results/primary.csv) | 所有种子与种子 0 的轨迹。`chosen` 保存顺序，`gain/loss/both` 为首次观察到 T 改善、P 回退和二者齐备的步号，0 表示没看到。`decision` 为上轮规则的附带输出，本轮没有测最终采纳准确率 |
| [selection.csv](results/selection.csv) 和 [stability.csv](results/stability.csv) | 按例池、策略、种子和 1 至 4 步前缀汇总。`target/loss/joint` 按改动计。`reachable` 为当前池内有回归的改动数，0 表示无机会。种子只影响平局，不能视作独立修复 |
| [ranking.csv](results/ranking.csv) | 事后将种子 0 的 N 保护顺序排到底，`rank_P` 从 1 开始。头两条须与实际选择相同 |
| [known.csv](results/known.csv) | 四项已知漏检，`exact` 给出同任务留出集中完全相同的文本编号。来自 [known_inputs.json](results/known_inputs.json) 和 [known_pairs.json](results/known_pairs.json) |
| [history.csv](results/history.csv) 和 [untrimmed.csv](results/untrimmed.csv) | 从 [history.json](results/history.json) 和 [untrimmed.json](results/untrimmed.json) 展开。前者逐版本逐请求，后者记录未截断计数与回归值。未截断测试与主实验有重合，不可直接相加 |

执行记号为 `=` 两版均符合、`+` 旧错新对、`-` 旧对新错、`x` 同错、`~` 两版错法不同。主实验有 47,026 次 `=`、744 次 `+`、10 次 `-`、1,002 次 `x` 和 5 次 `~`。`2866bb1` 的旧版不支持新的时间模式，152 次抛出 TypeError，另查默认接口可工作。`ff56dcf` 旧版另有 12 次、`0836777` 两版各有 3 次 TypeError。均未把异常当成正确拒绝。
