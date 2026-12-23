"""User-scope (--scope user) placement: global adapter table, HOME root,
refusal variants, env-override skips, cursor instructions limitation."""

from __future__ import annotations

import os
import subprocess
import tempfile
from pathlib import Path

from installer_fixtures import INSTALL_SH, REPO, InstallerTestCase

CATALOG = REPO


class UserScopeTestCase(InstallerTestCase):
    DOM = ("--domains", "omd-standards,literature-search")

    def make_home(self) -> str:
        td = tempfile.TemporaryDirectory(prefix="omd-home-")
        self._tmpdirs.append(td)
        root = Path(td.name).resolve()
        # macOS: /var resolves under /private; canonicalize like install.sh
        return os.popen(f'cd "{root}" && pwd -P').read().strip()

    def run_user(
        self,
        home: str,
        *args: str,
        env: dict[str, str] | None = None,
        install_sh: Path | None = None,
        check_rc: int | None = 0,
    ) -> subprocess.CompletedProcess[str]:
        e = dict(os.environ)
        e["HOME"] = home
        e.pop("CODEX_HOME", None)
        e.pop("COPILOT_HOME", None)
        if env:
            e.update(env)
        cmd = ["bash", str(install_sh or INSTALL_SH), "--scope", "user", *args]
        if "--no-interactive" not in args:
            cmd.append("--no-interactive")
        proc = subprocess.run(
            cmd, input="", capture_output=True, text=True, timeout=300, env=e,
        )
        if check_rc is not None and proc.returncode != check_rc:
            self.fail(
                f"install.sh rc={proc.returncode} (want {check_rc})\n"
                f"cmd: {' '.join(cmd)}\nstdout:\n{proc.stdout}\nstderr:\n{proc.stderr}"
            )
        return proc

    def test_user_scope_placement_all_agents(self) -> None:
        home = self.make_home()
        p = self.run_user(home, "--agents", "all", "--mode", "copy", *self.DOM)
        root = Path(home)
        self.assertIn("install: scope=user (global under", p.stdout)
        # skills dirs per the global adapter table
        for sdir in (".claude/skills", ".agents/skills", ".copilot/skills", ".kiro/skills"):
            self.assertTrue((root / sdir).is_dir(), sdir)
        self.assertTrue(any((root / ".claude/skills").glob("*/SKILL.md")))
        # managed blocks per agent
        for block in (".claude/CLAUDE.md", ".codex/AGENTS.md",
                      ".config/opencode/AGENTS.md", ".gemini/GEMINI.md"):
            text = (root / block).read_text()
            self.assertIn("<!-- omd-skills:begin", text, block)
            self.assertIn(
                "Source: .github/instructions/ee2-standards.instructions.md", text, block)
        # copilot: verbatim instruction files under ~/.copilot/instructions
        src = CATALOG / ".github" / "instructions" / "ee2-standards.instructions.md"
        dst = root / ".copilot/instructions/ee2-standards.instructions.md"
        self.assertEqual(dst.read_bytes(), src.read_bytes())
        self.assertIn("inclusion: always",
                      (root / ".kiro/steering/omd-base.md").read_text())
        # cursor: skills only, instructions skipped with guidance
        self.assertFalse((root / ".cursor/rules").exists())
        self.assertIn("cursor: user rules live in the Cursor settings UI", p.stdout)
        # record lives under HOME
        self.assertTrue((root / ".omd/omd-skills.lock").is_file())

    def test_kiro_user_skills_only(self) -> None:
        home = self.make_home()
        self.run_user(home, "--agents", "kiro", "--mode", "copy",
                      "--skills-only", "--skills", "literature-search")
        root = Path(home)
        self.assertTrue((root / ".kiro/skills/literature-search/SKILL.md").is_file())
        self.assertFalse((root / ".kiro/steering").exists())

    def test_scope_user_rejects_project_flag(self) -> None:
        home = self.make_home()
        p = self.run_user(home, "--agents", "claude", "--project", home,
                          *self.DOM, check_rc=2)
        self.assertIn("--scope user", p.stderr)

    def test_scope_bad_value(self) -> None:
        home = self.make_home()
        # run_user prepends --scope user; the later --scope bogus wins and
        # must be rejected by value validation.
        self.run_user(home, "--scope", "bogus", "--agents", "claude", check_rc=2)

    def test_codex_home_override_skips_codex(self) -> None:
        home = self.make_home()
        p = self.run_user(home, "--agents", "codex,claude", "--mode", "copy",
                          *self.DOM, env={"CODEX_HOME": home + "/elsewhere"})
        self.assertIn("skipping codex (CODEX_HOME", p.stderr)
        self.assertFalse((Path(home) / ".codex/AGENTS.md").exists())
        self.assertTrue((Path(home) / ".claude/CLAUDE.md").is_file())

    def test_all_agents_skipped_by_overrides_refuses(self) -> None:
        home = self.make_home()
        self.run_user(home, "--agents", "codex", *self.DOM,
                      env={"CODEX_HOME": home + "/elsewhere"}, check_rc=3)


