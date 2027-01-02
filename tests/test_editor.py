from decimal import Decimal
from pathlib import Path

import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

from bill_app.editor import add_column, millions, money, recalculate, remove_column
from scripts.make_dummy_bill import make

ITEMS = [{"Description": "A", "Quantity": "27", "Unit": "Each", "Rate": "7500"},
         {"Description": "B", "Quantity": "2.5", "Unit": "Cft", "Rate": "100.25"},
         {"Description": "C", "Quantity": "", "Unit": "L/S", "Rate": "500"}]


def test_amounts_and_total_are_correct():
    rows, total, warnings = recalculate(ITEMS)
    assert [r["Amount"] for r in rows] == ["202,500", "250.63", ""]
    assert total == Decimal("202750.63")
    assert len(warnings) == 1


def test_deleting_a_row_renumbers_and_keeps_others():
    rows = recalculate([ITEMS[0], ITEMS[2]])[0]
    assert [(r["S/No"], r["Description"]) for r in rows] == [("1", "A"), ("2", "C")]


def test_columns_are_added_and_removed():
    items, extras = add_column(ITEMS, [], "Remarks")
    assert recalculate(items, extras)[0][0]["Remarks"] == ""
    assert remove_column(items, extras, "Remarks") == (ITEMS, [])
    with pytest.raises(ValueError):
        add_column(ITEMS, [], "rate")
    with pytest.raises(ValueError):
        remove_column(ITEMS, [], "Rate")


def test_number_formats():
    assert money(Decimal("2351260")) == "2,351,260"
    assert millions(Decimal("2351260")) == "2.35"


def test_edit_screen_loads(tmp_path, monkeypatch):
    monkeypatch.setattr(st, "file_uploader", st.file_uploader)  # restored after the test
    bill = make(tmp_path / "bill.docx")
    app = Path(__file__).resolve().parents[1] / "app.py"
    script = f'''
import io, runpy, streamlit as st
st.file_uploader = lambda *a, **k: io.BytesIO(open({str(bill)!r}, "rb").read())
runpy.run_path({str(app)!r}, run_name="__main__")
'''
    result = AppTest.from_string(script, default_timeout=30).run()
    assert not result.exception
    assert any("624,250" in t.value for t in result.text)
