"""Use a persistent cmark reference inside the mandatory project sandbox."""

import json
from pathlib import Path
import sys
from functools import lru_cache

ROOT = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT), str(ROOT.parent / "tools")]
from subject_sandbox import require_active, check_output  # noqa: E402


def reference(lib):
    require_active()
    import ctypes

    fn = ctypes.CDLL(str(lib)).cmark_markdown_to_html
    fn.argtypes = [ctypes.c_char_p, ctypes.c_size_t, ctypes.c_int]
    fn.restype = ctypes.c_void_p
    free = ctypes.CDLL(None).free
    free.argtypes = [ctypes.c_void_p]
    free.restype = None

    @lru_cache(None)
    def render(x):
        b = x.encode()
        p = fn(b, len(b), 1 << 17)
        if not p:
            raise ValueError("cmark")
        try:
            return ctypes.string_at(p).decode()
        finally:
            free(p)

    return render


def pack(t, tr, lookup):
    from allocate import policies

    refs = {}

    def get(x):
        if x not in refs:
            refs[x] = lookup(x)
        return refs[x]

    sets, caps, selected, modes = policies(t, tr, get)
    docs = sorted(
        set().union(
            *(set(xs) for xs in selected.values()),
            *(set(p) for _, p, _ in sets.values()),
        )
    )
    return dict(ref=refs, selected=selected, modes=modes, docs=docs), sets, caps


def call(work, obj):
    lib = (work / "build/src/libcmark.so").resolve()
    return json.loads(
        check_output(
            [sys.executable, "-I", "-B", Path(__file__).resolve(), lib],
            input=json.dumps(obj).encode(),
            readable=[lib],
            timeout=120,
        )
    )


def contract(t, tr):
    return dict(
        t={k: t[k] for k in ("section", "text")},
        tr={k: tr[k] for k in ("weights", "entries", "conditions", "implicit")},
    )


if __name__ == "__main__":
    require_active()
    ref = reference(sys.argv[1])
    req = json.load(sys.stdin)
    if isinstance(req, list):
        result = [ref(x) for x in req]
    else:
        result = pack(req["t"], req["tr"], ref)[0]
    print(json.dumps(result))
