import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "skills/user-guides/trace.py"


class SessionTrace(unittest.TestCase):
    def setUp(self):
        home = tempfile.TemporaryDirectory()
        self.addCleanup(home.cleanup)
        self.home = Path(home.name)

    def run_cli(self, *args):
        return subprocess.run(
            [sys.executable, str(SCRIPT), *args], env={**os.environ, "HOME": str(self.home)},
            check=True, text=True, capture_output=True,
        ).stdout

    def trace(self, tool, records, *args):
        folder = ".claude/projects/private" if tool == "claude" else ".codex/sessions/2025/01/01"
        path = self.home / folder / "rollout-private.jsonl"
        path.parent.mkdir(parents=True, exist_ok=True)
        data = "".join(json.dumps(row) + "\n" for row in records)
        path.write_text(data)
        listing = self.run_cli("list", tool)
        self.assertNotIn("private", listing)
        self.assertNotIn("secret", listing)
        self.assertIn(tool, listing)
        self.assertIn("modified=", listing)
        result = self.run_cli("trace", tool, listing.split()[0], *args)
        self.assertEqual(path.read_text(), data)
        return result

    def test_claude(self):
        def row(role, content, **fields):
            return dict(type=role, message=dict(content=content, stop_reason="end_turn"), **fields)

        rows = [
            row("user", "Run the checks. password=secret", turnOrigin="human", promptSource="typed",
                timestamp="2025-01-02T12:00:00Z"),
            row("assistant", [dict(type="tool_use", name="Check", id="a"),
                              dict(type="tool_use", name="Read", id="b")]),
            row("user", [dict(type="tool_result", tool_use_id="b", content="ok"),
                         dict(type="tool_result", tool_use_id="a", content="failed", is_error=True)]),
            row("user", "secret", isMeta=True, turnOrigin="human"),
            row("assistant", [dict(type="thinking", thinking="secret"), dict(type="text", text="Failed")]),
            row("user", "Try later", turnOrigin="human"),
        ]
        for i, record in enumerate(rows):
            record.update(uuid=str(i + 1), parentUuid=str(i) if i else None)
        result = self.trace("claude", rows)
        self.assertIn("L1 human prompt at 2025-01-02T12:00:00+00:00", result)
        self.assertIn("L3 automated", result)
        self.assertIn("L3 result for L2 Read ok", result)
        self.assertIn("L3 error for L2 Check failed", result)
        self.assertIn("L4 automated", result)
        self.assertIn("L5 reply Failed", result)
        self.assertIn("L6 human next", result)
        self.assertNotIn("secret", result)

    def test_claude_follow_up_requires_the_same_branch(self):
        def row(i, role, parent):
            return dict(type=role, uuid=str(i), parentUuid=parent, turnOrigin="human",
                        promptSource="typed", message=dict(content="Check", stop_reason="end_turn"))

        rows = [row(1, "user", None), row(2, "assistant", "1"),
                row(3, "user", "2"), row(4, "assistant", "3")]
        for parent, expected in [("2", "separate branch from L2"), ("4", "human next / prompt"),
                                 ("missing", "follow-up unknown"), ("5", "follow-up unknown")]:
            with self.subTest(parent=parent):
                trace = self.trace("claude", rows + [row(5, "user", parent)], "--start", "5")
                self.assertIn(expected, trace)
                if parent not in ("2", "4"):
                    self.assertNotIn("human next", trace)

        rows += [dict(type="system", uuid="5", parentUuid="4"), row(6, "user", "5"),
                 row(7, "assistant", "3"), row(8, "user", "6")]
        trace = self.trace("claude", rows)
        self.assertIn("L6 human next", trace)
        self.assertIn("separate branch from L3", trace)
        self.assertIn("separate branch from L6", trace)
        self.assertNotIn("L8 human next", trace)

    def test_hidden_sibling_cannot_bridge_branches(self):
        trace = self.trace("claude", [
            dict(type="user", uuid="a", turnOrigin="human", message=dict(content="Check")),
            dict(type="assistant", uuid="b", parentUuid="a", message=dict(content="Done", stop_reason="end_turn")),
            dict(type="assistant", uuid="c", parentUuid="a", message=dict(phase="analysis", content="secret")),
            dict(type="user", uuid="d", parentUuid="c", turnOrigin="human", message=dict(content="Check")),
        ])
        self.assertNotIn("secret", trace)
        self.assertNotIn("human next", trace)
        self.assertIn("separate branch from L1", trace)

    def test_claude_sibling_prompts_and_replies_keep_parent(self):
        def row(key, role, parent):
            return dict(type=role, uuid=key, parentUuid=parent, turnOrigin="human",
                        message=dict(content=key, stop_reason="end_turn"))

        rows = [row("a", "user", None), row("b", "assistant", "a"),
                row("c", "user", "b"), row("d", "user", "b"),
                row("e", "assistant", "c")]
        result = self.trace("claude", rows)
        self.assertIn("L3 human next / prompt", result)
        self.assertIn("L4 human next / prompt (separate branch from L2)", result)
        self.assertIn("L5 separate branch from L3", result)

    def test_claude_turn_sources(self):
        def prompt(**fields):
            return dict(type="user", message=dict(content="Check"), **fields)

        rows = [prompt(turnOrigin="human", promptSource="typed"),
                prompt(turnOrigin="human", promptSource="system"),
                prompt(turnOrigin="human", origin=dict(type="task-notification")),
                prompt(turnOrigin="human", origin="peer"),
                prompt(turnOrigin="human", origin="unrecognised"),
                prompt(promptSource="typed"), prompt(turnOrigin="human"),
                prompt(turnOrigin="system"), prompt(turnOrigin="human", isCompactSummary=True)]
        trace = self.trace("claude", rows)
        self.assertIn("L1 human prompt", trace)
        for line in (2, 3, 4, 8, 9):
            self.assertIn(f"L{line} automated", trace)
        for line in (5, 6):
            self.assertIn(f"L{line} unknown", trace)
        self.assertIn("L7 human prompt", trace)
        self.assertIn("follow-up unknown", trace)
        self.assertNotIn("human next", trace)
        worker = self.trace("claude", rows, "--worker")
        self.assertNotIn("human", worker)
        self.assertIn("L1 unknown", worker)
        self.assertIn("L2 automated", worker)

    def test_codex_session_source(self):
        meta = dict(turn_id="a", content_item_kinds=["user.text"],
                    content_item_metadata=[dict(provenance=dict(type="user"))])
        rows = [dict(type="event_msg", payload=dict(type="task_started", turn_id="a")),
                dict(type="response_item", payload=dict(type="message", role="user",
                     internal_chat_message_metadata_passthrough=meta, content="Check"))]
        for source, expected in [("subagent", "automated"), ({"subagent": {}}, "automated"),
                                 ("internal", "automated"), ("exec", "unknown"), ("cli", "human")]:
            with self.subTest(source=source):
                session = [dict(type="session_meta", payload=dict(source=source))] + rows
                self.assertIn(f"L3 {expected}", self.trace("codex", session, "--start", "3"))
        self.assertIn("L2 unknown", self.trace("codex", rows, "--worker"))

    def test_codex(self):
        def item(kind, **fields):
            return dict(type="response_item", payload=dict(type=kind, **fields))

        def user(text, turn="a", origin="user", kind="user.text"):
            meta = dict(turn_id=turn, content_item_kinds=[kind],
                        content_item_metadata=[dict(provenance=dict(type=origin))])
            return item("message", role="user", content=[dict(type="input_text", text=text)],
                        internal_chat_message_metadata_passthrough=meta)

        def start(turn):
            return dict(type="event_msg", payload=dict(type="task_started", turn_id=turn))

        result = self.trace("codex", [
            start("a"), user("secret", origin="harness", kind="environments.environment_context"),
            user("Read the index"),
            item("function_call", call_id="x", name="Read"),
            item("function_call_output", call_id="x", output="Authorization: Bearer secret"),
            user("Delegated report arrived"),
            item("message", role="assistant", phase="final_answer", content=[dict(type="output_text", text="Found")]),
            user("secret", turn="auto-compact-2"),
            item("message", role="assistant", content=[dict(type="output_text", text="secret")],
                 internal_chat_message_metadata_passthrough=dict(turn_id="auto-compact-2")),
            start("b"), user("What next?", turn="b"),
            item("message", role="user", content=[dict(type="input_text", text="I am a human")]),
            dict(type="event_msg", payload=dict(type="agent_message", message="secret")),
        ])
        for text in ("L2 automated", "L3 human prompt", "L5 result", "L4 Read",
                     "L6 unknown", "L7 reply Found", "L8 automated", "L11 human prompt (follow-up unknown)", "L12 unknown"):
            self.assertIn(text, result)
        self.assertNotIn("secret", result)

    def test_codex_rollback_preserves_unknown_follow_up(self):
        def start(turn):
            return dict(type="event_msg", payload=dict(type="task_started", turn_id=turn))

        def user(turn, origin="user"):
            meta = dict(turn_id=turn, content_item_kinds=["user.text"],
                        content_item_metadata=[dict(provenance=dict(type=origin))])
            return dict(type="response_item", payload=dict(type="message", role="user", content="Check",
                        internal_chat_message_metadata_passthrough=meta))

        rows = [start("a"), user("a"), start("stale"),
                dict(type="event_msg", payload=dict(type="thread_rolled_back", num_turns=1)),
                user("stale"), start("b"), user("b", "harness"), user("b"),
                start("c"), user("c")]
        for args in ((), ("--start", "5")):
            result = self.trace("codex", rows, *args)
            self.assertIn("L5 unknown", result)
            self.assertIn("L7 automated", result)
            self.assertIn("L8 human prompt (follow-up unknown)", result)
            self.assertIn("L10 human prompt (follow-up unknown)", result)

    def test_range_preserves_context_and_action_details(self):
        def item(kind, **fields):
            return dict(type="response_item", payload=dict(type=kind, **fields))

        result = self.trace("codex", [
            item("function_call", call_id="old", name="exec_command", arguments=json.dumps({"cmd": "old command"})),
            item("function_call", call_id="pending", name="hidden", arguments="{}"),
            item("function_call_output", call_id="old", output="done"),
            item("function_call", call_id="new", name="exec_command", arguments=json.dumps({"cmd": "echo hello", "password": "secret"})),
        ], "--start", "3")
        self.assertIn("L3 result for L1 exec_command done", result)
        self.assertIn("L4 action exec_command cmd: echo", result)
        self.assertNotIn("hidden", result)
        self.assertNotIn("secret", result)

    def test_claude_action_details(self):
        result = self.trace("claude", [
            dict(type="assistant", message=dict(content=[dict(type="tool_use", id="a", name="Bash",
                input=dict(command="echo hello", description="Run check", password="secret"))])),
        ])
        self.assertIn("L1 action Bash command: echo", result)
        self.assertNotIn("secret", result)

    def test_action_details_omit_credentials_in_both_formats(self):
        inputs = dict(command="curl -u alice:privatevalue example.test",
                      cmd="echo hello", file_path="/project/one", path="/project/two")
        for tool in ("codex", "claude"):
            with self.subTest(tool=tool):
                if tool == "codex":
                    record = dict(type="response_item", payload=dict(type="function_call",
                        call_id="a", name="exec_command", arguments=json.dumps(inputs)))
                else:
                    record = dict(type="assistant", message=dict(content=[dict(type="tool_use",
                        id="a", name="Bash", input=inputs)]))
                result = self.trace(tool, [record])
                self.assertIn("curl -u [redacted] example.test", result)
                self.assertIn("echo hello", result)
                self.assertIn("/project/one", result)
                self.assertNotIn("privatevalue", result)
                self.assertNotIn("alice", result)

    def test_listing_and_full_output(self):
        for tool in ("codex", "claude"):
            with self.subTest(tool=tool):
                metadata = (dict(type="session_meta", payload=dict(cwd="/work/demo", timestamp="2025-01-01"))
                            if tool == "codex" else dict(type="user", cwd="/work/demo", timestamp="2025-01-01", message=dict(content="hello"), turnOrigin="human"))
                long = "start " + "x" * 700 + " end"
                result = (dict(type="response_item", payload=dict(type="function_call_output", call_id="x", output=long))
                          if tool == "codex" else dict(type="user", message=dict(content=[dict(type="tool_result", tool_use_id="x", content=long)])))
                output = self.trace(tool, [metadata, result])
                listing = self.run_cli("list", tool, "--project", "demo")
                self.assertIn("project=demo started=2025-01-01", listing)
                self.assertEqual(self.run_cli("list", tool, "--project", "other"), "")
                self.assertIn("characters omitted", output)
                self.assertIn(" end", output)
                self.assertIn(long, self.run_cli("trace", tool, listing.split()[0], "--full-line", "2"))

    def test_range_and_redaction(self):
        result = self.trace("claude", [
            dict(type="user", message=dict(content=text), turnOrigin="human",
                 uuid=str(i + 1), parentUuid=str(i) if i else None)
            for i, text in enumerate(["outside", 'token: "secret value" https://example.test/?token=secret',
                                      "sk-secretsecretsecretsecretsecret", "outside"])
        ], "--start", "2", "--end", "3")
        self.assertNotIn("secret", result)
        self.assertNotIn("outside", result)
        self.assertIn("L2 human next", result)
        self.assertIn("L3 human next", result)

    def test_redaction_preserves_evidence_and_plain_inputs(self):
        for tool in ("codex", "claude"):
            with self.subTest(tool=tool):
                text = ('curl -ualice:privatevalue example.test\n'
                        'curl --user="bob:other value" example.test\n'
                        'password="hidden value"\nThe tests failed\n'
                        '-----BEGIN PRIVATE KEY-----\nkeymaterial\n-----END PRIVATE KEY-----\n'
                        'After the key')
                patch = '*** Begin Patch\n+password=patchsecret\n+visible change\n*** End Patch'
                if tool == "codex":
                    records = [
                        dict(type="response_item", payload=dict(type="message", role="assistant", phase="final_answer", content=[dict(type="output_text", text=text)])),
                        dict(type="response_item", payload=dict(type="custom_tool_call", call_id="a", name="patch", input=patch)),
                    ]
                else:
                    records = [
                        dict(type="assistant", message=dict(content=text, stop_reason="end_turn")),
                        dict(type="assistant", message=dict(content=[dict(type="tool_use", id="a", name="patch", input=patch)])),
                    ]
                result = self.trace(tool, records)
                for visible in ("example.test", "The tests failed", "After the key", "+visible change", "*** End Patch"):
                    self.assertIn(visible, result)
                for hidden in ("alice", "privatevalue", "bob", "other value", "hidden value", "keymaterial", "patchsecret"):
                    self.assertNotIn(hidden, result)

    def test_headers_and_structured_inputs(self):
        for tool in ("codex", "claude"):
            with self.subTest(tool=tool):
                inputs = {
                    "file_path": "/work/demo.txt",
                    "content": "apt -update\nAuthorization: Basic c2VjcmV0\nnext line",
                    "chars": "hello",
                    "nested": [{"password": "inventedpassword", "note": "still visible"}],
                }
                if tool == "codex":
                    records = [
                        dict(type="response_item", payload=dict(type="function_call", name="write_stdin",
                            call_id="a", arguments=json.dumps(inputs))),
                        dict(type="response_item", payload=dict(type="function_call_output",
                            call_id="a", output="Authorization: Bearer inventedbearer\nresult end")),
                    ]
                else:
                    records = [
                        dict(type="assistant", message=dict(content=[dict(type="tool_use",
                            id="a", name="Write", input=inputs)])),
                        dict(type="user", message=dict(content=[dict(type="tool_result",
                            tool_use_id="a", content="Authorization: Bearer inventedbearer\nresult end")])),
                    ]
                output = self.trace(tool, records)
                for visible in ("/work/demo.txt", "apt -update", "next line", "hello",
                                "still visible", "result end"):
                    self.assertIn(visible, output)
                for hidden in ("c2VjcmV0", "inventedpassword", "inventedbearer"):
                    self.assertNotIn(hidden, output)

    def test_listing_collects_metadata_across_records(self):
        self.trace("claude", [
            dict(type="summary", timestamp="2025-01-01"),
            dict(type="user", cwd="/work/demo", message=dict(content="not listing metadata")),
        ])
        listing = self.run_cli("list", "claude", "--project", "demo")
        self.assertIn("project=demo started=2025-01-01", listing)
        self.assertNotIn("not listing metadata", listing)

    def test_private_reasoning_is_never_shown(self):
        for tool in ("codex", "claude"):
            with self.subTest(tool=tool):
                if tool == "codex":
                    records = [dict(type="response_item", payload=dict(type="message", role="assistant",
                        phase="analysis", content=[dict(type="output_text", text="private thought") ])),
                        dict(type="response_item", payload=dict(type="message", role="assistant",
                        phase="final_answer", content=[dict(type="output_text", text="public answer")]))]
                else:
                    records = [dict(type="assistant", message=dict(phase="analysis", content="private thought")),
                        dict(type="assistant", message=dict(stop_reason="end_turn", content=[
                            dict(type="thinking", thinking="private block"), dict(type="text", text="public answer")]))]
                output = self.trace(tool, records, "--full-line", "1")
                self.assertNotIn("private thought", output)
                self.assertNotIn("private block", output)
                self.assertIn("public answer", output)

    def test_public_links_and_url_credentials(self):
        text = ("Read https://example.test/docs?q=guide and "
                "https://alice:inventedpass@example.test/file?X-Amz-Signature=inventedsignature&view=full")
        for tool in ("codex", "claude"):
            with self.subTest(tool=tool):
                if tool == "codex":
                    records = [dict(type="response_item", payload=dict(type="message", role="assistant",
                        phase="final_answer", content=[dict(type="output_text", text=text)]))]
                else:
                    records = [dict(type="assistant", message=dict(stop_reason="end_turn", content=text))]
                output = self.trace(tool, records)
                self.assertIn("https://example.test/docs?q=guide", output)
                self.assertIn("example.test/file?", output)
                self.assertIn("view=full", output)
                for secret in ("alice", "inventedpass", "inventedsignature"):
                    self.assertNotIn(secret, output)

    def test_cookie_headers_are_redacted_in_all_trace_output(self):
        headers = ('> Cookie: session=firstcookie; csrf="second cookie"\n'
                   "< Set-Cookie: session=thirdcookie; csrf='fourth cookie'\n"
                   'INFO "request" > Cookie: session=seventhcookie; csrf=eighthcookie\n'
                   "following evidence\n"
                   "curl -H 'Cookie: session=fifthcookie; csrf=sixthcookie' "
                   '-H "Set-Cookie: session=ninthcookie; csrf=tenthcookie" https://example.test; echo done')
        for tool in ("codex", "claude"):
            with self.subTest(tool=tool):
                if tool == "codex":
                    records = [
                        dict(type="response_item", payload=dict(type="message", role="user", content=[dict(type="input_text", text=headers)])),
                        dict(type="response_item", payload=dict(type="message", role="assistant", phase="final_answer", content=[dict(type="output_text", text=headers)])),
                        dict(type="response_item", payload=dict(type="function_call", call_id="a", name="exec", arguments=json.dumps(dict(cmd=headers)))),
                        dict(type="response_item", payload=dict(type="function_call_output", call_id="a", output=headers)),
                    ]
                else:
                    records = [
                        dict(type="user", turnOrigin="human", message=dict(content=headers)),
                        dict(type="assistant", message=dict(stop_reason="end_turn", content=headers)),
                        dict(type="assistant", message=dict(content=[dict(type="tool_use", id="a", name="exec", input=dict(cmd=headers))])),
                        dict(type="user", message=dict(content=[dict(type="tool_result", tool_use_id="a", content=headers)])),
                    ]
                for args in ((), ("--full-line", "4")):
                    output = self.trace(tool, records, *args)
                    self.assertEqual(output.count("following evidence"), 4)
                    self.assertEqual(output.count("https://example.test; echo done"), 4)
                    for secret in ("firstcookie", "second cookie", "thirdcookie", "fourth cookie", "fifthcookie", "sixthcookie", "seventhcookie", "eighthcookie", "ninthcookie", "tenthcookie"):
                        self.assertNotIn(secret, output)

    def test_access_keys_and_quoted_cookie_commands(self):
        text = ("AWS_SECRET_ACCESS_KEY=firstinvented ACCESS_KEY='second invented' "
                'secret-access-key="third invented"\n'
                "curl -H 'Cookie: session=fourthinvented; csrf=fifthinvented' https://example.test; echo done\n"
                'curl -H "Set-Cookie: session=sixthinvented; Path=/" https://example.test/next; echo next')
        for tool in ("codex", "claude"):
            with self.subTest(tool=tool):
                if tool == "codex":
                    records = [
                        dict(type="response_item", payload=dict(type="message", role="user", content=[dict(type="input_text", text=text)])),
                        dict(type="response_item", payload=dict(type="message", role="assistant", phase="final_answer", content=[dict(type="output_text", text=text)])),
                        dict(type="response_item", payload=dict(type="function_call", call_id="a", name="exec", arguments=json.dumps(dict(cmd=text, access_key="structuredinvented")))),
                        dict(type="response_item", payload=dict(type="function_call_output", call_id="a", output=text)),
                    ]
                else:
                    records = [
                        dict(type="user", turnOrigin="human", message=dict(content=text)),
                        dict(type="assistant", message=dict(stop_reason="end_turn", content=text)),
                        dict(type="assistant", message=dict(content=[dict(type="tool_use", id="a", name="exec", input=dict(cmd=text, access_key="structuredinvented"))])),
                        dict(type="user", message=dict(content=[dict(type="tool_result", tool_use_id="a", content=text)])),
                    ]
                for args in ((), ("--full-line", "4")):
                    output = self.trace(tool, records, *args)
                    for secret in ("firstinvented", "second invented", "third invented", "fourthinvented", "fifthinvented", "sixthinvented", "structuredinvented"):
                        self.assertNotIn(secret, output)
                    self.assertEqual(output.count("https://example.test; echo done"), 4)
                    self.assertEqual(output.count("https://example.test/next; echo next"), 4)

    def test_escaped_quoted_secrets_in_trace(self):
        text = (r'curl -H "Cookie: theme=\"dark\"; session=cookiesecret" https://example.test; echo done' '\n'
                r"curl -H 'Set-Cookie: theme=\'dark\'; session=othersession' https://example.test/next" '\n'
                r'''password="first\"password" ACCESS_KEY='second'\''key' echo visible''' '\n'
                r'curl -u "user:third\"password" https://example.test/auth' '\n'
                r'Cookie: session=unfinishedsecret" and more' '\n'
                'after evidence')
        for tool in ("codex", "claude"):
            with self.subTest(tool=tool):
                if tool == "codex":
                    records = [
                        dict(type="response_item", payload=dict(type="message", role="user", content=[dict(type="input_text", text=text)])),
                        dict(type="response_item", payload=dict(type="message", role="assistant", phase="final_answer", content=[dict(type="output_text", text=text)])),
                        dict(type="response_item", payload=dict(type="function_call", call_id="a", name="exec", arguments=json.dumps(dict(cmd=text)))),
                        dict(type="response_item", payload=dict(type="function_call_output", call_id="a", output=text)),
                    ]
                else:
                    records = [
                        dict(type="user", turnOrigin="human", message=dict(content=text)),
                        dict(type="assistant", message=dict(stop_reason="end_turn", content=text)),
                        dict(type="assistant", message=dict(content=[dict(type="tool_use", id="a", name="exec", input=dict(cmd=text))])),
                        dict(type="user", message=dict(content=[dict(type="tool_result", tool_use_id="a", content=text)])),
                    ]
                output = self.trace(tool, records, "--full-line", "4")
                for secret in ("cookiesecret", "othersession", "first", "second", "third", "unfinishedsecret"):
                    self.assertNotIn(secret, output)
                for evidence in ("https://example.test; echo done", "https://example.test/next", "echo visible", "https://example.test/auth", "after evidence"):
                    self.assertEqual(output.count(evidence), 4)

    def test_curl_credentials_with_opposite_quotes(self):
        text = ('''curl -u"alice'o:privatevalue" example.test\n'''
                '''curl -u'bob"b:other value' example.test\n'''
                r'''curl -u"name\\part:backslashvalue" example.test''' '\n'
                '''curl -u":emptyuserpass" example.test\n'''
                '''curl -u "detached'o:detachedpass" example.test\n'''
                '''curl --user 'detached"b:longpass' example.test\n'''
                '''apt -update && echo visible''')
        for tool in ("codex", "claude"):
            with self.subTest(tool=tool):
                if tool == "codex":
                    records = [dict(type="response_item", payload=dict(type="function_call", call_id="a",
                        name="exec", arguments=json.dumps(dict(cmd=text))))]
                else:
                    records = [dict(type="assistant", message=dict(content=[dict(type="tool_use", id="a",
                        name="exec", input=dict(cmd=text))]))]
                output = self.trace(tool, records, "--full-line", "1")
                for secret in ("alice", "privatevalue", "bob", "other value", "name", "backslashvalue",
                               "emptyuserpass", "detachedpass", "longpass"):
                    self.assertNotIn(secret, output)
                self.assertEqual(output.count("example.test"), 6)
                self.assertIn("apt -update && echo visible", output)

    def test_split_shell_words_hide_credentials_in_all_trace_fields(self):
        text = ("curl -u 'alice':'privatevalue' example.test; echo first\n"
                'curl -u"bob":\'other value\' example.test; echo second\n'
                r"curl --user=carol:escaped\ value example.test; echo third" "\n"
                r"password='joined'\ secret echo fourth" "\n"
                'token="first"\'second\' echo fifth\n'
                "apt -update && echo visible")
        for tool in ("codex", "claude"):
            with self.subTest(tool=tool):
                if tool == "codex":
                    records = [
                        dict(type="response_item", payload=dict(type="message", role="user", content=[dict(type="input_text", text=text)])),
                        dict(type="response_item", payload=dict(type="message", role="assistant", phase="final_answer", content=[dict(type="output_text", text=text)])),
                        dict(type="response_item", payload=dict(type="function_call", call_id="a", name="exec", arguments=json.dumps(dict(cmd=text)))),
                        dict(type="response_item", payload=dict(type="function_call_output", call_id="a", output=text)),
                    ]
                else:
                    records = [
                        dict(type="user", turnOrigin="human", message=dict(content=text)),
                        dict(type="assistant", message=dict(stop_reason="end_turn", content=text)),
                        dict(type="assistant", message=dict(content=[dict(type="tool_use", id="a", name="exec", input=dict(cmd=text))])),
                        dict(type="user", message=dict(content=[dict(type="tool_result", tool_use_id="a", content=text)])),
                    ]
                output = self.trace(tool, records, "--full-line", "4")
                for secret in ("alice", "privatevalue", "bob", "other value", "carol", "escaped", "joined", "secret"):
                    self.assertNotIn(secret, output)
                for evidence in ("echo first", "echo second", "echo third", "echo fourth", "echo fifth", "apt -update && echo visible"):
                    self.assertEqual(output.count(evidence), 4)

    def test_shell_credential_boundaries_in_trace(self):
        cases = [
            ("users' request\npassword='first second' echo visible", 'second', 'echo visible'),
            ("users' request\ncurl -u 'alice:first second' example.test", 'second', 'example.test'),
            ("users' request\ncurl -u'alice:first second' example.test", 'second', 'example.test'),
            ("users' request\npassword='first\nsecond' echo visible", 'second', 'echo visible'),
            ('echo "prefix password=first second"; echo visible', 'second', '; echo visible'),
            ("echo 'multiple prefix token=first second'; echo visible", 'second', '; echo visible'),
            (r'echo "prefix\ word password=first second" adjacent', 'second', 'adjacent'),
            ("it's echo \"prefix password=first second\" adjacent", 'second', 'adjacent'),
            ('curl "prefix --user=alice:first second" example.test', 'second', 'example.test'),
            ("curl 'prefix -ualice:first second' example.test", 'second', 'example.test'),
            ('echo "password=first second"; echo visible', 'second', '; echo visible'),
            ("echo 'token=first second'; echo visible", 'second', '; echo visible'),
            ('echo password="first second"; echo visible', 'second', '; echo visible'),
            ("echo token='first second'; echo visible", 'second', '; echo visible'),
            ('curl "--user=alice:first second" example.test', 'second', 'example.test'),
            ("curl '--user alice:first second' example.test", 'second', 'example.test'),
            ('curl "-ualice:first second" example.test', 'second', 'example.test'),
            ("curl '-u alice:first second' example.test", 'second', 'example.test'),
            ("it's password=first echo visible", 'first', 'echo visible'),
            ("curl -u alice:part1,part2 example.test", "part2", "example.test"),
            ("curl -ubob:first,second example.test", "second", "example.test"),
            ("password=first,second echo visible", "second", "echo visible"),
            ("curl --user 'alice:first\nsecond' example.test", "second", "example.test"),
            ("token=first\\\nsecond echo visible", "second", "echo visible"),
            ("password='invented\\' echo first\nnext line", "invented", "echo first\nnext line"),
            ("curl -u 'alice:invented\\' example.test\nnext line", "invented", "example.test\nnext line"),
            ("curl -u'alice:invented\\' example.test\nnext line", "invented", "example.test\nnext line"),
            ('password="invented\\\"value" echo first\nnext line', "value", "echo first\nnext line"),
            ("password='invented\\\nvalue' echo first\nnext line", "value", "echo first\nnext line"),
            ("token=hidden|echo visible", "hidden", "|echo visible"),
            ("token=hidden>output", "hidden", ">output"),
            ("token=hidden;echo visible", "hidden", ";echo visible"),
            ('{"password":"first,second","note":"visible"}', "second", '"note":"visible"'),
        ]
        for tool in ("codex", "claude"):
            for value, secret, visible in cases:
                with self.subTest(tool=tool, value=value):
                    if tool == "codex":
                        records = [dict(type="response_item", payload=dict(type="message", role="assistant",
                            phase="final_answer", content=[dict(type="output_text", text=value)]))]
                    else:
                        records = [dict(type="assistant", message=dict(stop_reason="end_turn", content=value))]
                    output = self.trace(tool, records)
                    self.assertNotIn(secret, output)
                    self.assertIn(visible, output)
