import hashlib

import pandas as pd
import streamlit as st

from bill_app.checks import check_bill
from bill_app.editor import add_column, clean, millions, money, recalculate, remove_column
from bill_app.reader import find_problems, read_bill

EDITABLE = ["Description", "Quantity", "Unit", "Rate"]
LABELS = {"client": "Client", "project": "Project", "bill_no": "Bill No.", "date": "Date"}

st.set_page_config(page_title="Bill Creator", layout="wide")
st.title("Bill Creator")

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
    state.update(file_id=file_id, original=bill, extras=[], version=0,
                 base=[{k: item[k] for k in EDITABLE} for item in bill["items"]])

original = state.original
header = {key: st.text_input(label, original[key], key=f"{key}-{file_id}")
          for key, label in LABELS.items()}
with st.expander("Problems in the uploaded file"):
    for problem in find_problems(original) or ["None found."]:
        st.write(problem)

st.subheader("Edit items")
st.caption("Add a row at the bottom. To delete, select the row and press the bin icon.")
frame = pd.DataFrame(state.base, columns=EDITABLE + state.extras, dtype=str)
edited = st.data_editor(frame, num_rows="dynamic", use_container_width=True,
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

rows, total, warnings = recalculate(current, state.extras)
st.subheader("Updated bill")
st.dataframe(rows, hide_index=True, use_container_width=True)
st.text(f"Total: PKR {money(total)}")
st.text(f"Total (Millions): {millions(total)}")
for warning in warnings:
    st.warning(warning)
state.result = {**header, "items": rows, "extras": state.extras, "total": total}
