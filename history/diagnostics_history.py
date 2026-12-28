"""Post hoc attribution only. No calls from the frozen policy or main scoring."""

from pathlib import Path
import sys
from bridge import authors, read
from runstudy import panels, plan, primary
from history_policy import old, pools, pick, ctx
from measure import put


def audit(folder, check):
    f = authors()
    by_text = {v["text"]: i for i, v in enumerate(f)}
    log = read(folder / "dart.json")
    rows = []
    ledger = []
    rescue = []
    for _, items in panels(folder):
        for key, group, e, target, w, past in items:
            if group != "direct":
                continue
            raw = read(folder / "runs" / (key + ".json"))
            t, refs = plan(target, past, raw["ref"].__getitem__)
            baseline, base_refs = plan(target, None, raw["ref"].__getitem__)
            cov = old.Coverage(t)
            caps, choices = primary(t, cov)
            assert primary(baseline)[1]["111"] == choices["000"]
            cap = caps[1, 1]
            chosen = choices["111"]
            xs = pools(t)[1]

            def flag(sha, i):
                v = log["values"]["dart/" + sha]
                if not (int(v["valid"], 16) >> i) & 1:
                    return "?"
                return str((int(v["passed"], 16) >> i) & 1)

            def match(x):
                i = by_text[x]
                return "".join(flag(e[k], i) for k in ("o", "b", "f0", "f"))

            h = t["history"]
            z = w["text"]
            ranked = sorted(sorted(h), key=h.get, reverse=True)
            contexts = [
                [x for x in ranked if (ctx0(x) == ctx0(target["text"])) == same]
                for same in (True, False)
            ]
            assert t["retrieved"] == contexts[0][:12] + contexts[1][:12]
            # A sensitivity analysis with only successful historical guards
            # from the main pool (including those cut by K). No modern author
            # controls are required by this diagnostic selector.
            direct = sorted(set(xs) & h.keys())
            only = pick(t, cov, direct, 1, 0)[1::2]
            assert len(only) == 2 and set(only) <= h.keys()
            prior = 0
            for x in ranked:
                i = by_text[x]
                k = int(ctx0(x) != ctx0(target["text"]))
                pre = flag(past["sha"], i)
                m = match(x)
                if x in chosen:
                    assert m[0] == "1"
                    prior += 1
                ledger.append(
                    dict(
                        chain=key,
                        source=past["sha"],
                        example=past["hits"][str(i)],
                        fixture=f[i]["id"],
                        w=int(x == z),
                        group="cross" if k else "near",
                        rank=contexts[k].index(x) + 1,
                        snapshot=pre,
                        match=m,
                        retrieved=int(x in t["retrieved"]),
                        pool=int(x in xs),
                        cap=int(x in cap),
                        selected=int(x in chosen),
                        only=int(x in only),
                    )
                )
            assert prior == 2
            # Diagnostic intervention: insert an independently confirmed
            # counterexample into one free seat, without telling S its identity.
            from measure import grade

            valid = [x for x in xs if grade(raw, w, x, True)["same"]]
            for x in valid:
                injected = cap if x in cap else cap[:-1] + [x]
                assert len(set(injected)) == 24 and set(old.protected(t)) <= set(
                    injected
                )
                rescue.append(
                    dict(
                        chain=key,
                        id=list(t["rows"]).index(x),
                        in_cap=int(x in cap),
                        logged=int(x in h),
                        w=int(x == z),
                        picked=int(x in pick(t, cov, injected, 1, 0)),
                        previous=int(x in pick(t, cov, injected, 0, 0)),
                    )
                )
            main = [x for x in ledger if x["chain"] == key]
            rows.append(
                dict(
                    chain=key,
                    eligible=len(h),
                    retrieved=len(t["retrieved"]),
                    old_reference=len(base_refs),
                    new_reference=len(refs),
                    historical_seeds=len(t["seeds"]),
                    direct_picks_same=int(only == chosen[1::2]),
                    at_source=sum(x["snapshot"] == "1" for x in main),
                    at_O=sum(x["match"][0] == "1" for x in main),
                    already_wrong=sum(
                        x["snapshot"] == "0" and x["match"][0] == "0" for x in main
                    ),
                    lost=sum(
                        x["snapshot"] == "1" and x["match"][0] == "0" for x in main
                    ),
                    unknown=sum("?" in (x["snapshot"], x["match"][0]) for x in main),
                    historical_1001=sum(x["match"] == "1001" for x in main),
                    w_rank=next((x["rank"] for x in main if x["w"]), ""),
                    w_group=next((x["group"] for x in main if x["w"]), ""),
                    direct_1001=sum(match(x) == "1001" for x in only),
                    direct_w=int(z in only),
                    ctx_changed=int(chosen != choices["local"]),
                    cross=int(ctx(t, chosen[1]) != ctx(t, chosen[3])),
                )
            )
    put(folder, "audit", rows, check)
    put(folder, "obligations", ledger, check)
    put(folder, "inject", rescue, check)


def ctx0(x):
    from history_policy import context

    return context(old.gates(x))


if __name__ == "__main__":
    audit(Path(sys.argv[1]), "--check" in sys.argv)
