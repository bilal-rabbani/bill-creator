"""The 'type an instruction' section of the app."""
import uuid

import streamlit as st

from bill_app.commands import Command, build_graph, describe, groq_parser
from bill_app.settings import setting


def show_assistant(items):
    state = st.session_state
    st.subheader("Type an instruction")
    key = setting("GROQ_API_KEY")
    if not key:
        st.info("Add GROQ_API_KEY to use typed instructions. Table editing works without it.")
        return
    st.caption("Only your instruction and column names are sent to Groq.")
    instruction = st.text_input("Instruction", placeholder="Delete item 4 and set the rate of item 2 to 160")
    if st.button("Show proposed changes") and instruction.strip():
        graph = build_graph(groq_parser(key))
        config = {"configurable": {"thread_id": str(uuid.uuid4())}}
        try:
            result = graph.invoke({"instruction": instruction, "items": items, "extras": state.extras}, config)
        except Exception as error:
            st.error(f"The AI request failed ({type(error).__name__}). Try again or edit the table.")
            return
        state.pending = (graph, config, result["commands"], items, state.extras)
    if not state.get("pending"):
        return
    graph, config, commands, seen_items, seen_extras = state.pending
    if seen_items != items or seen_extras != state.extras:
        state.pending = None
        return
    if not commands:
        st.warning("I did not understand that as a bill edit. Try different wording.")
        return
    for command in commands:
        st.write("• " + describe(Command(**command)))
    if st.button("Approve"):
        try:
            result = graph.invoke(None, config)
        except ValueError as error:
            st.error(str(error))
            return
        state.base, state.extras = result["items"], result["extras"]
        state.header_changes = result["header"]
        state.version += 1
        state.pending = None
        st.rerun()
    if st.button("Cancel"):
        state.pending = None
        st.rerun()
