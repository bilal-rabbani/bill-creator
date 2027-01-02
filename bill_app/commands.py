"""Turn a typed instruction into actions. The AI sees only the instruction and column names."""
import re
from typing import Literal, TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel

from bill_app.editor import add_column, clean, remove_column

MODEL = "openai/gpt-oss-20b"
PROMPT = """You convert an instruction about a construction bill into actions.
Columns: {columns}. Header fields: client, project, bill_no, date.
Use "" for anything that does not apply. Never calculate or invent values.
add_row: description, quantity, unit, rate.
delete_row: target = serial number or item name.
set_value: target = serial number or item name, field = column, value.
add_column or remove_column: field = column name.
set_header: field = header field, value. Always use set_header for client, project, bill_no and date.
Example: "change client to Ahmed" is set_header, field "client", value "Ahmed".
If the instruction is unclear or is not a bill edit, return no commands."""


class Command(BaseModel):
    action: Literal["add_row", "delete_row", "set_value", "add_column", "remove_column", "set_header"]
    target: str
    field: str
    value: str
    description: str
    quantity: str
    unit: str
    rate: str


class Commands(BaseModel):
    commands: list[Command]


def messages(instruction, columns):
    return [("system", PROMPT.format(columns=", ".join(columns))), ("human", instruction)]


def groq_parser(api_key):
    from langchain_groq import ChatGroq
    model = ChatGroq(model=MODEL, api_key=api_key, temperature=0)
    return model.with_structured_output(
        Commands, method="json_schema", strict=True).with_retry(stop_after_attempt=3).invoke


def find_row(items, target):
    text = target.strip().lower().removeprefix("s/no").strip(" .#")
    if text.isdecimal():
        if 1 <= int(text) <= len(items):
            return int(text) - 1
        raise ValueError(f"There is no item number {text}.")
    names = [item["Description"].lower() for item in items]
    found = [i for i, n in enumerate(names) if n == text] or [
        i for i, n in enumerate(names) if text and re.search(rf"(?<!\w){re.escape(text)}s?(?!\w)", n)]
    if len(found) != 1:
        raise ValueError(f"'{target}' matches {len(found)} items. Use the serial number.")
    return found[0]


def match(name, options):
    for option in options:
        if option.lower().replace("_", " ") == name.strip().lower().replace("_", " "):
            return option
    raise ValueError(f"'{name}' cannot be changed.")


def apply_commands(items, extras, commands):
    """Return (items, extras, header changes). Serial numbers mean those shown before any change."""
    items = [dict(i) for i in items if any(clean(v) for v in i.values())]
    original, deleted, header = list(items), [], {}
    for c in commands:
        if c.action == "add_row":
            if not c.description:
                raise ValueError("A new item needs a description.")
            items.append({"Description": c.description, "Quantity": c.quantity, "Unit": c.unit,
                          "Rate": c.rate, **{e: "" for e in extras}})
        elif c.action == "delete_row":
            deleted.append(original[find_row(original, c.target)])
        elif c.action == "set_value":
            row = original[find_row(original, c.target)]
            row[match(c.field, ["Description", "Quantity", "Unit", "Rate", *extras])] = c.value
        elif c.action == "add_column":
            items, extras = add_column(items, extras, c.field)
            original = items[:len(original)]
        elif c.action == "remove_column":
            items, extras = remove_column(items, extras, match(c.field, extras))
            original = items[:len(original)]
        else:
            header[match(c.field, ["client", "project", "bill_no", "date"])] = c.value
    items = [i for i in items if not any(i is d for d in deleted)]
    return items, extras, header


def describe(c):
    if c.action == "add_row":
        return f"Add item: {c.description}, quantity {c.quantity or '-'}, unit {c.unit or '-'}, rate {c.rate or '-'}"
    if c.action == "delete_row":
        return f"Delete item: {c.target}"
    if c.action == "set_value":
        return f"Set {c.field} of item {c.target} to {c.value}"
    if c.action == "set_header":
        return f"Set {c.field} to {c.value}"
    return f"{c.action.replace('_', ' ').capitalize()}: {c.field}"


class State(TypedDict, total=False):
    instruction: str
    items: list
    extras: list
    commands: list
    header: dict


def build_graph(parse):
    """Read the instruction, pause for approval, then apply."""
    def understand(state):
        columns = ["S/No", "Description", "Quantity", "Unit", "Rate", "Amount", *state["extras"]]
        result = parse(messages(state["instruction"], columns))
        return {"commands": [c.model_dump() for c in result.commands]}

    def change(state):
        items, extras, header = apply_commands(
            state["items"], state["extras"], [Command(**c) for c in state["commands"]])
        return {"items": items, "extras": extras, "header": header}

    graph = StateGraph(State)
    graph.add_node("understand", understand)
    graph.add_node("change", change)
    graph.add_edge(START, "understand")
    graph.add_edge("understand", "change")
    graph.add_edge("change", END)
    return graph.compile(checkpointer=InMemorySaver(), interrupt_before=["change"])
