from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]

def read(f): return (ROOT / f).read_text()

def test_drawchart_retry_on_zero_dimensions():
    """Pre-fix: chart stays blank when clientWidth=0. Post-fix: retry via RAF."""
    engine = read('cloudflare-site/site/assets/engine.js')
    assert 'canvas._retry' in engine
    assert 'requestAnimationFrame(() => drawChart' in engine

def test_drawchart_handles_dpr_change():
    """Canvas width/height only reset if size or DPR actually changed."""
    engine = read('cloudflare-site/site/assets/engine.js')
    assert 'wantW' in engine and 'wantH' in engine
    assert 'canvas.width !== wantW || canvas.height !== wantH' in engine

def test_drawchart_has_animate_option():
    engine = read('cloudflare-site/site/assets/engine.js')
    assert 'opts && opts.animate' in engine
    assert 'DURATION' in engine

def test_chart_hover_and_pulse_exported():
    engine = read('cloudflare-site/site/assets/engine.js')
    assert 'attachChartHover' in engine
    assert 'pulseLatestCandle' in engine
    assert 'redrawVisibleCharts' in engine

def test_resize_handler_in_app():
    app = read('cloudflare-site/site/assets/app.js')
    assert 'addEventListener("resize"' in app
    assert 'redrawVisibleCharts' in app
    css = read('cloudflare-site/site/assets/style.css')
    assert '.chart-tip' in css and '.chart-pulse' in css and '.skeleton' in css
