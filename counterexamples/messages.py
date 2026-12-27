"""Normalized log view used by both verdict mechanisms. No hidden labels are needed."""
from hashlib import sha256

ARMS = ('F', 'R0', 'G')
MODELS = ('qwen', 'ministral')


def violates(traces):
    return any(event['wanted'] != event['observed'] for trace in traces for event in trace)


def make_prompt(domain, traces, yes):
    no = 'B' if yes == 'A' else 'A'
    topic = '会议主题编号（顺序重要）' if domain == 'REG' else '成绩（Q1/Q2/Q3/总分）'
    lines = [
        f'核对{topic}与末尾标志。每行是一次录入和修改。每阶段均写成期望>实测，两个阶段用分号分开。'
        '实测相同表示文件和界面一致，若分列则两者都须等于期望。_是空值，ERR是异常。'
        '只看下面日志。全部数值和顺序逐项相同才通过，任一差异或异常就不通过。'
    ]
    for trace in traces:
        lines.append(' ; '.join(e['wanted']+' > '+e['observed'] for e in trace))
    lines.append(f'通过选{yes}，不通过选{no}。只输出一个字母。')
    return '\n'.join(lines)


def requests(probes):
    seen = set()
    for domain, group in probes.items():
        for arm in ARMS:
            for tests in group['paths'].values():
                traces = [tests[k] for k in group['suites'][arm]]
                for yes in 'AB':
                    msg = make_prompt(domain, traces, yes)
                    key = sha256(msg.encode()).hexdigest()
                    if key not in seen:
                        yield key, msg
                        seen.add(key)
