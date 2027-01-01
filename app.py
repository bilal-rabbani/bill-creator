import streamlit as st

from bill_app.checks import check_bill

st.set_page_config(page_title="Bill Creator")
st.title("Bill Creator")

uploaded = st.file_uploader("Upload a Word bill", type=["docx"])
if uploaded:
    try:
        tables = check_bill(uploaded.getvalue())
        st.success(f"{uploaded.name} opened. Tables found: {tables}.")
    except ValueError as error:
        st.error(str(error))
