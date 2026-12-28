"""Pinned source trees and the previous round's unchanged policies."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE / "results"
COMBOS = HERE.parent / "combinations"
sys.path.insert(0, str(HERE.parent / "history"))
from bridge import (  # noqa: E402
    authors as authors,
    normal as normal,
    save as save,
    read as read,
    git as git,
    cmark as cmark,
    chains as chains,
)

APPS = {
    "mistune": (
        "lepture/mistune",
        "7a6c3c29b6c8301dcb28f1076e54cdba7282e577",
        "f7ec702edfc1ad5579a76f881238841af266d93c",
        ["mistune", "src/mistune"],
    ),
    "marko": (
        "frostming/marko",
        "f7dfd20d1106bef06e2b7513b15be70ef8786f0a",
        "5be5c04afc30c795d509c27c4cfb68f8eed7dcc9",
        ["marko"],
    ),
    "markdown-it-py": (
        "executablebooks/markdown-it-py",
        "9f642d0a542894115180da09820caa044b879f56",
        "08b742a244a729969f627d749039567b9f5789ed",
        ["markdown_it"],
    ),
}


def seq(work, a):
    _, lo, hi, _ = APPS[a]
    z = (
        git(work / a, "rev-list", "--first-parent", "--reverse", lo + ".." + hi)
        .decode()
        .splitlines()
    )
    assert git(work / a, "rev-parse", z[0] + "^1").decode().strip() == lo
    return [lo] + z


PILOT = tuple(APPS)
APPS.update(
    {
        "commonmark-java": (
            "commonmark/commonmark-java",
            "f64be6ee6fab6b6b0363cbe92135d8b3b3f80924",
            "5f0760f6c85f8c5e80245d66069cdb4bed5df7ce",
            ["commonmark/src/main/java"],
        ),
        "markdown": (
            "Python-Markdown/markdown",
            "e97ffebc9d22f6dc84087caaf11978d4548c617c",
            "ff92750af29fb1f07666cb3ab46a842a45286933",
            ["markdown"],
        ),
    }
)

COVERALLS = ("mistletoe", "remarkable", "markdown-it")
APPS.update(
    {
        "mistletoe": (
            "miyuchina/mistletoe",
            "a9c5c9d24ef0237a3c7beb4555593a0f93c45c53",
            "09e7d82533449d0df86f3b96876d4262be88709a",
            ["mistletoe"],
        ),
        "remarkable": (
            "jonschlinkert/remarkable",
            "f54ea502eec0458f880bf087d8147aad2636c9fb",
            "1c5b5b76bc7ca0e8ce7046e6ea627617b5293cc6",
            ["lib"],
        ),
        "markdown-it": (
            "markdown-it/markdown-it",
            "8470c1cae8341f37af0804e8de46b1525aecf2d0",
            "7d22cd945ecfc55c22dd5096c7d050cd5a80ccaf",
            ["lib"],
        ),
    }
)
