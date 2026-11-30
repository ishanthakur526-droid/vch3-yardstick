"""Display helpers shared by the sections."""

from __future__ import annotations

import math

import pandas as pd
import streamlit as st

from core.fmt import indian, month_label

ALL_GODOWNS = "All godowns"
XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

# A row of number tiles that wraps onto a second line when the screen is too narrow for all of them, instead of cutting
# a seven-digit quantity off with "…". Static text only (never data) goes into this style block.
TILES_CSS = (
    "<style>"
    "[class*='st-key-tiles'] [data-testid='stHorizontalBlock'] {flex-wrap: wrap; row-gap: 0.75rem;}"
    "[class*='st-key-tiles'] [data-testid='stColumn'] {flex: 1 1 10rem !important; min-width: 10rem !important;}"
    "[class*='st-key-tiles'] [data-testid='stMetricValue'] div "
    "{white-space: normal !important; overflow: visible !important; text-overflow: clip !important;}"
    "[class*='st-key-tiles'] [data-testid='stMetricValue'], [class*='st-key-tiles'] [data-testid='stMetricValue'] * "
    "{font-size: clamp(1.2rem, 1.6vw, 2rem) !important; line-height: 1.25;}"
    "[class*='st-key-tiles'] [data-testid='stMetricLabel'] * {white-space: normal !important;}"
    "</style>"
)


# Tables. Streamlit's grid sizes a column from its first rows only and never wider than 500 px by itself, and it cuts a
# cell at the column's edge, fullscreen or not. It wraps a cell's text only when the rows are taller than 64 px. So `fit`
# measures every row of every text column and gives each one the room it needs, wrapping the long ones.
# Advance widths (px) of the grid's font, 14px Source Sans, measured in the browser with canvas measureText.
_GLYPH_PX = dict(
    zip(
        " !\"#$%&'()*+,-./0123456789:;<=>?@ABCDEFGHIJKLMNOPQRSTUVWXYZ[\\]^_`abcdefghijklmnopqrstuvwxyz{|}~→…·–−×₹²—",
        (2.8, 4.05, 5.96, 6.96, 6.96, 11.54, 8.53, 3.49, 4.24, 4.24, 5.85, 6.96, 3.49, 4.35, 3.49, 4.9)
        + (6.96,) * 10
        + (3.49, 3.49, 6.96, 6.96, 6.96, 5.95, 11.86)
        + (7.6, 8.23, 7.99, 8.61, 7.38, 6.92, 8.64, 9.13, 3.68, 6.71, 8.11, 6.8, 10.18)
        + (9.06, 9.3, 7.92, 9.3, 7.97, 7.48, 7.5, 9.03, 7.21, 11.0, 7.18, 6.66, 7.55)
        + (4.24, 4.9, 4.24, 6.96, 7.0, 7.59)
        + (7.06, 7.74, 6.38, 7.77, 6.94, 4.09, 7.06, 7.62, 3.46, 3.46, 6.93, 3.57, 11.61)
        + (7.66, 7.59, 7.77, 7.77, 4.86, 5.87, 4.73, 7.62, 6.54, 10.07, 6.24, 6.54, 5.95)
        + (4.24, 3.37, 4.24, 6.96, 8.67, 13.27, 3.49, 6.72, 6.96, 6.96, 6.96, 5.14, 11.2),
        strict=True,
    )
)
_OTHER_GLYPH_PX = 12.0  # any other character (another script, a symbol): measured as wide, so it is never cut
CELL_PAD = 16  # the grid's padding, 8 px each side
HEADER_EXTRA = 24  # the header's own padding, and a little room
AUTO_MAX = 500  # the widest the grid makes a column by itself
FIRST_ROWS = 10  # the grid sizes a column from its first rows only
WRAP_AT = 320  # a text column that would be wider than this wraps instead
ROW_PX = 35  # the grid's standard row height
WRAP_ROW_MIN = 66  # the grid wraps text only in rows taller than 64 px
LINE_PX = 21  # one more line of wrapped text (14 px type, 1.5 line height)


def text_px(text: str) -> float:
    """How wide `text` is in the grid's font."""
    return sum(_GLYPH_PX.get(ch, _OTHER_GLYPH_PX) for ch in text)


def wrapped_lines(text: str, width: float) -> int:
    """How many lines `text` takes in a cell `width` px wide, wrapped at spaces as the grid does."""
    inner = max(width - CELL_PAD - 4, 20.0)  # a little slack for rounding in the browser
    space = _GLYPH_PX[" "]
    lines, used = 1, 0.0
    for word in str(text).split():
        w = text_px(word)
        need = w if used == 0 else used + space + w
        if used and need > inner:
            lines += 1
            need = w
        while need > inner:  # a word wider than the cell runs onto the next line
            lines += 1
            need -= inner
        used = need
    return lines


def row_height(lines: int) -> int | None:
    """Rows tall enough for `lines` lines of text, or None (the standard row) for one line."""
    if lines <= 1:
        return None
    return max(WRAP_ROW_MIN, math.ceil(14 + LINE_PX * (lines - 1) + 10))


