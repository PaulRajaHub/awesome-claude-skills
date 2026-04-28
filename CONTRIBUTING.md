# Contributing

Thanks for helping curate Awesome Claude Skills! This document covers the
two kinds of changes you might submit and the rules CI enforces for each.

## 1. Adding or editing a skill entry in `README.md`

Every entry must match the schema:

```
- [name](url) - One-sentence description.
```

Rules:

1. The `name` is the upstream skill name; link to the canonical repo or path.
2. The description is a single sentence ending in a period.
3. Use a hyphen `-` as the separator (em dash `—` is also accepted, but pick
   one and stay consistent within a section).
4. Add the entry to the most appropriate `##` section. If you create a new
   `##` section, also add it to the **Table of Contents** at the top — CI
   will fail if the two are out of sync.
5. Don't link the same upstream URL twice unless it's intentional (cross-
   listing). The validator emits a warning for duplicates so you'll see it
   in PR checks.

## 2. Editing or adding Python code

**All Python in this repository must follow [PEP 8](https://peps.python.org/pep-0008/).**
This applies to `scripts/`, `tests/`, and any future Python you add.

### PEP 8 rules enforced in CI

| Rule | Setting |
| ---- | ------- |
| Indentation | 4 spaces, no tabs |
| Max line length | 88 characters (flake8 `--max-line-length=88`) |
| Function / variable names | `snake_case` |
| Class names | `CamelCase` |
| Module constants | `UPPER_SNAKE_CASE` |
| Blank lines | 2 between top-level defs, 1 between methods |
| Imports | stdlib → third-party → local, separated by blank lines |
| Docstrings | Module-level docstring required; triple-quoted |
| Type hints | Required on public functions |
| Trailing whitespace | Forbidden |
| End of file | Single trailing newline |

`flake8 scripts tests --max-line-length=88` runs in CI and will block the
PR on any violation. Run it locally before pushing.

### Formatting

`black` (default config except `--line-length=88`) and `isort --profile black`
both produce PEP-8-compliant output. Configure your editor to format on save.

## Local validation workflow

```bash
# 1. Structural checks on README.md
python scripts/validate_readme.py

# 2. Validator unit tests
pytest -q

# 3. PEP 8 lint
flake8 scripts tests --max-line-length=88

# 4. Markdown lint and link check (require Node.js / npx)
npx markdownlint-cli2 "**/*.md"
npx markdown-link-check README.md --config .markdown-link-check.json
```

All four must pass before a PR can be merged.

## Adding a new validator check

1. Add the check function to `scripts/validate_readme.py`. Keep it pure —
   take `(lines, report)` and append to `report.errors` or `report.warnings`.
2. Wire it into `validate()`.
3. Add unit tests in `tests/test_validate_readme.py` covering the pass case,
   the failure case, and any edge cases.
4. Run `flake8 scripts tests --max-line-length=88` and `pytest -q`.
5. Update this document if the new check changes the contributor workflow.
