# pkg_eval

Evaluation rig: Georg's agent on rai_bench cases (fake world, several Ollama models) and on sim scenarios at night.

Owner: Lenny Kossyk · Status: sim (rai_bench, night run); replay of failed runs: pkg_replay

## Flow
Question: das ist nochmal erklären weil das soll ja mit dem RAI pln ja weg bzw. was nutzen wir davon wirklich von rai und was kann rai bench überhaupt und was ist custom von uns und alles ? Bräuchte man nicht vorallem sowas wie Misssions aber halt eben für die sim wie person kommt rein und alles (interessant wäre auch KI krierte bench_aufgaebn ) aber immer wieder sebe für vergleichbarkeit aber wäre ja interessant je nach wie roboter frägt antwortet man ja auch andrs so ? 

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
  class FakeTasks {
    state : Any
    world
    run(task: Any) bool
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
  FakeWorld --o FakeTasks : world
```
<!-- diagram:end -->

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

| Name | Type | Default | Meaning |
|---|---|---|---|
| `bench.models` | list | `["qwen3:8b", "llama3.1:8b"]` | Ollama models to compare (`--models`) |
| `bench.repeats` | int | 3 | runs of all cases per model (`--repeats`) |
| `bench.cases_file` | str | `bench_cases.yaml` | cases in the config folder |

## Run

```bash
docker compose -p georg -f compose.yaml --profile eval run --rm evaluation ros2 run evaluation bench_run --out /results/bench
docker compose -p georg -f compose.yaml --profile eval up evaluation   # view on http://localhost:8501
packages/pkg_eval/night.bash [results/<date>/night] [repeats]   # sim stack, ~1 h for 5 x 10
```
