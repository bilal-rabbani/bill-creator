import re
import subprocess
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from bill_app.checks import check_bill
from scripts.make_dummy_bill import make

ROOT = Path(__file__).resolve().parents[1]


def repo_files():
    out = subprocess.check_output(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard"], cwd=ROOT, text=True)
    return [ROOT / name for name in out.splitlines()]


def test_app_starts():
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
    assert not app.exception
    assert app.title[0].value == "Bill Creator"


def test_dummy_bill_is_accepted(tmp_path):
    assert check_bill(make(tmp_path / "bill.docx").read_bytes()) == 1


def test_wrong_file_is_rejected():
    with pytest.raises(ValueError):
        check_bill(b"not a word file")


def test_libreoffice_makes_pdf(tmp_path):
    bill = make(tmp_path / "bill.docx")
    subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", str(tmp_path), str(bill)],
                   check=True, capture_output=True, timeout=180)
    assert (tmp_path / "bill.pdf").read_bytes().startswith(b"%PDF")


def test_no_bill_files_in_repo():
    assert not [f for f in repo_files() if f.suffix.lower() in {".doc", ".docx", ".pdf", ".xlsx"}]


def test_no_keys_in_repo():
    pattern = re.compile(r"(ghp_|github_pat_|gsk_)[A-Za-z0-9_]{20,}")
    for file in repo_files():
        if file.is_file():
            assert not pattern.search(file.read_text(errors="ignore")), f"Key found in {file.name}"
