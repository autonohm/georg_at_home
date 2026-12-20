"""Install sim_worlds."""

from glob import glob

from setuptools import find_packages, setup

PACKAGE_NAME = "sim_worlds"

setup(
    name=PACKAGE_NAME,
    version="0.1.0",
    packages=find_packages(),
    data_files=[
        ("share/ament_index/resource_index/packages", ["resource/" + PACKAGE_NAME]),
        ("share/" + PACKAGE_NAME, ["package.xml"]),
        ("share/" + PACKAGE_NAME + "/config", glob("config/*.yaml")),
    ],
    install_requires=["setuptools"],
    zip_safe=True,
    maintainer="Lenny Kossyk",
    maintainer_email="271824205+lennykossyk@users.noreply.github.com",
    description="Worlds of the simulation: InteriorGS apartments, splat and test maps; shared world types",
    license="Apache-2.0",
    extras_require={"test": ["pytest"]},
)
