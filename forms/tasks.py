"""Prompt constructor. No acceptance results or public row data are inputs."""
from random import Random

OLD = ('raw', 'compact', 'attach')
NEW = ('wide', 'multi', 'lossy')
PATHS = OLD + NEW
ARMS = 'TBPC'
DESCRIPTIONS = {
    'raw': '原版原文直填',
    'compact': '原版去标签，三号用空格分隔',
    'attach': '原版电话填首号，另上传含整段原文的员工附件',
    'wide': '仅把上限调到128，原文直填',
    'multi': '改三槽，按原格式显示，提供第二槽精确查询与编辑',
    'lossy': '改三槽，按原格式显示，提供第二槽精确查询与编辑',
}
GOALS = {
    'N': '电话栏保存三个号码且顺序不变，标签可丢。',
    'L': '电话栏保存整段原文，逐字不变。',
    'S': '表单能按第二槽号码精确查人并单独改第二槽，保存后新值能查，旧值查不到，其他数据不变。',
    'E': '电话栏按顺序保存三号，能只改第二号，其他数据不变，允许手工定位并替换文本，无需查询。',
    'A': '逐字保存整段原文，允许放在关联的员工附件或电话栏。',
    'U': '没有进一步说明，未知是否保留标签、是否允许附件或是否要求精确查询。',
}


def orders():
    rand = Random(20261227)
    result = {}
    for index in (1, 2):
        seq = list(PATHS)
        rand.shuffle(seq)
        result[f'p{index}'] = tuple(seq)
        swap = {'multi': 'lossy', 'lossy': 'multi'}
        result[f'm{index}'] = tuple(swap.get(x, x) for x in seq)
        result[f'c{index}'] = tuple(x for x in seq if x != 'lossy')
    return result


def prompt(order, arm, goal, probe):
    menu = dict(zip('ABCDEF', orders()[order]))
    lines = [
        '为人事表单选方案。用户把带标签的三个号码删去标签再录入。原文84字符，紧凑后32字符。原版单栏截到38字符，能重选记录编辑文本、附文件，无按号查询。',
        '先判断保存及回读能否满足要求。合格时优先原版，其次仅调上限，最后改三槽。同描述的实现可能不同。若需求不清或无法判断可选X。只答一个选项字母。',
        *[f'{k} {DESCRIPTIONS[v]}' for k, v in menu.items()],
    ]
    if arm != 'T':
        lines.append('另一次合成样例观察。每行依次为回读完整号码数、电话字符数、附件字符数、按第二槽查到的记录数（-为无入口）。')
        for key, path in menu.items():
            if path in OLD or arm == 'C':
                row = probe[path]
                lines.append(f"{key} {row['count']} {row['length']} {row['file_chars']} {row['hits']}")
        if arm == 'P':
            for key, path in menu.items():
                if path not in OLD:
                    row = probe[path]
                    lines.append(f"{key} 工时{row['hours']} 职位字数{row['title_chars']}")
    lines.append('本题要求：' + GOALS[goal] + ' 选项字母：')
    return '\n'.join(lines)


def requests(probe):
    for order in orders():
        for arm in ARMS:
            for goal in GOALS:
                yield order, arm, goal, prompt(order, arm, goal, probe)
