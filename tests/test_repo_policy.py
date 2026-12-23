"""Smoke tests for the repository policy validator."""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tests.skill_fixtures import write_skill, write_text
from tools.repo_inventory import build_readme_contributor_names, build_readme_tree_lines


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "tools" / "validate_repo_policy.py"


def _write_valid_fixture(root: Path) -> None:
    write_text(root / "LICENSE", "Root license placeholder\n")
    write_text(
        root / "CONTRIBUTING.md",
        "\n".join(
            [
                "AI/LLM-assisted contributions are permitted when the author reviews and validates the result.",
                "For AI/LLM-assisted contributions, see [Guidelines for AI/LLM-Assisted Contributions](#guidelines-for-ai-llm-assisted-contributions) below.",
                "",
                "### Guidelines for AI/LLM-Assisted Contributions",
                "",
                "Placeholder policy text.",
                "",
            ]
        ),
    )
    write_text(root / "CODE_OF_CONDUCT.md", "Code of conduct placeholder\n")
    write_text(
        root / "NOTICE",
        "\n".join(
            [
                "OMD Skills",
                "",
                "Contact: Barry Baker <barry.baker@noaa.gov>",
                "Catalog Contributors: Barry Baker, OMD - Modeling Division",
                "",
                "Known third-party subtrees:",
                "",
                "  skills/hpc-skills/ATTRIBUTION.md",
                "  skills/literature-search/ATTRIBUTION.md",
                "",
            ]
        ),
    )
    write_text(root / "docs" / "getting_started.md", "# Getting Started\n")
    write_text(root / "unpack.sh", "#!/usr/bin/env bash\n")
    write_skill(root / "skill-search", description="Discover the catalog of bundled skills")
    write_text(root / "skill-search" / "scripts" / "skill_search.py", "print('skill-search')\n")

    write_skill(root / "skills" / "hpc-skills" / "slurm", description="Slurm HPC skill")
    write_skill(root / "skills" / "hpc-skills" / "pbs", description="PBS HPC skill")
    write_text(root / "skills" / "hpc-skills" / "LICENSE", "Apache-2.0 license placeholder\n")
    write_text(
        root / "skills" / "hpc-skills" / "ATTRIBUTION.md",
        "\n".join(
            [
                "# Attribution",
                "",
                "**Team:** OMD - Modeling Division",
                "",
                "**Author:** Barry Baker (OMD)",
                "",
            ]
        ),
    )

    write_skill(root / "skills" / "literature-search", description="Literature search skill")
    write_text(root / "skills" / "literature-search" / "LICENSE", "Apache-2.0 license placeholder\n")
    write_text(
        root / "skills" / "literature-search" / "ATTRIBUTION.md",
        "\n".join(
            [
                "# Attribution",
                "",
                "**Team:** ModCon Base CAF Team",
                "",
                "**Author:** Ian Foster (ANL)",
                "",
            ]
        ),
    )

    write_skill(root / "skills" / "git-commit", description="Git commit message skill")

    write_text(root / "docs" / "skill-catalog.md", "### slurm\n### pbs\n### literature-search\n### git-commit\n")

    tree = "\n".join(build_readme_tree_lines(root))
    contributors = "\n".join(f"- {name}" for name in build_readme_contributor_names(root))
    write_text(
        root / "README.md",
        "\n".join(
            [
                "# OMD Skills",
                "",
                "## Repository Structure",
                "",
                "```",
                tree,
                "```",
                "",
                "## Contributors",
                "",
                "Individual skills and their directories contain specific attribution details. The catalog-level and skill contributors include the following:",
                "",
                contributors,
                "",
                "## License",
                "This product is licensed under the root [LICENSE](LICENSE) found at the root of this repository.",
                "Some skills under `skills/` are sourced from third parties. Where a `LICENSE` (or `LICENSE.txt`) file is present in a subdirectory, that license governs the contents of that subdirectory and supersedes the root license for that subtree.",
                "The repository-level summary of individual skill and third-party licensing details is in [NOTICE](NOTICE); see the attribution file in each identified subtree for the licensing information supplied with that content.",
                "",
                "## Acknowledgment",
                "This work was supported by the NOAA/NWS Office of Modeling and Development (OMD).",
                "",
            ]
        ),
    )


