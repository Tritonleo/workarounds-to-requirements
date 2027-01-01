"""Before proving a realization theorem, try every short nonincreasing curve."""

from itertools import combinations_with_replacement, product


def check(heights):
    # Bit 0 always matters because its protected test is failing.
    k = len(heights) - 1
    h = heights[0]
    widths = []
    for b in range(1 << (k + 1)):
        need = (1 << heights[k]) - 1
        if not b & 1:
            need |= 1 << h
        for j in range(k):
            if not (b >> (j + 1)) & 1:
                need |= (1 << heights[j]) - 1
        widths.append(need)
    powers = range(len(widths))
    # Keep every completion consistent with the all-yes, all-but-last-pass row.
    feasible = []
    for q, t in product(powers, range(1 << (h + 1))):
        if all(
            bool(q & ~b) or (not r & (1 << h) and not (r & ~t))
            for b, r in enumerate(widths)
        ):
            feasible.append((q.bit_count(), t.bit_count()))
    assert min(a for a, b in feasible) == 1
    assert [min(t for q, t in feasible if q <= a + 1) for a in range(k + 1)] == heights


if __name__ == "__main__":
    if not __debug__:
        raise ValueError("enable assertions")
    count = 0
    for k in range(4):
        for v in combinations_with_replacement(range(5), k + 1):
            check(list(reversed(v)))
            count += 1
    print(count, "nonincreasing frontiers realized")
