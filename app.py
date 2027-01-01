import streamlit as st

from bill_app.checks import check_bill
from bill_app.reader import find_problems, read_bill

st.set_page_config(page_title="Bill Creator", layout="wide")
st.title("Bill Creator")

uploaded = st.file_uploader("Upload a Word bill", type=["docx"])
if uploaded:
    try:
        check_bill(uploaded.getvalue())
        bill = read_bill(uploaded.getvalue())
    except ValueError as error:
        st.error(str(error))
        st.stop()
    labels = {"client": "Client", "project": "Project", "bill_no": "Bill No.", "date": "Date"}
    for key, label in labels.items():
        st.text(f"{label}: {bill[key] or 'not found'}")
    st.dataframe(bill["items"], hide_index=True)
    total = bill["total"]
    st.text(f"Total on bill: {f'PKR {total:,}' if total is not None else 'not found'}")
    problems = find_problems(bill)
    for problem in problems:
        st.warning(problem)
    if not problems:
        st.success("No problems found.")
