#!/usr/bin/env python3
"""Runs the rai_bench tool calling benchmark with Georg's bench cases for several models.

Results go to <out>/<run>/tool_calling_agent/<model>/<repeat>/results.csv, the layout the
Streamlit view of rai_bench reads.

- main: reads cases, world and task manager parameters, runs every model and repeat
"""

import argparse
import datetime
from pathlib import Path

import yaml
from ament_index_python.packages import get_package_share_directory
from langchain_ollama import ChatOllama
from rai_bench.tool_calling_agent.benchmark import run_benchmark
from rai_bench.utils import define_benchmark_logger

from georg_task_manager.agent_places import Known, furniture_centres, places_from_world

from .bench_tasks import make_tasks
from .core import load_cases, things_from_world

BENCHMARK = "tool_calling_agent"  # folder name the rai_bench view expects
START_TYPE = "sim_start"  # world object where Georg stands at the start


def main() -> None:
    """Runs the benchmark; see --help."""
    config = Path(get_package_share_directory("evaluation")) / "config"
    bench = _read(config / "params.yaml")["bench"]
    manager_file = Path(get_package_share_directory("georg_task_manager")) / "config/params.yaml"
    manager = _read(manager_file)["task_manager"]["ros__parameters"]
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, required=True, help="experiments folder")
    parser.add_argument("--models", nargs="+", default=bench["models"])
    parser.add_argument("--repeats", type=int, default=bench["repeats"])
    parser.add_argument("--world", type=Path, default=Path(manager["world_file"]))
    args = parser.parse_args()

    world = _read(args.world)
    places = places_from_world(world)
    known = Known(places, tuple(manager["object_classes"]), furniture_centres(world, places))
    start = next(
        tuple(item["position"][:2])
        for item in world["objects"].values()
        if item["type"] == START_TYPE
    )
    cases = load_cases(_read(config / bench["cases_file"]))
    run_dir = args.out / f"run_{datetime.datetime.now():%Y-%m-%d_%H-%M-%S}" / BENCHMARK
    for model in args.models:
        llm = ChatOllama(
            model=model,
            base_url=manager["ollama_url"],
            temperature=0.0,
            reasoning=manager["llm_reasoning"],
        )
        for repeat in range(args.repeats):
            out = run_dir / model / str(repeat)
            tasks = make_tasks(cases, known, things_from_world(world), start)
            run_benchmark(llm, out, tasks, define_benchmark_logger(out))


def _read(path: Path) -> dict:
    with open(path, encoding="utf-8") as file:
        return yaml.safe_load(file)


if __name__ == "__main__":
    main()
