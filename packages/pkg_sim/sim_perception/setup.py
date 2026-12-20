"""Install sim_perception."""

from glob import glob

from setuptools import find_packages, setup

PACKAGE_NAME = "sim_perception"

setup(
    name=PACKAGE_NAME,
    version="0.1.0",
    packages=find_packages(),
    data_files=[
        ("share/ament_index/resource_index/packages", ["resource/" + PACKAGE_NAME]),
        ("share/" + PACKAGE_NAME, ["package.xml"]),
        ("share/" + PACKAGE_NAME + "/config", glob("config/*.yaml")),
        ("share/" + PACKAGE_NAME + "/launch", glob("launch/*.launch.py")),
    ],
    install_requires=["setuptools"],
    zip_safe=True,
    maintainer="Lenny Kossyk",
    maintainer_email="271824205+lennykossyk@users.noreply.github.com",
    description="GEORG_PERCEPTION=sim_coordinates: perception interfaces answered from the sim object list",
    license="Apache-2.0",
    extras_require={"test": ["pytest"]},
    entry_points={
        "console_scripts": [
            "sim_perception = sim_perception.perception_node:main",
        ],
    },
)
