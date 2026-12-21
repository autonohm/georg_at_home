# pkg_eval

Compares agent tool calls across Ollama models and tests complete tasks in simulation.

Owner: Lenny Kossyk · Status: sim and model benchmarks

- **Model comparison** · Georg supplies a fake world and [test cases](evaluation/config/bench_cases.yaml). `rai_bench` runs and scores calls and displays results.
- **Night run** · [night.bash](night.bash) repeats [scenarios](evaluation/config/scenarios.yaml) in the sim. [Replay](../pkg_replay/README.md) helps inspect failures.

## Flow

```mermaid
flowchart LR
    C[config/bench_cases.yaml] --> R(bench_run)
    W[/maps world file/] --> R
    R -->|tool calls| L[Ollama models]
    R --> O[/results/bench/run_*/tool_calling_agent/model/repeat/results.csv/]
    O --> V(rai_bench Streamlit view :8501)
    S[config/scenarios.yaml] --> N(scenario_run, night.bash)
    N -->|sim/set_world, instruct| K[sim stack]
    N --> Q[/results/date/night: scenarios.csv, failed MCAP/]
```

## Classes

<details>
<summary>Show class diagram</summary>

<!-- diagram:start -->
```mermaid
classDiagram
  class BenchCase {
    calls : tuple[ExpectedCall, ...]
    complexity : str
    extra_calls : int
    instruction : str
  }
  class ExpectedCall {
    args : dict
    free : tuple[str, ...]
    tool : str
  }
  class FakeGeorg {
    state
    world
    drive(pose: tuple[float, float, float]) bool
    gesture(_gesture: str, _side: str, _mode: str) bool
    listen(_wait_s: float) str
    now_s() float
    refusal_since(_start_s: float) str
    speak(_text: str, _language: str) bool
    spin(_angle_rad: float) bool
    wait(_seconds: float) bool
  }
  class FakePerception {
    world
    detect() list[SeenObject]
    list_objects(class_ids: tuple[str, ...]) list[SeenObject]
    locate(class_id: str) SeenObject | None
  }
  class FakeWorld {
    looks : int
    memory : dict[Thing, int]
    position : tuple[float, float]
    things : list[Thing]
    view_radius_m : float
    drive_to(position: tuple[float, float]) None
    in_view() list[Thing]
    look() int
    recall(class_ids: tuple[str, ...]) list[tuple[Thing, int]]
  }
  class GeorgTask {
    available_tools : list[BaseTool]
    case
    complexity : str
    optional_tool_calls_number : int
    type : str
    get_base_prompt() str
    get_prompt() str
    get_system_prompt() str
  }
  class ParsedArgsSubTask {
    tools : dict[str, BaseTool]
    validate(tool_call: Any) bool
  }
  class RunFacts {
    final_xy : tuple[float, float]
    max_speed_mps : float
    outcome : str
    said : str
  }
  class Scenario {
    instruction : str
    name : str
    object_jitter_m : float
    start_jitter_m : float
    success : dict
    timeout_s : float
  }
  class Thing {
    class_id : str
    x : float
    y : float
  }
  class Verdict {
    ok : bool
    reason : str
  }
  FakeWorld --> Thing : memory
  BenchCase --o GeorgTask : case
  FakeWorld --o FakeGeorg : world
  FakeWorld --o FakePerception : world
```
<!-- diagram:end -->

</details>

## Interfaces

| Name | Type | Direction | Content |
|---|---|---|---|
| `config/bench_cases.yaml` | YAML | in | instruction → expected tool calls (exact and free arguments) |
| task manager `config/params.yaml` | YAML | in | Ollama URL, world file, object classes, reasoning |
| `results/bench/run_*/…/results.csv` | rai_bench CSV | out | score, time and errors per case |
| `config/scenarios.yaml` | YAML | in | sim scenarios: instruction, jitter, success condition |
| `sim/set_world`, `instruct`, `perception/forget` | String, `Instruct`, `Trigger` | out | night run: world variant, instruction, empty memory |
| `results/<date>/night/` | CSV, JSON, MCAP | out | one row per run, pass rate per scenario, snapshot of failed runs |

## Parameters

| [params.yaml](evaluation/config/params.yaml) | Type | Default | Meaning |
|---|---|---|---|
| `bench.models` | list | `["qwen3:8b", "llama3.1:8b"]` | Ollama models to compare (`--models`) |
| `bench.repeats` | int | 3 | runs of all cases per model (`--repeats`) |
| `bench.cases_file` | str | `bench_cases.yaml` | cases in the config folder |

## Run

The first two commands use sim domain 30 and a running Ollama host. The last starts the independent night run.

```bash
ROS_DOMAIN_ID=30 PIB_BACKEND_DOMAIN_ID=30 GEORG_SIM_MODE=true docker compose -f compose.yaml --profile eval run --rm evaluation ros2 run evaluation bench_run --out /results/bench
ROS_DOMAIN_ID=30 PIB_BACKEND_DOMAIN_ID=30 GEORG_SIM_MODE=true docker compose -f compose.yaml --profile eval up evaluation   # view on http://localhost:8501
packages/pkg_eval/night.bash   # optional arguments: new output directory and repeat count (default 10)
```
