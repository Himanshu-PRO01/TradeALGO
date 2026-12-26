"""iOS table-gap regression: Daily Rules first column must not squeeze.

Screenshot (iPhone): "Daily max loss (hard stop)" broke letter-by-letter
because the value cell was nowrap and the first column used
overflow-wrap:anywhere. Two-column tables now use fixed layout on
phones; wider tables scroll at a minimum width.
"""
from pathlib import Path

CSS = (Path(__file__).resolve().parents[1]
       / "cloudflare-site/site/assets/style.css").read_text()


def test_first_column_no_letter_breaking():
    assert "overflow-wrap:break-word;word-break:normal" in CSS
    assert "td:first-child{text-align:left;white-space:normal;overflow-wrap:anywhere}" not in CSS


def test_two_column_tables_fixed_layout_on_phone():
    assert "table:not(:has(tr>:nth-child(3))){table-layout:fixed}" in CSS
    assert "td:first-child{width:44%}" in CSS


def test_wide_tables_scroll_instead_of_squeeze():
    assert "table:has(tr>:nth-child(3)){min-width:560px}" in CSS
    assert "td:first-child{min-width:140px}" in CSS
