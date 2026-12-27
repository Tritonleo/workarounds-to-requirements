"""Only the reported requirement and fixtures that predate each change."""

P, M, S = "picomatch", "minimatch", "node-semver"
PROJECTS = {P: "micromatch/picomatch", M: "isaacs/minimatch", S: "npm/node-semver"}
HISTORY = {
    P: "2dcf16f3cccd35aac6e5354a12259c7b72236a04",
    M: "20b4b562830680867feb75f9c635aca08e5c86ff",
    S: "77c95e3dcfafad310c03285586c1ee883007717d",
}
# Each row is (project, spec, 3 inputs needing the same result, result, goal, hand picks).
TASKS = {
    "1ae477e": (
        P,
        "../*.js",
        ["../.test.js", "../.x.js", "../.foo.js"],
        False,
        "父目录中的星号不能匹配隐藏文件",
        [16, 29],
    ),
    "e1c3f8e": (
        P,
        "**/a",
        ["a/", "x/a/", "b/c/a/"],
        False,
        "以字面文件名结束时拒绝尾斜杠",
        [24, 26],
    ),
    "2282df0": (
        P,
        "**/!(*.x).js",
        ["/a.x.js", "/b.x.js", "/dir/c.x.js"],
        False,
        "否定后缀要排除完整词干",
        [263, 270],
    ),
    "2f75242": (
        P,
        "a/**",
        ["a", "a/", "a/b"],
        True,
        "双星号允许目录本身和下级路径",
        [24, 27],
    ),
    "56083ef": (
        P,
        "/!(*.d).ts",
        ["/file.d.something.ts", "/file.dhello.ts", "/x.d.y.ts"],
        True,
        "词干内部出现标记时仍应匹配",
        [262, 264],
    ),
    "f35d0b8": (
        M,
        "@(*|.*)",
        [".a", ".js", ".a.js"],
        True,
        "显式点号分支能匹配隐藏文件",
        [4, 5],
    ),
    "297b6c1": (
        M,
        "./*",
        ["ab", "a", "name"],
        True,
        "忽略模式开头的当前目录前缀",
        [6, 7],
    ),
    "b378dc8": (
        M,
        "?(x-!(y)|z)",
        ["x-a", "x-ab", "x-z"],
        True,
        "正确处理可选分支里的否定子模式",
        [8, 9],
    ),
    "044c54c": (
        S,
        "^1.0.0",
        ["2.0.0-rc1", "2.0.0-beta", "2.0.0-alpha"],
        False,
        "包含预发布版本时仍排除下一主版本的候选版",
        [79, 116],
    ),
}
OPTIONS = {P: {}, M: {}, S: {"includePrerelease": True}}
# A modest, auditable fixture reader. Keys are source line numbers in P and S.
# M is a list of selected cells (line, pattern, file, membership).
MINI = [
    (14, "a*", "a", True),
    (14, "a*", "b", False),
    (14, "a*", "c", False),
    (128, "**", "a/.d", False),
    (128, "**", ".a/.d", False),
    (128, "**", "a/b", True),
    (28, "c*", "ca", True),
    (242, "*.!(js)", "foo.js", False),
    (242, "*.!(js)", "foo.js.js", True),
    (242, "*.!(js)", "foo.bar", True),
    (242, "*.!(js)", "foo.", True),
    (242, "*.!(js)", "blar.js", False),
    (242, "*.!(js)", "boo.js.boo", True),
    (14, "a*", "abc", True),
    (14, "a*", "bdir/cfile", False),
    (28, "c*", "c", True),
    (28, "c*", "cb", True),
    (28, "c*", "abc", False),
]
PICO = {
    "dotfiles": [
        14,
        15,
        16,
        17,
        18,
        19,
        20,
        24,
        25,
        26,
        27,
        28,
        29,
        30,
        34,
        35,
        36,
        37,
        39,
        40,
        41,
    ],
    "negation": [261, 262, 263, 264, 266, 267, 268, 269, 270, 271],
}
SEM = [("include", i) for i in [110, 111, 112, 114, 115, 116, 117]] + [
    ("exclude", i) for i in [78, 79, 80]
]
