# Agent mode reference

The tools agent mode and `--native-tools` expose, how each is approved, the `.aider-agent.json` settings
(command rules, network, hooks, sandbox, MCP servers) and how the tool loop behaves. Moved here from the README.

| Tool | Modes | Approval |
|---|---|---|
| `read_file`, `list_files`, `find_files`, `search_code`, `find_symbol` | `--agent`, `--native-tools` | none (read-only, confined to the project root); secret files such as `.env` or keys are asked every time and skipped by search |
| `edit_file`, `multi_edit`, `write_file` | `--agent` | diff shown; Yes/No/All/Skip all per request; `--yes-always` approves |
| `delete_file`, `move_file` | `--agent` | approved like an edit, with the removed content shown; one file per call, never a secret file such as `.env`; `/undo-agent` restores it |
| `git` (status, diff, log, show, blame) | `--agent`, `--native-tools` | none (read-only, allow-listed flags) |
| `read_spreadsheet` | `--agent`, `--native-tools` | none (read-only; .xlsx/.xlsm sheets as text, in pages) |
| `todo_write` | `--agent` | none (the agent's task list); the first plan of a request is shown for approval unless `"plan_approval": false` |
| `ask_user` | `--agent` | none (asks you one question, with numbered choices; unattended runs get no answer) |
| `research` | `--agent` | none (a read-only sub-conversation that returns only its answer) |
| `task` | `--agent` | the sub-agent's edits and commands are approved as usual (a delegated job with every tool but `ask_user` and `task`; only its report returns, followed by the commands that really ran and the files changed, taken from the operation log) |
| `web_search` | `--agent` | network: asked unless `"network": {"search": true}`; needs `"search_url"` or `AIDER_AGENT_SEARCH_URL` |
| `remember`, `use_skill` | `--agent` | none (`.aider-agent/memory.md`; skills from `.aider-agent/skills/` and `~/.aider-agent/skills/`) |
| `run_command`, `start_background`, `read_background`, `stop_background` | `--agent` | command policy: refused, asked with risk labels, or allowed by a rule (trusted, or any rule inside the sandbox); `--yes-always` never approves a command |
| `fetch_url` | `--agent` | asked for every URL; `--yes-always` never approves it |

Files changed by tools are linted, auto-committed and tested like any Aider edit, following your settings.
`/undo-agent` restores the files the agent changed in its latest request, also without git.
`/agent` switches a session back to agent mode (for example after `/ask`); `/agent REQUEST` runs one request in agent mode and returns to the current mode. The ask and agent prompts list the mode commands, so the model can answer questions about them.
Agent mode adds `AGENTS.md` / `CLAUDE.md` from the project root to the chat as read-only instructions.

For a reasoning model, `--agent-think` turns on its thinking trace (`--no-agent-think` turns it off), and `/think on | off | status` toggles it during a session without restarting the server. The choice persists per project in `.aider-agent.json` as `"thinking": true|false`; the CLI flag overrides it, which overrides the model's own default.

Command rules live in `.aider-agent.json` in the project root:

```json
{"commands": {"allow": [{"program": "pytest", "trust_unsandboxed": true}],
              "deny": [{"program": "docker"}]}}
```

`"network"` controls web access: `"allow_domains"` lists hosts (`"pypi.org"`, `"*.readthedocs.io"`) that
`fetch_url` reads without asking, `"search_url"` names a search service in SearXNG's JSON format
(`"http://127.0.0.1:8888/search?q={query}&format=json"`) for `web_search` (the `AIDER_AGENT_SEARCH_URL`
environment variable sets it for every project; `scripts/searxng_server.sh` runs a local SearXNG, see
[docs/LOCAL_SETUP.md](LOCAL_SETUP.md)), and `"search": true` stops each search from asking. `"plan_approval": false` turns off the plan approval prompt.

`"hooks"` runs your commands around tool calls: `{"before_tool": [{"tools": "edit_file|write_file", "command":
"./check.sh"}], "after_tool": [...]}`. A before hook that exits non-zero blocks the call and its output is the
reason; an after hook's output is added to the result. The hooks are shown once per session and run only if you
say yes; `--yes-always` runs never run them. Each gets `AIDER_TOOL`, `AIDER_TOOL_ARGS` and (after)
`AIDER_TOOL_RESULT` in its environment.

The agent can `remember` project facts in `.aider-agent/memory.md`, read at the start of later sessions, and load
skills: Markdown files in `.aider-agent/skills/` or `~/.aider-agent/skills/` whose first line describes them.
You can also start one yourself: `/skill` lists them, `/skill release 0.8.0` sends the `release` skill's
instructions with `0.8.0` as the request.

`"sandbox": true` runs commands under macOS `sandbox-exec`: writes only inside the project and temp directories, and
network only to localhost (services you run, such as a database, stay reachable; the internet is blocked). The agent
is told this in its system prompt, and a refused connection or a sandbox denial in command output gets a note naming
the likely cause, so the model reports a stopped service instead of debugging the code. Inside the sandbox every allow rule auto-approves; compound commands and risky programs are still asked.

Agent sessions are saved to `.aider.agent-session.json` after each request; `--resume` continues one with its tool
history, operation log and task list. Starting without `--resume` keeps the saved session as
`.aider.agent-session.previous.json` on the first save; rename it back to resume it.

After you approve a plain command, Aider offers to remember it as a rule ("Always allow `pytest` in this
project?"); answering yes writes the rule to `.aider-agent.json`.

MCP servers can be added in the same file, started over stdio (`command`) or reached over Streamable HTTP (`url`,
with `headers` whose values may use `${ENV_VAR}`); their tools appear as `mcp__<server>__<tool>` and each call is
asked unless the server is trusted:

```json
{"mcp_servers": {"docs": {"command": "npx", "args": ["-y", "some-mcp-server"], "env": {}, "trusted": false},
                 "remote": {"url": "https://mcp.example.com/mcp", "headers": {"Authorization": "Bearer ${MCP_TOKEN}"}},
                 "signin": {"url": "https://mcp.example.org/mcp", "oauth": true}}}
```

`"oauth": true` signs in with OAuth (authorization code + PKCE, as the MCP spec describes): on the first 401 the agent
discovers the authorization server, registers itself as a client, opens your browser and catches the redirect on a
local port. Tokens are kept in `~/.aider-agent/mcp-oauth.json` (mode 0600) and refreshed when they expire. For a
server without dynamic registration, give the pre-registered client instead:
`"oauth": {"client_id": "...", "scope": "...", "callback_port": 8765}`.

`read_file` also reads Jupyter notebooks (cells with outputs) and PDFs (through poppler's `pdftotext`: `brew install
poppler`); images and other binary files are refused with a short reason, since the model reads text only.

A rule matches the parsed program (`python -m pytest` counts as `pytest`, and a `python` rule also covers
`python -m anything`) and optional `subcommands`. Compound
commands (redirects into files, substitutions, env prefixes, background jobs), paths outside the project and risky
programs are asked even when a rule matches. A list joined by `&&`, `||` or `;` is judged command by command: it
runs without asking only when every command in it would, and it is refused when any part is. A quoted multi-line
argument (`python -c "..."` over several lines) and a here-document with a literal body (`python - <<'EOF'`) count
as the plain command they belong to. Without
`trust_unsandboxed`, an allow rule does not auto-approve, because the agent can change the code the command runs.
Redirects to `/dev/null`, `2>&1`, and pipes into read-only filters (`head`, `tail`, `grep`, `rg`, `wc`, `cut`,
`sort`, `uniq`, `tr`, `jq`, `nl`, `column`) are not compound: `pytest -q 2>&1 | tail -20` matches a `pytest` rule,
and the risks of every stage still count.

In a `--yes-always` run nobody can approve a command, so one that needs approval is not run and the model is told
why (the risk, or that no allow rule covers it) instead of that the user declined.

An approval prompt accepts only the answers it shows (`(Y)es/(N)o` takes yes or no) and asks again for anything else.
A reply of several words typed at a prompt is not an answer: it is passed to the model as a message from you after
that step, and the question is asked again. After you decline a command, the agent asks what to do instead; your
reply reaches the model the same way (Enter skips it).

The system prompt names the working directory, the OS and how to run the project's Python (`uv run python` with
`uv.lock`, `poetry run python` with `poetry.lock`, or `.venv/bin/python`), so the model does not guess paths or use
the system pip. An identical `read_file` of a file that has not changed, or the same command run twice in a row, is
refused at the first repeat.

`PYTHONPATH` is required: launching the `aider` command or running a script from elsewhere imports the unpatched
installed copy instead.

- `--native-tools` (default off) exposes the read-only and search tools in any chat mode.
- Works with and without streaming; tool calls are assembled from stream chunks.
- Agent mode waits up to 30 minutes for a reply (`--timeout` changes it) and does not re-send a request that timed out: a local server is still generating it, and a retry would queue the same work again.
- After a request with tool calls, Aider prints the number of rounds, calls and the elapsed time.
- Up to `--max-tool-rounds` (default 25) model/tool round trips per message; then Aider asks whether to continue
  (at most three times) or the model answers without tools.
- Every tool call is recorded in an operation ledger and in `.aider.tools.jsonl`; the model gets a working state
  built from it at the end of each request. Older tool results are sent as one-line summaries once the history
  grows (superseded file reads first, then other results, file contents last).
- The request prefix stays stable between rounds, so a server with prefix caching (for `mlx_vlm.server`:
  `APC_ENABLED=1`) only processes the new tokens of each round.
- Tool errors (unknown tool, invalid JSON, arguments that do not match the tool schema) are returned to the model,
  not raised.
- Structured `tool_calls` and Qwen-style `<tool_call>` blocks in the text are both understood.
