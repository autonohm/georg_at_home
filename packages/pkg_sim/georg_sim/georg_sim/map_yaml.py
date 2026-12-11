"""Write map YAMLs (format of pkg_slam/maps) compactly: every point list on one line.

Generated worlds have hundreds of polygons; one coordinate per line made them 10 000+ lines.

- dump_map: YAML text of a map document, number lists and point lists in flow style
"""

import yaml


class _MapDumper(yaml.SafeDumper):
    """SafeDumper that writes lists of numbers or of number lists on one line."""


def dump_map(doc: dict) -> str:
    """Turn a map document into YAML text, keys in their given order.

    Args:
        doc: Map document, e.g. from georg_sim.molmo.world_yaml.
    Returns:
        YAML text; ``yaml.safe_load`` gives ``doc`` back.
    """
    return yaml.dump(doc, Dumper=_MapDumper, sort_keys=False, width=float("inf"))


def _represent_list(dumper: yaml.SafeDumper, data: list) -> yaml.SequenceNode:
    flat = all(_is_number(v) or (isinstance(v, list) and all(map(_is_number, v))) for v in data)
    return dumper.represent_sequence("tag:yaml.org,2002:seq", data, flow_style=flat)


def _is_number(value: object) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


_MapDumper.add_representer(list, _represent_list)
