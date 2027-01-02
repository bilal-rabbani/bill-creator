"""Read keys from the environment or Streamlit secrets, and protect the app with a password."""
import hmac
import os

import streamlit as st


def setting(name):
    if os.environ.get(name):
        return os.environ[name]
    try:
        return str(st.secrets[name])
    except (KeyError, FileNotFoundError):
        return ""


def require_password():
    password = setting("APP_PASSWORD")
    if not password or st.session_state.get("signed_in"):
        return
    entered = st.text_input("Password", type="password")
    if entered and hmac.compare_digest(entered.encode(), password.encode()):
        st.session_state.signed_in = True
        st.rerun()
    if entered:
        st.error("Wrong password.")
    st.stop()
