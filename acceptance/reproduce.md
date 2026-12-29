# 复核采纳决定

[结论](README.md) · [43 张任务卡](cases.md) · [事前设计](plan.md) · [数据来源及许可](results/NOTICE.md)

## 离线复算

在仓库根目录执行 `python3 tools/verify.py` 可检查全库。以下只检查本次实验，需 CPython 3.11 或更高版本的标准库。实测 3.12.14。保留默认断言，不需要联网、Rust 或安装被测解析器。

```bash
cd acceptance
python3 -B evaluate.py --check
python3 -B diagnostics.py --check
python3 -B test_adoption.py
```

首个命令先检查 [证据清单](evidence.sha256)，再用缓存的双版本输出重新选择 43 × 6 × 32 条提交轨迹和 35 × 6 × 32 条发布版本轨迹，逐字节比较生成的表和案例索引。动态方案的主种子另核对实际逐步执行的 172 对输出。第二个命令核查否决证据的可见性、换行敏感性与按版本对分组的结果。第三个命令检查全部五种方向组合下的判定、测试预算、前缀、留出隔离与实例。前两个脚本若省略 `--check` 会重写衍生表。

### 查看一条误接受及一条正确否决

在 `acceptance` 目录下执行。输入和值使用 `repr` 保留反斜线和空白。输出中 `['invalid']` 表示按接口拒绝，意外异常另记。

```bash
python3 -B - <<'PY'
from common import read, sign
from diagnostics import rows
docs,raw,tasks = (read(x+'.json') for x in ('inputs','pairs','tasks'))
for c, ids in [('4d09672',['s102','s106']), ('f4f0b84',['f4f0b84.b.root','f4f0b84.j']),
               ('5a9d3a4',['s355'])]:
    for row in rows('primary'):
        if row['case']==c and row['arm'] in ('I','A','D'):
            print(c,row['arm'],row['chosen'],row['signs'],row['decision'])
    for key in ids:
        scope = 'visible' if key in tasks[c]['visible'] else 'hidden'
        role = tasks[c][scope][key][0]
        doc = docs[key]
        a,b = raw[c][key]
        print(scope,role,repr(doc['text']),sign(doc['want'],a,b))
        print('expected',repr(doc['want']),'old',repr(a),'new',repr(b))
PY
```

## 从真实上游源码重新运行

下列 Bash 命令从仓库根目录开始。实测 Linux、Git、CPython 3.12.14。仅生成任务时使用 `rtoml==0.12.0` 官方二进制包交叉核对。历史实现从 Git 对象导出，未运行其安装脚本。执行旧源码宜使用不含私密信息的临时环境。工作目录放在新目录内，仓库中的输入证据不会被覆盖。

```bash
set -eu
WORK=$(mktemp -d)
OUT="$WORK/check"
git clone -q --no-checkout https://github.com/toml-lang/toml-test.git "$WORK/toml-test"
git clone -q --no-checkout https://github.com/uiri/toml.git "$WORK/toml"
git clone -q --no-checkout https://github.com/hukkin/tomli.git "$WORK/tomli"
git clone -q --no-checkout https://github.com/python-poetry/tomlkit.git "$WORK/tomlkit"
git -C "$WORK/toml-test" archive 369cc3ae275fd76b6e21780ebf87609e5b2a951a tests COPYING | tar -xf - -C "$WORK"
python3 -m venv "$WORK/ref"
python3 -E -S tools/dependency_sandbox.py install --python "$WORK/ref/bin/python" --no-deps rtoml==0.12.0
mkdir "$OUT"

cd acceptance
python3 -E -S ../tools/dependency_sandbox.py run --readable "$WORK" --writable "$OUT" -- \
  "$WORK/ref/bin/python" -B prepare.py "$WORK" "$OUT"
for f in tasks inputs oracle_check; do cmp "$OUT/$f.json" "results/$f.json"; done

python3 -B run.py "$WORK" "$OUT/pairs.json"
cmp "$OUT/pairs.json" results/pairs.json
python3 -B run.py "$WORK" "$OUT/live.json" --live
cmp "$OUT/live.json" results/live.json
python3 -B releases.py "$WORK" "$OUT"
for f in tags release_pairs; do cmp "$OUT/$f.json" "results/$f.json"; done
python3 -B evaluate.py --check
python3 -B diagnostics.py --check
python3 -B test_adoption.py
```

`rtoml` 仅以 wheel 下载，在断网沙箱内安装；导入原生模块的 `prepare.py` 也整体在该沙箱运行。宿主仓库只读，环境变量采用允许列表，缺少受信任的 Bubblewrap 时直接停止。

