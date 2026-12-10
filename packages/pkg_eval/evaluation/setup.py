"""Install rules of the ROS package evaluation."""

from glob import glob

from setuptools import find_packages, setup

PACKAGE = "evaluation"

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
    description="Evaluation rig: rai_bench cases for Georg's agent, compared across LLMs.",
    license="Apache-2.0",
    entry_points={"console_scripts": [f"bench_run = {PACKAGE}.bench_run:main"]},
)
