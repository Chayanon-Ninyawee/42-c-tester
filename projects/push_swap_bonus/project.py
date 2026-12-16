from framework import BuildConfig, Project

project = Project(
    name="push_swap_bonus",
    build=BuildConfig(
        method="make",
        target="bonus",
    ),
    # push_swap itself is tested by the push_swap project
    test_dir="push_swap",
    tests=[
        "makefile_bonus",
        "functions",
        "checker",
        "checker_errors",
        "memory",
    ],
)
