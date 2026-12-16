"""Install the simulator nodes and launch configuration."""

from glob import glob

from setuptools import find_packages, setup

PACKAGE_NAME = "georg_sim"

setup(
    name=PACKAGE_NAME,
    version="0.1.0",
    packages=find_packages(exclude=["test"]),
    data_files=[
        ("share/ament_index/resource_index/packages", ["resource/" + PACKAGE_NAME]),
        ("share/" + PACKAGE_NAME, ["package.xml"]),
        ("share/georg_sim/config", glob("config/*.yaml")),
        ("share/georg_sim/launch", glob("launch/*.launch.py")),
    ],
    install_requires=["setuptools"],
    zip_safe=True,
    maintainer="Lenny Kossyk",
    maintainer_email="271824205+lennykossyk@users.noreply.github.com",
    description="2D simulator of Georg: cmd_vel in, odom/scan/tf out",
    license="Apache-2.0",
    extras_require={"test": ["pytest"]},
    entry_points={
        "console_scripts": [
            "sim2d = georg_sim.sim2d_node:main",
            "simmj = georg_sim.simmj_node:main",
            "sim_camera = georg_sim.camera_node:main",
            "sim_perception = georg_sim.perception_node:main",
            "sim_objects = georg_sim.objects_node:main",
            "fake_pib_backend = georg_sim.fake_pib_backend_node:main",
        ],
    },
)
