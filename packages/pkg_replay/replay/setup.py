"""Install rules of the ROS package replay."""

from glob import glob

from setuptools import find_packages, setup

PACKAGE = "replay"

setup(
    name=PACKAGE,
    version="0.1.0",
    packages=find_packages(),
    data_files=[
        ("share/ament_index/resource_index/packages", [f"resource/{PACKAGE}"]),
        (f"share/{PACKAGE}", ["package.xml"]),
        (f"share/{PACKAGE}/config", glob("config/*.yaml")),
    ],
    install_requires=["setuptools"],
    zip_safe=True,
    maintainer="Lenny Kossyk",
    description="Replay: a recording without SLAM output, played back for the live stack.",
    license="Apache-2.0",
    entry_points={"console_scripts": [f"raw_only = {PACKAGE}.raw_only:main"]},
)
