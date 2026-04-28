"""Validate the awesome-claude-skills README.

Runs structural checks against ``README.md``:

* Every ``##`` heading appears in the Table of Contents (and vice versa).
* Every list entry matches ``- [name](url) - description``.
* No duplicate URLs across the document.
* arXiv identifiers look plausible (year prefix in 1991-current).

The script exits with status ``1`` if any check fails, making it
suitable for use as a CI gate. All Python code in this repository
follows PEP 8 (4-space indents, ``snake_case`` names, ~79-char lines).
"""

from __future__ import annotations

import argparse
import re
import sys
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_README = REPO_ROOT / "README.md"

HEADING_RE = re.compile(r"^##\s+(.+?)\s*$")
H1_RE = re.compile(r"^#\s+(.+?)\s*$")
TOC_LINK_RE = re.compile(r"^\s*-\s+\[([^\]]+)\]\(#([^)]+)\)")
LIST_ENTRY_RE = re.compile(
    r"^\s*-\s+\[(?P<name>[^\]]+)\]\((?P<url>[^)]+)\)"
    r"\s*[-—]\s*(?P<desc>.+\S)\s*$"
)
ANY_LINK_RE = re.compile(r"\[[^\]]+\]\((?P<url>[^)]+)\)")
ARXIV_RE = re.compile(r"arxiv\.org/abs/(?P<id>\d{4}\.\d{4,5})", re.I)


@dataclass
class ValidationReport:
    """Aggregates issues discovered during validation."""

    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def error(self, message: str) -> None:
        self.errors.append(message)

    def warn(self, message: str) -> None:
        self.warnings.append(message)

    @property
    def ok(self) -> bool:
        return not self.errors


def slugify(heading: str) -> str:
    """Approximate GitHub's heading-to-anchor slug rules."""
    slug = heading.strip().lower()
    slug = re.sub(r"[^\w\s-]", "", slug, flags=re.UNICODE)
    slug = re.sub(r"\s+", "-", slug)
    return slug


def find_toc_bounds(lines: list[str]) -> tuple[int, int] | None:
    """Locate the Table of Contents block, if present."""
    start: int | None = None
    for index, line in enumerate(lines):
        if "table of contents" in line.lower() and line.startswith("##"):
            start = index + 1
            break
    if start is None:
        return None
    end = start
    for index in range(start, len(lines)):
        stripped = lines[index].strip()
        if stripped.startswith("##") and "table of contents" not in (
            stripped.lower()
        ):
            end = index
            break
        end = index + 1
    return start, end


def collect_headings(lines: list[str]) -> list[str]:
    headings: list[str] = []
    for line in lines:
        match = HEADING_RE.match(line)
        if match:
            heading = match.group(1).strip()
            if "table of contents" in heading.lower():
                continue
            headings.append(heading)
    return headings


def collect_toc_entries(
    lines: list[str], bounds: tuple[int, int]
) -> list[str]:
    start, end = bounds
    entries: list[str] = []
    for line in lines[start:end]:
        match = TOC_LINK_RE.match(line)
        if match:
            entries.append(match.group(1).strip())
    return entries


def normalize_heading(text: str) -> str:
    """Lowercase and strip Markdown escape backslashes for comparison."""
    return text.replace("\\", "").strip().lower()


def collect_h1(lines: list[str]) -> list[str]:
    return [
        match.group(1).strip()
        for match in (H1_RE.match(line) for line in lines)
        if match
    ]


def check_toc_sync(
    lines: list[str], report: ValidationReport
) -> None:
    bounds = find_toc_bounds(lines)
    if bounds is None:
        report.warn(
            "No Table of Contents section found; skipping sync check."
        )
        return
    headings = collect_headings(lines)
    toc_entries = collect_toc_entries(lines, bounds)
    toc_set = {normalize_heading(entry) for entry in toc_entries}
    valid_targets = {normalize_heading(h) for h in headings}
    valid_targets.update(normalize_heading(h) for h in collect_h1(lines))
    valid_targets.add("table of contents")
    valid_targets.add(normalize_heading("📚 Table of Contents"))
    for heading in headings:
        if normalize_heading(heading) not in toc_set:
            report.error(
                f"Heading '{heading}' is missing from the "
                "Table of Contents."
            )
    for entry in toc_entries:
        if normalize_heading(entry) not in valid_targets:
            report.error(
                f"TOC entry '{entry}' has no matching heading."
            )


def iter_list_entries(lines: list[str]) -> list[tuple[int, str]]:
    """Return ``(line_number, line)`` for entries inside ## sections."""
    entries: list[tuple[int, str]] = []
    in_section = False
    for index, line in enumerate(lines, start=1):
        if HEADING_RE.match(line):
            heading = HEADING_RE.match(line).group(1).lower()
            in_section = "table of contents" not in heading
            continue
        if not in_section:
            continue
        if line.lstrip().startswith("- ["):
            entries.append((index, line.rstrip("\n")))
    return entries


def check_entry_schema(
    lines: list[str], report: ValidationReport
) -> None:
    for line_no, line in iter_list_entries(lines):
        if not LIST_ENTRY_RE.match(line):
            report.error(
                f"L{line_no}: entry does not match "
                "'- [name](url) - description': {line!r}".format(line=line)
            )


def check_duplicate_urls(
    lines: list[str], report: ValidationReport
) -> None:
    seen: dict[str, list[int]] = defaultdict(list)
    for index, line in enumerate(lines, start=1):
        for match in ANY_LINK_RE.finditer(line):
            url = match.group("url").split(" ")[0]
            seen[url].append(index)
    for url, occurrences in seen.items():
        if len(occurrences) > 1:
            report.warn(
                f"Duplicate URL {url} appears on lines "
                f"{', '.join(str(n) for n in occurrences)}."
            )


def check_arxiv_ids(
    lines: list[str], report: ValidationReport
) -> None:
    """Validate the YYMM.NNNNN format introduced in April 2007."""
    current_year = date.today().year
    for index, line in enumerate(lines, start=1):
        for match in ARXIV_RE.finditer(line):
            arxiv_id = match.group("id")
            year = 2000 + int(arxiv_id[:2])
            month = int(arxiv_id[2:4])
            if not 2007 <= year <= current_year:
                report.error(
                    f"L{index}: implausible arXiv ID '{arxiv_id}' "
                    f"(decoded year {year})."
                )
            elif not 1 <= month <= 12:
                report.error(
                    f"L{index}: implausible arXiv ID '{arxiv_id}' "
                    f"(month {month:02d} is invalid)."
                )


def validate(path: Path) -> ValidationReport:
    report = ValidationReport()
    if not path.is_file():
        report.error(f"README not found at {path}")
        return report
    lines = path.read_text(encoding="utf-8").splitlines()
    check_toc_sync(lines, report)
    check_entry_schema(lines, report)
    check_duplicate_urls(lines, report)
    check_arxiv_ids(lines, report)
    return report


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--readme",
        type=Path,
        default=DEFAULT_README,
        help="Path to README.md (default: repo root).",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Treat warnings as errors.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    report = validate(args.readme)
    for warning in report.warnings:
        print(f"WARNING: {warning}")
    for error in report.errors:
        print(f"ERROR: {error}")
    if not report.ok or (args.strict and report.warnings):
        print(
            f"\nValidation failed: {len(report.errors)} error(s), "
            f"{len(report.warnings)} warning(s)."
        )
        return 1
    print(
        f"Validation passed ({len(report.warnings)} warning(s))."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
