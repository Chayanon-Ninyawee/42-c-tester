from framework import BuildConfig, Project, TestConfig

SOURCES = [
    "get_next_line_bonus.c",
    "get_next_line_utils_bonus.c",
]

project = Project(
    name="get_next_line_bonus",
    # There is no Makefile: only check that the sources compile cleanly
    build=BuildConfig(
        method="cc",
        flags=[
            "-Wall",
            "-Wextra",
            "-Werror",
            "-D",
            "BUFFER_SIZE=42",
            "-fsyntax-only",
        ],
        sources=SOURCES,
    ),
    # Each test compiles the sources itself with its own -D BUFFER_SIZE
    test=TestConfig(
        includes=[
            ".",
        ],
        cflags=[
            "-include",
            "get_next_line_bonus.h",
        ],
        link=SOURCES,
    ),
    # The bonus must also pass every mandatory test
    test_dir="get_next_line",
    tests=[
        "read_file",
        "stdin",
        "multiple_files",
        "invalid_fd",
        "malloc_fail",
        "get_next_line",
        "multiple_fd",
    ],
)
