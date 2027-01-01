"""A single worker imports one historical source tree and returns raw observations."""

import inspect
import json
import os
import random
import sys
import tempfile
from io import BytesIO
from pathlib import Path
from time import perf_counter_ns
from unittest.mock import patch

from sources import module_dir
from spec import TESTS


def prepare(k, work):
    if k == "1663":
        import jinja2 as j

        (work / "one").mkdir()
        (work / "two").mkdir()
        (work / "two" / "ok.html").write_text("hello")
        env = j.Environment()

        def run(name):
            paths = ["one"] if name == "single" else ["one", "two"]
            loader = j.FileSystemLoader(paths)
            if name == "found":
                return loader.get_source(env, "ok.html")[0]
            try:
                loader.get_source(env, "absent.html")
            except j.TemplateNotFound as exc:
                return [exc.name, str(exc), getattr(exc, "searchpath", None)]
            return "no error"

        return run
    if k == "1105":
        from babel.messages.catalog import Catalog
        from babel.messages.pofile import read_po, write_po

        def run(name):
            path = "a" + ("\t" if name.endswith("tab") else " ") + "b.py"
            buf = BytesIO()
            if name.startswith(("write", "roundtrip")):
                catalog = Catalog()
                catalog.add("foo", locations=[(path, 3)])
                write_po(buf, catalog, omit_header=True, include_lineno=True)
                if name.startswith("roundtrip"):
                    buf.seek(0)
                    return list(map(list, read_po(buf)["foo"].locations))
                return buf.getvalue().decode().splitlines()[0]
            # Known-good fixture, independent of the writer under test.
            data = f'#: \u2068{path}\u2069:3\nmsgid "foo"\nmsgstr ""\n'
            return list(map(list, read_po(BytesIO(data.encode()))["foo"].locations))

        return run
    if k == "1173":
        from babel.core import default_locale

        keys = {
            "ordered": "LC_MONETARY",
            "fallback": "UNSET",
            "empty": "",
            "null": None,
        }

        def run(name):
            seen = []
            env = {"LC_MONETARY": "fi_FI", "LC_NUMERIC": "fr_FR", "LANG": "en_US"}
            lookup = os.getenv

            def spy(key, *args):
                seen.append(key)
                return lookup(key, *args)

            with (
                patch.dict(os.environ, env, clear=True),
                patch.object(os, "getenv", spy),
            ):
                value = default_locale([keys[name], "LC_NUMERIC"])
                return [value, seen]

        return run
    if k == "855":
        from more_itertools import sample

        def run(name):
            random.seed(17)
            kw = {"strict": True} if name in ("strict", "weighted") else {}
            if name == "weighted":
                kw["weights"] = [1, 2]
            return sorted(sample(iter([1, 2]), -1 if name == "negative" else 3, **kw))

        return run
    if k == "1040":
        import more_itertools as mit

        window = (
            "maxlen"
            if hasattr(mit, "running_median")
            and "maxlen" in inspect.signature(mit.running_median).parameters
            else "window"
        )

        def run(name):
            series = [5, 9, 4, 12]
            if not hasattr(mit, "running_median"):
                return "absent"
            if name in ("iterable", "data"):
                return list(mit.running_median(**{name: series}))
            kw = {window: 0 if name == "zero" else 3} if name != "median" else {}
            return list(mit.running_median(series, **kw))

        return run
    if k == "1417":
        import attrs

        def run(name):
            def transform(cls, fields):
                if name == "generator":
                    return (f for f in fields)
                if name == "map":
                    return map(lambda f: f, fields)  # noqa: C417 - distinguish map from a generator
                return list(fields) if name == "list" else iter(fields)

            @attrs.define(field_transformer=transform)
            class C:
                x: int

            return C(x=7).x

        return run
    if k == "1457":
        import attrs

        def run(name):
            if name == "explicit":

                @attrs.define(kw_only=True)
                class E:
                    a: int = attrs.field(kw_only=False)

                return E(7).a
            if name == "inherited":

                @attrs.define
                class Parent:
                    a: int

                @attrs.define(kw_only=True)
                class Child(Parent):
                    b: int

                return Child(3, b=4).a

            kw = {"force_kw_only": True} if name == "force" else {}

            @attrs.define(kw_only=True, **kw)
            class A:
                a: int
                b: int = attrs.field(default=1, kw_only=False)

            @attrs.define
            class B(A):
                c: int

            x = B(a=2, c=3)
            return [x.a, x.b, x.c]

        return run
    raise KeyError(k)


def invoke(fn, name):
    try:
        return fn(name)
    except (
        TypeError,
        ValueError,
        IndexError,
        AttributeError,
        KeyError,
        StopIteration,
    ) as e:
        return {"error": type(e).__name__, "detail": str(e)[:220]}


def worker(k, stage):
    root = module_dir(k, stage)
    sys.path.insert(0, str(root))
    with tempfile.TemporaryDirectory() as td:
        os.chdir(td)
        fn = prepare(k, Path(td))
        for pkg in ["attrs", "attr", "jinja2", "babel", "more_itertools"]:
            if pkg in sys.modules and not Path(
                sys.modules[pkg].__file__
            ).resolve().is_relative_to(root):
                raise RuntimeError("wrong import: " + pkg)
        raw = {name: invoke(fn, name) for name in TESTS[k]}
        ns = {name: [] for name in TESTS[k]}
        for i in range(9):
            order = list(TESTS[k])
            random.Random(i).shuffle(order)
            for name in order:
                start = perf_counter_ns()
                for _ in range(10):
                    if invoke(fn, name) != raw[name]:
                        raise ValueError(f"unstable {k} {stage} {name}")
                ns[name].append((perf_counter_ns() - start) // 10)
        extra = (
            {s: invoke(fn, s) for s in ["roundtrip_space", "roundtrip_tab"]}
            if k == "1105"
            else {}
        )
        print(json.dumps({"raw": raw, "ns": ns, "extra": extra}))


if __name__ == "__main__":
    worker(*sys.argv[1:])
