#!/usr/bin/env python3
"""Writes the repo overview (diagram, package table) between the overview markers of README.md.

Usage: python3 scripts/update_overview.py – reads every package README and scripts/overview.yaml.

- parse_interfaces: ROS names and their role from a README Interfaces table
- edges: who sends to whom (topics) and who calls whom (services, actions)
- mermaid: the flowchart with one box per package, grouped by area
- package_table: one row per package with link, purpose and owner (readme_head)
"""

import re
from collections import defaultdict
from pathlib import Path

import yaml
from check_readme import package_text

START = "<!-- overview:start -->"
END = "<!-- overview:end -->"
IGNORED_NAMES = {"tf", "tf_static", "clock"}  # everyone uses them; edges would hide the rest
MAX_LABEL_NAMES = 3


def parse_interfaces(readme: str) -> list[tuple[str, str]]:
    """Reads the ROS names of the Interfaces tables of a README (one per part, AGENTS §4).

    Args:
        readme: Text of a package README, with the READMEs of its parts.

    Returns:
        (name without leading slash, role) with role pub, sub, server or client, in table order.
    """
    sections = re.findall(r"^## Interfaces\n(.*?)(?=^## |\Z)", readme, re.MULTILINE | re.DOTALL)
    found = []
    for row in re.findall(r"^\|(.*)\|\s*$", "".join(sections), re.MULTILINE):
        cells = [c.strip() for c in row.split("|")]
        if len(cells) < 3:
            continue
        for role in sorted(_roles(cells[2]), key=["sub", "pub", "server", "client"].index):
            found += [(n, role) for n in _names(cells[0])]
    return found


def edges(interfaces: dict[str, list[tuple[str, str]]]) -> dict[tuple[str, str, str], list[str]]:
    """Connects the packages through their interfaces.

    Args:
        interfaces: Package (or outside system) -> its (name, role) pairs.

    Returns:
        (from, to, "topic" or "call") -> sorted names. A name that someone serves is a call
        from every other user of the name to the server; any other name links publishers
        to subscribers.
    """
    by_role: dict[str, dict[str, set]] = defaultdict(lambda: defaultdict(set))
    for package, pairs in interfaces.items():
        for name, role in pairs:
            by_role[name][role].add(package)
    result: dict[tuple[str, str, str], list[str]] = defaultdict(list)
    for name, roles in by_role.items():
        if roles["server"]:
            users = roles["client"] | roles["pub"] | roles["sub"]
            pairs = {(u, s, "call") for u in users for s in roles["server"]}
        else:
            pairs = {(p, s, "topic") for p in roles["pub"] for s in roles["sub"]}
        for src, dst, kind in pairs:
            if src != dst:
                result[(src, dst, kind)].append(name)
    return {key: sorted(names) for key, names in sorted(result.items())}


def mermaid(areas: dict[str, list[str]], outside: dict[str, str], links: dict) -> str:
    """Draws the flowchart.

    Args:
        areas: Area title -> package folders in it.
        outside: Id -> label of systems outside the repo.
        links: Edges as returned by edges().

    Returns:
        Mermaid source.
    """
    lines = ["flowchart TB"]  # brain on top, hardware at the bottom
    for i, (title, packages) in enumerate(areas.items()):
        lines.append(f'    subgraph area_{i}["{title}"]')
        lines += [f'        {p}["{p.removeprefix("pkg_")}"]' for p in packages]
        lines.append("    end")
    lines.append('    subgraph outside["Outside the repo"]')
    lines += [f'        {key}[/"{label}"/]' for key, label in outside.items()]
    lines.append("    end")
    for (src, dst, kind), names in links.items():
        extra = len(names) - MAX_LABEL_NAMES
        shown = names[:MAX_LABEL_NAMES] + ([f"+{extra}"] if extra > 0 else [])
        arrow = "-->" if kind == "topic" else "-.->"
        lines.append(f'    {src} {arrow}|"{"<br>".join(shown)}"| {dst}')
    return "\n".join(lines)