执行脚本会读取已存档的任务与输入，因此先比较上一步的三个文件再运行。全套过程用另一个输出目录重跑过，两次生成的七份 JSON 均逐字节一致。标签复查依赖上游 Git 标签，实际使用的完整 SHA 也已存档。抽样需要阅读上游材料，自动化复现从固定任务卡开始。

### 实现边界

- [prepare.py](prepare.py) 从两个规范清单中剔除字节编码目录。1.0.0 的 544 条记录按路径排序，1.1.0 独有记录接在末尾。用 `s` 加从 0 开始的序号标识。个别路径的文本相同，构造每项任务时按完整文本去重。先加入显式目标，再加入预选保护例，余下按文件路径散列分组。相同任务内留出文本不会进入可选池。不同任务可以共享规范例。
- [common.py](common.py) 比较映射和带类型的值，区分整数、布尔、浮点和字符串。时间保留小数秒和时区，非数统一为 `nan`。对应 `tomlkit` 的文档通过 `.value` 取数据。程序抛出的非约定异常不能作为正确拒绝。`s85` 涉及超范围时区，toml 在本次提交组的两版均返回无法转成标准时间戳的对象，记录为 `conversion-error`，未产生方向性变化。
- [run.py](run.py) 按每个任务的两个 Git SHA 导出 Python 包，用隔离模式启动新进程，核实实际导入位置。批量执行每个输入一次，在线模式则选定一个输入才分别启动新旧进程。每次测试算两次解析。缓存仅用于等价重放，不将全池执行计入单种策略预算。
- [policy.py](policy.py) 从 [上一轮原代码](../paired-search/search.py) 导入 C 与 D。H、I 为不同的固定四例。新旧自动方法都从目标首例开始，属性包括角色、规范合法性、标点、嵌套标记、换行与长度等。语法特征只做近似。搜索函数只有可见输入的属性，在选定具体输入后才调用反馈。
- [releases.py](releases.py) 在记录的项目历史上界内，只取第一父链上的正式三段数字标签。先找父方向最近标签，再找改动或其后最早标签。在该范围未找到后一标签的 8 项不进入发布版比较。不能从缺失记录推断项目没有发布过该修改。

## 数据字典

| 入口 | 用法 |
| --- | --- |
| [cards.py](cards.py)、[tasks.json](results/tasks.json) | 七位提交前缀索引项目、父提交与改动 SHA、时间、要求、`anchor`、`manual`、`fixed` 和 `novel`。`visible` 与 `hidden` 分别把编号映射到角色和来源族。S 为规范原例，U 为项目测试或描述，A 为助手构造。`pure` 指 H 的输入均来自人写材料 |
| [inputs.json](results/inputs.json)、[oracle_check.json](results/oracle_check.json) | 全局编号对应文本、预期和来源。后者只列 Rust 与主预期不同的目标。`edit` 是可见编辑，`context` 是验收用的新上下文 |
| [pairs.json](results/pairs.json)、[live.json](results/live.json) | 前者按任务与编号存非共同通过的 `[旧输出,新输出]`。只在该任务的实际输入池内，缺失键表示两版都通过。后者完整保存 A 主种子每一步的 `[编号,旧输出,新输出]` |
| [cases.csv](results/cases.csv)、[witnesses.csv](results/witnesses.csv) | 每项主验收 `gold`、留出目标改善数与失败数、保护回归数、各策略决定。`novel` 只保留两道另选目标题，`union` 同时考核两池，`strict` 把 M 当 P。见证表列所有目标题及其他范围的变化 |
| [primary.csv](results/primary.csv)、[trials.csv](results/trials.csv) | 主种子和所有种子的四例选择顺序、角色、方向、判定和主指标。`+` 由错变对，`-` 由对变错，`=` 都对，`x` 同错，`~` 两版错法不同 |
| [summary.csv](results/summary.csv)、[comparisons.csv](results/comparisons.csv) | `all` 按预算和种子，其他组按四次预算。`correct` 明确判对数，`coverage` 明确决定占比，`selective` 明确决定中的正确率，`binary_correct` 将暂缓当不采纳，`withheld_good` 包含暂缓和误拒的合格修改。配对表按相同任务计算 A 的胜负 |
| [exposure.csv](results/exposure.csv)、[sensitivity.csv](results/sensitivity.csv) | 全部可见例能否推翻建议、各范围的退步数量、主种子是否实际测到保护退步、换行等价检查。`reachable_veto` 限定留出应拒绝且可见池也存在否决例的任务 |
| [tags.json](results/tags.json)、[release_pairs.json](results/release_pairs.json)、[release_cases.csv](results/release_cases.csv)、[release_groups.csv](results/release_groups.csv) | 正式版本与 SHA、重跑输出、任务结果、合并相同版本对后的计数。其余 `release_` 表与提交表同名同义。按版本对等权时先逐行用判对数除以 `n`，再对 14 行取平均 |
