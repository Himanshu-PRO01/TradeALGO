from pathlib import Path
UI = Path(__file__).resolve().parents[1] / "algobot" / "ui.py"

def test_phone_width_audit_block():
    css = UI.read_text(encoding="utf-8")
    assert "Phone-width audit final" in css
    assert '[data-testid="stTable"]{display:block !important;overflow-x:auto' in css
    assert "flex:1 1 100% !important;min-width:100%" in css
