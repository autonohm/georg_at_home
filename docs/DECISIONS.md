# Decisions

Architecture decisions of branch `taskmanager_rai`. Newest first.
Each entry: **context – options – decision – consequences**.
Decisions of the earlier branch `pkg_task_manager_burr` are in that branch's `docs/DECISIONS.md`;
entries are copied here when their code is taken over.

## D2 – What is taken from `pkg_task_manager_burr` (P0, 2026-12-06)

- **Context:** Burr has a working simulation, profiles, interfaces and mocks, but its brain (Burr
  state machine, task catalog, own LLM planner, Lichtblick panel) is what RAI replaces.
- **Options:** (a) start from Burr and swap the brain; (b) start from `integrate/pib-backend` and
  take Burr's infrastructure package by package.
- **Decision:** (b), as the plan says. Taken: `pkg_sim`, `georg_sim_msgs`, `pkg_pib_model`,
  worlds, `projectctl` profiles, `pkg_interfaces` layout, `pkg_pib_bridge`, mocks, the
  matching tests, the macOS pixi environment. Not taken: Burr engine, catalog, planner,
  `pkg_llm`, Lichtblick panel, decision replay. List: [rai/INVENTORY.md](rai/INVENTORY.md) §7.
- **Consequences:** the task loop from `integrate` (with `If`/`Wait`/`Remember` and the
  priority rules the team uses) stays the `missions` mode; every taken file arrives in its own
  "move" commit, adaptations follow separately.

## D1 – Branch base and push target (P0, 2026-12-06)

- **Context:** `taskmanager_rai` is created from `origin/integrate/pib-backend`; git sets the
  source branch as upstream, so a plain `git push` would go to `integrate/pib-backend`.
- **Decision:** upstream removed (`git branch --unset-upstream`); pushes only as
  `git push -u origin taskmanager_rai`.
- **Consequences:** `integrate/*`, `main` and `pkg_*` cannot be changed by accident.
