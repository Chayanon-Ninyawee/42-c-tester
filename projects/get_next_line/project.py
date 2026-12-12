from framework import BuildConfig, Project, TestConfig

SOURCES = [
    "get_next_line.c",
    "get_next_line_utils.c",
]

project = Project(
    name="get_next_line",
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
            "get_next_line.h",
        ],
        link=SOURCES,
    ),
    tests=[
        "read_file",
        "stdin",
        "multiple_files",
        "invalid_fd",
        "malloc_fail",
        "get_next_line",
    ],
)
