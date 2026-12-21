from check_readme import package_text, parts_of, problems

FULL = """# pkg_x

Does x.

Owner: Ada

## Flow
## Classes
<!-- diagram:start -->
<!-- diagram:end -->
## Interfaces
## Parameters
## Run
"""

OVERVIEW = """# pkg_x

Does x with two parts.

Owner: Ada

## Parts

| Part | Purpose |
|---|---|
| [x_a](x_a/README.md) | a |
| [x_b](group/b/README.md) | b |

## Flow
## Run
"""


def _package(tmp_path, readme):
    package = tmp_path / "packages" / "pkg_x"
    package.mkdir(parents=True)
    (package / "README.md").write_text(readme)
    return package


def test_full_readme_passes(tmp_path):
    assert problems(_package(tmp_path, FULL) / "README.md") == []


def test_overview_needs_parts_flow_run_and_no_diagram(tmp_path):
    assert problems(_package(tmp_path, OVERVIEW) / "README.md") == []


def test_overview_with_template_sections_fails(tmp_path):
    readme = _package(tmp_path, OVERVIEW.replace("## Run", "## Classes\n## Run")) / "README.md"
    assert problems(readme) == ["sections must be exactly: ## Parts, ## Flow, ## Run"]


def test_parts_are_the_linked_readmes(tmp_path):
    package = _package(tmp_path, OVERVIEW)
    assert parts_of(package / "README.md") == [
        package / "x_a/README.md",
        package / "group/b/README.md",
    ]


def test_a_linked_part_needs_the_full_template(tmp_path):
    part = _package(tmp_path, OVERVIEW) / "x_a" / "README.md"
    part.parent.mkdir()
    part.write_text("# x_a\n\nOwner: Ada\n")
    assert "diagram markers missing" in problems(part)


def test_a_readme_that_is_no_part_is_skipped(tmp_path):
    other = _package(tmp_path, OVERVIEW) / "assets" / "README.md"
    other.parent.mkdir()
    other.write_text("# Assets\n")
    assert problems(other) == []


def test_package_text_joins_the_part_readmes(tmp_path):
    package = _package(tmp_path, OVERVIEW)
    for part, title in (("x_a", "# x_a\n"), ("group/b", "# x_b\n")):
        (package / part).mkdir(parents=True)
        (package / part / "README.md").write_text(title)
    assert package_text(package / "README.md") == OVERVIEW + "\n# x_a\n\n# x_b\n"


def test_package_text_without_readme_is_empty(tmp_path):
    assert package_text(tmp_path / "README.md") == ""
