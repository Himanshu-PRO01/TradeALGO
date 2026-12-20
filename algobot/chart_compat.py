"""Streamlit redeploy/cache race guard for chart calls.

20 Dec 2026, PR #58 merge ke ~8 min baad live Live Markets crash hua:
TypeError pages/22_Live_Markets.py line 133 par, kyunki Streamlit ne
naya page file chala diya lekin process me cached purana
algobot.charts module (bina zoomable param ke) hi raha. Main branch ka
code sahi tha; race sirf deploy ke beech ki thi.

Ye helper page (jo har rerun par fresh padha jata hai) se call hota
hai aur candlestick ke asal signature ke hisaab se sirf wahi kwargs
bhejta hai jo cached module samajhta hai. Naya module mile toh
zoomable=False (domain lock) jaisa hai waisa lagta hai; purana cached
module mile toh zoomable chup-chaap gir jata hai aur chart render ho
jata hai (zoom lock redeploy poora hone par apne aap wapas).
"""

import inspect


def call_candlestick(candlestick_fn, *args, **kwargs):
    """candlestick_fn ko sirf uske signature wale kwargs ke saath call karo."""
    try:
        params = inspect.signature(candlestick_fn).parameters
    except (TypeError, ValueError):
        params = {}
    if params and not any(
            p.kind is inspect.Parameter.VAR_KEYWORD for p in params.values()):
        kwargs = {k: v for k, v in kwargs.items() if k in params}
    return candlestick_fn(*args, **kwargs)
