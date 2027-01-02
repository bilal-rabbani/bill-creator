import pytest

from bill_app.commands import Command, Commands, apply_commands, build_graph

ITEMS = [{"Description": d, "Quantity": "1", "Unit": "Each", "Rate": "10"} for d in ("Fan", "Door", "Tube Light")]


def command(action, **values):
    blank = dict.fromkeys(["target", "field", "value", "description", "quantity", "unit", "rate"], "")
    return Command(action=action, **{**blank, **values})


def test_serials_refer_to_the_bill_before_changes():
    items = apply_commands(ITEMS, [], [command("delete_row", target="1"),
                                       command("set_value", target="3", field="rate", value="99")])[0]
    assert [(i["Description"], i["Rate"]) for i in items] == [("Door", "10"), ("Tube Light", "99")]
    assert ITEMS[2]["Rate"] == "10"


def test_unclear_targets_are_refused():
    for target in ("9", "o"):
        with pytest.raises(ValueError):
            apply_commands(ITEMS, [], [command("delete_row", target=target)])


def test_nothing_changes_before_approval_and_no_bill_data_is_sent():
    sent = []

    def fake(messages):
        sent.extend(messages)
        return Commands(commands=[command("delete_row", target="2")])

    graph, config = build_graph(fake), {"configurable": {"thread_id": "test"}}
    first = graph.invoke({"instruction": "delete item 2", "items": ITEMS, "extras": []}, config)
    assert first["items"] == ITEMS
    text = str(sent)
    assert "Door" not in text and "Tube Light" not in text
    assert len(graph.invoke(None, config)["items"]) == 2
