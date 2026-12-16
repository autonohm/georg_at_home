#!/usr/bin/env python3
"""Probe for the P6 gate: RAI agent instructions in the sim, checked by tool calls and motion.

- CASES: instruction, expected outcome and a check of the task sequence
- run_case: instruct, follow mission_status, speech and true speed until the run ends
- check_modes: instruct only in mode agent, start_mission only in mode missions
- run_cancel: cancel_mission while the agent drives; Georg must stand still
"""

import json
import time
from pathlib import Path

from georg_task_manager_msgs.srv import CancelMission, Instruct, SetMode, StartMission

from mission_watcher import Watcher
from motion_samples import standstill_s

PROOF = Path("/proof")
RUN_TIMEOUT_S = 420.0  # LLM load (~45 s) plus a drive with recovery (REVIEW N2)
STILL_MPS = 0.02
MOVING_MPS = 0.05
CANCEL_WATCH_S = 10.0
SEEING = {"Detect", "LookAround"}  # either tool lets Georg see what is at a place


def _drives(tasks: list[str]) -> list[str]:
    return [task for task in tasks if task.startswith("NavigatePlace(")]


# door first: from the start spot the narrow way around the dining table fails (REVIEW N2,
# results/2026-12-09/p6_agent); from Eingang Nav2 reaches Esstisch (P2 tour)
CASES = {  # name: (instruction, outcome, check of the task names in order)
    "door": (
        "Begrüß den Gast an der Tür",
        "succeeded",
        lambda t: _drives(t)[:1] == ["NavigatePlace(Eingang)"] and "Speak" in t,
    ),
    "table": (
        "Fahr zum Tisch und sag, was du siehst",
        "succeeded",
        lambda t: (
            _drives(t)[:1]
            and "tisch" in _drives(t)[0].lower()
            and bool(SEEING & set(t))
            and "Speak" in t
        ),
    ),
    "bathroom": ("Fahr ins Bad", "failed", lambda t: not _drives(t)),
}


def instruct(watcher: Watcher, text: str) -> tuple[bool, int, float]:
    """Sends an instruction.

    Args:
        watcher: Running watcher.
        text: Instruction.

    Returns:
        accepted, index of the first new status and the start time.
    """
    since, start = len(watcher.statuses), time.time()
    response = watcher.call(Instruct, "instruct", Instruct.Request(text=text))
    # a repeated call after a lost answer finds the run already active
    return response.accepted or "active" in response.reason, since, start


def run_case(watcher: Watcher, name: str) -> dict:
    """Runs one case and checks it.

    Args:
        watcher: Running watcher in mode agent.
        name: Key of CASES.

    Returns:
        What happened, with ok.
    """
    text, expected, check = CASES[name]
    accepted, since, start = instruct(watcher, text)
    outcome = watcher.outcome("agent", since, RUN_TIMEOUT_S) if accepted else None
    statuses = [s for s in watcher.statuses[since:] if s.mission_id == "agent"]
    tasks = [s.current_task for s in statuses if s.current_task != "Idle"]
    speeds = [v for t, v in watcher.recorder.truth if t > start]
    moved = max(speeds, default=0.0)
    ok = outcome == expected and bool(check(tasks))
    if not _drives(tasks):
        ok = ok and moved < STILL_MPS
    return {
        "case": name,
        "instruction": text,
        "accepted": accepted,
        "outcome": outcome,
        "message": statuses[-1].message if statuses else "",
        "tasks": tasks,
        "max_speed_mps": round(moved, 3),
        "duration_s": round(time.time() - start, 1),
        "ok": ok,
    }


def check_modes(watcher: Watcher) -> dict:
    """Checks the mode rules on the idle task manager and ends in mode agent.

    Args:
        watcher: Running watcher, task manager in mode missions.

    Returns:
        The answers, with ok.
    """
    in_missions = watcher.call(Instruct, "instruct", Instruct.Request(text="Sag Hallo"))
    switched = watcher.call(SetMode, "task_manager/set_mode", SetMode.Request(mode="agent"))
    start = watcher.call(StartMission, "start_mission", StartMission.Request(mission_id="greeting"))
    result = {
        "instruct_in_missions": in_missions.reason,
        "set_mode_agent": switched.mode,
        "start_mission_in_agent": start.reason,
    }
    result["ok"] = not in_missions.accepted and switched.accepted and not start.accepted
    return result


def run_cancel(watcher: Watcher) -> dict:
    """Cancels an agent run while Georg drives.

    Args:
        watcher: Running watcher in mode agent.

    Returns:
        Outcome, standstill time and the speed after it, with ok.
    """
    # any long drive will do; the bedroom is often not mapped yet (REVIEW N24)
    accepted, since, start = instruct(watcher, "Fahr zum Sofa")
    end = start + RUN_TIMEOUT_S
    while not any(v > MOVING_MPS for t, v in watcher.recorder.truth[-5:] if t > start):
        assert time.time() < end, "Georg never drove"
        time.sleep(0.05)
    busy = watcher.call(SetMode, "task_manager/set_mode", SetMode.Request(mode="missions"))
    t0 = time.time()
    cancel = watcher.call(CancelMission, "cancel_mission", CancelMission.Request())
    outcome = watcher.outcome("agent", since, CANCEL_WATCH_S)
    time.sleep(CANCEL_WATCH_S)
    stop_s = standstill_s(watcher.recorder.truth, t0)
    quiet = [v for t, v in watcher.recorder.truth if stop_s is not None and t > t0 + stop_s]
    result = {
        "accepted": accepted,
        "set_mode_while_running": busy.reason,
        "cancel_accepted": cancel.accepted,
        "outcome": outcome,
        "standstill_s": stop_s,
        "max_speed_after_standstill_mps": max(quiet, default=None),
    }
    result["ok"] = (
        accepted
        and not busy.accepted
        and outcome == "aborted"
        and stop_s is not None
        and max(quiet, default=1.0) < STILL_MPS
    )
    return result


def main() -> None:
    """Runs the mode check, every case and the cancel; writes p6_agent.json.

    Raises:
        SystemExit: 1 if anything failed.
    """
    watcher = Watcher()
    try:
        report = {"modes": check_modes(watcher)}
        report["cases"] = [run_case(watcher, name) for name in CASES]
        report["cancel"] = run_cancel(watcher)
        report["spoken"] = list(watcher.spoken)
    finally:
        watcher.close()
    parts = [report["modes"], report["cancel"], *report["cases"]]
    report["ok"] = all(part["ok"] for part in parts)
    (PROOF / "p6_agent.json").write_text(json.dumps(report, indent=2, ensure_ascii=False))
    raise SystemExit(0 if report["ok"] else 1)


if __name__ == "__main__":
    main()
