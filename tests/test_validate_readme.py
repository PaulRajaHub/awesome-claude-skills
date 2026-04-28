"""Unit tests for ``scripts/validate_readme.py``.

All code follows PEP 8: 4-space indents, ``snake_case`` names,
~79-char lines, and one blank line between methods.
"""

from __future__ import annotations

import sys
from pathlib import Path
from textwrap import dedent

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "scripts"))

import validate_readme as vr  # noqa: E402  (import after sys.path tweak)


def write_readme(tmp_path: Path, body: str) -> Path:
    path = tmp_path / "README.md"
    path.write_text(dedent(body).lstrip("\n"), encoding="utf-8")
    return path


def test_clean_readme_passes(tmp_path: Path) -> None:
    readme = write_readme(
        tmp_path,
        """
        # Title

        ## Table of Contents
        - [Alpha](#alpha)

        ## Alpha
        - [skill-one](https://example.com/one) - Does one thing.
        """,
    )
    report = vr.validate(readme)
    assert report.ok
    assert report.errors == []


def test_missing_toc_entry_is_error(tmp_path: Path) -> None:
    readme = write_readme(
        tmp_path,
        """
        # Title

        ## Table of Contents
        - [Alpha](#alpha)

        ## Alpha
        - [a](https://example.com/a) - desc.

        ## Beta
        - [b](https://example.com/b) - desc.
        """,
    )
    report = vr.validate(readme)
    assert not report.ok
    assert any("Beta" in e for e in report.errors)


def test_orphan_toc_entry_is_error(tmp_path: Path) -> None:
    readme = write_readme(
        tmp_path,
        """
        # Title

        ## Table of Contents
        - [Alpha](#alpha)
        - [Ghost](#ghost)

        ## Alpha
        - [a](https://example.com/a) - desc.
        """,
    )
    report = vr.validate(readme)
    assert any("Ghost" in e for e in report.errors)


def test_malformed_entry_is_error(tmp_path: Path) -> None:
    readme = write_readme(
        tmp_path,
        """
        ## Table of Contents
        - [Alpha](#alpha)

        ## Alpha
        - [no-description](https://example.com/x)
        """,
    )
    report = vr.validate(readme)
    assert any("does not match" in e for e in report.errors)


def test_em_dash_separator_is_accepted(tmp_path: Path) -> None:
    readme = write_readme(
        tmp_path,
        """
        ## Table of Contents
        - [Alpha](#alpha)

        ## Alpha
        - [a](https://example.com/a) — uses em dash.
        """,
    )
    report = vr.validate(readme)
    assert report.ok


def test_duplicate_url_is_warning(tmp_path: Path) -> None:
    readme = write_readme(
        tmp_path,
        """
        ## Table of Contents
        - [Alpha](#alpha)

        ## Alpha
        - [a](https://example.com/dup) - first.
        - [b](https://example.com/dup) - second.
        """,
    )
    report = vr.validate(readme)
    assert report.ok
    assert any("Duplicate URL" in w for w in report.warnings)


def test_implausible_arxiv_id_is_error(tmp_path: Path) -> None:
    readme = write_readme(
        tmp_path,
        """
        ## Table of Contents
        - [Alpha](#alpha)

        ## Alpha
        - [paper](https://arxiv.org/abs/9912.99999) - bad year.
        """,
    )
    report = vr.validate(readme)
    assert any("implausible arXiv" in e for e in report.errors)


def test_strict_mode_promotes_warnings(tmp_path: Path) -> None:
    readme = write_readme(
        tmp_path,
        """
        ## Table of Contents
        - [Alpha](#alpha)

        ## Alpha
        - [a](https://example.com/dup) - first.
        - [b](https://example.com/dup) - second.
        """,
    )
    exit_code = vr.main(["--readme", str(readme), "--strict"])
    assert exit_code == 1


def test_main_returns_zero_on_clean(tmp_path: Path) -> None:
    readme = write_readme(
        tmp_path,
        """
        ## Table of Contents
        - [Alpha](#alpha)

        ## Alpha
        - [a](https://example.com/a) - desc.
        """,
    )
    assert vr.main(["--readme", str(readme)]) == 0


def test_slugify_strips_emoji_and_spaces() -> None:
    assert vr.slugify("📄 Document Skills") == "-document-skills"
    assert vr.slugify("Foo Bar") == "foo-bar"
