import hashlib
import subprocess

import pandas as pd
import streamlit as st

from bill_app.assistant import show_assistant
from bill_app.checks import check_bill
from bill_app.editor import add_column, clean, millions, money, recalculate, remove_column
from bill_app.export import make_pdf, make_word
from bill_app.reader import find_problems, read_bill
from bill_app.settings import require_password

EDITABLE = ["Description", "Quantity", "Unit", "Rate"]
LABELS = {"client": "Client", "project": "Project", "bill_no": "Bill No.", "date": "Date"}

st.set_page_config(page_title="Bill Creator", layout="wide")
st.title("Bill Creator")
require_password()

uploaded = st.file_uploader("Upload a Word bill", type=["docx"])
if not uploaded:
    st.stop()
data = uploaded.getvalue()
file_id = hashlib.md5(data).hexdigest()
state = st.session_state
if state.get("file_id") != file_id:
    try:
        check_bill(data)
        bill = read_bill(data)
    except ValueError as error:
        st.error(str(error))
        st.stop()
    except Exception:
        st.error("This bill's layout could not be read. Check that it uses your usual template.")
        st.stop()
    state.update(pending=None, header_changes={}, file_id=file_id, original=bill, extras=bill["extras"], version=0, files=None,
                 base=[{k: item[k] for k in EDITABLE + bill["extras"]} for item in bill["items"]])

original = state.original
for key, value in state.pop("header_changes", {}).items():
    state[f"{key}-{file_id}"] = value
for key in LABELS:
    state.setdefault(f"{key}-{file_id}", original[key])
header = {key: (st.text_area if key == "client" else st.text_input)(label, key=f"{key}-{file_id}")
          for key, label in LABELS.items()}
with st.expander("Problems in the uploaded file"):
    for problem in find_problems(original) or ["None found."]:
        st.write(problem)

st.subheader("Edit items")
st.caption("Add a row at the bottom. To delete, select the row and press the bin icon.")
frame = pd.DataFrame(state.base, columns=EDITABLE + state.extras, dtype=str)
edited = st.data_editor(frame, num_rows="dynamic", width="stretch",
                        key=f"editor-{file_id}-{state.version}")
current = [{k: clean(v) for k, v in row.items()} for row in edited.to_dict("records")]


def change_columns(function, name):
    try:
        state.base, state.extras = function(current, state.extras, name)
    except ValueError as error:
        st.error(str(error))
        return
    state.version += 1
    st.rerun()


left, right = st.columns(2)
name = left.text_input("New column name")
if left.button("Add column"):
    change_columns(add_column, name)
if state.extras:
    chosen = right.selectbox("Added column", state.extras)
    if right.button("Remove column"):
        change_columns(remove_column, chosen)

show_assistant(current)

rows, total, warnings = recalculate(current, state.extras)
st.subheader("Updated bill")
st.dataframe(rows, hide_index=True, width="stretch")
st.text(f"Total: PKR {money(total)}")
st.text(f"Total (Millions): {millions(total)}")
for warning in warnings:
    st.warning(warning)
state.result = {**header, "items": rows, "extras": state.extras, "total": total}

st.subheader("Download")
signature = repr(state.result)
if st.button("Prepare Word and PDF"):
    try:
        with st.spinner("Preparing files"):
            word, failed = make_word(data, state.result)
            state.files = (signature, word, make_pdf(word), failed)
    except (OSError, subprocess.SubprocessError):
        st.error("The PDF could not be made. Check that LibreOffice is installed.")
    except Exception:
        st.error("The files could not be made. Check that the bill uses your usual template.")
if state.files and state.files[0] == signature:
    _, word, pdf, failed = state.files
    for key in failed:
        st.warning(f"{LABELS[key]} could not be changed. Edit it in the downloaded Word file.")
    stem = "".join(c if c.isalnum() or c in "-_" else "-" for c in header["bill_no"]) or "bill"
    st.download_button("Download Word", word, f"{stem}.docx")
    st.download_button("Download PDF", pdf, f"{stem}.pdf", "application/pdf")
