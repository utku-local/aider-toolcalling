# aider-toolcalling

A patched copy of the [Aider](https://github.com/Aider-AI/aider) 0.86.2 `aider` package that adds OpenAI-compatible
native tool calling, aimed at a local MLX model served by `mlx_lm`. With `--native-tools` the model can call
read-only project tools; Aider executes them, sends the results back and the final answer goes through Aider's
normal edit pipeline. `--agent` turns it into a local coding agent in the style of Claude Code.

## What it does

- **Native tool calling** in any chat mode (`--native-tools`): read, list, find and search files, symbols, git
  history and spreadsheets, confined to the project root.
- **Agent mode** (`--agent`): edits, file delete and move, shell and background commands, `fetch_url` and web search,
  a task list, sub-agents, memory and skills, and MCP servers over stdio or HTTP.
- **Safety**: every edit and command is approved or matched against a command policy in `.aider-agent.json`; an
  optional macOS sandbox confines writes and network; `/undo-agent` restores what the agent changed.
- **Discipline checks**: plan first and verify before finishing, judged from an operation ledger of every tool call.
- **Long sessions**: a working state built from the ledger, history compaction, saved sessions with `--resume`, and
  optional extended thinking for reasoning models.
- **Evaluation**: task sets, real-project tasks mined from your own commits and behaviour scenarios, to compare models.

Only the `aider/` package is tracked; it runs on top of an installed `aider-chat` 0.86.2, which provides all
dependencies.

## Getting started

1. Install Aider 0.86.2 as a uv tool (provides the interpreter and dependencies):

   ```
   uv tool install --python 3.12 aider-chat==0.86.2
   ```

2. Clone this repo, for example to `~/aider-toolcalling-dev`.
3. Point Aider at the local model server in `~/.aider.conf.yml` (`model: openai/<model-id>`,
   `openai-api-base: http://127.0.0.1:<port>/v1`).

[docs/LOCAL_SETUP.md](docs/LOCAL_SETUP.md) walks through a full Mac setup (model servers, LaunchAgents, aider
configuration, which model fits a 32 GB Mac), with templates in `docs/examples/`.

Install the `aider-agent` command (it does not replace an existing `aider` command):

```
uv tool install --python 3.12 git+https://github.com/utku-local/aider-toolcalling.git@main
aider-agent            # agent mode; any aider option works, e.g. --model, --resume, --chat-mode ask
```

From a clone, `uv tool install --python 3.12 .` installs the working copy.

Or run the patched package from any project directory without installing it:

```
PYTHONPATH=~/aider-toolcalling-dev ~/.local/share/uv/tools/aider-chat/bin/python -m aider --native-tools
PYTHONPATH=~/aider-toolcalling-dev ~/.local/share/uv/tools/aider-chat/bin/python -m aider --agent
```

`PYTHONPATH` is required there: launching the `aider` command imports the unpatched installed copy instead.

Run the tests from the repo root, so the patched package is imported:

```
~/.local/share/uv/tools/aider-chat/bin/python -m unittest discover -s tests
```

## How it works

The model's tool calls (structured `tool_calls` or Qwen-style `<tool_call>` blocks, streamed or not) are normalised,
validated against each tool's schema and executed by a tool registry; results go back to the model for up to
`--max-tool-rounds` rounds. Edits made by tools are linted, committed and tested like any Aider edit. A small set of
hooks in upstream files (`models.py`, `base_coder.py`, `args.py`, `main.py`) wires this in; everything else lives in
`aider/native_*.py` and `aider/coders/`.

```
aider/        the patched package: tool registry, tools, agent coder, command policy, sandbox, sessions
evals/        evaluation tasks, scenarios, scoring and model comparison
tests/        unit and mocked end-to-end tests
scripts/      helper scripts for local servers (SearXNG, Coder-Next)
maintenance/  import of new upstream Aider releases (see docs/UPSTREAM.md)
docs/         setup, reference and project notes
```

More detail:

- [docs/AGENT_MODE.md](docs/AGENT_MODE.md): every tool and its approval, `.aider-agent.json` settings (command rules,
  network, hooks, sandbox, MCP servers) and tool-loop behaviour.
- [docs/STRUCTURE.md](docs/STRUCTURE.md): what each module does.
- [docs/EVALUATION.md](docs/EVALUATION.md): running evals, the expert set, real-project tasks and scenarios.
- [docs/MODEL_COMPARISON.md](docs/MODEL_COMPARISON.md): why the 27B is the agent model.
- [docs/PARITY.md](docs/PARITY.md): how agent mode compares with Claude Code.
- [docs/UPSTREAM.md](docs/UPSTREAM.md): importing new Aider releases as `upstream-X.Y.Z` tags.

## Status

Version 0.9.6. The release history is in [CHANGELOG.md](CHANGELOG.md); open work and known limits are in
[docs/TECH_DEBT.md](docs/TECH_DEBT.md), so check it before starting something new.

## License

Aider is licensed under the Apache License 2.0; see `LICENSE.txt`. The changes in this repo use the same license.
