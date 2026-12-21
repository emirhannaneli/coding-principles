import csv
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import report


class ReportTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.work = Path(temp.name)
        self.path = self.work / "results/skill/B5-1-retry.jsonl"
        self.path.parent.mkdir(parents=True)
        self.exit = Path(str(self.path) + ".exit")
        self.exit.write_text("exit=0\n")

    def row(self, *events):
        self.path.write_text("".join(json.dumps(e) + "\n" for e in events))
        return report.summarize(self.work, self.path)

    def test_claude_final_usage_only(self):
        row = self.row({"type": "system", "subtype": "init", "model": "sonnet"},
                       {"type": "assistant", "usage": {"input_tokens": 200}},
                       {"type": "result", "subtype": "success", "duration_ms": 100,
                        "num_turns": 2, "usage": {"input_tokens": 7, "output_tokens": 9,
                                                  "cache_creation_input_tokens": 0}})
        self.assertEqual((row["model"], row["turns"], row["input_tokens"],
                          row["cache_write_tokens"], row["duration_ms"]), ("sonnet", 2, 7, 0, 100))
        self.assertIsNone(row.get("test_result"))
        self.assertIsNone(row.get("skill_loaded"))
        self.assertEqual(row["rep"], "1-retry")
        self.assertEqual(row["status"], "ok")

    def test_claude_skill_loaded_only_by_skill_tool_or_skill_path(self):
        init = {"type": "system", "subtype": "init", "model": "sonnet"}
        done = {"type": "result", "subtype": "success", "num_turns": 1, "usage": {}}

        def call(name, **tool_input):
            return {"type": "assistant", "message": {"content": [
                {"type": "tool_use", "id": "t", "name": name, "input": tool_input}]}}

        # A working-copy path that merely contains the project name is not a skill load.
        trial = call("Bash", command="cd /work/coding-principles-trials/run && ls")
        self.assertFalse(self.row(init, trial, done)["skill_loaded"])
        self.assertTrue(self.row(init, call("Skill", skill="coding-principles"), done)["skill_loaded"])
        read = call("Read", file_path="/w/.claude/skills/coding-principles/SKILL.md")
        self.assertTrue(self.row(init, read, done)["skill_loaded"])

    def test_claude_discovery_and_reads(self):
        root = ".claude/skills/coding-principles"
        skill = root + "/SKILL.md"
        ref = root + "/references/lang/kotlin.md"
        init = {"type": "system", "subtype": "init"}
        done = {"type": "result", "subtype": "success"}

        def call(name, tool_id="t1", **inputs):
            return {"type": "assistant", "message": {"content": [
                {"type": "tool_use", "id": tool_id, "name": name, "input": inputs}]}}

        def signals(*events, result=done):
            row = self.row(init, *events, result)
            return tuple(row[k] for k in ("skill_discovered", "skill_loaded",
                                          "references_read", "repeated_reads"))

        self.assertEqual(signals(call("Bash", command="ls " + root)), (True, False, 0, 0))
        self.assertEqual(signals({"type": "user", "message": {"content": skill}},
                                 call("Bash", command="echo " + skill),
                                 call("Bash", command="cat " + skill + " && echo ok"),
                                 call("Skill", skill="coding-principles-extra"),
                                 call("Read", file_path=root + "-extra/SKILL.md")),
                         (False, False, 0, 0))
        self.assertEqual(signals(call("Bash", command="cat " + skill)), (True, True, 0, 0))
        read = call("Read", file_path=skill)
        denied = dict(done, permission_denials=[{"tool_use_id": "t1"}])
        self.assertEqual(signals(call("Skill", skill="coding-principles"), result=denied),
                         (True, False, 0, 0))
        failure = {"type": "user", "message": {"content": [
            {"type": "tool_result", "tool_use_id": "t1", "is_error": True}]}}
        self.assertEqual(signals(read, failure), (True, False, 0, 0))
        success = {"type": "user", "message": {"content": [
            {"type": "tool_result", "tool_use_id": "t2", "is_error": False}]}}
        self.assertEqual(signals(read, failure, call("Read", "t2", file_path=skill), success),
                         (True, True, 0, 0))
        first = call("Read", file_path=ref, offset=1, limit=10)
        same = call("Read", "t2", file_path=ref, offset=1, limit=10)
        next_part = call("Read", "t3", file_path=ref, offset=11, limit=10)
        self.assertEqual(signals(first, same), (True, False, 1, 1))
        self.assertEqual(signals(first, next_part, call("Read", "t4", file_path=ref)),
                         (True, False, 1, 0))
        self.assertEqual(signals(first, call("Read", "t2", file_path=root + "/references/tests.md")),
                         (True, False, 2, 0))
        self.assertEqual(signals(first, failure), (True, False, 0, 0))
        self.assertEqual(signals(read, call("Bash", command="cat " + skill)), (True, True, 0, 1))

    def test_invalid_tool_inputs_keep_usage_and_status(self):
        blocks = [{"type": "tool_use", "name": "Read", "input": value}
                  for value in (None, [], "text", {"file_path": []})]
        row = self.row({"type": "assistant", "message": {"content": blocks}},
                       {"type": "result", "subtype": "error", "usage": {"input_tokens": 7}})
        self.assertEqual((row["status"], row["malformed_lines"], row["input_tokens"],
                          row["skill_loaded"]), ("failed", 0, 7, False))

    def test_read_metrics_are_unknown_outside_claude_and_protected(self):
        row = self.row({"type": "turn.completed"})
        for key in ("skill_loaded", "skill_discovered", "references_read", "repeated_reads"):
            self.assertIsNone(row.get(key))
            Path(str(self.path) + ".meta.json").write_text(json.dumps({key: 1}))
            with self.assertRaises(ValueError):
                self.row()

    def test_codex_uses_only_complete_counters(self):
        event = {"type": "turn.completed", "usage": {"input_tokens": 3, "cached_input_tokens": 1}}
        row = self.row(event, {"type": "turn.completed", "usage": {"input_tokens": 4}})
        self.assertEqual((row["agent"], row["turns"], row["input_tokens"]), ("codex", 2, 7))
        self.assertIsNone(row["cache_read_tokens"])
        self.assertEqual(self.row(event, {"type": "turn.failed"})["status"], "failed")

    def test_agy_last_result_includes_prior_steps(self):
        row = self.row({"event": "init", "init": {"model": "example"}},
                       {"event": "result", "result": {"status": "SUCCESS", "num_turns": 1}},
                       {"event": "result", "result": {
                           "status": "SUCCESS", "duration_seconds": 1.25, "num_turns": 2,
                           "usage": {"input_tokens": 11, "cache_read_tokens": 4}}})
        self.assertEqual((row["agent"], row["model"], row["duration_ms"], row["turns"],
                          row["input_tokens"], row["cache_read_tokens"], row["status"]),
                         ("agy", "example", 1250, 2, 11, 4, "ok"))
        error = self.row({"event": "result", "result": {"status": "ERROR"}})
        self.assertEqual(error["status"], "failed")

    def test_nested_stderr_only_and_filter_smoke(self):
        folder = self.work / "results/agy/baseline"
        folder.mkdir(parents=True)
        (folder / "S12-x1.jsonl.err").write_text("private error")
        (folder / "S12-smoke.jsonl").touch()
        output = subprocess.check_output([sys.executable, report.__file__, self.work,
                                          "--rep", "x1"], text=True)
        row, = csv.DictReader(io.StringIO(output))
        self.assertNotIn("private error", output)
        self.assertEqual((row["agent"], row["status"], row["stderr_bytes"]),
                         ("agy", "incomplete", "13"))

    def test_partial_and_unknown(self):
        self.assertEqual(self.row({"type": "other"})["status"], "unverified")
        self.exit.unlink()
        self.assertEqual(self.row({"type": "turn.completed"})["status"], "incomplete")
        self.exit.write_text("exit=124")
        self.path.write_text("{")
        row = report.summarize(self.work, self.path)
        self.assertEqual((row["status"], row["malformed_lines"]), ("timeout", 1))

    def test_cli_preserves_exit_only_and_metadata(self):
        self.exit.write_text("exit=1")
        Path(str(self.path) + ".meta.json").write_text(
            '{"agent":"antigravity","test_result":"failed","duration_ms":42}')
        output = subprocess.check_output([sys.executable, report.__file__, self.work], text=True)
        row, = csv.DictReader(io.StringIO(output))
        self.assertEqual((row["agent"], row["test_result"], row["status"], row["turns"]),
                         ("antigravity", "failed", "failed", ""))

    def test_run_metadata(self):
        metadata = dict(agent="codex", agent_version="codex-cli 1.0", model="gpt-6.3-astra",
                        effort="high", skill_commit="a" * 40)
        Path(str(self.path) + ".meta.json").write_text(json.dumps(metadata))
        row = self.row()
        self.assertEqual({key: row[key] for key in metadata}, metadata)

    def test_git_setup_excluded_and_agent_edits_counted(self):
        run = self.work / "skill/S10-1"
        (run / ".claude/skills/coding-principles").mkdir(parents=True)

        def git(*args):
            subprocess.run(["git", "-c", "user.name=test", "-c", "user.email=t@example.org",
                            *args], cwd=run, check=True)

        git("init", "-q")
        (run / "code").write_text("initial")
        git("add", ".")
        git("commit", "-qm", "fixture")
        (run / "code").write_text("plant")
        git("commit", "-qam", "plant")
        (run / ".claude/skills/coding-principles/SKILL.md").write_text("setup")
        (run / "gradle.properties").write_text("\norg.gradle.daemon=false\n")
        self.assertEqual(report.changed_files(run), 0)
        (run / "code").unlink()
        (run / "new file").write_text("new")
        self.assertEqual(report.changed_files(run), 2)

    def test_expected_matrix_retains_missing_runs_and_excludes_other_labels(self):
        folder = self.work / "results/codex/skill"
        folder.mkdir(parents=True)
        (folder / "S12-x1.jsonl").write_text('{"type":"turn.completed"}')
        (folder / "S12-x1.jsonl.exit").write_text("exit=0")
        (folder / "S12-smoke.jsonl").touch()
        result = subprocess.run([sys.executable, report.__file__, self.work,
                                 "--rep", "x1", "--agents", "codex", "agy",
                                 "--scenarios", "S12", "B5", "B7", "SEC1", "B4", "T6",
                                 "--check"], capture_output=True, text=True)
        rows = list(csv.DictReader(io.StringIO(result.stdout)))
        self.assertEqual(result.returncode, 1)
        self.assertEqual(len(rows), 24)
        self.assertEqual(sum(row["status"] == "missing" for row in rows), 23)
        self.assertEqual({row["rep"] for row in rows}, {"x1"})
        self.assertIn("23 of 24", result.stderr)

    def test_check_requires_readable_complete_stream(self):
        self.row({"type": "turn.completed"})
        command = [sys.executable, report.__file__, self.work, "--check"]
        self.assertEqual(subprocess.run(command, capture_output=True).returncode, 0)
        with self.path.open("a") as stream:
            stream.write("{")
        self.assertEqual(subprocess.run(command, capture_output=True).returncode, 1)

    def test_matrix_rejects_invalid_paths(self):
        result = subprocess.run([sys.executable, report.__file__, self.work,
                                 "--rep", "x1", "--scenarios", "../outside", "--agents", "agy"],
                                capture_output=True)
        self.assertEqual(result.returncode, 2)

    def test_claude_denied_final_build_command_needs_review(self):
        def use(tool_id, command):
            return {"type": "assistant", "message": {"content": [
                {"type": "tool_use", "id": tool_id, "input": {"command": command}}]}}
        result = {"type": "result", "subtype": "success", "num_turns": 8, "usage": {"input_tokens": 3}}
        denial = lambda tool_id: dict(result, permission_denials=[{"tool_use_id": tool_id}])
        self.assertEqual(self.row(use("a", "./gradlew test"), result)["status"], "ok")
        self.assertEqual(self.row(use("a", "./gradlew test"), denial("a"))["status"], "needs_review")
        self.assertEqual(self.row(use("a", "./gradlew test"), use("b", "./gradlew test"),
                                  denial("a"))["status"], "ok")
        self.assertEqual(self.row(use("a", "ls && cat x"), denial("a"))["status"], "ok")
        self.exit.write_text("exit=124")
        self.assertEqual(self.row(use("a", "./gradlew test"), denial("a"))["status"], "timeout")

    def test_agy_denial_without_answer_needs_review_even_on_zero_exit(self):
        result = {"status": "SUCCESS", "response": "", "duration_seconds": 12,
                  "denied_actions": [{"action": "command"}], "usage": {"input_tokens": 3}}
        event = {"event": "result", "result": result}
        row = self.row(event)
        self.assertEqual(row["status"], "needs_review")
        self.assertEqual(row["input_tokens"], 3)
        result["response"] = "Finished using a different command"
        self.assertEqual(self.row(event)["status"], "ok")
        self.exit.write_text("exit=124")
        self.assertEqual(self.row(event)["status"], "timeout")
