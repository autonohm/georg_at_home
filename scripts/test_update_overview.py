import pytest
import update_overview as ov

README = """# pkg_demo

Demo package that turns scans into maps.

Owner: Ada · Status: tested in sim

## Interfaces

| Name | Type | Direction | Content |
|---|---|---|---|
| `/merged_scan` | `sensor_msgs/LaserScan` | in | lidar |
| `map`, `map_metadata` | `nav_msgs/OccupancyGrid` | out, latched | the map |
| `navigate_to_pose` | `nav2_msgs/NavigateToPose` | client | drive |
| `perception/detect` | `Detect` | service: objects in view | now |
| `results/<date>/x.json` | file | out | not a ROS name |
| `/play_audio` | srv | fake pib-backend, domain +1 | ignored |

## Parameters
"""


def test_interfaces_come_from_the_readme_table():
    assert ov.parse_interfaces(README) == [
        ("merged_scan", "sub"),
        ("map", "pub"),
        ("map_metadata", "pub"),
        ("navigate_to_pose", "client"),
        ("perception/detect", "server"),
    ]


def test_words_after_a_colon_are_no_direction():
    row = (
        "## Interfaces\n\n| `perception/detections` | T | out, 2 Hz: scene objects in view | c |\n"
    )
    assert ov.parse_interfaces(row) == [("perception/detections", "pub")]


def test_every_part_readme_adds_its_interfaces_table():
    part = "# part\n\n## Interfaces\n\n| Name | Type | Direction |\n|---|---|---|\n| `cmd_vel` | Twist | in |\n"
    assert ov.parse_interfaces(README + part)[-1] == ("cmd_vel", "sub")


def test_readme_without_interfaces_table_has_none():
    assert not ov.parse_interfaces("# pkg_old\n\nNo table here.\n")


def test_topics_link_publishers_to_subscribers_and_calls_go_to_the_server():
    interfaces = {
        "slam": [("map", "pub")],
        "nav2": [("map", "sub"), ("navigate_to_pose", "server")],
        "explore": [("map", "sub"), ("navigate_to_pose", "pub")],  # caller written as "out"
        "brain": [("navigate_to_pose", "client")],
    }
    assert ov.edges(interfaces) == {
        ("brain", "nav2", "call"): ["navigate_to_pose"],
        ("explore", "nav2", "call"): ["navigate_to_pose"],
        ("slam", "explore", "topic"): ["map"],
        ("slam", "nav2", "topic"): ["map"],
    }


def test_purpose_and_owner_from_the_readme_head():
    assert ov.readme_head(README) == ("Demo package that turns scans into maps.", "Ada")
    assert ov.readme_head("# x\n\n> note only\n") == ("–", "–")


def test_purpose_spans_its_whole_paragraph_and_skips_lists():
    readme = "# x\n\n- step one\n\nFinds objects\nand answers.\n\nOwner: Bo\n"
    assert ov.readme_head(readme) == ("Finds objects and answers.", "Bo")


def test_mermaid_groups_packages_and_labels_edges():
    text = ov.mermaid(
        {"Karte": ["pkg_slam", "pkg_nav2"]},
        {"pib": "pib-backend"},
        {
            ("pkg_slam", "pkg_nav2", "topic"): ["map"],
            ("pib", "pkg_nav2", "call"): ["a", "b", "c", "d"],
        },
    )
    assert 'subgraph area_0["Karte"]' in text and 'pkg_slam["slam"]' in text
    assert 'pib[/"pib-backend"/]' in text
    assert 'pkg_slam -->|"map"| pkg_nav2' in text
    assert 'pib -.->|"a<br>b<br>c<br>+1"| pkg_nav2' in text


def test_table_links_point_into_the_package_folder():
    readme = "# x\n\nSee [setup](docs/setup.md) and [pib](https://pib.rocks).\n"
    table = ov.package_table({"Area": ["pkg_x", "pkg_y"]}, {"pkg_x": readme, "pkg_y": ""})
    assert (
        "| [pkg_x](packages/pkg_x/README.md) | Area | See [setup](packages/pkg_x/docs/setup.md)"
        in table
    )
    assert "[pib](https://pib.rocks)" in table and "| pkg_y | Area | – | – |" in table


def test_block_replaced_between_markers_only():
    text = "intro\n<!-- a -->\nold\n<!-- b -->\nrest\n"
    assert ov.replace_between(text, "<!-- a -->", "<!-- b -->", "new") == (
        "intro\n<!-- a -->\nnew\n<!-- b -->\nrest\n"
    )
    with pytest.raises(ValueError):
        ov.replace_between("no markers", "<!-- a -->", "<!-- b -->", "new")
