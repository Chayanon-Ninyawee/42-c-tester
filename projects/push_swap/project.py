from framework import BuildConfig, Project

project = Project(
    name="push_swap",
    build=BuildConfig(
        method="make",
        target="all",
    ),
    tests=[
        "makefile",
        "readme",
        "functions",
        "errors",
        "sort",
        "strategies",
        "performance",
        "bench",
        "memory",
    ],
)
