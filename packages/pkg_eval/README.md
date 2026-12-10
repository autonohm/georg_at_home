# pkg_eval

Evaluation rig: Georg's agent (real whoami and tools, fake world) on rai_bench cases, compared across Ollama models.

Owner: Lenny Kossyk · Status: in progress (P8: rai_bench done; sim scenarios, night run, replay open)

## Flow

```mermaid
flowchart LR
    C[config/bench_cases.yaml] --> R(bench_run)
    W[/maps world file/] --> R
    R -->|tool calls| L[Ollama models]
    R --> O[/results/bench/run_*/tool_calling_agent/model/repeat/results.csv/]
    O --> V(rai_bench Streamlit view :8501)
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
    type : str
    get_prompt() str
    get_system_prompt() str
  }
  class Thing {
    class_id : str
    x : float
    y : float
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
docker compose -p georg -f compose.yaml --profile eval run --rm evaluation bash -c "cd /ws/evaluation && pytest -q evaluation"
```
