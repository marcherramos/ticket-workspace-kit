"""Behavioural tests for the installer, the hooks and the brain linter.

Run with:  python -m unittest discover -s tests -v
Standard library only.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PY = sys.executable
INSTALLER = str(ROOT / "bin" / "new-workspace.py")
TICKET_FILE = str(ROOT / "examples" / "tickets" / "PLAT-123.json")


def run(cmd, cwd=None, stdin=None):
    return subprocess.run(cmd, cwd=cwd, input=stdin, capture_output=True, text=True, encoding="utf-8", timeout=120)


class WorkspaceCase(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="twk-test-"))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.brain = self.tmp / "brain"
        self.ws = self.tmp / "ws" / "PLAT-123"

    def install(self, *extra, ticket="PLAT-123"):
        return run([PY, INSTALLER, ticket, "--dest", str(self.tmp / "ws"), "--brain", str(self.brain),
                    "--init-brain", "--profile", "terraform", "--ticket-file", TICKET_FILE,
                    "--cache", str(self.tmp / "cache"), *extra])

    def make_origin(self):
        """A local repository with one commit on main, standing in for the remote."""
        origin = self.tmp / "origin"
        origin.mkdir()
        self.git(origin, "init", "-q", "-b", "main")
        (origin / "main.tf").write_text("# base\n", encoding="utf-8")
        self.commit(origin, "init")
        return origin

    def git(self, cwd, *args):
        result = run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *args], cwd=cwd)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout.strip()

    def commit(self, cwd, message):
        self.git(cwd, "add", "-A")
        self.git(cwd, "commit", "-q", "-m", message)

    def hook(self, script, payload=None):
        stdin = json.dumps(payload) if payload is not None else ""
        return run([PY, str(self.ws / ".claude" / "hooks" / script)], cwd=self.ws, stdin=stdin)


class InstallerTests(WorkspaceCase):
    def test_creates_a_complete_workspace(self):
        result = self.install()
        self.assertEqual(result.returncode, 0, result.stderr)
        for rel in ("CLAUDE.md", ".workspace.json", ".mcp.json", "ticket.source.json", "tasks/README.md",
                    ".claude/settings.json", ".claude/agents/verifier.md", ".claude/skills/ticket/SKILL.md",
                    ".claude/skills/profile-terraform/SKILL.md", ".claude/profiles/terraform.json",
                    "PLAT-123.code-workspace"):
            self.assertTrue((self.ws / rel).is_file(), rel)
        meta = json.loads((self.ws / ".workspace.json").read_text(encoding="utf-8"))
        self.assertEqual(meta["ticket"], "PLAT-123")
        self.assertEqual(meta["profiles"], ["terraform"])
        self.assertEqual(meta["ticket_source"], "file")

    def test_brain_is_linked_for_the_editor_and_the_agent(self):
        self.install()
        folders = json.loads((self.ws / "PLAT-123.code-workspace").read_text(encoding="utf-8"))["folders"]
        self.assertEqual([f["name"] for f in folders], ["PLAT-123", "brain"])
        local = json.loads((self.ws / ".claude" / "settings.local.json").read_text(encoding="utf-8"))
        self.assertEqual(local["permissions"]["additionalDirectories"], [self.brain.resolve().as_posix()])
        self.assertTrue((self.brain / "AGENTS.md").is_file())

    def test_second_run_keeps_user_edits(self):
        self.install()
        (self.ws / "CLAUDE.md").write_text("edited by the user\n", encoding="utf-8")
        (self.brain / "index.md").write_text("edited brain\n", encoding="utf-8")
        result = self.install()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual((self.ws / "CLAUDE.md").read_text(encoding="utf-8"), "edited by the user\n")
        self.assertEqual((self.brain / "index.md").read_text(encoding="utf-8"), "edited brain\n")

    def test_mcp_config_has_no_credentials(self):
        self.install()
        mcp = json.loads((self.ws / ".mcp.json").read_text(encoding="utf-8"))
        self.assertEqual(list(mcp["mcpServers"]), ["atlassian"])
        self.assertEqual(set(mcp["mcpServers"]["atlassian"]), {"type", "url"})

    def test_rejects_something_that_is_not_a_ticket_key(self):
        result = self.install(ticket="not a ticket")
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse((self.tmp / "ws").exists())

    def test_rejects_an_unknown_profile(self):
        result = self.install("--profile", "does-not-exist")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Unknown profile", result.stderr)



class RepositoryTests(WorkspaceCase):
    def workspace(self, ticket):
        return self.tmp / "ws" / ticket

    def test_two_tickets_work_on_the_same_repository_on_their_own_branches(self):
        origin = self.make_origin()
        for ticket in ("PLAT-123", "PLAT-456"):
            result = self.install("--repo", str(origin), ticket=ticket)
            self.assertEqual(result.returncode, 0, result.stderr)
        one = self.workspace("PLAT-123") / "repos" / "origin"
        two = self.workspace("PLAT-456") / "repos" / "origin"
        self.assertEqual(self.git(one, "branch", "--show-current"), "PLAT-123")
        self.assertEqual(self.git(two, "branch", "--show-current"), "PLAT-456")

        (one / "billing.tf").write_text("# work for 123\n", encoding="utf-8")
        self.commit(one, "PLAT-123 change")
        self.assertFalse((two / "billing.tf").exists())
        self.assertEqual(self.git(two, "status", "--porcelain"), "")
        self.assertNotEqual(self.git(one, "rev-parse", "HEAD"), self.git(two, "rev-parse", "HEAD"))

        caches = list((self.tmp / "cache").iterdir())
        self.assertEqual(len(caches), 1, "both workspaces must share one cached clone")
        meta = json.loads((self.workspace("PLAT-456") / ".workspace.json").read_text(encoding="utf-8"))
        self.assertEqual((meta["repos"], meta["branch"]), (["origin"], "PLAT-456"))

    def test_the_branch_starts_from_the_latest_default_branch(self):
        origin = self.make_origin()
        self.install("--repo", str(origin), ticket="PLAT-123")
        (origin / "later.tf").write_text("# merged after the first ticket started\n", encoding="utf-8")
        self.commit(origin, "later change on main")
        self.install("--repo", str(origin), ticket="PLAT-456")
        self.assertTrue((self.workspace("PLAT-456") / "repos" / "origin" / "later.tf").exists())
        self.assertFalse((self.workspace("PLAT-123") / "repos" / "origin" / "later.tf").exists())

    def test_running_again_keeps_the_worktree_and_its_commits(self):
        origin = self.make_origin()
        self.install("--repo", str(origin))
        tree = self.ws / "repos" / "origin"
        (tree / "wip.tf").write_text("# wip\n", encoding="utf-8")
        self.commit(tree, "wip")
        head = self.git(tree, "rev-parse", "HEAD")
        result = self.install("--repo", str(origin))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.git(tree, "rev-parse", "HEAD"), head)

    def test_a_branch_that_already_exists_on_the_remote_is_continued(self):
        origin = self.make_origin()
        self.git(origin, "checkout", "-q", "-b", "PLAT-123")
        (origin / "started.tf").write_text("# a colleague started this\n", encoding="utf-8")
        self.commit(origin, "started elsewhere")
        self.git(origin, "checkout", "-q", "main")
        self.install("--repo", str(origin))
        tree = self.ws / "repos" / "origin"
        self.assertEqual(self.git(tree, "branch", "--show-current"), "PLAT-123")
        self.assertTrue((tree / "started.tf").exists())

    def test_the_same_branch_cannot_be_open_in_two_workspaces(self):
        origin = self.make_origin()
        self.install("--repo", str(origin), "--branch", "shared", ticket="PLAT-123")
        result = self.install("--repo", str(origin), "--branch", "shared", ticket="PLAT-456")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("open in another workspace", result.stderr)

    def test_a_deleted_workspace_does_not_block_recreating_it(self):
        origin = self.make_origin()
        self.install("--repo", str(origin))
        shutil.rmtree(self.ws)
        result = self.install("--repo", str(origin))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.git(self.ws / "repos" / "origin", "branch", "--show-current"), "PLAT-123")

    def test_clone_mode_makes_an_independent_full_clone(self):
        origin = self.make_origin()
        result = self.install("--repo", str(origin), "--clone")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue((self.ws / "repos" / "origin" / ".git").is_dir())
        self.assertFalse((self.tmp / "cache").exists())


class SessionStartTests(WorkspaceCase):
    def test_reports_ticket_tasks_and_brain_entry_points(self):
        self.install()
        (self.ws / "tasks" / "T01-state.md").write_text(
            "---\nid: T01\ntitle: State bucket exists\nstatus: done\nverified: no\n---\n", encoding="utf-8")
        (self.ws / "tasks" / "T02-backend.md").write_text(
            "---\nid: T02\ntitle: Backend configured\nstatus: todo\nverified: no\n---\n", encoding="utf-8")
        out = self.hook("session_start.py")
        self.assertEqual(out.returncode, 0)
        self.assertIn("PLAT-123", out.stdout)
        self.assertIn("Run /ticket", out.stdout)
        self.assertIn("[done] T01 State bucket exists  <- done but NOT verified", out.stdout)
        self.assertIn("[todo] T02 Backend configured", out.stdout)
        self.assertIn("How this brain works", out.stdout)
        self.assertIn("company/", out.stdout)

    def test_survives_a_missing_brain(self):
        self.install()
        shutil.rmtree(self.brain)
        out = self.hook("session_start.py")
        self.assertEqual(out.returncode, 0)
        self.assertIn("not reachable", out.stdout)

    def test_survives_a_corrupt_workspace_file(self):
        self.install()
        (self.ws / ".workspace.json").write_text("{not json", encoding="utf-8")
        self.assertEqual(self.hook("session_start.py").returncode, 0)


class GuardTests(WorkspaceCase):
    ASK = [
        "terraform apply -auto-approve",
        "terraform -chdir=envs/prod destroy",
        "cd infra && terraform apply tfplan",
        "terraform state rm aws_s3_bucket.state",
        "kubectl apply -f deploy.yaml",
        "kubectl -n prod delete pod api-0",
        "helm upgrade --install api ./chart",
        "git push --force origin main",
        "git push -f",
    ]
    PASS = [
        "terraform plan -out=tfplan",
        "terraform validate",
        "terraform fmt -check -recursive",
        "kubectl get pods -A",
        "kubectl apply --dry-run=client -f deploy.yaml",
        "helm template ./chart",
        "git push origin feature/plat-123",
        "ls -la",
    ]

    def decision(self, command):
        out = self.hook("guard.py", {"tool_name": "Bash", "tool_input": {"command": command}})
        self.assertEqual(out.returncode, 0, out.stderr)
        if not out.stdout.strip():
            return None
        return json.loads(out.stdout)["hookSpecificOutput"]["permissionDecision"]

    def test_asks_before_destructive_commands(self):
        self.install()
        for command in self.ASK:
            with self.subTest(command=command):
                self.assertEqual(self.decision(command), "ask")

    def test_stays_out_of_the_way_of_safe_commands(self):
        self.install()
        for command in self.PASS:
            with self.subTest(command=command):
                self.assertIsNone(self.decision(command))

    def test_asks_before_writing_to_jira_but_not_before_reading(self):
        self.install()
        write = self.hook("guard.py", {"tool_name": "mcp__atlassian__addCommentToJiraIssue", "tool_input": {}})
        read = self.hook("guard.py", {"tool_name": "mcp__atlassian__getJiraIssue", "tool_input": {}})
        self.assertIn('"ask"', write.stdout)
        self.assertEqual(read.stdout.strip(), "")

    def test_ignores_input_it_does_not_understand(self):
        self.install()
        for stdin in ("", "not json", "{}"):
            out = run([PY, str(self.ws / ".claude" / "hooks" / "guard.py")], cwd=self.ws, stdin=stdin)
            self.assertEqual((out.returncode, out.stdout.strip()), (0, ""))


class ValidateTests(WorkspaceCase):
    def profile(self, command):
        path = self.ws / ".claude" / "profiles" / "stub.json"
        path.write_text(json.dumps({"validators": [{"name": "stub", "glob": "*.txt", "command": command}]}),
                        encoding="utf-8")

    def edit(self, name):
        target = self.ws / "scratch" / name
        target.write_text("content\n", encoding="utf-8")
        return self.hook("validate.py", {"tool_name": "Write", "tool_input": {"file_path": str(target)}})

    def test_reports_a_failing_validator_to_the_agent(self):
        self.install()
        self.profile(["git", "hash-object", "--no-such-flag", "{file}"])
        out = self.edit("a.txt")
        self.assertEqual(out.returncode, 2)
        self.assertIn("stub failed on a.txt", out.stderr)

    def test_is_silent_when_the_validator_passes(self):
        self.install()
        self.profile(["git", "hash-object", "{file}"])
        out = self.edit("a.txt")
        self.assertEqual((out.returncode, out.stderr), (0, ""))

    def test_skips_files_no_validator_applies_to(self):
        self.install()
        self.profile(["git", "hash-object", "--no-such-flag", "{file}"])
        self.assertEqual(self.edit("a.md").returncode, 0)

    def test_skips_a_validator_whose_tool_is_not_installed(self):
        self.install()
        self.profile(["this-tool-does-not-exist-anywhere", "{file}"])
        self.assertEqual(self.edit("a.txt").returncode, 0)


class BrainLintTests(WorkspaceCase):
    def lint(self, *args):
        return run([PY, str(self.brain / "_tools" / "brain_lint.py"), *args])

    def setUp(self):
        super().setUp()
        self.install()

    def test_fresh_brain_is_clean(self):
        out = self.lint()
        self.assertEqual(out.returncode, 0, out.stdout)

    def test_detects_a_note_without_front_matter(self):
        (self.brain / "runbooks" / "orphan.md").write_text("# no front matter\n", encoding="utf-8")
        out = self.lint()
        self.assertEqual(out.returncode, 1)
        self.assertIn("runbooks/orphan.md: front matter missing", out.stdout)

    def test_detects_a_note_missing_from_its_index_and_fix_repairs_it(self):
        note = "---\ntitle: Drain a node\ntype: runbook\nsummary: Steps to drain a node safely.\nupdated: 2026-12-01\nstatus: current\n---\n"
        (self.brain / "runbooks" / "drain-node.md").write_text(note, encoding="utf-8")
        self.assertIn("runbooks/index.md: generated index is out of date", self.lint().stdout)
        self.assertEqual(self.lint("--fix").returncode, 0)
        index = (self.brain / "runbooks" / "index.md").read_text(encoding="utf-8")
        self.assertIn("- [Drain a node](drain-node.md): Steps to drain a node safely.", index)

    def test_detects_a_broken_link(self):
        path = self.brain / "systems" / "remote-state.md"
        path.write_text(path.read_text(encoding="utf-8") + "\nSee [gone](../runbooks/gone.md).\n", encoding="utf-8")
        out = self.lint()
        self.assertEqual(out.returncode, 1)
        self.assertIn("broken link to ../runbooks/gone.md", out.stdout)

    def test_a_new_section_is_picked_up_without_changing_the_tool(self):
        section = self.brain / "postmortems"
        section.mkdir()
        (section / "index.md").write_text(
            "---\ndescription: Incident reviews with timeline and actions.\n---\n\n# Postmortems\n", encoding="utf-8")
        self.assertEqual(self.lint("--fix").returncode, 0)
        root = (self.brain / "index.md").read_text(encoding="utf-8")
        self.assertIn("- [postmortems/](postmortems/index.md): Incident reviews with timeline and actions.", root)

    def test_a_section_without_description_is_an_error(self):
        (self.brain / "misc").mkdir()
        out = self.lint("--fix")
        self.assertEqual(out.returncode, 1)
        self.assertIn("misc/index.md: front matter needs a real 'description'", out.stdout)


if __name__ == "__main__":
    unittest.main()
