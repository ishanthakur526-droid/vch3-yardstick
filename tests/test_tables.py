"""Every table and chart text can be read in full.

Streamlit's grid sizes a column from its first rows only, never wider than 500 px by itself, and cuts a cell at the
column's edge, even in fullscreen; it wraps text only in rows taller than 64 px. `ui.common.fit` gives each text column
the room it needs. These tests check `fit` itself, then every table and chart on every screen.
"""

import json
from pathlib import Path

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from conftest import real
from ui import common
from ui.common import AUTO_MAX, CELL_PAD, FIRST_ROWS, HEADER_EXTRA, WRAP_AT, fit, row_height, text_px, wrapped_lines

APP = str(Path(__file__).resolve().parent.parent / "app.py")
SECTIONS = ["Home", "See it", "Plan it", "Requisition", "Match the sets", "About the data", "Your data"]
# Made-up names and numbers, as long as the longest a real project has
LONG_NAME = "Three phase pole-top distribution box (made-up name) with glass fibre body, clamps, nuts and bolts"
REASON = (
    "Cover for 3 months of forecast demand plus a safety margin is 500 KM; the godowns hold 300 KM and 0 KM is already "
    "on order. Contractors hold 200 KM beyond their cover, counted first. Room left under the cap: 9.99 KM."
)
LONG_CHILD = "TWO-HOLE ALUMINIUM LUGS (MADE-UP) WITH WASHERS AND NUTS"


def width_of(cfg: dict, col: str) -> int | None:
    entry = cfg.get(col)
    return entry.get("width") if isinstance(entry, dict) else None


def test_widths_match_the_browser():
    # measured in the browser with canvas measureText, 14px Source Sans: 593.1 px and 263.1 px
    sentence = "North has 0.14 KG and needs about 1,683 KG this month; East holds more than its own lead-time need."
    assert text_px(sentence) == pytest.approx(593.1, rel=0.01)
    assert text_px("SINGLE PHASE POLE-TOP DISTRIBUTION BOX") == pytest.approx(263.1, rel=0.01)


def test_wrapping_counts_lines():
    assert wrapped_lines("EYE HOOK", 200) == 1
    assert wrapped_lines(REASON, 430) == 4
    assert all(wrapped_lines(REASON, w) >= wrapped_lines(REASON, w + 40) for w in range(160, 900, 40))
    assert wrapped_lines("x" * 300, 200) > 1  # a word wider than the cell still counts its lines


def test_rows_grow_only_when_text_wraps():
    assert row_height(1) is None
    assert row_height(2) == row_height(3) == 66  # the grid wraps only in rows taller than 64 px
    assert row_height(4) > row_height(3)


def test_a_short_table_is_left_as_it_was():
    df = pd.DataFrame({"Step": ["Actual", "Order by use"], "Average idle": ["29,572", "30,497"], "Qty": [1.0, 2.0]})
    assert fit(df) == {"column_config": {}, "row_height": None}


def test_a_long_cell_after_the_first_rows_gets_room():
    df = pd.DataFrame({"Counts?": ["Yes"] * (FIRST_ROWS + 2) + ["No: ran short"]})
    shape = fit(df)
    assert width_of(shape["column_config"], "Counts?") >= text_px("No: ran short") + CELL_PAD
    assert shape["row_height"] is None


def test_long_text_wraps_and_the_rows_fit_it():
    df = pd.DataFrame({"Item": ["EYE HOOK", LONG_NAME], "Why": ["Short.", REASON], "Qty": [1, 2]})
    shape = fit(df, wrap={"Why": 430})
    cfg = shape["column_config"]
    assert width_of(cfg, "Item") == WRAP_AT and width_of(cfg, "Why") == 430
    assert "Qty" not in cfg  # numbers are left to the grid
    lines = max(wrapped_lines(LONG_NAME, WRAP_AT), wrapped_lines(REASON, 430))
    assert shape["row_height"] == row_height(lines) and shape["row_height"] > 64


