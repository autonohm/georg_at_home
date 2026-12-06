# Changelog – branch `taskmanager_rai`

One section per phase, newest first. Commit links point to
`https://github.com/autonohm/georg_at_home/commit/<hash>`.
Undo a whole phase: `git revert --no-edit rai-p(N-1)..rai-pN` (creates revert commits, no force push).

## P0 – Inventory (tag `rai-p0`)

**What:** no code change. Work plan, inventory of the base commit and of the Burr templates,
first decisions and open issues.

| Commit | Change |
| --- | --- |
| [3309c25](https://github.com/autonohm/georg_at_home/commit/3309c25) | `docs/rai/PLAN.md` – the work plan |
| [b2c98e0](https://github.com/autonohm/georg_at_home/commit/b2c98e0) | `docs/rai/INVENTORY.md` – tasks, missions, interfaces, target modules, templates |
| [dc2e831](https://github.com/autonohm/georg_at_home/commit/dc2e831) | `docs/DECISIONS.md` (D1, D2), `docs/OPEN_ISSUES.md` (E1–E2, T1–T7, G1, S1–S2) |

**Why:** the plan requires a complete picture before code moves; several bugs were found on the
way (OPEN_ISSUES T1–T4, G1).

**Tested:** documentation only. The P0 gate "unchanged state starts in profile `sim`" cannot be
met: the base commit has no `sim` profile and no simulator (INVENTORY §8). The first sim start
is the P2 gate.

**Undo:** `git revert --no-edit f94bc5d..rai-p0`.
