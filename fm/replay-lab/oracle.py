"""Raw observation adapters and a direct, full checklist for the resolved scope."""

from spec import TESTS


def value_error(x):
    return isinstance(x, dict) and x.get("error") == "ValueError"


def outcome(k, name, value, narrow=False):
    if k == "1663":
        if name == "found":
            return int(value == "hello")
        if not isinstance(value, list) or value[0] != "absent.html":
            return 0
        dirs = ["one"] if name == "single" else ["one", "two"]
        if all(d in value[1] for d in dirs) and value[2] is None:
            return 1
        if not any(d in value[1] for d in dirs) and value[2] == dirs:
            return 2
        return 0
    if k == "1105":
        path = "a b.py" if name.endswith("space") else "a\tb.py"
        if name.startswith("read"):
            return int(value == [[path, 3]])
        expected = "#: \u2068" + path + "\u2069:3"
        return int(
            value == expected
            or (narrow and isinstance(value, str) and value.split() == expected.split())
        )
    if k == "1173":
        if not isinstance(value, list):
            return 0
        return int(
            value[0] == ("fi_FI" if name == "ordered" else "fr_FR")
            and (name != "empty" or "" not in value[1])
            and (name != "null" or None not in value[1])
        )
    if k == "855":
        return int(value == [1, 2] if name == "short" else value_error(value))
    if k == "1040":
        if name == "zero":
            return int(value_error(value))
        return int(value == [5, 7, 5, 9 if name == "rolling" else 7])
    if k == "1417":
        return int(value == 7)
    if k == "1457":
        return int(value == {"explicit": 7, "inherited": 3}.get(name, [2, 1, 3]))
    raise KeyError(k)


def observed(k, raw, answers, narrow=False):
    return tuple(outcome(k, t, raw[t], narrow) for t in TESTS[k]) + tuple(answers)


def checklist(k, r):
    """Historical policy applied directly to raw records, without using the planner."""
    if k == "1663":
        return (
            r["found"] == "hello"
            and all(
                isinstance(x, list)
                and x[0] == "absent.html"
                and x[2] is None
                and "one" in x[1]
                for x in (r["single"], r["multiple"])
            )
            and "two" in r["multiple"][1]
        )
    if k == "1105":
        return (
            r["write_space"] == "#: \u2068a b.py\u2069:3"
            and r["write_tab"] == "#: \u2068a\tb.py\u2069:3"
            and r["read_space"] == [["a b.py", 3]]
            and r["read_tab"] == [["a\tb.py", 3]]
        )
    if k == "1173":
        return (
            all(isinstance(v, list) for v in r.values())
            and r["ordered"][0] == "fi_FI"
            and all(r[s][0] == "fr_FR" for s in ("fallback", "empty", "null"))
            and "" not in r["empty"][1]
            and None not in r["null"][1]
        )
    if k == "855":
        return r["short"] == [1, 2] and all(
            value_error(r[s]) for s in ("negative", "strict", "weighted")
        )
    if k == "1040":
        return (
            r["median"] == r["iterable"] == [5, 7, 5, 7]
            and r["rolling"] == [5, 7, 5, 9]
            and value_error(r["zero"])
        )
    if k == "1417":
        return all(r[t] == 7 for t in ("generator", "list", "map", "iterator"))
    if k == "1457":
        return (r["explicit"], r["inherited"], r["force"]) == (7, 3, [2, 1, 3])
    raise KeyError(k)