class UserScopeLifecycleTestCase(UserScopeTestCase):
    def test_skills_only_install_refresh_and_uninstall_preserve_instructions(self) -> None:
        home = self.make_home()
        root = Path(home)
        args = ("--agents", "codex,copilot", "--mode", "copy", "--skills",
                "literature-search")
        self.run_user(home, *args, "--skills-only")
        block = root / ".codex" / "AGENTS.md"
        instructions = root / ".copilot" / "instructions"
        skill = root / ".agents" / "skills" / "literature-search" / "SKILL.md"
        self.assertTrue(skill.is_file())
        self.assertFalse(block.exists())
        self.assertFalse(instructions.exists())
        self.assertTrue(all(entry["type"] == "skill" for entry in self.lock_entries(home)))

        self.run_user(home, *args, "--instructions")
        rule = instructions / "ee2-standards.instructions.md"
        rule.write_text(rule.read_text() + "\nLocal instruction edit.\n")
        before_block, before_rule = block.read_bytes(), rule.read_bytes()
        before_records = [entry for entry in self.lock_entries(home)
                          if entry["type"] != "skill"]
        self.run_user(home, *args, "--skills-only")
        self.run_user(home, *args, "--skills-only", "--uninstall")

        self.assertEqual(block.read_bytes(), before_block)
        self.assertEqual(rule.read_bytes(), before_rule)
        self.assertEqual(self.lock_entries(home), before_records)
        self.assertFalse(skill.exists())
        self.assertFalse((root / ".copilot" / "skills" / "literature-search").exists())


    def test_refresh_moves_global_language_guidance_into_skills(self) -> None:
        home = self.make_home()
        catalog = self.make_catalog_copy()
        old_rules = ("bash", "cpp", "fortran", "python")
        new_skills = tuple(f"{name}-guidance" for name in old_rules)
        sources = catalog / ".github" / "instructions"
        for name in old_rules:
            (sources / f"{name}.instructions.md").write_text(
                "---\ndescription: Old language guidance\napplyTo: '**/*'\n---\n"
                "Old passive language guidance\n",
            )
        args = ("--agents", "codex,copilot", "--mode", "copy", "--skills",
                ",".join(new_skills), "--instructions")
        self.run_user(home, *args, install_sh=catalog / "install.sh")
        root = Path(home)
        installed = root / ".copilot" / "instructions"
        for name in old_rules:
            self.assertTrue((installed / f"{name}.instructions.md").is_file())
            (sources / f"{name}.instructions.md").unlink()
        edited = installed / "python.instructions.md"
        edited.write_text("User-owned Python guidance\n")

        self.run_user(home, *args, install_sh=catalog / "install.sh")

        for name in old_rules[:-1]:
            self.assertFalse((installed / f"{name}.instructions.md").exists())
        self.assertEqual(edited.read_text(), "User-owned Python guidance\n")
        block = (root / ".codex" / "AGENTS.md").read_text()
        self.assertNotIn("Old passive language guidance", block)
        self.assertIn("ee2-standards.instructions.md", block)
        for name in new_skills:
            for dest in (".agents", ".copilot"):
                self.assertTrue((root / dest / "skills" / name / "SKILL.md").is_file())

    def test_refresh_after_catalog_change(self) -> None:
        home = self.make_home()
        cat = self.make_catalog_copy()
        self.run_user(home, "--agents", "claude", "--mode", "copy", *self.DOM,
                      install_sh=cat / "install.sh")
        f = cat / ".github/instructions/ee2-standards.instructions.md"
        f.write_text(f.read_text() + "\nrefresh-marker\n")
        p = self.run_user(home, "--agents", "claude", "--mode", "copy", *self.DOM,
                          install_sh=cat / "install.sh")
        self.assertIn("refreshed", p.stdout)
        self.assertIn("refresh-marker", (Path(home) / ".claude/CLAUDE.md").read_text())

    def test_local_edit_protected_non_interactive(self) -> None:
        home = self.make_home()
        self.run_user(home, "--agents", "copilot", "--mode", "copy", *self.DOM)
        dst = Path(home) / ".copilot/instructions/ee2-standards.instructions.md"
        dst.write_text(dst.read_text() + "\nmy local edit\n")
        p = self.run_user(home, "--agents", "copilot", "--mode", "copy", *self.DOM,
                          check_rc=3)
        self.assertIn("skipped-local-edit", p.stdout)
        self.assertIn("my local edit", dst.read_text())

    def test_uninstall_shared_skills_untag(self) -> None:
        home = self.make_home()
        self.run_user(home, "--agents", "codex,gemini", "--mode", "copy", *self.DOM)
        self.run_user(home, "--agents", "codex", "--uninstall")
        entries = self.lock_entries(home)
        shared = [e for e in entries
                  if e["type"] == "skill" and e["path"].startswith(".agents/skills/")]
        self.assertTrue(shared)
        for e in shared:
            self.assertEqual(e["agents"], ["gemini"])
        self.assertFalse((Path(home) / ".codex/AGENTS.md").exists())
        self.assertTrue((Path(home) / ".gemini/GEMINI.md").is_file())
        self.run_user(home, "--agents", "all", "--uninstall")
        self.assertFalse((Path(home) / ".omd").exists())
        self.assertFalse((Path(home) / ".agents/skills").exists())

    def test_foreign_omd_refused(self) -> None:
        home = self.make_home()
        omd = Path(home) / ".omd"
        omd.mkdir()
        (omd / "foreign.txt").write_text("not ours\n")
        self.run_user(home, "--agents", "claude", *self.DOM, check_rc=3)
        self.assertTrue((omd / "foreign.txt").is_file())

    def test_destination_inside_catalog_refused(self) -> None:
        home = self.make_home()
        cat = self.make_catalog_copy()
        # Make the catalog root BE ~/.claude so the managed skills destination
        # (~/.claude/skills) sits inside the catalog tree.
        inside = Path(home) / ".claude"
        cat.rename(inside)
        p = self.run_user(home, "--agents", "claude", *self.DOM,
                          install_sh=inside / "install.sh", check_rc=3)
        self.assertIn("is inside the catalog", p.stderr)

    def test_uninstall_without_record_is_noop(self) -> None:
        home = self.make_home()
        p = self.run_user(home, "--agents", "all", "--uninstall")
        self.assertIn("no install record", p.stdout)
