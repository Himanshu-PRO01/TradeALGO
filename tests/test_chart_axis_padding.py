"""Guard: chart x-axis domain exact data range ho, candles poori width bharein.

20 Dec live check: 240 candles 11:30-15:29, lekin axis 10:30-17:00 tak
faila tha, candles beech ke ~59% me simti thi. Jad: kuch layers
(overlay/signal/trade) par exact scale nahi tha, shared scale nice
boundaries tak badh gaya. Ye test spec ke har x encoding ko check karta hai.
"""
import pandas as pd

from algobot import charts


def _x_scales(spec):
    found = []
    if isinstance(spec, dict):
        enc = spec.get("encoding") or {}
        x = enc.get("x")
        if isinstance(x, dict) and x.get("type") == "temporal":
            found.append(x.get("scale") or {})
        for value in spec.values():
            found += _x_scales(value)
    elif isinstance(spec, list):
        for item in spec:
            found += _x_scales(item)
    return found


def _bars(n=240):
    idx = pd.date_range("2026-12-18 11:30", periods=n, freq="1min",
                        tz="Asia/Kolkata")
    close = [25800.0 + (i % 7) for i in range(n)]
    return pd.DataFrame(
        {"open": close, "high": [c + 2 for c in close],
         "low": [c - 2 for c in close], "close": close,
         "volume": [100] * n, "ema": close}, index=idx)


def test_candlestick_every_layer_exact_domain_no_padding():
    df = _bars()
    signals = pd.DataFrame({
        "datetime": [df.index[10]], "price": [25801.0],
        "shape": ["triangle-up"], "kind": ["BUY"], "reason": ["test"]})
    trades = pd.DataFrame({
        "entry_time": [df.index[5]], "exit_time": [df.index[50]],
        "side": ["LONG"], "entry_price": [25800.0],
        "exit_price": [25805.0], "net_pnl": [100.0]})
    chart = charts.candlestick(df, trades=trades, overlays={"EMA 20": "ema"},
                               signals=signals, interval_minutes=1)
    scales = _x_scales(chart.to_dict())
    # wick, body, overlay, signal, trade marker, volume = kam se kam 6
    assert len(scales) >= 6
    expected = [df.index.min().isoformat(),
                (df.index.max() + pd.Timedelta(minutes=1)).isoformat()]
    for scale in scales:
        assert scale.get("domain") == expected, scale
        assert scale.get("nice") is False, scale
        assert scale.get("padding") == 0, scale


def test_order_flow_and_rsi_exact_domain():
    df = _bars(60)
    df["Order-flow delta"] = 1.0
    df["Cumulative delta"] = range(len(df))
    for chart in (charts.order_flow_chart(df),
                  charts.rsi_chart(df["close"])):
        scales = _x_scales(chart.to_dict())
        assert scales
        for scale in scales:
            assert scale.get("nice") is False, scale
            assert scale.get("padding") == 0, scale
            assert scale.get("domain"), scale


def _find_all(spec, key):
    found = []
    if isinstance(spec, dict):
        if key in spec:
            found.append(spec[key])
        for value in spec.values():
            found += _find_all(value, key)
    elif isinstance(spec, list):
        for item in spec:
            found += _find_all(item, key)
    return found


def test_live_markets_chart_spec_domain_locked():
    """Live Markets ka asal call: naive IST index (live_market.snapshot
    tz-naive deta hai), 240 x 1m candles, volume on, height 430.

    20 Dec 17:59 live check: candles 11:30-15:29 lekin axis labels
    11:00-16:30, candles ~66-69% width. Spec ka domain exact tha, lekin
    .interactive() ka bind-scales param domainRaw se us exact domain ko
    override kar sakta hai (scroll-zoom / purani selection), aur page
    har 2s fragment rerun karta hai. Isliye Live Markets zoomable=False
    use karta hai; ye test usi spec ko lock karta hai: har temporal x
    scale exact domain + nice False + padding 0, aur spec
    me koi bind-scales param / domainRaw nahi.
    """
    idx = pd.date_range("2026-12-18 11:30", periods=240, freq="1min")
    close = [25800.0 + (i % 7) for i in range(240)]
    df = pd.DataFrame(
        {"open": close, "high": [c + 2 for c in close],
         "low": [c - 2 for c in close], "close": close,
         "volume": [100] * 240}, index=idx)
    chart = charts.candlestick(df, height=430, max_bars=240, volume=True,
                               zoomable=False)
    spec = chart.to_dict()
    scales = _x_scales(spec)
    # wick, body, volume
    assert len(scales) >= 3
    expected = ["2026-12-18T11:30:00", "2026-12-18T15:30:00"]
    for scale in scales:
        assert scale.get("domain") == expected, scale
        assert scale.get("nice") is False, scale
        assert scale.get("padding") == 0, scale
    x2s = _find_all(spec, "x2")
    assert any(isinstance(x2, dict) and x2.get("field") == "bar_end"
               for x2 in x2s)
    params = _find_all(spec, "params")
    flat = [p for group in params if isinstance(group, list) for p in group]
    assert not any(isinstance(p, dict) and p.get("bind") == "scales"
                   for p in flat), flat
    assert not _find_all(spec, "domainRaw")
