from framework import BuildConfig, Project, TestConfig

project = Project(
    name="ft_printf_bonus",
    build=BuildConfig(
        method="make",
        target="bonus",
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
    # The bonus must also pass every mandatory test
    test_dir="ft_printf",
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
        "flag_width",
        "flag_minus",
        "flag_zero",
        "flag_precision",
        "flag_hash",
        "flag_space",
        "flag_plus",
        "flag_combinations",
    ],
)
