"""Audit a single HTML page for the accessibility basics.

Parses the page with `html.parser` and checks for the things that
make a page unusable without a mouse or a screen reader: images
without alt text, form controls without labels, nameless buttons,
skipped heading levels, a missing page language, vague link text,
and videos without captions. Each finding carries a rule id
(AC001-AC007), a severity, and a line number.

Exit codes: 0 = clean, 2 = findings, 1 = usage error.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys
from html.parser import HTMLParser

VAGUE_LINK_TEXT = {"click here", "here", "read more", "link"}

# Input types that are labelled by their value or alt text, not by a
# <label>: a submit button says what it does, a hidden input is
# never shown. type="image" is covered by its alt attribute.
LABEL_EXEMPT_TYPES = {"hidden", "submit", "button", "reset", "image"}


class PageParser(HTMLParser):
    """Collect the facts the checks need; checks run after parsing."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.images: list[dict] = []
        self.controls: list[dict] = []
        self.label_fors: set[str] = set()
        self.buttons: list[dict] = []
        self.headings: list[dict] = []
        self.html_line: int | None = None
        self.html_lang: str | None = None
        self.links: list[dict] = []
        self.videos: list[dict] = []
        self._label_depth = 0
        self._text_stack: list[dict] = []
        self._video: dict | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs_dict = dict(attrs)
        line, _ = self.getpos()
        if tag == "html":
            self.html_line = line
            self.html_lang = attrs_dict.get("lang")
        elif tag == "img":
            self.images.append(
                {"line": line, "has_alt": "alt" in attrs_dict}
            )
            if self._text_stack:
                self._text_stack[-1]["text"].append(attrs_dict.get("alt") or "")
        elif tag == "label":
            self._label_depth += 1
            if attrs_dict.get("for"):
                self.label_fors.add(attrs_dict["for"])
        elif tag in ("input", "textarea", "select"):
            self.controls.append(
                {
                    "line": line,
                    "tag": tag,
                    "type": (attrs_dict.get("type") or "text").lower(),
                    "id": attrs_dict.get("id"),
                    "aria-label": attrs_dict.get("aria-label"),
                    "aria-labelledby": attrs_dict.get("aria-labelledby"),
                    "wrapped": self._label_depth > 0,
                }
            )
        elif tag == "button":
            self._text_stack.append(
                {
                    "kind": "button",
                    "line": line,
                    "text": [],
                    "aria-label": attrs_dict.get("aria-label"),
                    "aria-labelledby": attrs_dict.get("aria-labelledby"),
                }
            )
        elif tag == "a":
            self._text_stack.append(
                {
                    "kind": "link",
                    "line": line,
                    "text": [],
                    "aria-label": attrs_dict.get("aria-label"),
                    "aria-labelledby": attrs_dict.get("aria-labelledby"),
                }
            )
        elif tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
            self.headings.append({"level": int(tag[1]), "line": line})
        elif tag == "video":
            self._video = {"line": line, "has_captions": False}
        elif tag == "track" and self._video is not None:
            if (attrs_dict.get("kind") or "").lower() == "captions":
                self._video["has_captions"] = True

    def handle_endtag(self, tag: str) -> None:
        if tag == "label":
            self._label_depth = max(0, self._label_depth - 1)
        elif tag in ("button", "a"):
            if self._text_stack and self._text_stack[-1]["kind"] == tag:
                finished = self._text_stack.pop()
                if tag == "button":
                    self.buttons.append(finished)
                else:
                    self.links.append(finished)
        elif tag == "video" and self._video is not None:
            self.videos.append(self._video)
            self._video = None

    def handle_data(self, data: str) -> None:
        if self._text_stack:
            self._text_stack[-1]["text"].append(data)

    def close(self) -> None:
        super().close()
        # Unclosed button/link/video still counts.
        for finished in self._text_stack:
            if finished["kind"] == "button":
                self.buttons.append(finished)
            else:
                self.links.append(finished)
        self._text_stack = []
        if self._video is not None:
            self.videos.append(self._video)
            self._video = None


