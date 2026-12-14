import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from adapters.cursor_task import bind_cursor_task, describe_binding
from rageswarm.scripts.state import replay
from rageswarm.scripts.engine import parse
from scripts.manage_install import manage


def event(i, kind, rev="v1", criterion="A", **kw):
    row = dict(run_id="run", event_id=str(i), kind=kind, task_id="t",
               agent_instance_id="agent", revision=rev, criterion_id=criterion,
               verified=True, evidence_refs=["checks/qa"])
    row.update(kw)
    return row


assign = event(1, "task.assigned", criteria=["A", "B"])
result = event(2, "worker.result")
passed = event(3, "review.passed")


class Acceptance(unittest.TestCase):
    def test_unsubmitted(self):
        for kind in ("review.passed", "review.failed"):
            self.assertIn("3", replay([assign, event(3, kind)])["ignored"])

    def test_no_verification(self):
        for flag in (None, False, 1, "true"):
            self.assertEqual(replay([assign, result, dict(passed, verified=flag)])["passed"], 0)

    def test_refs(self):
        for refs in ([], [" "], ["../private"], ["checks/ok", "unknown"]):
            self.assertEqual(replay([assign, result, dict(passed, evidence_refs=refs)])["passed"], 0)

    def test_revision_scope(self):
        rows = [assign, result, passed, event(4, "worker.result", "v2"),
                event(5, "review.passed", "v2", "B")]
        state = replay(rows)
        self.assertEqual(state["tasks"]["t"]["passed"], ["B"])
        self.assertEqual(state["agents"]["agent"]["passed"], 1)
        self.assertEqual(state["passed"], 1)
        self.assertEqual(state["active"], ["agent"])
        final = replay(rows + [event(6, "review.passed", "v2")])
        self.assertEqual(final["tasks"]["t"]["status"], "passed")
        self.assertEqual(final["agents"]["agent"]["score"], 100)

    def test_retraction(self):
        rows = [assign, result, event(4, "review.failed")]
        self.assertEqual(replay(rows + [passed])["passed"], 0)
        self.assertEqual(replay(rows + [event(5, "score.reverted", target="4"), passed])["passed"], 1)

    def test_permission_block(self):
        state = replay([assign, result, event(9, "task.blocked", reason="permission"), passed,
                        event(10, "review.failed")])
        self.assertEqual(state["tasks"]["t"]["status"], "blocked")
        self.assertEqual(state["agents"]["agent"]["score"], 80)
        self.assertFalse(state["corrections"])

    def test_rage_five_no_defect(self):
        self.assertEqual(str(parse("$rageswarm --rage 5 fix export").rage), "5")
        state = replay([assign, result, passed, event(4, "review.passed", criterion="B")])
        self.assertFalse(state["corrections"])
        self.assertEqual(state["level"], 0)

    def test_stop(self):
        state = replay([assign, result, event(4, "run.cancelled"), passed])
        self.assertTrue(state["stopped"])
        self.assertEqual(state["passed"], 0)


class Bindings(unittest.TestCase):
    def test_modes(self):
        tools = {}
        for key, mode in zip((None, "assign", "collect", "follow_up", "status", "stop"),
                             ("solo", "dispatch_only", "swarm_basic", "swarm_interactive",
                              "swarm_interactive", "swarm_managed")):
            if key:
                tools[key] = lambda *args: "agent"
            self.assertEqual(describe_binding(bind_cursor_task(**tools))["mode"], mode)

    def test_partial(self):
        host = bind_cursor_task(assign=lambda spec: "agent")
        who = host.assign(dict(role="worker", scope=[]))
        with self.assertRaisesRegex(RuntimeError, "collect"):
            host.collect(who)
        self.assertEqual(host.board(), {"agent": "unknown"})
        self.assertEqual(host.stop(), {"agent": "unknown"})
        with self.assertRaises(RuntimeError):
            host.assign(dict(role="worker", scope=[]))

    def test_late_receipt(self):
        host = bind_cursor_task(assign=lambda spec: "agent", follow_up=lambda *a: "unknown")
        who = host.assign(dict(role="worker", scope=[]))
        row = host.follow_up(who, "id", "check")
        self.assertEqual(row["delivery"], "unknown")
        host.receipt("id", "replied")
        host.receipt("id", "submitted")
        self.assertEqual(row["delivery"], "replied")

    def test_supervisor_no_channel(self):
        host = bind_cursor_task(assign=lambda spec: "agent")
        who = host.assign(dict(role="worker", scope=[]))
        row = host.follow_up(who, "id", "check", author="Supervisor", sender="Boss")
        self.assertEqual((row["author"], row["sender"], row["delivery"]),
                         ("Supervisor", "Boss", "not_sent"))


class Installation(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        self.src = self.home / "source"
        self.src.mkdir()
        (self.src / "SKILL.md").write_bytes(b"v1")
        self.target = self.home / ".codex/skills/rageswarm"

    def apply(self, action="install", dry=False):
        with contextlib.redirect_stdout(io.StringIO()):
            manage(self.home, [".codex", ".cursor"], action, dry, self.src)

    def test_dry(self):
        self.apply(dry=True)
        self.assertFalse(self.target.parent.exists())

    def test_conflict_preflight(self):
        conflict = self.home / ".cursor/skills/rageswarm"
        conflict.mkdir(parents=True)
        with self.assertRaises(ValueError):
            self.apply()
        self.assertFalse(self.target.exists())

    def test_upgrade_and_remove(self):
        self.apply()
        (self.src / "SKILL.md").write_bytes(b"v2")
        self.apply()
        self.assertEqual((self.target / "SKILL.md").read_bytes(), b"v2")
        self.apply("uninstall")
        self.assertFalse(self.target.exists())
        self.assertEqual({p.read_bytes() for p in (self.home / ".codex").glob(
            "rageswarm-backup-*/previous/SKILL.md")}, {b"v1", b"v2"})

    def test_edits_and_additions(self):
        self.apply()
        for name in ("notes.txt", "SKILL.md"):
            path = self.target / name
            path.write_bytes(b"private")
            for action in ("install", "uninstall"):
                with self.assertRaises(ValueError):
                    self.apply(action)
                self.assertEqual(path.read_bytes(), b"private")
            path.unlink()

    def test_invalid_marker(self):
        self.apply()
        (self.target / ".rageswarm-inventory.json").write_bytes(b"{}")
        with self.assertRaises(ValueError):
            self.apply("uninstall")

    def test_rollback(self):
        self.apply()
        rename = Path.rename

        def interrupted(src, dst):
            if src.name == "new":
                raise OSError("interrupted")
            return rename(src, dst)

        with patch.object(Path, "rename", interrupted), self.assertRaises(OSError):
            self.apply()
        self.assertEqual((self.target / "SKILL.md").read_bytes(), b"v1")
