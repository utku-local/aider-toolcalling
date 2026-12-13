# Code map

What each module of the patched `aider` package and the evaluation harness does. Moved here from the README.

| Path | Purpose |
|---|---|
| `aider/native_toolcalling.py` | Tool registry, execution and tool result messages |
| `aider/native_tool_loop.py` | Pure helpers for one tool round |
| `aider/native_tool_calls.py` | Normalizes tool calls from any response shape |
| `aider/native_tool_schema.py` | Validates tool arguments against their JSON schema |
| `aider/native_tool_stream.py` | Assembles streamed tool-call fragments |
| `aider/native_tools_builtin.py` | Read-only `read_file` / `list_files` tools |
| `aider/coders/native_tool_rounds.py` | Drives the tool loop for a Coder |
| `aider/coders/agent_coder.py`, `agent_prompts.py` | Agent chat mode |
| `aider/coders/native_tool_setup.py` | Builds the tool registry and approvals for a Coder |
| `aider/native_tool_context.py` | Context and permission levels shared by the tools |
| `aider/native_tools_search.py`, `native_tools_edit.py`, `native_tools_shell.py` | Search, edit and shell tools |
| `aider/native_tools_files.py` | `delete_file` and `move_file` |
| `aider/models.py`, `aider/coders/base_coder.py`, `aider/args.py`, `aider/main.py` | Small hooks into upstream Aider |
| `aider/native_tool_ledger.py`, `native_working_state.py` | Operation ledger and the working state built from it |
| `aider/native_command_policy.py`, `coders/native_agent_config.py` | Command policy and `.aider-agent.json` |
| `aider/native_command_shape.py` | Lists, quoted newlines and here-documents the policy judges part by part |
| `aider/native_status_tail.py` | Drops a trailing `; echo "exit: $?"`, `&& echo OK` or `\|\| true`, so run_command reports the real exit code |
| `aider/native_tools_git.py`, `native_todo.py`, `native_snapshots.py`, `native_undo.py` | Git tool, task list, snapshots and `/undo-agent` |
| `aider/native_sandbox.py`, `native_tools_background.py`, `native_tools_fetch.py` | Sandbox, background commands, `fetch_url` |
| `aider/native_environment.py` | What the agent is told about its command environment, and hints on connection errors |
| `aider/native_task_gates.py` | Plan-first and verify-before-finishing checks, read from the operation ledger |
| `aider/native_subtask_report.py`, `native_failure_streak.py` | What a `task` sub-agent really ran, and the note for commands failing with one repeated error |
| `aider/native_length_cut.py` | Sends back a reply cut off at the output limit instead of ending the request |
| `aider/native_request_timeout.py` | The agent's request timeout and the rule that a timed-out request is not re-sent |
| `evals/scenarios.py`, `scenario_scoring.py`, `run_scenarios.py`, `compare_models.py` | Behaviour scenarios, their scoring, runner and model comparison |
| `aider/coders/native_session.py`, `aider/agent_main.py`, `pyproject.toml` | Session save and `--resume`, the `aider-agent` command, packaging |
| `aider/native_tool_compaction.py`, `native_tool_summary.py` | History compaction and one-line result summaries |
| `evals/` | Evaluation tasks (basic, hard, expert, mined from real commits), metrics and runner |
| `evals/expert/`, `evals/tasks_expert.py` | Expert task fixtures (prompt, project, hidden check, reference solution) and their loader |
| `maintenance/import_upstream.py`, `upstream_deps.py` | Import of a new upstream Aider release and its dependency pins (`docs/UPSTREAM.md`) |
| `tests/` | Unit and mocked end-to-end tests |
