# agent-skill-a11y-check

A portable agent skill for auditing a single HTML page for the
accessibility basics: image alt text, form labels, button text,
heading order, page language, vague link text, and video captions.
It works in Claude Code, Codex, and Gemini CLI as a skill, and in
ChatGPT or Gemini chat as a pasted playbook.

Accessibility is not a polish step. It is whether someone can use
the page at all: with a keyboard alone, with a screen reader, with
the styles off.

## Install

```bash
git clone https://github.com/Gamttae/agent-skill-a11y-check.git
```

Then copy the directory into your agent's skills folder (same `SKILL.md`
format works in all of them):

| Tool | Skills folder |
| --- | --- |
| Claude Code | `~/.claude/skills/a11y-check` |
| Codex | `~/.codex/skills/a11y-check` |
| Gemini CLI | `~/.gemini/skills/a11y-check` |
| ChatGPT / Gemini chat | paste `SKILL.md` into a Custom GPT's or Gem's instructions, or attach it and say "follow this skill" |

`SKILL.md` at the repo root is the skill; `scripts/` holds its tool.

## Use the script directly

No Claude needed — the script is plain Python 3.9+, zero dependencies.

```bash
python scripts/a11y_check.py page.html
python scripts/a11y_check.py page.html --format json
```

It prints one line per finding (`AC001 [error] line 4: ...`) and a
summary. Exit codes: `0` clean, `2` findings, `1` usage error.

## What it checks

| Rule | What it catches | Severity |
| --- | --- | --- |
| AC001 | `<img>` without an alt attribute | error |
| AC002 | Form control without a label or aria-label | error |
| AC003 | `<button>` without text or aria-label | warn |
| AC004 | Heading levels skip, or first heading is not `h1` | warn |
| AC005 | `<html>` without a `lang` attribute | warn |
| AC006 | Link text that is only "click here", "here", "read more", or "link" | warn |
| AC007 | `<video>` without a captions track | info |

`alt=""` is fine — it marks an image decorative. A placeholder is
not a label.

## Development

Tests need pytest (`pip install pytest`); `python -m unittest` finds
0 tests because the suite is plain test functions, not unittest.TestCase classes.

```bash
python -m pytest          # 31 tests
```

## License

MIT
