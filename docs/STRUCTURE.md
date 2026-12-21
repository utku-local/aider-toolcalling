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
| `aider/native_argument_repair.py`, `native_edit_match.py` | Repairs two unambiguous malformed argument shapes; finds an `edit_file` old_string exactly or ignoring trailing whitespace |
| `aider/native_file_state.py`, `native_sensitive.py` | Which files the agent has read (no blind or stale edits); files that usually hold secrets |
| `aider/native_documents.py`, `native_tools_spreadsheet.py`, `native_output_spill.py` | Notebooks, PDFs and binaries as text; `read_spreadsheet`; long tool output kept whole in a file with a preview |
| `aider/native_tools_ask.py`, `coders/native_user_io.py` | The `ask_user` tool; plan approval, plan notes and user replies through Aider's io |
| `aider/native_tools_websearch.py`, `native_web_policy.py` | `web_search`, and which web requests run without asking |
| `aider/native_root_cd.py`, `native_stream_guard.py`, `native_thinking.py` | Drops a leading `cd <root> &&`; trims a runaway repeated reply; turns a reasoning model's thinking on or off |
| `aider/native_loop_options.py`, `native_session_help.py` | Optional tool-loop behaviour in one bundle; the chat-mode commands told to the model |
| `aider/native_context_summary.py`, `coders/native_context.py` | Model-written summary that replaces old tool rounds when a request grows too long |
| `aider/native_hooks.py`, `coders/native_hook_setup.py` | User hooks around tool calls from `.aider-agent.json`, run after the user agrees |
| `aider/native_mcp_client.py`, `native_mcp_http.py`, `coders/native_mcp_setup.py` | MCP client over stdio and Streamable HTTP, and registering the servers' tools |
| `aider/native_mcp_oauth.py`, `native_mcp_oauth_flow.py` | MCP OAuth with PKCE: the pure steps and the I/O side (discovery, registration, browser, token store) |
| `aider/native_memory_skills.py` | Project memory and skills the agent can load |
| `aider/coders/native_rule_offer.py`, `coders/native_tool_log.py` | "Always allow this" offers for approved commands; the JSON Lines audit log of finished operations |
| `evals/scenarios.py`, `scenario_scoring.py`, `run_scenarios.py`, `compare_models.py` | Behaviour scenarios, their scoring, runner and model comparison |
| `aider/coders/native_session.py`, `aider/agent_main.py`, `pyproject.toml` | Session save and `--resume`, the `aider-agent` command, packaging |
| `aider/native_tool_compaction.py`, `native_tool_summary.py` | History compaction and one-line result summaries |
| `evals/` | Evaluation tasks (basic, hard, expert, mined from real commits), metrics and runner |
| `evals/run_evals.py`, `tasks_hard.py` | Eval runner (one JSON line per task) and the hard task set |
| `evals/real_tasks.py`, `real_project.py`, `mine_real_tasks.py` | Real-project tasks from past bug-fix commits: the tasks, their git and test adapter, and the miner |
| `evals/expert/`, `evals/tasks_expert.py` | Expert task fixtures (prompt, project, hidden check, reference solution) and their loader |
| `maintenance/import_upstream.py`, `upstream_deps.py` | Import of a new upstream Aider release and its dependency pins (`docs/UPSTREAM.md`) |
| `tests/` | Unit and mocked end-to-end tests |
