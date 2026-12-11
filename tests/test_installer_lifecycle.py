"""US2/US3: idempotence, refresh-on-catalog-change, stale pruning, uninstall
semantics, local-edit protection, and mode switching (tasks T020/T021/T022/
T023/T024/T025; quickstart V3/V4/V5/V6 scenarios)."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

from installer_fixtures import INSTALL_SH, InstallerTestCase


class TestIdempotence(InstallerTestCase):
    """SC-003: re-install with no catalog change mutates nothing but ts."""

    def test_t020_reinstall_is_unchanged(self) -> None:
        proj = self.make_project()
        p1 = self.run_installer(proj, "--agents", "all", "--domains", "hpc-skills")
        self.assertIn("created=1", p1.stdout)
        tree1 = self.tree_hash(proj)
        lock1 = self.lock_entries(proj)
        p2 = self.run_installer(proj, "--agents", "all", "--domains", "hpc-skills")
        self.assertNotIn("created=1", p2.stdout)
        self.assertNotIn("refreshed=1", p2.stdout)
        self.assertIn("unchanged=1", p2.stdout)
        self.assertEqual(tree1, self.tree_hash(proj), "tree must not drift")
        lock2 = self.lock_entries(proj)
        self.assertEqual(len(lock1), len(lock2))
        for a, b in zip(lock1, lock2):
            a = {k: v for k, v in a.items() if k != "ts"}
            b = {k: v for k, v in b.items() if k != "ts"}
            self.assertEqual(a, b, "record must only refresh timestamps")



class TestCacheHygiene(InstallerTestCase):
    """A cache in the catalog source must never reach a project or the record.

    The wheel build skips ``__pycache__``/``*.pyc``/``.DS_Store``, so a clone
    install that carried them would both litter the project and make the recorded
    hash differ from a ``pipx`` install of the same catalog. Dropping them keeps
    those two paths byte-identical and keeps re-installs idempotent.
    """

    def test_installed_tree_excludes_caches_from_the_source(self) -> None:
        cat = self.make_catalog_copy()
        cache = cat / "skills" / "hpc-skills" / "slurm" / "scripts" / "__pycache__"
        cache.mkdir(parents=True, exist_ok=True)
        (cache / "stale.cpython-314.pyc").write_bytes(b"byte-compiled droppings")
        (cat / "skills" / "hpc-skills" / "slurm" / ".DS_Store").write_bytes(b"dropping")
        proj = self.make_project()
        p1 = self.run_installer(proj, "--agents", "codex", "--mode", "copy",
                                "--domains", "hpc-skills",
                                install_sh=cat / "install.sh")
        self.assertIn("created=1", p1.stdout)
        installed = Path(proj) / ".agents" / "skills" / "slurm"
        self.assertFalse((installed / "scripts" / "__pycache__").exists(),
                         "byte-compiled caches must not be installed")
        self.assertFalse((installed / ".DS_Store").exists(),
                         "Finder droppings must not be installed")
        self.assertTrue((installed / "SKILL.md").is_file(), "the skill itself installs")
        # the recorded hash describes the installed tree, so a re-run is unchanged
        p2 = self.run_installer(proj, "--agents", "codex", "--mode", "copy",
                                "--domains", "hpc-skills",
                                install_sh=cat / "install.sh")
        self.assertIn("unchanged=1", p2.stdout,
                     "a cache in the source must not look like a catalog change")

    def test_dirty_and_clean_catalogs_install_identically(self) -> None:
        """The clone path must match a cache-free catalog byte for byte."""
        dirty = self.make_catalog_copy()
        clean = self.make_catalog_copy()
        for root in (dirty, clean):
            for dirpath, dirnames, filenames in os.walk(root / "skills"):
                for name in list(dirnames) + list(filenames):
                    if name == "__pycache__" or name.endswith((".pyc", ".DS_Store")):
                        target = Path(dirpath) / name
                        (shutil.rmtree if target.is_dir() else target.unlink)(target)
        cache = dirty / "skills" / "hpc-skills" / "slurm" / "scripts" / "__pycache__"
        cache.mkdir(parents=True, exist_ok=True)
        (cache / "a.pyc").write_bytes(b"compiled at some point")
        (dirty / "skills" / "hpc-skills" / "slurm" / ".DS_Store").write_bytes(b"finder")

        proj_dirty = self.make_project()
        proj_clean = self.make_project()
        self.run_installer(proj_dirty, "--agents", "codex", "--mode", "copy",
                           "--domains", "hpc-skills", install_sh=dirty / "install.sh")
        self.run_installer(proj_clean, "--agents", "codex", "--mode", "copy",
                           "--domains", "hpc-skills", install_sh=clean / "install.sh")
        self.assertEqual(self.tree_hash(proj_dirty), self.tree_hash(proj_clean),
                         "a stray cache must not change what a project receives")
        hashes = [{e["path"]: e.get("hash") for e in self.lock_entries(proj)}
                  for proj in (proj_dirty, proj_clean)]
        self.assertEqual(hashes[0], hashes[1], "recorded hashes must agree")


class TestCatalogChange(InstallerTestCase):
    """US2: content of an edited catalog refreshes; deleted leaves prune."""

    def test_instruction_rename_preserves_user_edits_and_uninstall(self) -> None:
        cat = self.make_catalog_copy()
        source = cat / ".github/instructions"
        old = source / "migration-old.instructions.md"
        old.write_text("---\ndescription: migration\napplyTo: '**/*'\n---\nOld content\n")
        proj = self.make_project()
        self.run_installer(proj, "--agents", "copilot", "--domains", "literature-search", install_sh=cat / "install.sh")
        target = Path(proj) / ".github/instructions/migration-old.instructions.md"
        target.write_text(target.read_text() + "user edit\n")
        old.rename(source / "migration-new.instructions.md")
        self.run_installer(proj, "--agents", "copilot", "--domains", "literature-search", install_sh=cat / "install.sh", check_rc=None)
        self.assertIn("user edit", target.read_text())
        self.assertTrue((target.parent / "migration-new.instructions.md").exists())
        self.run_installer(proj, "--agents", "copilot", "--uninstall", install_sh=cat / "install.sh", check_rc=None)
        self.assertIn("user edit", target.read_text())

    def test_instruction_rename_prunes_only_managed_stale_file(self) -> None:
        cat = self.make_catalog_copy()
        source = cat / ".github/instructions"
        old = source / "migration-old.instructions.md"
        old.write_text("---\ndescription: migration\napplyTo: '**/*'\n---\nOld content\n")
        proj = self.make_project()
        self.run_installer(proj, "--agents", "copilot,cursor", "--domains", "literature-search", install_sh=cat / "install.sh")
        target = Path(proj) / ".github/instructions"
        cursor_old = Path(proj) / ".cursor/rules/migration-old.mdc"
        foreign = target / "my-own.instructions.md"
        foreign.write_text("user-owned\n")
        old.rename(source / "migration-new.instructions.md")
        self.run_installer(proj, "--agents", "copilot", "--domains", "literature-search", install_sh=cat / "install.sh")
        self.assertFalse((target / "migration-old.instructions.md").exists())
        self.assertTrue((target / "migration-new.instructions.md").is_file())
        self.assertTrue(cursor_old.is_file(), "unselected adapter must remain untouched")
        self.assertEqual(foreign.read_text(), "user-owned\n")
        self.run_installer(proj, "--agents", "copilot", "--uninstall", install_sh=cat / "install.sh")
        self.assertEqual(foreign.read_text(), "user-owned\n")

    def test_stale_missing_symlink_is_pruned_from_record(self) -> None:
        cat = self.make_catalog_copy()
        proj = self.make_project()
        self.run_installer(proj, "--agents", "copilot", "--mode", "symlink",
                           "--domains", "hpc-skills", install_sh=cat / "install.sh")
        installed = Path(proj) / ".github/skills/slurm"
        self.assertTrue(installed.is_symlink())
        installed.unlink()
        shutil.rmtree(cat / "skills/hpc-skills/slurm")
        self.run_installer(proj, "--agents", "copilot", "--mode", "symlink",
                           "--domains", "hpc-skills", install_sh=cat / "install.sh")
        self.assertNotIn(".github/skills/slurm",
                         {entry["path"] for entry in self.lock_entries(proj)})

    def test_t021_leaf_edit_refreshes_and_deletion_prunes(self) -> None:
        cat = self.make_catalog_copy()
        proj = self.make_project()
        self.run_installer(proj, "--agents", "codex", "--mode", "copy",
                            "--domains", "hpc-skills", install_sh=cat / "install.sh")
        before = self.tree_hash(proj)
        # (a) leaf content change -> refresh that path only
        (cat / "skills" / "hpc-skills" / "slurm" / "SKILL.md").write_text(
            "# slurm\n\nedited by catalog\n")
        p2 = self.run_installer(proj, "--agents", "codex", "--mode", "copy",
                                "--domains", "hpc-skills",
                                install_sh=cat / "install.sh")
        self.assertIn("slurm refreshed=1", p2.stdout)
        self.assertNotEqual(before, self.tree_hash(proj))
        # (b) leaf removal -> stale path pruned from project and record
        shutil.rmtree(cat / "skills" / "hpc-skills" / "pbs")
        self.run_installer(proj, "--agents", "codex", "--mode", "copy",
                                "--domains", "hpc-skills",
                                install_sh=cat / "install.sh")
        self.assertFalse((Path(proj) / ".agents" / "skills" / "pbs").exists(),
                         "stale skill must be removed")
        self.assertNotIn(".agents/skills/pbs",
                         {e["path"] for e in self.lock_entries(proj)})
        self.assertTrue((Path(proj) / ".agents" / "skills" / "slurm").is_dir())

    def test_t021_stale_pruning_is_scope_limited(self) -> None:
        cat = self.make_catalog_copy()
        proj = self.make_project()
        self.run_installer(proj, "--agents", "codex", "--mode", "copy")
        self.assertIn(".agents/skills/ee2-standards", self.paths_in(proj, "skill"))
        shutil.rmtree(cat / "skills" / "hpc-skills" / "slurm")
        # refresh only hpc-skills: omd entries outside the scope stay put
        p = self.run_installer(proj, "--agents", "codex", "--mode", "copy",
                               "--domains", "hpc-skills",
                               install_sh=cat / "install.sh")
        self.assertTrue((Path(proj) / ".agents" / "skills" / "ee2-standards").exists())
        self.assertFalse((Path(proj) / ".agents" / "skills" / "slurm").exists())
        # and an out-of-scope refresh never prunes the deleted leaf's peers
        self.assertIn(".agents/skills/git-commit", self.paths_in(proj, "skill"))

        del p


class TestUninstall(InstallerTestCase):
    """US3: full clean, shared-path tag pruning, foreign-file survival."""

    def test_t022_full_uninstall_restores_project(self) -> None:
        proj = self.make_project(files={"README.md": "mine\n"})
        baseline = self.tree_hash(proj)
        self.run_installer(proj, "--agents", "all")
        self.run_installer(proj, "--agents", "all", "--uninstall")
        self.assertEqual(baseline, self.tree_hash(proj),
                         "project must be pristine after full uninstall")
        self.assertFalse((Path(proj) / ".omd").exists(),
                         ".omd must be torn down when the record empties")
        self.assertTrue((Path(proj) / "README.md").is_file())

    def test_t023_agent_filtered_uninstall_keeps_shared_paths(self) -> None:
        proj = self.make_project()
        self.run_installer(proj, "--agents", "codex,opencode,gemini",
                           "--mode", "copy", "--domains", "hpc-skills")
        shared = Path(proj) / ".agents" / "skills" / "slurm"
        self.assertTrue(shared.is_dir())
        entry = [e for e in self.lock_entries(proj) if e["path"] == ".agents/skills/slurm"][0]
        self.assertEqual(sorted(entry["agents"]), ["codex", "gemini", "opencode"])
        self.run_installer(proj, "--agents", "codex", "--uninstall")
        self.assertTrue(shared.is_dir(), "shared path survives while other agents use it")
        entry = [e for e in self.lock_entries(proj) if e["path"] == ".agents/skills/slurm"][0]
        self.assertEqual(sorted(entry["agents"]), ["gemini", "opencode"])
        # AGENTS.md (codex+opencode shared) keeps existing until last agent leaves
        self.assertTrue((Path(proj) / "AGENTS.md").is_file())
        # gemini skills live under .agents/skills too; claude none installed
        self.run_installer(proj, "--agents", "gemini", "--uninstall")
        self.assertTrue(shared.is_dir(), "opencode still references it")
        self.run_installer(proj, "--agents", "opencode", "--uninstall")
        self.assertFalse(shared.exists())
        self.assertFalse((Path(proj) / "AGENTS.md").exists())

    def test_t023_rules_block_uninstall_preserves_host_file(self) -> None:
        proj = self.make_project(files={
            "CLAUDE.md": "# My prose\n\nkeep me\n",
        })
        self.run_installer(proj, "--agents", "claude", "--domains", "omd-standards")
        claude_md = Path(proj) / "CLAUDE.md"
        text = claude_md.read_text()
        self.assertIn("# My prose", text)
        self.assertIn(self.MARK_BEGIN, text)
        self.run_installer(proj, "--agents", "claude", "--uninstall")
        after = claude_md.read_text()
        self.assertIn("# My prose", after, "user prose must survive")
        self.assertNotIn("omd-skills", after, "managed blocks must be stripped")
        self.assertNotIn("genesis-skills", after, "no block of any generation may remain")

    def test_t024_foreign_file_in_skill_dir_survives_uninstall(self) -> None:
        proj = self.make_project()
        self.run_installer(proj, "--agents", "codex", "--mode", "copy",
                           "--domains", "literature-search")
        d = Path(proj) / ".agents" / "skills" / "literature-search"
        (d / "user-notes.md").write_text("local research\n")
        p = self.run_installer(proj, "--agents", "codex", "--uninstall")
        self.assertTrue((d / "user-notes.md").is_file(),
                        "foreign files force directory retention")
        self.assertIn("files kept", p.stderr, "warn on retained foreign dir")
        lock = Path(proj) / ".omd" / "omd-skills.lock"
        kept_paths = ({e["path"] for e in self.lock_entries(proj)}
                      if lock.is_file() else set())
        self.assertNotIn(".agents/skills/literature-search", kept_paths,
                         "record entry is dropped even when dir is kept")


    def test_uninstall_removes_skill_from_every_agent_dir(self) -> None:
        """The staging copy is shared by all dirs holding one skill.

        Regression: clearing ``.omd/omd-skills.lock.d/skills/<name>`` inside
        the record pass meant the ownership check for every later copy of the
        same skill found no reference to compare against, decided the
        directory was foreign, and left it in place -- so ``--agents all``
        (three agent dirs per skill) removed one copy and silently orphaned
        the other two.
        """
        proj = self.make_project()
        self.run_installer(proj, "--agents", "all", "--mode", "copy",
                           "--skills", "cmake-hpc")
        dirs = self.skill_dirs(proj, "cmake-hpc")
        self.assertGreater(len(dirs), 1, "multi-agent install is the point")
        proc = self.run_installer(proj, "--agents", "all", "--uninstall")
        for d in dirs:
            self.assertFalse(d.exists(), f"{d} must be removed by uninstall")
        self.assertNotIn("did not create", proc.stderr,
                         "the copies are ours; no foreign-content warning")

    def test_scoped_uninstall_matches_individual_skill_names(self) -> None:
        """``--skills`` on uninstall selects skills, not only domains.

        Regression: scope was tested against domain names only, so a flat
        skill (no domain path component) matched nothing and an individually
        scoped uninstall removed no skill copies at all.
        """
        proj = self.make_project()
        self.run_installer(proj, "--agents", "all", "--mode", "copy",
                           "--skills", "git-commit,cmake-hpc")
        flat = self.skill_dirs(proj, "git-commit")
        kept = self.skill_dirs(proj, "cmake-hpc")
        self.assertTrue(flat and kept)
        proc = self.run_installer(proj, "--agents", "all",
                                  "--skills", "git-commit", "--uninstall")
        self.assertEqual("", proc.stderr.strip(), "no warnings expected")
        for d in flat:
            self.assertFalse(d.exists(), f"{d} is in scope and must go")
        for d in kept:
            self.assertTrue(d.is_dir(), f"{d} is out of scope and must stay")
        paths = {e["path"] for e in self.lock_entries(proj)} \
            if (Path(proj) / ".omd" / "omd-skills.lock").is_file() else set()
        self.assertFalse(any("git-commit" in p for p in paths))
        self.assertTrue(any("cmake-hpc" in p for p in paths))


class TestLocalEditProtection(InstallerTestCase):
    """US4: edits after install are never silently clobbered."""

    def _install_copy(self, proj: str) -> Path:
        self.run_installer(proj, "--agents", "codex", "--mode", "copy",
                           "--domains", "literature-search")
        return Path(proj) / ".agents" / "skills" / "literature-search" / "SKILL.md"

    def test_t025_non_interactive_skips_with_exit_3(self) -> None:
        proj = self.make_project()
        skill_md = self._install_copy(proj)
        skill_md.write_text(skill_md.read_text() + "\nlocal edit\n")
        skip = self.run_installer(proj, "--agents", "codex", "--mode", "copy",
                                  "--domains", "literature-search", check_rc=3)
        self.assertIn("skipped-local-edit", skip.stdout + skip.stderr)
        self.assertIn("local edit", skill_md.read_text(),
                      "the local edit must still be there")

    def test_t025_interactive_confirm_refreshes(self) -> None:
        proj = self.make_project()
        skill_md = self._install_copy(proj)
        skill_md.write_text("totally mine\n")
        p = self.run_installer(
            proj, "--agents", "codex", "--mode", "copy",
            "--domains", "literature-search",
            stdin="y\n", env={"OMD_FORCE_INTERACTIVE": "1"})
        self.assertIn("refreshed=1", p.stdout)
        self.assertNotIn("totally mine", skill_md.read_text())

    def test_t025_interactive_decline_keeps_edit(self) -> None:
        proj = self.make_project()
        skill_md = self._install_copy(proj)
        skill_md.write_text("totally mine\n")
        self.run_installer(
            proj, "--agents", "codex", "--mode", "copy",
            "--domains", "literature-search",
            stdin="n\n", env={"OMD_FORCE_INTERACTIVE": "1"}, check_rc=3)
        self.assertIn("totally mine", skill_md.read_text())


class TestModeSwitch(InstallerTestCase):
    """record mode change rewrites the path in place (contracts §modes)."""

    def test_mode_switch_refreshes_and_reverts(self) -> None:
        proj = self.make_project()
        self.run_installer(proj, "--agents", "codex", "--mode", "copy",
                           "--domains", "literature-search")
        link = Path(proj) / ".agents" / "skills" / "literature-search"
        self.assertTrue(link.is_dir() and not link.is_symlink())
        p2 = self.run_installer(proj, "--agents", "codex", "--mode", "symlink",
                                "--domains", "literature-search")
        self.assertIn("refreshed=1", p2.stdout)
        self.assertTrue(link.is_symlink())
        p3 = self.run_installer(proj, "--agents", "codex", "--mode", "copy",
                                "--domains", "literature-search")
        self.assertIn("refreshed=1", p3.stdout)
        self.assertTrue(link.is_dir() and not link.is_symlink())
        # uninstall works in either recorded mode
        self.run_installer(proj, "--agents", "codex", "--uninstall")
        self.assertFalse(link.exists())


class TestRefusals(InstallerTestCase):
    """FR-010/011 refusals exit 3 leaving the project untouched."""

    def test_collision_with_existing_path_refuses(self) -> None:
        # block a skill destination with a foreign regular file
        proj = self.make_project(files={".agents/skills/git-commit": "mine\n"})
        victim = Path(proj) / ".agents" / "skills" / "git-commit"
        self.assertTrue(victim.is_file() and not victim.is_dir())
        base = self.tree_hash(proj)
        p = self.run_installer(proj, "--agents", "codex", check_rc=3)
        self.assertEqual(base, self.tree_hash(proj))
        self.assertFalse((Path(proj) / ".omd" / "omd-skills.lock").exists())
        self.assertIn("exists", p.stdout + p.stderr)

    def test_self_install_refuses(self) -> None:
        catalog = str(Path(__file__).resolve().parent.parent)
        p = self.run_installer(catalog, "--agents", "codex", check_rc=3)
        msg = p.stdout + p.stderr
        self.assertIn("is the catalog itself", msg)
        self.assertIn(catalog, msg)
        self.assertIn("--project", msg)

    def test_project_containing_catalog_refuses(self) -> None:
        # e.g. $HOME when the catalog sits under a packaged install
        ancestor = str(Path(__file__).resolve().parent.parent.parent)
        p = self.run_installer(ancestor, "--agents", "codex", check_rc=3)
        msg = p.stdout + p.stderr
        self.assertIn("contains the catalog", msg)
        self.assertIn(ancestor, msg)
        self.assertIn("--project", msg)

    def test_project_inside_catalog_refuses(self) -> None:
        inside = str(Path(__file__).resolve().parent.parent / "docs")
        p = self.run_installer(inside, "--agents", "codex", check_rc=3)
        msg = p.stdout + p.stderr
        self.assertIn("is inside the catalog", msg)
        self.assertIn(inside, msg)

    def test_foreign_omd_refuses(self) -> None:
        proj = self.make_project(files={".omd/other.lock": "foreign\n"})
        (Path(proj) / ".omd" / "omd-skills.lock.d").mkdir(exist_ok=True)
        p = self.run_installer(proj, "--agents", "codex", check_rc=3)
        self.assertIn("was not created by this installer", p.stderr)
        self.assertTrue((Path(proj) / ".omd" / "other.lock").is_file())


class TestWorkflowArtifacts(InstallerTestCase):
    def test_installed_porting_skill_can_start_a_standalone_session(self) -> None:
        project = Path(self.make_project())
        self.run_installer(str(project), "--agents", "copilot", "--mode", "copy",
                           "--skills", "nsight-port-cpu-to-gpu")
        helper = project / ".github/skills/nsight-port-cpu-to-gpu/scripts/session_artifacts.py"
        output = subprocess.check_output(
            [sys.executable, str(helper), "Standalone halo"],
            cwd=project,
            text=True,
        )
        session = Path(output.strip())
        self.assertEqual(session, project / ".omd/sessions/001-standalone-halo")
        self.assertEqual({path.name for path in session.iterdir()},
                         {"spec.md", "plan.md", "research.md", "quickstart.md"})

    def test_copilot_install_and_uninstall_preserve_sessions(self) -> None:
        proj = self.make_project()
        first = subprocess.check_output(
            ["bash", str(INSTALL_SH), "session", "Halo Exchange", "--project", proj], text=True,
        )
        folder = Path(first.strip())
        self.assertEqual(folder.name, "001-halo-exchange")
        self.assertEqual({p.name for p in folder.iterdir()}, {"spec.md", "plan.md", "research.md", "quickstart.md"})
        second = subprocess.check_output(
            ["bash", str(INSTALL_SH), "session", "Transport", "--project", proj], text=True,
        )
        self.assertEqual(Path(second.strip()).name, "002-transport")
        (folder / "report.md").write_text("Keep this evidence.")
        args = ("--agents", "copilot", "--mode", "copy", "--skills", "hpc-cpp-perf,dask")
        self.run_installer(proj, *args)
        self.run_installer(proj, *args)
        root = Path(proj)
        self.assertTrue((root / ".omd/omd-skills.lock").is_file())
        self.assertTrue((root / ".github/skills/dask/SKILL.md").is_file())
        self.run_installer(proj, "--agents", "copilot", "--uninstall")
        self.assertFalse((root / ".omd/omd-skills.lock").exists())
        self.assertEqual((folder / "report.md").read_text(), "Keep this evidence.")
