from framework import BuildConfig, Project, TestConfig

project = Project(
    name="ft_printf",
    build=BuildConfig(
        method="make",
        target="all",
    ),
    test=TestConfig(
        # ft_printf.h may live in a subfolder and may include libft.h.
        # Folders that do not exist are ignored by the compiler.
        includes=[
            ".",
            "include",
            "includes",
            "inc",
            "libft",
        ],
        # The prototype must come from ft_printf.h
        cflags=[
            "-Werror=implicit-function-declaration",
        ],
        link=[
            "libftprintf.a",
        ],
    ),
    tests=[
        "makefile",
        "readme",
        "functions",
        "text",
        "char",
        "string",
        "pointer",
        "decimal",
        "unsigned",
        "hex",
        "percent",
        "mixed",
        "malloc_fail",
    ],
)