def check_page(html: str) -> list[dict]:
    parser = PageParser()
    parser.feed(html)
    parser.close()
    findings: list[dict] = []

    for image in parser.images:
        if not image["has_alt"]:
            findings.append(
                {
                    "id": "AC001",
                    "severity": "error",
                    "line": image["line"],
                    "message": "Image without alt text: say what it shows, or use alt=\"\" when it is decorative.",
                }
            )

    for control in parser.controls:
        if control["tag"] == "input" and control["type"] in LABEL_EXEMPT_TYPES:
            continue
        labelled = (
            control["wrapped"]
            or bool(control["aria-label"])
            or bool(control["aria-labelledby"])
            or (control["id"] and control["id"] in parser.label_fors)
        )
        if not labelled:
            findings.append(
                {
                    "id": "AC002",
                    "severity": "error",
                    "line": control["line"],
                    "message": f"Form control <{control['tag']}> without a label: add a <label>, aria-label, or aria-labelledby.",
                }
            )

    for button in parser.buttons:
        name = "".join(button["text"]).strip()
        if not name and not button["aria-label"] and not button["aria-labelledby"]:
            findings.append(
                {
                    "id": "AC003",
                    "severity": "warn",
                    "line": button["line"],
                    "message": "Button without text or aria-label: say what it does.",
                }
            )

    previous_level = None
    for heading in parser.headings:
        if previous_level is None and heading["level"] != 1:
            findings.append(
                {
                    "id": "AC004",
                    "severity": "warn",
                    "line": heading["line"],
                    "message": f"First heading is h{heading['level']}, not h1: start the page with one h1.",
                }
            )
        elif previous_level is not None and heading["level"] > previous_level + 1:
            findings.append(
                {
                    "id": "AC004",
                    "severity": "warn",
                    "line": heading["line"],
                    "message": f"Heading level skips from h{previous_level} to h{heading['level']}: do not skip levels.",
                }
            )
        previous_level = heading["level"]

    if parser.html_lang is None:
        findings.append(
            {
                "id": "AC005",
                "severity": "warn",
                "line": parser.html_line or 1,
                "message": "No lang attribute on <html>: say what language the page is in.",
            }
        )

    for link in parser.links:
        name = (link["aria-label"] or "".join(link["text"])).strip().lower()
        if name in VAGUE_LINK_TEXT:
            findings.append(
                {
                    "id": "AC006",
                    "severity": "warn",
                    "line": link["line"],
                    "message": f"Vague link text {name!r}: say where the link goes before anyone clicks it.",
                }
            )

    for video in parser.videos:
        if not video["has_captions"]:
            findings.append(
                {
                    "id": "AC007",
                    "severity": "info",
                    "line": video["line"],
                    "message": "Video without a captions track: add <track kind=\"captions\">.",
                }
            )

    findings.sort(key=lambda f: (f["line"], f["id"]))
    return findings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="a11y-check",
        description="Audit an HTML page for accessibility basics.",
    )
    parser.add_argument("page", help="path to the HTML file")
    parser.add_argument("--format", choices=["text", "json"], default="text")
    args = parser.parse_args(argv)

    path = pathlib.Path(args.page)
    if not path.is_file():
        print(f"a11y-check: not a file: {args.page}", file=sys.stderr)
        return 1
    findings = check_page(path.read_text(errors="ignore"))

    if args.format == "json":
        print(json.dumps(findings, indent=2))
    else:
        for finding in findings:
            print(f"{finding['id']} [{finding['severity']}] line {finding['line']}: {finding['message']}")
        if findings:
            errors = sum(1 for f in findings if f["severity"] == "error")
            print(f"{len(findings)} finding(s), {errors} error(s)")
        else:
            print("Page is clean.")
    return 2 if findings else 0


if __name__ == "__main__":
    raise SystemExit(main())
