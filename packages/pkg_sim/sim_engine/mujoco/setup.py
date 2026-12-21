"""Install sim_engine_mujoco."""

from glob import glob

from setuptools import find_packages, setup

PACKAGE_NAME = "sim_engine_mujoco"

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
    description="Simulator engine: replaces the drive controller, lidars and pib motors (MuJoCo; sim2d until it goes)",
    license="Apache-2.0",
    extras_require={"test": ["pytest"]},
    entry_points={
        "console_scripts": [
            "sim2d = sim_engine_mujoco.sim2d_node:main",
            "mujoco = sim_engine_mujoco.mujoco_node:main",
            "sim_objects = sim_engine_mujoco.objects_node:main",
        ],
    },
)
