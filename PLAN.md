# 
---

# Plan: Agent auf RAI – Meilenstein 1 (Gedächtnis, Zustand, HRI)

> **Für Agenten:** Mit superpowers:subagent-driven-development oder superpowers:executing-plans
> Aufgabe für Aufgabe abarbeiten. Schritte als Checkboxen.

**Ziel.** Georgs Agent merkt sich die letzten Aufträge, kennt in jeder Runde seinen Zustand und
nimmt Aufträge über RAIs HRI-Schnittstelle an (`/from_human` → `/to_human`). `/instruct` entfällt.

**Aufbau.** RAI liefert den Graphen (`create_state_based_runnable`) und das Nachrichtenformat
(`rai_interfaces/msg/HRIMessage`). Eigen bleiben die Schleife `AgentRun` (Abbruch, `finish`,
`mission_status`), die engen Tools mit `agent_writable`/`agent_forbidden` und `pkg_safety`.
RAIs `StateBasedAgent`-Klasse wird **nicht** genommen: Abbruch und Laufende hängen dort an
privaten Methoden (`_run_agent`, `_interrupt_agent_and_run`).

**Versionen.** ROS 2 Jazzy · `rai-core==2.14.1` · `ros-jazzy-rai-interfaces` 0.3.0 (apt)

**Entscheidung (Lenny, 19.12.):** Keine Übergangs-Adapter. `/instruct` und `Instruct.srv` werden
gelöscht; alle Nutzer ziehen auf `/from_human` um.

## Feste Vorgaben

- `core_*.py` ohne rclpy (AGENTS §3); jede Funktion mit Test daneben.
- Gedächtnis: `agent_history_runs` (int, Standard 3; Thor mit ≥ 35B: höher) ganze Aufträge.
  Gekürzt wird nur um ganze Aufträge, nie mitten in Tool-Aufruf/-Antwort.
- Gedächtnis leeren bei `task_manager/set_mode` und bei neuer Welt auf `sim/world`.
- Zustand pro Runde: Pose (x, y, Gierwinkel) und nächster bekannter Ort; ohne SLAM „unbekannt“.
  Zustandsnachrichten kommen **nicht** ins Gedächtnis.
- Auftrag abgelehnt (falscher Modus, beschäftigt, leer) → Grund als HRI-Antwort auf `/to_human`.

## Was jeder Test übersieht (Review Focus)

1. Zweiter Auftrag kommt, während der erste läuft → abgelehnt, Antwort „beschäftigt“, Gedächtnis unverändert.
2. Lauf bricht ab (Abbruch, Schrittlimit, LLM-Fehler) → Auftrag kommt trotzdem ins Gedächtnis, mit Ergebnistext.
3. Weltwechsel mitten im Lauf → Gedächtnis wird nach dem Lauf leer, nicht davor.
4. Sehr lange Tool-Ausgaben (ListObjects mit vielen Objekten) → Kürzung bleibt bei ganzen Aufträgen.
5. HRIMessage ohne Text (nur Bild/Audio) → abgelehnt als „leerer Auftrag“.

## Aufgaben

### 1: `rai_interfaces` in Task-Manager- und Bridge-Image
**Dateien:** `packages/pkg_task_manager/Dockerfile`, `packages/pkg_viz/Dockerfile` (Stage `foxglove_bridge`)
- [ ] `ros-jazzy-rai-interfaces` zu den apt-Paketen beider Stages.
- [ ] Prüfen: `docker exec task_manager python3 -c "from rai_interfaces.msg import HRIMessage"` läuft;
      `ros2 interface show rai_interfaces/msg/HRIMessage` in `foxglove_bridge` zeigt das Feld `text`.
- [ ] Commit `build(task_manager): rai_interfaces for RAI's HRI messages` (+ `build(viz)`).

### 2: Gedächtnis als reine Logik
**Dateien:** neu `task_manager/core_agent_memory.py`, `test_core_agent_memory.py`
**Liefert:** `class AgentMemory(max_runs: int)` mit `messages() -> list[BaseMessage]`,
`add_run(messages: list[BaseMessage]) -> None`, `clear() -> None`;
`STATE_KEY = "georg_state"` (Kennzeichen in `additional_kwargs` für Zustandsnachrichten).
- [ ] Tests: `test_keeps_only_the_last_runs` (max_runs=2, drei Läufe → erster fehlt ganz);
      `test_drops_system_and_state_messages` (SystemMessage und Nachricht mit `STATE_KEY` fehlen);
      `test_run_is_kept_whole` (AI-Nachricht mit tool_calls und ToolMessage bleiben zusammen);
      `test_clear_forgets_everything`; `test_failed_run_is_kept` (Review Focus 2).
- [ ] Rot sehen, umsetzen, grün sehen, Commit `feat(task_manager): agent memory of whole runs`.

