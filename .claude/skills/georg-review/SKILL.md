---
name: georg-review
description: Use when reviewing code in the Georg repo – a package, a branch, a commit range or someone else's changes – or when taking stock of the whole repo (status, open issues, what blocks the merge, a new plan).
---

# Georg Review

A review reads and reports – it never repairs. AGENTS.md is the rulebook it checks against;
this skill does not repeat AGENTS.md and never changes it. Answer in the user's language.

| Request | Mode |
|---|---|
| "review pkg_x", "go through the commits", "check branch y" | Package review |
| "where do we stand", "what is open", "inventory", "new plan" | Inventory |

## Package review

Order: 1. foreign packages (README `Owner:` is not the user) → 2. moved packages → 3. topics
still open in `REVIEW.md` → 4. the rest. Base: the start of the integration named at the top of
`COMMIT_REVIEW.md` (`f94bc5d`) unless the user names another.

1. **Final state, not commit by commit.** `git diff -M --stat <base>..HEAD -- packages/pkg_x/`.
   Lines marked `R100` are pure moves – skip them, review only real changes.
   Commits are only the timeline:
   `git log --format="%h %an %ad %s" --date=short <base>..HEAD -- packages/pkg_x/`.
2. **Check against AGENTS.md** §3 (core without Georg), §5–§7 (layout, limits), §8 (ROS rules),
   §9 (Docker), §10 (tests, proof).
   **Dead code:** follow `ln-626-dead-code-pruning-auditor` on `packages/pkg_x/` (unused,
   unreachable, commented-out, old shims), then the rule in "Dead code" below.
3. **Report in exactly this shape**, every package:

   ````
   ### pkg_x · Owner <name> · +A/−B in N files (M pure moves)
   ```diff
   <the real hunks behind each finding>
   ```
   - B|F|S|I · finding · path:line
   Verdict: accept / ask owner / send back
   ````

   At most 5 lines of text besides the diff. Art: **B** blocker · **F** missing function ·
   **S** polish · **I** idea.
4. **Record.** Tick the reviewed files in `COMMIT_REVIEW.md` – a file counts once, however many
   commits touched it; files changed after the list was made get a new row. Notes for the owner under
   "An das Team"; each finding as one row in the `PLAN.md` list with Stand **offen**. When the
   user decides a fix, set it to **beschlossen** – fixes are done at the end, not during review.

## Inventory

1. **Collect, repair nothing:** `PLAN.md`, open O/Q rows in `REVIEW.md`, `COMMIT_REVIEW.md`
   (open commits, "An das Team"), GitHub issues
   (`curl -s "https://api.github.com/repos/autonohm/georg_at_home/issues?state=open&per_page=100"`),
   `grep -rn TODO packages`, `Owner:`/`Status:` lines of every README, the "Überblick" in `README.md`,
   dead code per package with `ln-626-dead-code-pruning-auditor` (see "Dead code").
2. **System map** in `PLAN.md`: one row per area of `scripts/overview.yaml`, plus "Roboter" and
   "Repo und Team". Columns: Ziel · Ampel · größtes Risiko · nächster Meilenstein.
   Ampel: 🟢 sim and robot · 🟡 sim only or workaround · 🔴 blocked · ⚪ not looked at.
3. **One list** in `PLAN.md`: Nr · Teilsystem · Art (B/F/S/I) · Stand (offen/beschlossen) · Was ·
   Quelle. Blockers first.
4. **Stop and ask for the goal** (next demo or competition). Prioritising is the user's step.

## Dead code

`ln-626` reports only. Before a finding counts, check it is really unused: entry points in
`setup.py`, launch files, `validate/`, compose `command:` and other packages (`grep -rn <name>
packages`). Each finding is one **S** row in `PLAN.md` (action `DELETE_DEAD_CODE` …), never a
report file – skip its `.hex-skills/` report and JSON summary (AGENTS §1.8). The hex-graph/hex-line
MCP tools are not installed: use Read/Grep/Bash and `ruff check --select F401,F841`.

## Hard rules

- No delete, push, merge or PR during a review. Ask first – one action per question, naming the
  action and its target ("Delete branch sva/p1 on GitHub?"). A "yes" to a bundled question is
  not a yes to deleting.
- "Works" only with the sim command and the MCAP; otherwise write "unit-tested only".
  `sim2d` and `simmj` collide as a circle r = 0.2 m – a green gate says nothing about Georg's
  real outline.
- A finding in someone else's package goes to its owner, not into a fix.

## Common mistakes

| Mistake | Instead |
|---|---|
| Walking 200 commits one by one | Final state per package, commits as timeline |
| Summary without the diff | Show the hunks |
| Long report | ≤ 5 lines + diff |
| Fixing what you found | Row in `PLAN.md`; the owner decides |
| Reading moved files as new code | `git diff -M`, skip `R100` |
