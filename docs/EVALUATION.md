# Evaluation

How to run the evaluation tasks, the expert set, real-project tasks mined from your own commits and the behaviour
scenarios. Moved here from the README. Run from the repo root so the patched package is imported.

```
~/.local/share/uv/tools/aider-chat/bin/python -m evals.run_evals [--tasks fix-discount,find-the-bug] [--model M]
```

Runs the tasks in `evals/tasks.py` in temporary repos through the `aider-agent` entry point (so the model settings in
`~/.aider.agent.model.settings.yml` apply, as in real use) with `--yes-always` (edits approved, commands not) and
writes one JSON line per task to `evals/results/`, plus a summary: success rate, rounds, calls, time, tokens.
`--sandbox` adds a sandbox config allowing python and pytest, so the agent can run its own checks.
`--set hard` (or `all`) selects the harder tasks in `evals/tasks_hard.py`; `--repeat N` runs each task N times and
reports a pass rate per task.

`--set expert` runs the eight tasks under `evals/expert/`, written because the hard set saturated: a specified
evaluator with error positions, a command line tool built from a README, three reported bugs behind passing tests,
a module split that must delete the old file, a circular import hiding two more faults, four precise edits among
forty near-identical functions, a signature change across every caller, and a quadratic function that must become
fast with identical output. Each folder holds `prompt.txt`, the starting `project/`, a hidden `check.py` and a
reference `solution/`; `tests/test_expert_tasks.py` proves every check fails on the project and passes on the
solution. Run it with `--sandbox --timeout 2400`: the tasks need commands, and a local model needs the time.

A long run does not have to finish in one go. Every result is written as soon as its task ends, so a run can be
stopped at any time; `--resume evals/results/<stamp>.jsonl` continues it, skipping the tasks already in that file
and appending the rest. `--tasks a,b` with `--resume` runs chosen tasks one at a time into the same file.
`--after-timeout 'COMMAND'` runs a shell command after any task that used its whole time limit; use it to restart
the model server, which otherwise keeps generating the killed task's last request and starves the next task.

Real-project tasks come from your own bug-fix commits:

```
python -m evals.mine_real_tasks --repo ~/path/to/repo --python /path/to/its/python   # writes evals/real/<repo>.json
python -m evals.run_evals --real evals/real/<repo>.json --sandbox
```

The task project has no git history and the fix's non-test changes undone, so the agent cannot read the answer;
the check runs the fix's tests and requires them to be unchanged.

Behaviour scenarios check how the agent works, not only whether it passes: planning, re-testing after a failure,
and a stopped service.

```
python -m evals.run_scenarios [--model M] [--repeat 3]       # writes evals/results/scenarios-<time>/
python -m evals.compare_models --run 27B:hard:<stamp> --scenarios 27B:evals/results/scenarios-<time>
```

Each run is scored on order (plan, inspect, test, verify), what followed each failed call, success judged from the
project, time and tokens. `scripts/coder_next_server.sh start|stop|status` swaps the 8080 and 8083 servers for
Coder-Next on 8084 (64 GB Mac only).
