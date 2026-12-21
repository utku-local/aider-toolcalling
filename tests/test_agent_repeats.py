"""Tests for the repeat guard and retries in a full agent run.
They drive a Coder with a scripted model to check that identical reads, commands and edits are refused, that a
file change resets the count and that a given-up call is remembered across turns until a file changes.
An end-to-end test shows an API retry resuming after the tool rounds already executed instead of redoing them.
"""

import json
import os
import tempfile
import unittest
from unittest.mock import patch

import litellm
from test_agent_coder import tool_call
from test_agent_state import record
from test_coder_native_tools import FINAL_TEXT, MODEL_NAME, ScriptedModel, make_completion

from aider.coders import Coder
from aider.io import InputOutput
from aider.models import Model
from aider.native_tool_calls import ToolCall
from aider.native_tool_ledger import OperationLedger, OperationStatus
from aider.native_tool_loop import (
    REPEAT_ACROSS_TURNS_REFUSAL,
    REPEAT_COMMAND_REFUSAL,
    REPEAT_READ_REFUSAL,
    REPEAT_REFUSAL,
    REPEAT_REFUSAL_MARKER,
    REPEAT_STOP_NUDGE,
    build_tool_round_messages,
    repeat_refusal,
)
from aider.native_loop_options import LoopOptions
from aider.native_toolcalling import NativeToolRegistry


class RepeatLoopTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        with open(os.path.join(self.tmp.name, "calc.py"), "w") as handle:
            handle.write("x = 1\n")
        self.cwd = os.getcwd()
        os.chdir(self.tmp.name)

    def tearDown(self) -> None:
        os.chdir(self.cwd)
        self.tmp.cleanup()

    def run_reads(self, reads: int) -> tuple[Coder, ScriptedModel]:
        coder = Coder.create(
            main_model=Model(MODEL_NAME), edit_format="agent", io=InputOutput(yes=True, pretty=False),
            fnames=[], use_git=False, map_tokens=0, auto_lint=False, stream=False,
        )
        same_read = [make_completion(tool_calls=tool_call(f"r{i}", "read_file", {"path": "calc.py"}))
                     for i in range(reads)]
        scripted = ScriptedModel(same_read + [make_completion(FINAL_TEXT)])
        with patch("aider.models.litellm.completion", side_effect=scripted):
            coder.run(with_message="Look at calc.py.")
        return coder, scripted

    def test_refused_repeats_get_one_more_chance(self) -> None:
        coder, scripted = self.run_reads(4)

        self.assertEqual(coder.native_ledger.repeat_refusals(REPEAT_REFUSAL_MARKER), 3)
        user_texts = [m["content"] for m in scripted.requests[-1]["messages"] if m["role"] == "user"]
        self.assertIn(REPEAT_STOP_NUDGE, user_texts)
        self.assertNotEqual(scripted.requests[-1].get("tool_choice"), "none")
        self.assertEqual(coder.partial_response_content, FINAL_TEXT)

    def test_identical_reads_are_refused_and_the_loop_ends(self) -> None:
        coder, scripted = self.run_reads(7)

        # The file never changes, so the first re-read is already refused.
        statuses = [r.status for r in coder.native_ledger.records]
        self.assertEqual(statuses.count(OperationStatus.EXECUTED), 1)
        self.assertTrue(coder.native_ledger.records[1].result.startswith(REPEAT_READ_REFUSAL))
        self.assertEqual(coder.native_ledger.repeat_refusals(REPEAT_REFUSAL_MARKER), 6)
        self.assertEqual(scripted.requests[-1]["tool_choice"], "none")
        self.assertEqual(coder.partial_response_content, FINAL_TEXT)

    def test_a_file_change_resets_the_repeat_count(self) -> None:
        ledger = OperationLedger()
        ledger.start_request()
        test = {"command": "python -m unittest"}
        record(ledger, "run_command", test, "exit 1", OperationStatus.EXECUTED)
        record(ledger, "run_command", test, "exit 1", OperationStatus.EXECUTED)
        self.assertEqual(ledger.times_run("run_command", json.dumps(test)), 2)
        record(ledger, "multi_edit", {"path": "calc.py"}, "ok", OperationStatus.EXECUTED)
        self.assertEqual(ledger.times_run("run_command", json.dumps(test)), 0)

    def test_identical_commands_are_refused_until_a_file_changes(self) -> None:
        registry = NativeToolRegistry()
        schema = {"type": "object", "properties": {"command": {"type": "string"}}}
        registry.register("run_command", "Run", schema, lambda **_: "Exit code: 0")
        registry.register("edit_file", "Edit", {"type": "object", "properties": {}}, lambda: "Edited")
        ledger = OperationLedger()
        ledger.start_request()

        def run(call_id: str, tool: str, arguments: str = "{}") -> str:
            return build_tool_round_messages(registry, "", [ToolCall(call_id, tool, arguments)], ledger)[1]["content"]

        other = '{"command": "ls"}'
        self.assertEqual([run("c0", "run_command"), run("o0", "run_command", other)], ["Exit code: 0"] * 2)
        self.assertEqual(run("c1", "run_command"), "Exit code: 0")
        run("o1", "run_command", other)
        self.assertEqual(run("c2", "run_command"), REPEAT_REFUSAL.format(count=2))
        run("e", "edit_file")
        self.assertEqual(run("c3", "run_command"), "Exit code: 0")

    def test_a_command_repeated_back_to_back_is_refused_at_once(self) -> None:
        registry = NativeToolRegistry()
        registry.register("run_command", "Run", {"type": "object", "properties": {}}, lambda: "Exit code: 1")
        ledger = OperationLedger()
        ledger.start_request()

        def run(call_id: str) -> str:
            calls = [ToolCall(call_id, "run_command", "{}")]
            return build_tool_round_messages(registry, "", calls, ledger)[1]["content"]

        self.assertEqual(run("c0"), "Exit code: 1")
        self.assertEqual(run("c1"), REPEAT_COMMAND_REFUSAL)

    def test_a_reread_is_refused_only_while_the_file_is_unchanged(self) -> None:
        registry = NativeToolRegistry()
        registry.register("read_file", "Read", {"type": "object", "properties": {}}, lambda: "x = 1")
        registry.register("search_code", "Search", {"type": "object", "properties": {}}, lambda: "No matches.")
        ledger = OperationLedger()
        ledger.start_request()
        unchanged = [True]
        options = LoopOptions(file_unchanged=lambda arguments: unchanged[0])

        def call(call_id: str, tool: str = "read_file") -> str:
            calls = [ToolCall(call_id, tool, "{}")]
            return build_tool_round_messages(registry, "", calls, ledger, options)[1]["content"]

        self.assertEqual(call("r0"), "x = 1")
        call("s0", "search_code")
        self.assertEqual(call("r1"), REPEAT_READ_REFUSAL)
        unchanged[0] = False
        self.assertTrue(call("r2").endswith("x = 1"))

    def test_an_identical_edit_is_applied_only_once(self) -> None:
        registry = NativeToolRegistry()
        registry.register("edit_file", "Edit", {"type": "object", "properties": {}}, lambda: "Edited")
        ledger = OperationLedger()
        ledger.start_request()

        def edit(call_id: str) -> str:
            return build_tool_round_messages(registry, "", [ToolCall(call_id, "edit_file", "{}")], ledger)[1]["content"]

        self.assertEqual(edit("e1"), "Edited")
        self.assertTrue(edit("e2").startswith(REPEAT_REFUSAL_MARKER))
        self.assertEqual(ledger.repeat_refusals(REPEAT_REFUSAL_MARKER), 1)
        ledger.start_request()
        self.assertEqual(edit("e3"), "Edited")

    def test_starting_a_background_process_resets_the_repeat_count(self) -> None:
        ledger = OperationLedger()
        ledger.start_request()
        client = {"command": "python client.py"}
        record(ledger, "run_command", client, "exit 1", OperationStatus.EXECUTED)
        record(ledger, "run_command", client, "exit 1", OperationStatus.EXECUTED)
        record(ledger, "start_background", {"command": "python server.py"}, "Started bg1", OperationStatus.EXECUTED)
        self.assertEqual(ledger.times_run("run_command", json.dumps(client)), 0)

class RetryResumeTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        with open(os.path.join(self.tmp.name, "calc.py"), "w") as handle:
            handle.write("def add(a, b):\n    return a - b\n")
        self.cwd = os.getcwd()
        os.chdir(self.tmp.name)

    def tearDown(self) -> None:
        os.chdir(self.cwd)
        self.tmp.cleanup()

    def test_retry_resumes_after_executed_rounds(self) -> None:
        coder = Coder.create(
            main_model=Model(MODEL_NAME), edit_format="agent", io=InputOutput(yes=True, pretty=False),
            fnames=[], use_git=False, map_tokens=0, auto_lint=False, stream=False,
        )
        fix = {"path": "calc.py", "old_string": "a - b", "new_string": "a + b"}
        outage = litellm.APIConnectionError(message="down", llm_provider="openai", model=MODEL_NAME)
        # The last completion answers the one-time reminder to verify the unverified change.
        scripted = ScriptedModel([make_completion(tool_calls=tool_call("r0", "read_file", {"path": "calc.py"})),
                                  make_completion(tool_calls=tool_call("e1", "edit_file", fix)), outage,
                                  make_completion(FINAL_TEXT), make_completion(FINAL_TEXT)])
        scripted_call = scripted.__call__

        def respond(**kwargs: object) -> object:
            result = scripted_call(**kwargs)
            if isinstance(result, Exception):
                raise result
            return result

        with patch("aider.models.litellm.completion", side_effect=respond):
            coder.run(with_message="Fix add().")

        self.assertEqual(len(coder.native_ledger.records), 2)
        retry = scripted.requests[-2]
        retry_tools = [m for m in retry["messages"] if m["role"] == "tool"]
        self.assertEqual([m["tool_call_id"] for m in retry_tools], ["r0", "e1"])
        with open("calc.py") as handle:
            self.assertIn("return a + b", handle.read())
        self.assertIn("Files changed: calc.py", retry["messages"][-1]["content"])


class CrossTurnRepeatTest(unittest.TestCase):
    """The repeat guard is per request; these check it remembers a given-up call across user messages so the loop
    cannot restart from zero every turn, and forgets it once a file changes."""

    ARGS = {"pattern": "def root("}

    def given_up_ledger(self) -> OperationLedger:
        ledger = OperationLedger()
        ledger.start_request()
        record(ledger, "search_code", self.ARGS, "No matches.", OperationStatus.EXECUTED)
        record(ledger, "search_code", self.ARGS, REPEAT_REFUSAL.format(count=1), OperationStatus.FAILED)
        return ledger

    def test_the_same_turn_does_not_count_as_an_earlier_one(self) -> None:
        ledger = self.given_up_ledger()
        self.assertFalse(ledger.abandoned("search_code", json.dumps(self.ARGS), REPEAT_REFUSAL_MARKER))

    def test_a_given_up_call_is_remembered_next_turn(self) -> None:
        ledger = self.given_up_ledger()
        ledger.start_request()
        self.assertTrue(ledger.abandoned("search_code", json.dumps(self.ARGS), REPEAT_REFUSAL_MARKER))

    def test_a_file_change_forgets_the_given_up_call(self) -> None:
        ledger = self.given_up_ledger()
        ledger.start_request()
        packed = json.dumps(self.ARGS)
        self.assertTrue(ledger.abandoned("search_code", packed, REPEAT_REFUSAL_MARKER))
        record(ledger, "edit_file", {"path": "x.py"}, "Edited", OperationStatus.EXECUTED)
        self.assertFalse(ledger.abandoned("search_code", packed, REPEAT_REFUSAL_MARKER))

    def test_repeat_refusal_refuses_a_call_given_up_last_turn(self) -> None:
        ledger = self.given_up_ledger()
        ledger.start_request()
        call = ToolCall("c1", "search_code", json.dumps(self.ARGS))
        self.assertEqual(repeat_refusal(ledger, call), REPEAT_ACROSS_TURNS_REFUSAL)
        self.assertTrue(REPEAT_ACROSS_TURNS_REFUSAL.startswith(REPEAT_REFUSAL_MARKER))

    def test_a_fresh_call_is_not_refused(self) -> None:
        ledger = self.given_up_ledger()
        ledger.start_request()
        call = ToolCall("c1", "search_code", json.dumps({"pattern": "def main("}))
        self.assertEqual(repeat_refusal(ledger, call), "")


if __name__ == "__main__":
    unittest.main()