def table_height(rows: int, row_px: int | None, most: int) -> int:
    """A fixed table height: every row if they fit in `most` px, else `most` (the table then scrolls)."""
    return min(most, 38 + (row_px or ROW_PX) * rows)


def _is_text(s: pd.Series) -> bool:
    return not (
        pd.api.types.is_numeric_dtype(s) or pd.api.types.is_bool_dtype(s) or pd.api.types.is_datetime64_any_dtype(s)
    )


def fit(df: pd.DataFrame, wrap: dict[str, int] | None = None, config: dict | None = None) -> dict:
    """`st.dataframe` / `st.data_editor` keyword arguments that leave no text cut off.

    Every text column is measured on all its rows. One the grid would cut (a long cell after the first rows, or past its
    500 px limit) gets the width it needs; one wider than `WRAP_AT` px, or than its width in `wrap`, gets that width and
    wraps, and the rows grow to the most lines any cell needs. Columns that already fit are left to the grid, so a short
    table looks as before. `config` is the table's own column config; a hidden column (None) and one it sets to another
    type than text (a number column to type into) are left as they are."""
    wrap = dict(wrap or {})
    cfg = dict(config or {})
    lines = 1
    widths: dict = {}  # the columns that get a width of their own
    natural: dict = {}  # the rest, at the width their text needs
    for col in df.columns:
        own = cfg.get(col, {})
        kind = (own.get("type_config") or {}).get("type") if isinstance(own, dict) else None
        if own is None or kind not in (None, "text") or not _is_text(df[col]):
            continue
        cells = ["" if v is None or (not isinstance(v, str) and pd.isna(v)) else str(v) for v in df[col].tolist()]
        if not cells:
            continue
        head = text_px(str(col)) * 1.04 + HEADER_EXTRA
        longest = max(text_px(c) for c in cells)
        first = max(text_px(c) for c in cells[:FIRST_ROWS])  # what the grid sizes the column from
        need = longest + CELL_PAD + 6
        limit = wrap.get(col, WRAP_AT)
        if need > limit:
            widths[col] = math.ceil(max(limit, head))
            lines = max(lines, max(wrapped_lines(c, widths[col]) for c in cells))
        elif need > AUTO_MAX or (longest > first and need > head):  # the grid's own sizing would cut it
            widths[col] = math.ceil(max(need, head))
        else:
            natural[col] = math.ceil(max(need, head))
    if lines > 1:  # with wrapping on, the grid may narrow a column it sizes itself, so each one gets its width
        widths.update(natural)
    for col, width in widths.items():
        own = cfg.get(col)
        cfg[col] = dict(own, width=width) if isinstance(own, dict) else st.column_config.TextColumn(width=width)
    return {"column_config": cfg, "row_height": row_height(lines)}


# A number tile whose value is a list of names: the value wraps onto more lines instead of ending in "…". Static text
# only (never data) goes into this style block.
WRAP_VALUE_CSS = (
    "<style>[class*='st-key-wrapvalue'] [data-testid='stMetricValue'] div "
    "{white-space: normal !important; overflow: visible !important; text-overflow: clip !important;}</style>"
)


def number_columns(df: pd.DataFrame, decimals: int) -> dict:
    """Column formats for a numeric table: the item's own decimals, one decimal for months of cover."""
    cfg = {}
    for col in df.columns:
        if col == "Month":
            continue
        cfg[col] = st.column_config.NumberColumn(format="%.1f" if col == "Months of cover" else f"%.{decimals}f")
    return cfg


def qty(v: float, decimals: int) -> str:
    return indian(v, decimals)


def lever_rows_table(rows: pd.DataFrame, dec: int) -> pd.DataFrame:
    """The lever waterfall as a table: one row per step."""
    return pd.DataFrame(
        {
            "Step": rows["label"],
            "Average idle": [indian(v, dec) for v in rows["avg_idle"]],
            "vs actual": ["" if i == 0 else f"{-c:+.0%}" for i, c in enumerate(rows["cut"])],
            "In godowns (avg)": [indian(v, dec) for v in rows["avg_godowns"]],
            "With contractors (avg)": [indian(v, dec) for v in rows["avg_contractors"]],
            "Peak idle": [
                f"{indian(v, dec)} ({month_label(m)})" for v, m in zip(rows["peak_idle"], rows["peak_month"])
            ],
            "Could not supply": ["–" if i == 0 else f"{v:.1%}" for i, v in enumerate(rows["shortage_pct"])],
            "Counts?": ["–" if i == 0 else ("Yes" if ok else "No: ran short") for i, ok in enumerate(rows["counts"])],
        }
    )


def tiles(key: str, n: int = 5) -> list:
    """`n` columns for number tiles, in a keyed container so the tiles wrap rather than cut numbers off."""
    st.markdown(TILES_CSS, unsafe_allow_html=True)
    return list(st.container(key=key).columns(n))
