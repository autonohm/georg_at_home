"""Install rules of the ROS package safety."""

from glob import glob

from setuptools import find_packages, setup

PACKAGE = "safety"

setup(
    name=PACKAGE,
    version="0.1.0",
    packages=find_packages(),
    data_files=[
        ("share/ament_index/resource_index/packages", [f"resource/{PACKAGE}"]),
        (f"share/{PACKAGE}", ["package.xml"]),
        (f"share/{PACKAGE}/config", glob("config/*.yaml")),
        (f"share/{PACKAGE}/launch", glob("launch/*.launch.py")),
    ],
    install_requires=["setuptools"],
    zip_safe=True,
    maintainer="Lenny Kossyk",
    description="L4 safety: confirm every motion of the brain before it starts, log decisions.",
    license="Apache-2.0",
    entry_points={"console_scripts": [f"motion_gate_node = {PACKAGE}.motion_gate_node:main"]},
)