def test_a_table_config_is_kept():
    df = pd.DataFrame({"code": ["A"], "Item": [LONG_NAME], "Rate": [None]})
    rate = {"type_config": {"type": "number"}, "label": None}
    shape = fit(df, config={"code": None, "Rate": rate})
    assert shape["column_config"]["code"] is None and shape["column_config"]["Rate"] == rate
    assert width_of(shape["column_config"], "Item") == WRAP_AT


def test_a_name_with_markup_is_only_measured():
    df = pd.DataFrame({"Item": ["<b>**bold**</b> [link](http://x)" * 5]})
    cfg = fit(df)["column_config"]["Item"]
    assert cfg["label"] is None and cfg["help"] is None  # the name itself is never put into the config


# Every screen: no table leaves text to be cut, and no name is cut short with "…".


def run(section: str, dataset: str) -> AppTest:
    at = AppTest.from_file(APP, default_timeout=300)
    at.session_state["dataset"] = dataset
    at.session_state["section"] = section
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    return at


def assert_nothing_cut(at: AppTest) -> None:
    for table in at.dataframe:
        df, cfg, rows = table.value, json.loads(table.proto.columns or "{}"), table.proto.row_height or None
        for col in df.columns:
            entry = cfg.get(col)
            if isinstance(entry, dict) and entry.get("hidden") or not common._is_text(df[col]):
                continue
            cells = ["" if v is None or (not isinstance(v, str) and pd.isna(v)) else str(v) for v in df[col].tolist()]
            assert not any(c.endswith("…") for c in cells), f"{col}: a name is cut short"
            longest = max((text_px(c) for c in cells), default=0)
            width = width_of(cfg, col)
            if width is None:  # left to the grid: it must size the column right by itself
                first = max((text_px(c) for c in cells[:FIRST_ROWS]), default=0)
                need, head = longest + CELL_PAD + 6, text_px(str(col)) * 1.04 + HEADER_EXTRA
                assert need <= AUTO_MAX and (longest <= first or need <= head), f"{col} would be cut"
            else:
                lines = max((wrapped_lines(c, width) for c in cells), default=1)
                assert lines == 1 or (rows or 0) >= row_height(lines), f"{col} needs {lines} lines"


def assert_charts_show_whole_names(at: AppTest) -> None:
    for chart in at.get("plotly_chart"):
        spec = json.loads(chart.proto.spec)
        assert spec["layout"]["hoverlabel"]["namelength"] == -1
        text = json.dumps(spec, ensure_ascii=False)
        assert "…" not in text


@pytest.mark.parametrize("section", SECTIONS)
def test_the_sample_project_cuts_no_text(section):
    at = run(section, "sample")
    assert_nothing_cut(at)
    assert_charts_show_whole_names(at)


@real
@pytest.mark.parametrize("section", SECTIONS)
def test_the_real_project_cuts_no_text(section):
    at = run(section, "bundle")
    assert_nothing_cut(at)
    assert_charts_show_whole_names(at)


def test_the_waterfall_hover_gives_each_steps_whole_name():
    at = run("Home", "sample")
    spec = json.loads(at.get("plotly_chart")[0].proto.spec)
    trace = spec["data"][0]
    assert trace["type"] == "waterfall" and trace["hoverinfo"] == "text" and spec["layout"]["hovermode"] == "closest"
    steps = at.dataframe[0].value["Step"].tolist()
    assert [h.split("</b>")[0].removeprefix("<b>") for h in trace["hovertext"]] == steps


def test_a_long_child_name_wraps_in_the_set_chart_title():
    from core import charts

    account = pd.DataFrame({"godown": ["NAGAR", "NAGAR"], "month": ["2024-01", "2024-02"], "off": [0.1, -0.2]})
    short = charts.set_account(account, "EYE HOOK", 0.15, 0.3).layout.yaxis.title.text
    assert short == "EYE HOOK: ahead (+) or behind (−) the parents"  # as it was
    title = charts.set_account(account, LONG_CHILD + " & CO", 0.15, 0.3).layout.yaxis.title.text
    assert "<br>" in title and "TWO-HOLE ALUMINIUM LUGS" in title and "&amp; CO" in title  # whole, escaped
    assert all(len(line) <= 34 for line in title.replace("&amp;", "&").split("<br>"))
