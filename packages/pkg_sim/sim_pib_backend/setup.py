"""Install sim_pib_backend."""

from glob import glob

from setuptools import find_packages, setup

PACKAGE_NAME = "sim_pib_backend"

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
    description="Fake pib-backend: speech and audio services in pib-backend's own domain",
    license="Apache-2.0",
    extras_require={"test": ["pytest"]},
    entry_points={
        "console_scripts": [
            "fake_pib_backend = sim_pib_backend.fake_pib_backend_node:main",
        ],
    },
)