### 3: Zustand pro Runde
**Dateien:** `task_manager/core_agent_memory.py` (+ Test)
**Liefert:** `state_messages(pose: tuple[float, float, float] | None, place: str) -> dict[str, HumanMessage]`
mit `STATE_KEY` gesetzt; Ort aus `core_places.nearest_place`.
- [ ] Tests: Pose und Ort im Text; `None` → „Position unbekannt“; `STATE_KEY` gesetzt.
- [ ] Commit `feat(task_manager): robot state in every agent round`.

### 4: `AgentRun` auf RAIs State-Graphen mit Gedächtnis
**Dateien:** `task_manager/agent_run.py:79-118`, `task_manager/agent_mode.py:14,178`,
`config/params.yaml` (`agent_history_runs: 3`), `test_agent.py`
**Verbraucht:** Aufgabe 2 und 3.
- [ ] `create_react_runnable` → `create_state_based_runnable(llm, tools, prompt, state_retriever)`;
      `state_retriever` baut `state_messages` aus `robot.state.map_pose`.
- [ ] `_stream` startet mit `memory.messages() + [HumanMessage(text)]`, ruft danach
      `memory.add_run(messages)` – auch bei Abbruch und Fehler.
- [ ] `on_set_mode` und neue Welt auf `sim/world` (latched) → `memory.clear()`; während eines
      Laufs erst nach dessen Ende (Review Focus 3).
- [ ] Test in `test_agent.py`: zweiter Lauf bekommt die Nachrichten des ersten (Fake-LLM wie dort üblich).
- [ ] Commit `feat(task_manager): agent remembers earlier instructions`.

### 5: Aufträge über HRI statt `/instruct`
**Dateien:** `task_manager/agent_mode.py:72-108,126-140`; löschen
`pkg_interfaces/georg_task_manager_msgs/srv/Instruct.srv` (+ CMakeLists-Eintrag)
- [ ] Subscription `/from_human` (`rai_interfaces/msg/HRIMessage`, reliable), Publisher `/to_human`
      (gleicher Typ) am vorhandenen Node – kein zweiter Node, kein `ROS2HRIConnector`.
- [ ] `refuse_instruction` bleibt; Grund bzw. Endergebnis des Laufs als HRIMessage auf `/to_human`.
- [ ] Test: Ablehnung „beschäftigt“ (Review Focus 1) und leerer Text (Review Focus 5).
- [ ] Commit `feat(task_manager)!: instructions over RAI HRI, /instruct removed`.

### 6: Nutzer umziehen
**Dateien:** `pkg_eval/scenario_run.py:103`, `pkg_task_manager/validate/check_agent.py:53-115`,
`validate/check_find.py:60`, `validate/mission_watcher.py` (neu: `say(text)` sendet HRIMessage,
`answers` sammelt `/to_human`), Layouts `pkg_viz/config/lichtblick_layout.json` und
`config/layouts/agent.json` (CallService `/instruct` → Publish `/from_human`, dazu Panel
„Raw Messages“ auf `/to_human`), READMEs `README.md:57,160,167` und `pkg_task_manager/README.md`
(Diagramm mit `scripts/update_readme_diagram.py`, Übersicht mit `scripts/update_overview.py`).
- [ ] `check_agent.py`: der Fall „instruct im Modus missions“ prüft jetzt die Antwort auf `/to_human`.
- [ ] `pre-commit run --files <geänderte Dateien>`.
- [ ] Commits je Paket: `refactor(eval)`, `test(task_manager)`, `feat(viz)`, `docs(task_manager)`.

### 7: Nachweis in der Sim
**Dateien:** neu `pkg_task_manager/validate/check_agent_memory.py`
- [ ] Modus `agent`; „Fahr in die Küche“; warten auf Erfolg; „Fahr zum Start und dann nochmal dahin“.
      Erwartet: zwei `navigate_to_pose`-Ziele in der Küche, beide Läufe `SUCCEEDED`.
- [ ] Aufnahme: `results/2026-12-19/agent_memory_followup.mcap` (nur dieser Lauf).
- [ ] `check_agent.py` und `pkg_eval` einmal laufen lassen: keine Verschlechterung.

## Spätere Meilensteine (nicht Teil dieses Plans)

2. RAIs `Nav2Toolkit`/`GetCurrentPoseTool` statt eigener Fahr-Tools; eigene Tools als `BaseROS2Tool`.
3. `pib_bridge` spricht HRI (ASR → `/from_human`, `/to_human` → Sprechen); `rai_whoami` für den Prompt; Tracing (`config.toml`).
4. `rai_perception` (GroundingDINO) als Zusatz-Tool neben YOLO.
5. Skill-Tool für schwierige Handgriffe („Milch ins Glas“): Action mit Text-Auftrag an ein VLA-Modell
   (GR00T/Cosmos oder LeRobot) auf dem Thor; `pkg_safety` bleibt Schranke vor den Motoren.