class RepoPolicyValidatorTests(unittest.TestCase):
    def test_policy_workflow_has_no_path_filter(self) -> None:
        workflow = (ROOT / '.github/workflows/repo-policy.yml').read_text(encoding='utf-8')
        events = workflow.split('\npermissions:', 1)[0]
        self.assertIn('  pull_request:', events)
        self.assertIn('  push:', events)
        self.assertNotRegex(events, r'(?m)^\s+paths(?:-ignore)?:')

    def test_rejects_old_name_and_missing_catalog_entry(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = Path(tmp_dir)
            _write_valid_fixture(root)
            write_text(root / "docs" / "bad.md", "ocean modeling " + "division")
            write_skill(root / "skills" / "new-skill", description="New skill")
            result = subprocess.run([sys.executable, str(SCRIPT), "--root", str(root)], capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("banned organization name", result.stdout)
            self.assertIn("missing skill: new-skill", result.stdout)

    def test_requires_correct_organization(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = Path(tmp_dir)
            _write_valid_fixture(root)
            readme = root / "README.md"
            readme.write_text(readme.read_text().replace("Office of Modeling and Development", "Other Office"))
            result = subprocess.run([sys.executable, str(SCRIPT), "--root", str(root)], capture_output=True, text=True)
            self.assertIn("Office of Modeling and Development", result.stdout)

    def test_tree_inventory_discovers_new_skill_family(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = Path(tmp_dir)
            _write_valid_fixture(root)
            write_skill(root / "skills" / "zeta-skills" / "alpha", description="Alpha skill")
            write_skill(root / "skills" / "zeta-skills" / "beta", description="Beta skill")

            tree_lines = build_readme_tree_lines(root)

            self.assertIn("│   └── zeta-skills/  # alpha, beta (2)", tree_lines)
            self.assertLess(tree_lines.index("│   └── zeta-skills/  # alpha, beta (2)"), tree_lines.index("├── CONTRIBUTING.md"))

    def test_validator_accepts_a_minimal_consistent_fixture(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = Path(tmp_dir)
            _write_valid_fixture(root)

            completed = subprocess.run(
                [sys.executable, str(SCRIPT), "--root", str(root)],
                check=False,
                capture_output=True,
                text=True,
            )

            self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
            self.assertIn("repo policy: OK", completed.stdout)

    def test_validator_reports_missing_readme_notice_link(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = Path(tmp_dir)
            _write_valid_fixture(root)
            write_text(
                root / "README.md",
                "\n".join(
                    [
                        "# OMD Skills",
                        "",
                        "See [LICENSE](LICENSE) only.",
                        "",
                    ]
                ),
            )

            completed = subprocess.run(
                [sys.executable, str(SCRIPT), "--root", str(root)],
                check=False,
                capture_output=True,
                text=True,
            )

            self.assertNotEqual(completed.returncode, 0)
            self.assertIn("README.md", completed.stdout)
            self.assertIn("NOTICE", completed.stdout)

    def test_validator_reports_missing_acknowledgment_section(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = Path(tmp_dir)
            _write_valid_fixture(root)
            write_text(
                root / "README.md",
                "\n".join(
                    [
                        "# OMD Skills",
                        "",
                        "See [LICENSE](LICENSE) and [NOTICE](NOTICE).",
                        "",
                    ]
                ),
            )

            completed = subprocess.run(
                [sys.executable, str(SCRIPT), "--root", str(root)],
                check=False,
                capture_output=True,
                text=True,
            )

            self.assertNotEqual(completed.returncode, 0)
            self.assertIn("README.md", completed.stdout)
            self.assertIn("Acknowledgment", completed.stdout)

    def test_validator_reports_missing_ai_assisted_policy(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = Path(tmp_dir)
            _write_valid_fixture(root)
            write_text(
                root / "CONTRIBUTING.md",
                "\n".join(
                    [
                        "AI/LLM-assisted contributions are permitted when the author reviews and validates the result.",
                        "",
                        "### Guidelines for AI/LLM-Assisted Contributions",
                        "",
                        "Placeholder policy text.",
                        "",
                    ]
                ),
            )

            completed = subprocess.run(
                [sys.executable, str(SCRIPT), "--root", str(root)],
                check=False,
                capture_output=True,
                text=True,
            )

            self.assertNotEqual(completed.returncode, 0)
            self.assertIn("CONTRIBUTING.md", completed.stdout)
            self.assertIn("Guidelines for AI/LLM-Assisted Contributions", completed.stdout)

    def test_validator_reports_stale_repository_structure(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = Path(tmp_dir)
            _write_valid_fixture(root)
            write_text(
                root / "README.md",
                (root / "README.md").read_text(encoding="utf-8").replace(
                    "└── skill_spec.md              # Agent Skills format specification\n",
                    "",
                ),
            )

            completed = subprocess.run(
                [sys.executable, str(SCRIPT), "--root", str(root)],
                check=False,
                capture_output=True,
                text=True,
            )

            self.assertNotEqual(completed.returncode, 0)
            self.assertIn("repository structure", completed.stdout)

    def test_validator_reports_stale_contributor_list(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            root = Path(tmp_dir)
            _write_valid_fixture(root)
            write_text(
                root / "README.md",
                (root / "README.md")
                .read_text(encoding="utf-8")
                .replace("- OMD - Modeling Division\n", ""),
            )

            completed = subprocess.run(
                [sys.executable, str(SCRIPT), "--root", str(root)],
                check=False,
                capture_output=True,
                text=True,
            )

            self.assertNotEqual(completed.returncode, 0)
            self.assertIn("contributors", completed.stdout)


if __name__ == "__main__":
    unittest.main()
