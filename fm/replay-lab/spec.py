"""Hand-encoded competing scopes. No historical answers or candidate outcomes here."""

from itertools import product

# Test order only breaks exact ties. 1 = passed, 0 = failed, 2 = attribute only.
TESTS = {
    "1663": ("found", "single", "multiple"),
    "1105": ("write_space", "write_tab", "read_space", "read_tab"),
    "1173": ("ordered", "fallback", "empty", "null"),
    "855": ("negative", "short", "strict", "weighted"),
    "1040": ("median", "rolling", "zero", "iterable", "data"),
    "1417": ("generator", "list", "map", "iterator"),
    "1457": ("explicit", "inherited", "force", "legacy"),
}

QUESTIONS = {
    "1663": ("message_instead_of_attribute",),
    "1105": ("include_read",),
    "1173": ("skip_empty", "skip_none"),
    "855": ("require_strict",),
    "1040": ("reject_nonpositive", "keep_iterable_instead_of_data"),
    "1417": ("support_other_iterators",),
    "1457": ("hypothesis_waives_legacy", "airflow_waives_legacy"),
}


def domains(k):
    return [range(3 if name in ("single", "multiple") else 2) for name in TESTS[k]]


def worlds(k):
    return tuple(product(*domains(k), *([range(2)] * len(QUESTIONS[k]))))


def required(k, bits):
    """Target vector in TESTS order. None means no constraint."""
    a = bits[0]
    if k == "1663":
        return (1, 1 if a else 2, 1 if a else 2)
    if k in ("1105", "855", "1417"):
        return (1, 1, a or None, a or None)
    if k == "1173":
        return (1, 1, a or None, bits[1] or None)
    if k == "1040":
        return (1, 1, a or None, bits[1] or None, 1 if not bits[1] else None)
    if k == "1457":
        return (1, 1, 1, None if all(bits) else 1)
    raise KeyError(k)


def verdict(k, world):
    n = len(TESTS[k])
    return all(
        v is None or v == x
        for x, v in zip(world[:n], required(k, world[n:]), strict=True)
    )