def readme_head(readme: str) -> tuple[str, str]:
    """Reads purpose (first text paragraph below the title) and owner ("Owner:" line) of a README.

    Args:
        readme: Text of a package README.

    Returns:
        Purpose and owner, "–" for what is missing.
    """
    paragraphs = [" ".join(p.split()) for p in re.split(r"\n\s*\n", readme.partition("\n")[2])]
    skip = ("#", "Owner:", ">", "!", "[", "|", "```", "-", "*")
    text = next((p for p in paragraphs if p and not p.startswith(skip)), "–")
    match = re.search(r"Owner:\s*([^·\n(]+)", readme)
    return text, match.group(1).strip() if match else "–"


def package_table(areas: dict[str, list[str]], readmes: dict[str, str]) -> str:
    """Lists every package with a link to its README.

    Args:
        areas: Area title -> package folders in it.
        readmes: Package folder -> README text ("" without README).

    Returns:
        Markdown table.
    """
    rows = ["| Package | Area | Purpose | Owner |", "|---|---|---|---|"]
    for title, packages in areas.items():
        for p in packages:
            text = readmes[p]
            link = f"[{p}](packages/{p}/README.md)" if text else p
            purpose, name = readme_head(text)
            purpose = re.sub(r"\]\((?!https?:|/|#)", f"](packages/{p}/", purpose)  # relative links
            rows.append(f"| {link} | {title} | {purpose} | {name} |")
    return "\n".join(rows)


def replace_between(text: str, start: str, end: str, block: str) -> str:
    """Puts a block between two marker lines.

    Args:
        text: Whole file.
        start: Opening marker.
        end: Closing marker.
        block: New content between them.

    Returns:
        The file with the old content between the markers replaced.

    Raises:
        ValueError: If a marker is missing.
    """
    if start not in text or end not in text:
        raise ValueError(f"markers {start} … {end} missing")
    pattern = re.escape(start) + ".*?" + re.escape(end)
    return re.sub(pattern, lambda _: f"{start}\n{block}\n{end}", text, flags=re.DOTALL)


def _roles(direction: str) -> set[str]:
    text = direction.lower().split(":")[0]  # after a colon comes a note ("objects in view")
    if "client" in text:
        return {"client"}
    if "service" in text or "action" in text:
        return {"server"}
    roles = {"sub"} if re.search(r"\bin\b", text) else set()
    return roles | ({"pub"} if re.search(r"\bout\b", text) else set())


def _names(cell: str) -> list[str]:
    names = [n.lstrip("/") for n in re.findall(r"`([^`]+)`", cell)]
    return [n for n in names if re.fullmatch(r"[A-Za-z0-9_/]+", n) and n not in IGNORED_NAMES]


def main() -> None:
    """Builds the overview from the package READMEs and scripts/overview.yaml."""
    repo = Path(__file__).resolve().parent.parent
    config = yaml.safe_load((repo / "scripts" / "overview.yaml").read_text(encoding="utf-8"))
    areas = config["areas"]
    listed = {p for packages in areas.values() for p in packages}
    missing = sorted({p.name for p in (repo / "packages").iterdir() if p.is_dir()} - listed)
    if missing:
        raise SystemExit(f"packages without an area in scripts/overview.yaml: {missing}")
    paths = {p: repo / "packages" / p / "README.md" for p in listed}
    readmes = {p: package_text(f) for p, f in paths.items()}
    interfaces = {p: parse_interfaces(text) for p, text in readmes.items()}
    for key, rows in config["interfaces"].items():
        interfaces.setdefault(key, [])
        interfaces[key] += [(n.lstrip("/"), r) for n, d in rows for r in _roles(d)]
    links = edges(interfaces)
    links.update({(a, b, "call"): [label] for a, b, label in config["links"]})
    diagram = mermaid(areas, config["outside"], links)
    block = f"```mermaid\n{diagram}\n```\n\n{package_table(areas, readmes)}"
    readme = repo / "README.md"
    text = replace_between(readme.read_text(encoding="utf-8"), START, END, block)
    readme.write_text(text, encoding="utf-8")
    print(f"Overview updated: {readme}")


if __name__ == "__main__":
    main()
