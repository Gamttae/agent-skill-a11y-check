"""Tests for a11y-check: every rule, positive and negative."""

import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from a11y_check import check_page  # noqa: E402

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"

CLEAN_PAGE = """<!DOCTYPE html>
<html lang="en">
<head><title>Clean page</title></head>
<body>
<h1>Title</h1>
<h2>Section</h2>
<img src="cat.jpg" alt="A cat sleeping">
<label for="name">Name</label>
<input id="name" type="text">
<button>Save</button>
<a href="/docs">Read the docs</a>
<video src="demo.mp4"><track kind="captions" src="demo.vtt"></video>
</body>
</html>
"""


def ids(findings):
    return sorted(f["id"] for f in findings)


def test_clean_page_has_no_findings():
    assert check_page(CLEAN_PAGE) == []


def test_img_without_alt_is_ac001_error():
    findings = check_page('<html lang="en"><img src="x.jpg"></html>')
    ac001 = [f for f in findings if f["id"] == "AC001"]
    assert len(ac001) == 1
    assert ac001[0]["severity"] == "error"


def test_img_empty_alt_is_decorative():
    assert "AC001" not in ids(check_page('<html lang="en"><img src="x.jpg" alt=""></html>'))


def test_img_with_alt_is_clean():
    assert "AC001" not in ids(check_page('<html lang="en"><img src="x.jpg" alt="A cat"></html>'))


def test_img_finding_has_line_number():
    findings = check_page('<html lang="en">\n<img src="x.jpg">\n')
    assert [f for f in findings if f["id"] == "AC001"][0]["line"] == 2


def test_input_with_label_for_id():
    page = '<html lang="en"><label for="email">Email</label><input id="email" type="email"></html>'
    assert "AC002" not in ids(check_page(page))


def test_input_wrapped_in_label():
    page = '<html lang="en"><label>Email <input type="email"></label></html>'
    assert "AC002" not in ids(check_page(page))


def test_input_with_aria_label():
    page = '<html lang="en"><input type="text" aria-label="Search"></html>'
    assert "AC002" not in ids(check_page(page))


def test_input_with_aria_labelledby():
    page = '<html lang="en"><span id="lbl">Name</span><input type="text" aria-labelledby="lbl"></html>'
    assert "AC002" not in ids(check_page(page))


def test_unlabelled_input_is_ac002_error():
    findings = check_page('<html lang="en"><input type="text"></html>')
    ac002 = [f for f in findings if f["id"] == "AC002"]
    assert len(ac002) == 1
    assert ac002[0]["severity"] == "error"


def test_unlabelled_textarea_and_select():
    page = '<html lang="en"><textarea></textarea><select></select></html>'
    assert ids(check_page(page)).count("AC002") == 2


def test_hidden_input_needs_no_label():
    page = '<html lang="en"><input type="hidden" name="token"></html>'
    assert "AC002" not in ids(check_page(page))


def test_submit_input_needs_no_label():
    page = '<html lang="en"><input type="submit" value="Send"></html>'
    assert "AC002" not in ids(check_page(page))


def test_button_without_name_is_ac003():
    findings = check_page('<html lang="en"><button></button></html>')
    assert "AC003" in ids(findings)


def test_button_with_text_is_clean():
    assert "AC003" not in ids(check_page('<html lang="en"><button>Save</button></html>'))


def test_button_with_aria_label_is_clean():
    assert "AC003" not in ids(check_page('<html lang="en"><button aria-label="Close"></button></html>'))


def test_button_with_icon_alt_is_clean():
    page = '<html lang="en"><button><img src="x.png" alt="Close"></button></html>'
    assert "AC003" not in ids(check_page(page))


def test_heading_skip_is_ac004():
    findings = check_page('<html lang="en"><h1>T</h1><h3>Sub</h3></html>')
    assert "AC004" in ids(findings)


def test_first_heading_not_h1_is_ac004():
    findings = check_page('<html lang="en"><h2>T</h2></html>')
    assert "AC004" in ids(findings)


def test_heading_sequence_clean():
    page = '<html lang="en"><h1>T</h1><h2>A</h2><h3>B</h3><h2>C</h2></html>'
    assert "AC004" not in ids(check_page(page))


def test_missing_lang_is_ac005():
    findings = check_page('<html><body><h1>T</h1></body></html>')
    assert "AC005" in ids(findings)


def test_lang_present_is_clean():
    assert "AC005" not in ids(check_page('<html lang="ko"><body><h1>T</h1></body></html>'))


def test_vague_link_text_variants():
    for text in ("click here", "here", "read more", "link", "Click Here", "READ MORE"):
        findings = check_page(f'<html lang="en"><a href="/x">{text}</a></html>')
        assert "AC006" in ids(findings), text


def test_descriptive_link_is_clean():
    page = '<html lang="en"><a href="/x">Read the full guide</a></html>'
    assert "AC006" not in ids(check_page(page))


def test_link_aria_label_overrides_vague_text():
    page = '<html lang="en"><a href="/x" aria-label="Download the report">here</a></html>'
    assert "AC006" not in ids(check_page(page))


def test_video_without_captions_is_ac007_info():
    findings = check_page('<html lang="en"><video src="v.mp4"></video></html>')
    ac007 = [f for f in findings if f["id"] == "AC007"]
    assert len(ac007) == 1
    assert ac007[0]["severity"] == "info"


def test_video_with_captions_track_is_clean():
    page = '<html lang="en"><video src="v.mp4"><track kind="captions" src="v.vtt"></video></html>'
    assert "AC007" not in ids(check_page(page))


def test_cli_clean_page_exits_zero(tmp_path):
    page = tmp_path / "page.html"
    page.write_text(CLEAN_PAGE)
    result = subprocess.run(
        [sys.executable, str(SCRIPTS / "a11y_check.py"), str(page)],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0
    assert "Page is clean." in result.stdout


def test_cli_findings_exit_two(tmp_path):
    page = tmp_path / "page.html"
    page.write_text('<html lang="en"><img src="x.jpg"></html>')
    result = subprocess.run(
        [sys.executable, str(SCRIPTS / "a11y_check.py"), str(page)],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 2
    assert "AC001" in result.stdout


def test_cli_json_output(tmp_path):
    page = tmp_path / "page.html"
    page.write_text('<html lang="en"><img src="x.jpg"></html>')
    result = subprocess.run(
        [sys.executable, str(SCRIPTS / "a11y_check.py"), str(page), "--format", "json"],
        capture_output=True,
        text=True,
    )
    data = json.loads(result.stdout)
    assert any(f["id"] == "AC001" for f in data)


def test_cli_missing_file_exits_one(tmp_path):
    result = subprocess.run(
        [sys.executable, str(SCRIPTS / "a11y_check.py"), str(tmp_path / "nope.html")],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 1
