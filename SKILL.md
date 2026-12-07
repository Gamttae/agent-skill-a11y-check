---
name: a11y-check
description: Audit an HTML page for the accessibility basics — image alt text, form labels, button text, heading order, page language, vague link text, and video captions. Works in Claude Code, Codex, and Gemini CLI as a skill, and in ChatGPT or Gemini chat as a pasted playbook. Use before shipping a page, when a form is unusable by keyboard, after generating a UI, or before an accessibility review.
---

# Accessibility check

Accessibility is not a polish step. It is whether someone can use
the page at all: with a keyboard alone, with a screen reader, with
the styles off. This skill audits a single HTML page for the
basics, so the obvious failures are caught before anyone has to
find them the hard way.

## When to use it

- Before shipping a page.
- When a form is unusable by keyboard.
- After generating a UI.
- Before an accessibility review.

## How it works

### 1. Run the audit

```bash
python scripts/a11y_check.py page.html
```

The auditor checks seven rules:

| Rule | What it catches | Severity |
| --- | --- | --- |
| AC001 | `<img>` without an alt attribute (`alt=""` is fine — decorative) | error |
| AC002 | Form control (`input`/`textarea`/`select`) with no associated `<label>` and no `aria-label`/`aria-labelledby` | error |
| AC003 | `<button>` with no text content and no `aria-label` | warn |
| AC004 | Heading levels skip, or the first heading is not `h1` | warn |
| AC005 | `<html>` without a `lang` attribute | warn |
| AC006 | Link text that is only "click here", "here", "read more", or "link" | warn |
| AC007 | `<video>` without a `<track kind="captions">` | info |

Exit codes: `0` clean, `2` findings, `1` usage error.
`--format json` prints the findings as JSON.

Two honest limits, stated up front:

- A `<label>` is matched by `for`/`id` or by wrapping the control.
  A label that exists but says the wrong thing is not caught.
- Hidden, submit, button, reset, and image inputs are exempt from
  AC002: they are labelled by their value or alt text, not by a
  `<label>`.

### 2. Fix errors first

Alt text and labels are errors for a reason: without them, the
content is missing, not ugly. Fix every AC001 and AC002 before
touching the warnings.

### 3. Test the page with a keyboard only

The linter catches what is missing. The keyboard test catches what
is wrong. Tab through the page: can you reach everything, can you
tell where you are, can you submit the form? If any answer is no,
the page is not ready even when the audit is clean.

### 4. Re-run until clean

```bash
python scripts/a11y_check.py page.html
```

A page that passes this audit is not fully accessible -- a static
check cannot see colour contrast, focus order, or whether the label
text makes sense. It is the floor, not the ceiling: the failures
below this line should never ship.

## The five accessibility questions

Answer each in one line before shipping:

1. Can you use it with a keyboard alone?
2. Does every image say what it shows?
3. Does every form field say what it wants?
4. Does the page make sense with the styles off?
5. Would you know where a link goes before clicking it?

## Rules

- Every image needs alt text or an explicit empty alt. There is
  no third option.
- Every input needs a label. A placeholder is not a label.
- A button must say what it does.
- One `h1`, no skipped levels.
- Never use "click here" as link text.
- Do not call a page accessible because this audit is clean. It
  checks the basics; a real review also needs a keyboard, a screen
  reader, and a person.

## Scripts

- `scripts/a11y_check.py` -- stdlib-only accessibility auditor
  (`html.parser`), rules AC001-AC007, `--format json`, exit
  `0`/`2`/`1`.

Runs on Python 3.9+ with no dependencies. Tests live in `tests/`
and use pytest.

## Using this skill outside Claude Code

The skill is plain Markdown plus one standalone script, so it works
anywhere:

- **Claude Code:** copy this directory to `~/.claude/skills/a11y-check/`
- **Codex:** copy it to `~/.codex/skills/a11y-check/`
- **Gemini CLI:** copy it to `~/.gemini/skills/a11y-check/`
- **ChatGPT / Gemini chat:** paste this file into a Custom GPT's or a
  Gem's instructions (or attach it and say "follow this skill"), then
  run the script in a terminal.
