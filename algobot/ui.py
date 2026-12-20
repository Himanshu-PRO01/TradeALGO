"""The look and feel of every page: a dark trading desk.

Each page starts with `ui.setup(...)` (which must be the first Streamlit call) and then `ui.header(...)`.
Colours come from palette.py so the CSS and the charts always agree: green is up, profit and buy; red is
down, loss and sell; amber means caution or practice.
"""
from __future__ import annotations

import sys
from html import escape
from typing import Iterable, Optional

import streamlit as st

try:
    import streamlit.components.v2 as _components_v2
except ImportError:  # Older Streamlit versions simply skip the gesture.
    _components_v2 = None

from . import __version__
from .appstate import is_hosted, password_gate
from .palette import BG, BLUE, BORDER, DOWN, MUTED, PANEL, TEXT, UP, WARN


_SWIPE_MENU_COMPONENT = None
_SIDEBAR_TOGGLE_COMPONENT = None


def is_dark_mode() -> bool:
    """Return the current TradeALGO appearance preference."""
    return st.session_state.get("tradealgo_theme", "dark") == "dark"


# Inline SVG logo: always renders, no asset file to go missing or be
# mislabelled (the old .webp asset showed as a broken image with its
# alt text "TradeALGO / Trading Desk" clipped in the header card).
_LOGO_SVG = (
    '<svg class="ta-logo-svg" viewBox="0 0 48 48" role="img" aria-label="TradeALGO logo">'
    '<defs>'
    '<linearGradient id="taLogoBg" x1="0" y1="0" x2="1" y2="1">'
    '<stop offset="0" stop-color="#1D2B4F"/><stop offset=".55" stop-color="#172033"/>'
    '<stop offset="1" stop-color="#0B3B4D"/></linearGradient>'
    '<linearGradient id="taLogoLine" x1="0" y1="1" x2="1" y2="0">'
    '<stop offset="0" stop-color="#14B8A6"/><stop offset=".55" stop-color="#20D9A0"/>'
    '<stop offset="1" stop-color="#60A5FA"/></linearGradient>'
    '</defs>'
    '<rect x="1.5" y="1.5" width="45" height="45" rx="13" fill="url(#taLogoBg)" '
    'stroke="rgba(147,197,253,.55)" stroke-width="1.5"/>'
    '<rect x="5" y="5" width="38" height="38" rx="10" fill="none" '
    'stroke="rgba(255,255,255,.10)" stroke-width="1"/>'
    # faint candlesticks behind the arrow
    '<g stroke-linecap="round">'
    '<line x1="13" y1="24" x2="13" y2="37" stroke="rgba(20,184,166,.55)" stroke-width="2"/>'
    '<rect x="10.5" y="28" width="5" height="7" rx="1.5" fill="rgba(20,184,166,.75)"/>'
    '<line x1="23" y1="19" x2="23" y2="33" stroke="rgba(32,217,160,.55)" stroke-width="2"/>'
    '<rect x="20.5" y="23" width="5" height="8" rx="1.5" fill="rgba(32,217,160,.80)"/>'
    '<line x1="33" y1="13" x2="33" y2="27" stroke="rgba(96,165,250,.60)" stroke-width="2"/>'
    '<rect x="30.5" y="17" width="5" height="8" rx="1.5" fill="rgba(96,165,250,.85)"/>'
    '</g>'
    '<polyline points="9,34 18,26 25,29.5 37,15" fill="none" stroke="url(#taLogoLine)" '
    'stroke-width="3.6" stroke-linecap="round" stroke-linejoin="round"/>'
    '<path d="M31.5 14.5 L37.8 13.8 L37.2 20.2" fill="none" stroke="#60A5FA" '
    'stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"/>'
    '<circle cx="37" cy="15" r="2.6" fill="#FFFFFF"/>'
    '</svg>'
)



def _swipe_menu_component():
    """Install a tiny mobile edge-swipe listener without changing trading logic."""
    global _SWIPE_MENU_COMPONENT
    if _components_v2 is None:
        return None
    if _SWIPE_MENU_COMPONENT is None:
        _SWIPE_MENU_COMPONENT = _components_v2.component(
            name="algobot_mobile_swipe_menu",
            html="",
            css="",
            js="""
            export default function() {
                let startX = 0;
                let startY = 0;

                const onStart = (event) => {
                    if (window.matchMedia("(min-width: 769px)").matches) return;
                    if (!event.touches || event.touches.length !== 1) return;
                    startX = event.touches[0].clientX;
                    startY = event.touches[0].clientY;
                };

                const onEnd = (event) => {
                    if (window.matchMedia("(min-width: 769px)").matches) return;
                    if (!event.changedTouches || event.changedTouches.length !== 1) return;

                    const endX = event.changedTouches[0].clientX;
                    const endY = event.changedTouches[0].clientY;
                    const deltaX = endX - startX;
                    const deltaY = Math.abs(endY - startY);

                    // Only a deliberate right-swipe from the left screen edge opens the menu.
                    if (startX > 28 || deltaX < 60 || deltaY > 70) return;

                    const sidebar =
                        document.querySelector('[data-testid="stSidebar"]') ||
                        document.querySelector("section.stSidebar");

                    const isOpen = sidebar?.getAttribute("aria-expanded") === "true";
                    if (isOpen) return;

                    const button =
                        document.querySelector('[data-testid="stSidebarCollapseButton"] button') ||
                        document.querySelector('button[aria-label*="sidebar" i]');

                    if (button) button.click();
                };

                document.addEventListener("touchstart", onStart, {passive: true});
                document.addEventListener("touchend", onEnd, {passive: true});

                return () => {
                    document.removeEventListener("touchstart", onStart);
                    document.removeEventListener("touchend", onEnd);
                };
            }
            """,
        )
    return _SWIPE_MENU_COMPONENT



def _sidebar_toggle_component():
    """Our own always-visible sidebar collapse/expand button.

    19 Dec live: the native collapse button element does not exist in
    the sidebar at all (config showSidebarNavigation=false plus the
    stSidebarNav display:none layer mean Streamlit renders no native
    sidebar chrome to pin with CSS). So setup() installs this glass
    toggle instead: it clicks the native button if one ever appears,
    otherwise it toggles html.ta-sidebar-closed, which GLASS_CSS uses
    to slide the sidebar out/in at every width.
    """
    global _SIDEBAR_TOGGLE_COMPONENT
    if _components_v2 is None:
        return None
    if _SIDEBAR_TOGGLE_COMPONENT is None:
        _SIDEBAR_TOGGLE_COMPONENT = _components_v2.component(
            name="algobot_sidebar_toggle",
            html="",
            css="",
            js="""
            export default function() {
                const doc = document;
                const stale = doc.getElementById("ta-sidebar-toggle");
                if (stale) stale.remove();
                const btn = doc.createElement("button");
                btn.id = "ta-sidebar-toggle";
                btn.type = "button";
                btn.setAttribute("aria-label", "Toggle sidebar");
                // Inline styles WITH !important priority (20 Dec live
                // PR #42 fresh-load home: button sirf tiny clipped
                // sliver dikha, click nahi hua; dusre page par theek).
                // Jad: PR #42 button ko sidebar ke ANDAR le gaya
                // (left:206), lekin Trading Desk ki sabse late CSS
                // layer #ta-sidebar-toggle ka z-index 100008 par gira
                // deti thi, isliye sidebar stack button ko dhak deta
                // tha. Dusre pages par GLASS_CSS ka max z-index
                // jeet-ta tha. Plain inline styles stylesheet
                // !important se haar jate hain, isliye har critical
                // property setProperty(..., "important") se pin hai:
                // koi bhi late/cached CSS layer geometry ya stacking
                // gira nahi sakti, fresh load par bhi nahi.
                const pin = (prop, value) =>
                    btn.style.setProperty(prop, value, "important");
                pin("position", "fixed");
                pin("top", "10px");
                pin("left", "206px");
                pin("width", "44px");
                pin("height", "44px");
                pin("min-width", "44px");
                pin("min-height", "44px");
                pin("z-index", "2147483000");
                pin("pointer-events", "auto");
                pin("visibility", "visible");
                pin("opacity", "1");
                pin("display", "flex");
                pin("align-items", "center");
                pin("justify-content", "center");
                pin("background", "linear-gradient(135deg,#2563EB,#14B8A6)");
                pin("color", "#FFFFFF");
                pin("border", "1px solid rgba(255,255,255,.45)");
                pin("border-radius", "13px");
                pin("box-shadow", "0 8px 22px rgba(0,0,0,.45)");
                pin("cursor", "pointer");
                pin("font-size", "20px");
                pin("font-weight", "800");
                pin("line-height", "1");
                pin("margin", "0");
                pin("padding", "0");
                pin("transform", "none");
                pin("clip-path", "none");
                pin("overflow", "visible");
                pin("box-sizing", "border-box");
                const paint = () => {
                    const closed = doc.documentElement.classList.contains("ta-sidebar-closed");
                    btn.textContent = closed ? "\u203a" : "\u2039";
                    btn.setAttribute("aria-expanded", closed ? "false" : "true");
                    // Open: inside the sidebar menu bar top-right.
                    // Closed: outside, top-left of the page.
                    pin("left", closed ? "10px"
                        : (window.innerWidth <= 768 ? "calc(min(86vw,320px) - 54px)" : "206px"));
                    pin("top", "10px");
                    pin("z-index", "2147483000");
                };
                btn.addEventListener("click", () => {
                    // 20 Dec live PR #40: delegating to the native
                    // button did nothing (hidden/covered native chrome
                    // swallowed the synthetic click, sidebar stayed
                    // open). Always toggle our own class instead --
                    // GLASS_CSS slides the sidebar on it at any width.
                    doc.documentElement.classList.toggle("ta-sidebar-closed");
                    paint();
                });
                doc.body.appendChild(btn);
                paint();
                window.addEventListener("resize", paint);
                // Fresh-load self-heal: Desk ka script data fetch ke
                // baad late CSS bhejta hai aur Streamlit deltas
                // button ko hata/daba sakte hain. Pehle kuch seconds
                // re-assert karo: button body me hi rahe, geometry
                // aur stacking pin rahe. Navigation par component
                // remount hota hai, isliye wahan ye kabhi dikha nahi.
                const heal = () => {
                    if (!btn.isConnected || btn.parentElement !== doc.body) {
                        doc.body.appendChild(btn);
                    }
                    paint();
                };
                if (window.requestAnimationFrame) {
                    window.requestAnimationFrame(heal);
                }
                const timers = [50, 250, 750, 1500, 3000].map(
                    (ms) => window.setTimeout(heal, ms));
                return () => {
                    timers.forEach((t) => window.clearTimeout(t));
                    window.removeEventListener("resize", paint);
                    btn.remove();
                };
            }
            """,
        )
    return _SIDEBAR_TOGGLE_COMPONENT


def _install_sidebar_toggle() -> None:
    # Never let the toggle break a page on an older Streamlit.
    try:
        component = _sidebar_toggle_component()
        if component is not None:
            component(key="algobot_sidebar_toggle")
    except Exception:
        pass

CSS = """
<style>
:root{--ta-green:#318616;--ta-ink:#171717;--ta-muted:#4d5761;--ta-surface:#fff;--ta-raised:#f7f8f6;--ta-border:#e5e7eb}
body,.stApp{font-family:Lexend,sans-serif}
.block-container,
[data-testid="stMainBlockContainer"],
.stMainBlockContainer {
    padding-top: 1rem !important;
    padding-bottom: 3rem !important;
}
[data-testid="stToolbar"] { display:none !important; }
header[data-testid="stHeader"] {
    height: 2.75rem !important;
    min-height: 2.75rem !important;
    background: transparent !important;
}
.ta-auth-shell{min-height:0;display:block;padding:18px 16px 28px}
.st-key-auth_card{width:min(980px,100%);margin:0 auto;background:var(--ta-surface);border:1px solid var(--ta-border);border-radius:24px;overflow:hidden;box-shadow:0 18px 55px rgba(20,30,20,.1);padding:0}
.st-key-auth_card [data-testid="stHorizontalBlock"]{gap:0!important}
.ta-auth-brand{height:100%;padding:46px 48px;background:linear-gradient(145deg,#f2f8ed 0%,#fff 72%);border-right:1px solid var(--ta-border)}
.ta-auth-logo-image{width:min(100%,500px);margin:-8px 0 8px;display:flex;align-items:center}.ta-auth-logo-image img{display:block;width:100%;height:auto;max-height:170px;object-fit:contain;object-position:left center}
.ta-auth-kicker{margin-top:58px;color:var(--ta-green);font-size:.78rem;font-weight:800;text-transform:uppercase;letter-spacing:.12em}
.ta-auth-title{margin:12px 0 14px;color:var(--ta-ink);font-size:clamp(2rem,4vw,3.35rem);line-height:1.04;font-weight:850;letter-spacing:-.055em}
.ta-auth-copy{max-width:470px;color:var(--ta-muted);font-size:1rem;line-height:1.7}.ta-auth-features{margin-top:28px;display:grid;gap:10px}
.ta-auth-feature{display:flex;gap:10px;align-items:center;color:var(--ta-ink);font-size:.9rem;font-weight:600}
.ta-auth-check{width:24px;height:24px;border-radius:999px;display:grid;place-items:center;background:#eaf5e5;color:var(--ta-green);font-weight:900}
.ta-auth-form{padding:54px}.st-key-ab_login{padding:0 54px 54px;max-width:470px;margin:0 auto}.st-key-ab_login_btn button{background:#318616!important;color:#fff!important;border-color:#318616!important;font-weight:800!important;border-radius:12px!important;min-height:48px!important}.st-key-ab_login_btn button:hover{background:#24630f!important;border-color:#24630f!important}.st-key-ab_pw input{border-radius:12px!important;min-height:48px!important}.ta-auth-form h2,.ta-auth-form-head h2{margin:0 0 7px;color:var(--ta-ink);font-size:1.65rem;letter-spacing:-.035em}
.ta-auth-form .ta-auth-sub,.ta-auth-form-head .ta-auth-sub{color:var(--ta-muted);margin-bottom:24px;font-size:.9rem;line-height:1.5}.ta-auth-note{margin-top:16px;padding:12px 14px;border-radius:12px;background:var(--ta-raised);color:var(--ta-muted);font-size:.78rem;line-height:1.5}
.ta-auth-footer{margin-top:24px;text-align:center;color:#6b7280;font-size:.72rem}
.ta-auth-loading{
    position:fixed;
    inset:0;
    z-index:999999;
    display:flex;
    align-items:center;
    justify-content:center;
    background:rgba(250,252,255,.98);
    backdrop-filter:blur(12px);
    animation:taLoadingFadeIn .22s ease both;
}
.ta-auth-loading-card{
    width:min(560px,calc(100vw - 36px));
    padding:48px 32px 38px;
    text-align:center;
    border:1px solid #E6EBF2;
    border-radius:28px;
    background:rgba(255,255,255,.94);
    box-shadow:0 24px 70px rgba(20,45,80,.12);
}
.ta-loading-logo{
    width:min(270px,72vw);
    height:auto;
    max-height:92px;
    object-fit:contain;
    margin:0 auto 18px;
    display:block;
    filter:drop-shadow(0 12px 22px rgba(37,99,235,.16));
    animation:taLogoPulse 1.8s ease-in-out infinite;
}
.ta-loading-title{
    margin:0;
    color:#172033;
    font-size:1.45rem;
    font-weight:850;
    letter-spacing:-.035em;
}
.ta-loading-sub{
    margin:8px 0 25px;
    color:#718096;
    font-size:.86rem;
}
.ta-loading-bar{
    width:min(380px,100%);
    height:7px;
    margin:0 auto 13px;
    overflow:hidden;
    border-radius:999px;
    background:#E9EEF5;
}
.ta-loading-bar::before{
    content:"";
    display:block;
    width:42%;
    height:100%;
    border-radius:inherit;
    background:linear-gradient(90deg,#2563EB,#16C7FF,#20D9A0);
    box-shadow:0 0 16px rgba(32,217,160,.34);
    animation:taLoadingSweep 1.25s ease-in-out infinite;
}
.ta-loading-status{
    color:#607087;
    font-size:.74rem;
    font-weight:700;
    letter-spacing:.08em;
    text-transform:uppercase;
}
.ta-loading-dots{
    margin-top:18px;
    display:flex;
    justify-content:center;
    gap:7px;
}
.ta-loading-dots span{
    width:6px;
    height:6px;
    border-radius:50%;
    background:#20D9A0;
    animation:taDotPulse 1.1s ease-in-out infinite;
}
.ta-loading-dots span:nth-child(2){animation-delay:.14s;background:#16C7FF}
.ta-loading-dots span:nth-child(3){animation-delay:.28s;background:#2563EB}
@keyframes taLoadingFadeIn{from{opacity:0}to{opacity:1}}
@keyframes taLogoPulse{0%,100%{transform:scale(1);opacity:.92}50%{transform:scale(1.035);opacity:1}}
@keyframes taLoadingSweep{0%{transform:translateX(-120%)}100%{transform:translateX(330%)}}
@keyframes taDotPulse{0%,100%{transform:translateY(0);opacity:.35}50%{transform:translateY(-4px);opacity:1}}
@media(max-width:760px){
    .ta-auth-loading-card{padding:38px 22px 30px;border-radius:22px}
    .ta-loading-logo{width:min(230px,76vw);height:auto;max-height:76px}
    .ta-loading-title{font-size:1.25rem}
}
@media(max-width:760px){.st-key-auth_card [data-testid="stHorizontalBlock"]{flex-direction:column!important}.ta-auth-brand{padding:30px 24px;border-right:0;border-bottom:1px solid var(--ta-border)}.ta-auth-logo-image{width:min(100%,430px);margin:-2px 0 8px}.ta-auth-logo-image img{max-height:130px}.ta-auth-kicker{margin-top:30px}.ta-auth-title{font-size:2.15rem}.ta-auth-form-head{padding:30px 24px 6px}.st-key-ab_login{padding:10px 24px 0}
}
.block-container,
[data-testid="stMainBlockContainer"],
.stMainBlockContainer {
    padding-top: 0.25rem !important;
    padding-bottom: 3rem !important;
    max-width: 1540px !important;
}
/* Completely remove invisible utility elements from the layout flow */
[data-testid="stElementContainer"]:has(> .stMarkdown > [data-testid="stMarkdownContainer"] > style:only-child),
[data-testid="stElementContainer"]:has(#tradealgo-top),
[data-testid="stElementContainer"].st-key-algobot_mobile_swipe_menu,
[data-testid="stElementContainer"]:has(iframe[title*="swipe" i]) {
    display: none !important;
    height: 0 !important;
    margin: 0 !important;
    padding: 0 !important;
    border: none !important;
}
/* Isolate floating back-to-top button out of document flow */
[data-testid="stElementContainer"]:has(.ta-back-to-top) {
    position: fixed !important;
    right: 24px !important;
    bottom: 24px !important;
    z-index: 999999 !important;
    width: auto !important;
    height: auto !important;
    margin: 0 !important;
    padding: 0 !important;
    border: none !important;
    pointer-events: none !important;
}
.ta-back-to-top {
    pointer-events: auto !important;
}
h1, h2, h3 { letter-spacing: -0.01em; }



/* Premium TradeALGO utility-bar logo */
.st-key-utility_bar .ta-utility-brand {
    display:flex;
    align-items:center;
    gap:12px;
    min-width:0;
    max-width:100%;
    overflow:hidden;
    height:46px;
    margin-right:auto !important;
    margin-left:0 !important;
    color:#F4F7FB;
}
.st-key-utility_bar .ta-logo-svg {
    width:42px;
    height:42px;
    flex:0 0 42px;
    display:block;
    overflow:visible;
    filter:drop-shadow(0 5px 12px rgba(37,99,235,.22));
}
.st-key-utility_bar .ta-utility-wordmark {
    display:flex;
    flex-direction:column;
    justify-content:center;
    line-height:1;
}
.st-key-utility_bar .ta-utility-name {
    color:#F4F7FB;
    font-size:1rem;
    font-weight:900;
    letter-spacing:.025em;
}
.st-key-utility_bar .ta-utility-name span {
    color:#20D9A0;
}
.st-key-utility_bar .ta-utility-tag {
    margin-top:4px;
    color:#7F8DA0;
    font-size:.5rem;
    font-weight:800;
    letter-spacing:.22em;
}
.st-key-utility_bar .st-key-utility_actions {
    margin-left:auto;
    flex:0 0 auto;
}
[data-testid="stSidebar"] {
    background: #121923;
    border-right: 1px solid #1F2A37;
    box-shadow: 10px 0 34px rgba(0,0,0,.12);
}
[data-testid="stSidebar"] > div:first-child {
    height: 100vh;
    overflow-y: auto;
    overflow-x: hidden;
    scrollbar-width: thin;
    scrollbar-color: #344255 transparent;
}
[data-testid="stSidebar"] > div:first-child::-webkit-scrollbar { width: 5px; }
[data-testid="stSidebar"] > div:first-child::-webkit-scrollbar-track { background: transparent; }
[data-testid="stSidebar"] > div:first-child::-webkit-scrollbar-thumb { background: #344255; border-radius: 999px; }
[data-testid="stSidebarNav"] { display:none; }
.ab-menu-head {
    position: sticky;
    top: 0;
    z-index: 50;
    padding: 10px 8px 10px;
    margin: 0 2px 6px;
    border-bottom: 1px solid #263242;
    background: linear-gradient(180deg,#121923 88%,rgba(18,25,35,.92) 100%);
    backdrop-filter: blur(10px);
}
.ab-menu-brand {
    display:flex;
    align-items:center;
    gap:6px;
    font-weight:900;
    letter-spacing:.08em;
    font-size:1.08rem;
    color:#F4F7FB;
}
.ab-menu-brand::before {
    content:"";
    width:9px;
    height:9px;
    border-radius:50%;
    background:#16C784;
    box-shadow:0 0 0 4px rgba(22,199,132,.10), 0 0 14px rgba(22,199,132,.28);
}
.ab-menu-brand span { color:#16C784; }
.ab-menu-status {
    margin-top:7px;
    padding-left:15px;
    color:#7F8DA0;
    font-size:.68rem;
    font-weight:600;
    letter-spacing:.05em;
}
.ab-menu-section {
    display:flex;
    align-items:center;
    gap:8px;
    color:#9fb0c3;
    font-size:.75rem;
    font-weight:800;
    letter-spacing:.14em;
    text-transform:uppercase;
    margin:12px 8px 4px;
}
.ab-menu-section::after {
    content:"";
    height:1px;
    flex:1;
    background:#202B39;
}

/* Desktop sidebar — keep the reference layout in landscape and make the menu visible. */
@media (min-width:769px) {
    [data-testid="stSidebar"][aria-expanded="true"] {
        width:250px !important;
        min-width:250px !important;
        max-width:250px !important;
    }
    [data-testid="stSidebar"][aria-expanded="true"] > div:first-child {
        width:250px !important;
    }
}
.ta-sidebar-brand{
    display:flex;
    align-items:center;
    gap:9px;
    color:#F4F7FB;
    font-size:1.28rem;
    font-weight:900;
    letter-spacing:-.035em;
}
.ta-sidebar-mark{
    display:grid;
    place-items:center;
    width:31px;
    height:31px;
    color:#20D9A0;
    font-size:1.55rem;
    font-weight:900;
    line-height:1;
}
.ta-sidebar-word span{color:#2F7DF6}
.ta-sidebar-tag{
    margin:4px 0 0 40px;
    color:#9fb0c3;
    font-size:.65rem;
    font-weight:800;
    letter-spacing:.16em;
}
/* Premium sidebar navigation */
[data-testid="stSidebar"] [data-testid="stPageLink"] {
    margin:2px 0;
}
[data-testid="stSidebar"] [data-testid="stPageLink"] a {
    position:relative;
    display:flex;
    align-items:center;
    min-height:36px;
    padding:6px 10px !important;
    border:1px solid transparent;
    border-radius:10px;
    background:transparent;
    color:#AAB6C5 !important;
    font-size:.88rem;
    font-weight:600;
    letter-spacing:0;
    transition:background .16s ease, color .16s ease, border-color .16s ease, transform .16s ease;
}
[data-testid="stSidebar"] [data-testid="stPageLink"] a:hover {
    background:rgba(255,255,255,.045);
    border-color:#273444;
    color:#F4F7FB !important;
    transform:translateX(2px);
}
[data-testid="stSidebar"] [data-testid="stPageLink"] a[aria-current="page"] {
    background:linear-gradient(90deg,rgba(59,130,246,.14),rgba(59,130,246,.045));
    border-color:rgba(59,130,246,.20);
    color:#F4F7FB !important;
    box-shadow:inset 3px 0 0 #3B82F6;
}
[data-testid="stSidebar"] [data-testid="stPageLink"] a[aria-current="page"]::after {
    content:"";
    width:5px;
    height:5px;
    margin-left:auto;
    border-radius:50%;
    background:#3B82F6;
    box-shadow:0 0 9px rgba(59,130,246,.65);
}
[data-testid="stSidebar"] [data-testid="stPageLink"] a p {
    margin:0 !important;
    color:inherit !important;
    font-size:.88rem;
    font-weight:600;
}
[data-testid="stSidebar"] [data-testid="stPageLink"] a span {
    width:auto;
    min-width:0;
    margin-right:0;
    font-size:.88rem;
    text-align:left;
    opacity:.9;
    overflow:visible;
}
[data-testid="stSidebar"] [data-testid="stPageLink"] a span:first-child {
    width:24px;
    min-width:24px;
    flex:0 0 24px;
    margin-right:7px;
    font-size:1rem;
    text-align:center;
    line-height:1;
}
[data-testid="stSidebar"] [data-testid="stPageLink"] a[aria-current="page"] span {
    opacity:1;
}
[data-testid="stSidebar"] [data-testid="stPageLink"] a p {
    flex:1 1 auto;
    min-width:0;
    overflow:visible;
    white-space:nowrap;
}

/* Sidebar footer/status */
[data-testid="stSidebar"] .stCaption {
    margin:10px 4px 4px;
    padding:11px 12px;
    border:1px solid #202B39;
    border-radius:10px;
    background:rgba(255,255,255,.025);
    color:#9fb0c3 !important;
    font-size:.75rem;
    line-height:1.45;
}

/* Professional docked desktop sidebar */
@media (min-width:769px) {
    [data-testid="stSidebar"][aria-expanded="true"] {
        width: 250px !important;
        min-width: 250px !important;
        max-width: 250px !important;
        background: #090e15 !important;
        border-right: 1px solid #16202c !important;
        box-shadow: 2px 0 16px rgba(0, 0, 0, 0.25) !important;
    }

    [data-testid="stSidebar"][aria-expanded="true"] > div:first-child {
        width: 250px !important;
        background: #090e15 !important;
    }

    /* Keep sidebar labels readable without clipping */
    [data-testid="stSidebar"] [data-testid="stPageLink"] a span:not(:first-child) {
        width: auto !important;
        min-width: 0 !important;
        white-space: nowrap !important;
        opacity: 1 !important;
    }

    /* Style the sidebar toggle button cleanly */
    [data-testid="collapsedControl"] {
        display: flex !important;
        visibility: visible !important;
        position: fixed !important;
        top: 12px !important;
        left: 12px !important;
        z-index: 99999 !important;
        background: rgba(12, 20, 31, 0.85) !important;
        border: 1px solid #1e2c3d !important;
        border-radius: 8px !important;
        backdrop-filter: blur(8px) !important;
        box-shadow: 0 4px 12px rgba(0,0,0,0.3) !important;
    }
}

/* Mobile menu */
@media (max-width:768px) {
    [data-testid="stSidebar"] [data-testid="stPageLink"] a {
        min-height:46px;
        border-radius:11px;
    }
}


/* mobile-first trading UX */
@media (max-width: 768px) {
    .block-container {
        padding: .65rem .75rem 3rem;
        max-width: 100%;
    }
    .ab-top {
        align-items: flex-start;
        gap: 7px;
        padding: 3px 0 8px;
        margin-bottom: 6px;
    }
    .ab-brand {
        font-size: .82rem;
        letter-spacing: .12em;
    }
    .ab-pills {
        width: 100%;
        gap: 5px;
        overflow-x: auto;
        flex-wrap: nowrap;
        padding-bottom: 2px;
        -webkit-overflow-scrolling: touch;
        scrollbar-width: none;
    }
    .ab-pills::-webkit-scrollbar { display:none; }
    .ab-pill {
        flex: 0 0 auto;
        padding: 4px 9px;
        font-size: 10px;
    }
    h1 { font-size: 1.65rem !important; }
    h2 { font-size: 1.35rem !important; }
    h3 { font-size: 1.05rem !important; }
    .ab-hero {
        padding: 18px 16px;
        border-radius: 16px;
        margin-bottom: 12px;
    }
    .ab-hero h2 { font-size: 1.45rem; }
    .ab-card {
        min-height: auto;
        padding: 14px;
        border-radius: 12px;
    }
    .ab-nav-card {
        min-height: auto;
        padding: 14px;
    }
    .ab-strip {
        gap: 0;
        padding: 9px 10px;
        border-radius: 11px;
        overflow-x: auto;
        flex-wrap: nowrap;
        -webkit-overflow-scrolling: touch;
        scrollbar-width: none;
    }
    .ab-strip::-webkit-scrollbar { display:none; }
    .ab-strip > div {
        flex: 0 0 auto;
        min-width: 125px;
        padding-right: 16px;
    }
    .ab-strip .val { font-size: .96rem; }
    .stButton > button,
    .stDownloadButton > button,
    [data-testid="stFormSubmitButton"] > button {
        width: 100%;
        min-height: 46px;
        border-radius: 11px;
    }
    .stTextInput input,
    .stNumberInput input,
    .stTextArea textarea,
    .stDateInput input,
    .stTimeInput input {
        font-size: 16px !important;
        min-height: 44px;
    }
    .stSelectbox [data-baseweb="select"],
    .stMultiSelect [data-baseweb="select"] {
        min-height: 44px;
    }
    .stTabs [data-baseweb="tab-list"] {
        gap: 4px;
        overflow-x: auto;
        flex-wrap: nowrap;
        scrollbar-width: none;
    }
    .stTabs [data-baseweb="tab-list"]::-webkit-scrollbar { display:none; }
    .stTabs [data-baseweb="tab"] {
        flex: 0 0 auto;
        padding: 9px 12px;
        font-size: .84rem;
    }
    [data-testid="stDataFrame"] {
        max-width: 100%;
        overflow-x: auto;
    }
    [data-testid="stSidebar"] {
        min-width: min(88vw, 340px);
        max-width: min(88vw, 340px);
    }
    [data-testid="stSidebar"] > div:first-child {
        padding-top: .65rem;
    }
    [data-testid="stSidebar"] [data-testid="stPageLink"] {
        margin: 5px 0;
    }
    [data-testid="stSidebar"] [data-testid="stPageLink"] a {
        min-height: 48px;
        padding: 10px 12px !important;
        border-radius: 12px;
        font-size: .92rem;
    }
    .ab-menu-section {
        margin: 12px 6px 4px;
    }
    .stCaption {
        line-height: 1.4;
    }
    /* Streamlit columns become easier to scan when their contents are separated. */
    [data-testid="stHorizontalBlock"] {
        gap: .65rem !important;
    }
}
@media (max-width: 430px) {
    .block-container {
        padding-left: .6rem;
        padding-right: .6rem;
    }
    .ab-brand {
        font-size: .76rem;
    }
    .ab-menu-brand {
        font-size: .92rem;
    }
    .ab-menu-status {
        font-size: .66rem;
    }
    .ab-check {
        gap: 8px;
        padding: 9px 10px;
    }
    .ab-check .txt span {
        font-size: .82rem;
    }
    [data-testid="stMetric"] {
        padding: 10px 12px;
    }
}

/* ---------- Market ticker / quote strip ---------- */
.ab-strip {
    display:flex !important;
    align-items:stretch !important;
    gap:0 !important;
    width:100% !important;
    margin:14px 0 18px !important;
    padding:0 !important;
    overflow:hidden !important;
    border:1px solid #1F2A37 !important;
    border-radius:14px !important;
    background:linear-gradient(180deg,#121923 0%,#0F151D 100%) !important;
    box-shadow:0 10px 28px rgba(0,0,0,.16) !important;
}
.ab-strip > div {
    flex:1 1 0 !important;
    min-width:0 !important;
    padding:15px 18px !important;
    border-right:1px solid #1F2A37 !important;
}
.ab-strip > div:last-child { border-right:0 !important; }
.ab-strip .lab {
    margin-bottom:6px !important;
    color:#7F8DA0 !important;
    font-size:.68rem !important;
    font-weight:700 !important;
    line-height:1.2 !important;
    letter-spacing:.08em !important;
    text-transform:uppercase !important;
}
.ab-strip .val {
    color:#F4F7FB !important;
    font-size:1rem !important;
    font-weight:750 !important;
    line-height:1.25 !important;
    white-space:nowrap !important;
    overflow:hidden !important;
    text-overflow:ellipsis !important;
    font-variant-numeric:tabular-nums !important;
}
.ab-strip .val.up { color:#20D9A0 !important; }
.ab-strip .val.down { color:#FF5C70 !important; }
.ab-strip .val.warn { color:#F5B942 !important; }

@media (max-width:900px) {
    .ab-strip {
        overflow-x:auto !important;
        scrollbar-width:none !important;
    }
    .ab-strip::-webkit-scrollbar { display:none !important; }
    .ab-strip > div {
        flex:0 0 150px !important;
    }
}
@media (max-width:600px) {
    .ab-strip {
        border-radius:12px !important;
    }
    .ab-strip > div {
        flex-basis:138px !important;
        padding:13px 14px !important;
    }
    .ab-strip .val {
        font-size:.92rem !important;
    }
}

/* metric cards */
[data-testid="stMetric"] { background: #121923; border: 1px solid #1F2A37; border-radius: 12px; padding: 12px 16px; }
[data-testid="stMetricLabel"] { color: #8B98A9; text-transform: uppercase; font-size: 0.72rem; letter-spacing: .06em; }
[data-testid="stMetricValue"] { font-family: ui-monospace, "SF Mono", Menlo, Consolas, monospace;
    font-variant-numeric: tabular-nums; font-weight: 600; }

/* buttons */
.stButton > button, .stDownloadButton > button, [data-testid="stFormSubmitButton"] > button {
    border-radius: 9px; font-weight: 600; border: 1px solid #1F2A37; }
.st-key-pr_buy button { background: #16C784; color: #03130C; border: 0; }
.st-key-pr_close button { background: #EA3943; color: #fff; border: 0; }
.st-key-pr_buy button:hover { filter: brightness(1.1); }
.st-key-pr_close button:hover { filter: brightness(1.1); }

/* square graphic workflow cards + shadcn-inspired hover previews */
[class*="st-key-workflow_step_"] > button {
    position: relative !important;
    width: 148px !important;
    min-width: 148px !important;
    max-width: 148px !important;
    height: 148px !important;
    min-height: 148px !important;
    padding: 12px 8px !important;
    border-radius: 18px !important;
    line-height: 1.15 !important;
    white-space: pre-line !important;
    text-align: center !important;
    font-size: .86rem !important;
    overflow: hidden !important;
    transition: transform .16s ease, border-color .16s ease, box-shadow .16s ease !important;
}
[class*="st-key-workflow_step_"] > button:hover {
    transform: translateY(-3px) !important;
    border-color: #3B82F6 !important;
    box-shadow: 0 8px 22px rgba(0,0,0,.24), inset 0 0 0 1px rgba(59,130,246,.18) !important;
    z-index: 20 !important;
}
[class*="st-key-workflow_step_"] > button p {
    white-space: pre-line !important;
    line-height: 1.2 !important;
    margin: 0 !important;
}

/* HoverCard behavior: preview the step description on hover/focus.
   This mirrors shadcn HoverCard's trigger -> content pattern while keeping
   navigation native to Streamlit. */
[class*="st-key-workflow_step_"] > button::after {
    position: absolute !important;
    left: 8px !important;
    right: 8px !important;
    bottom: 8px !important;
    min-height: 52px !important;
    box-sizing: border-box !important;
    display: flex !important;
    align-items: center !important;
    justify-content: center !important;
    padding: 8px 9px !important;
    border: 1px solid rgba(59,130,246,.35) !important;
    border-radius: 11px !important;
    background: linear-gradient(180deg, rgba(17,25,35,.97), rgba(10,15,22,.98)) !important;
    color: #AAB7C7 !important;
    font-size: .70rem !important;
    font-weight: 600 !important;
    line-height: 1.25 !important;
    text-align: center !important;
    white-space: normal !important;
    opacity: 0 !important;
    transform: translateY(7px) !important;
    pointer-events: none !important;
    transition: opacity .14s ease, transform .14s ease !important;
    z-index: 30 !important;
    box-shadow: 0 10px 26px rgba(0,0,0,.38) !important;
}
[class*="st-key-workflow_step_"] > button:hover::after,
[class*="st-key-workflow_step_"] > button:focus-visible::after {
    opacity: 1 !important;
    transform: translateY(0) !important;
}
.st-key-workflow_step_0 > button::after { content: "Start with the trading idea and define what you want to test."; }
.st-key-workflow_step_1 > button::after { content: "Turn the idea into clear, measurable entry and exit rules."; }
.st-key-workflow_step_2 > button::after { content: "Use AI to research, refine, and challenge the strategy."; }
.st-key-workflow_step_3 > button::after { content: "Run the strategy on historical market data and inspect results."; }
.st-key-workflow_step_4 > button::after { content: "Test controlled variations to see how robust the strategy is."; }
.st-key-workflow_step_5 > button::after { content: "Challenge the evidence with risk and robustness checks."; }
.st-key-workflow_step_6 > button::after { content: "Rehearse trades with fake money before using a broker."; }
.st-key-workflow_step_7 > button::after { content: "Test broker integration safely in the sandbox environment."; }
.st-key-workflow_step_8 > button::after { content: "Run the full paper-to-sandbox rehearsal before execution."; }
.st-key-workflow_step_9 > button::after { content: "Controlled execution stage. Live orders remain locked by default."; }

@media (max-width:768px) {
    [class*="st-key-workflow_step_"] > button {
        width: 132px !important;
        min-width: 132px !important;
        max-width: 132px !important;
        height: 132px !important;
        min-height: 132px !important;
        font-size: .8rem !important;
    }
    [class*="st-key-workflow_step_"] > button::after {
        left: 6px !important;
        right: 6px !important;
        bottom: 6px !important;
        min-height: 48px !important;
        font-size: .66rem !important;
        padding: 7px !important;
    }
}

/* tabs, expanders, dataframes */
.stTabs [data-baseweb="tab"] { font-weight: 600; }
[data-testid="stExpander"] { border: 1px solid #1F2A37; border-radius: 12px; background: #121923; }
[data-testid="stDataFrame"] { border: 1px solid #1F2A37; border-radius: 10px; }

/* mobile menu drawer -- opened from header()'s "☰ Menu" button in the utility
   bar now (one menu entry point, not a separate floating one here too). */
@media (max-width:768px) {
    .st-key-mobile_menu_drawer {
        position: fixed !important;
        top: 60px !important;
        left: 10px !important;
        right: 10px !important;
        width: auto !important;
        max-height: calc(100vh - 74px) !important;
        overflow-y: auto !important;
        z-index: 100000 !important;
        padding: 16px !important;
        border: 1px solid #263242 !important;
        border-radius: 18px !important;
        background: linear-gradient(180deg,#111923 0%,#0d131b 100%) !important;
        box-shadow: 0 24px 70px rgba(0,0,0,.58) !important;
    }
    .st-key-mobile_menu_drawer [data-testid="stPageLink"] a {
        min-height: 46px !important;
        padding: 10px 12px !important;
        border-radius: 11px !important;
        font-size: .92rem !important;
    }
    .st-key-mobile_menu_drawer [data-testid="stPageLink"] a:hover {
        background: rgba(255,255,255,.06);
    }
}

/* Floating back-to-top control */
.ta-back-to-top {
    position: fixed !important;
    right: 24px !important;
    bottom: 24px !important;
    z-index: 99999 !important;
    display: none !important;  /* removed 19 Dec: never show, any layer */
    align-items: center !important;
    justify-content: center !important;
    width: 36px !important;
    height: 36px !important;
    border-radius: 50% !important;
    background: rgba(14, 22, 34, 0.9) !important;
    border: 1px solid #233549 !important;
    color: #94a3b8 !important;
    font-size: 15px !important;
    font-weight: 700 !important;
    text-decoration: none !important;
    backdrop-filter: blur(8px) !important;
    box-shadow: 0 4px 18px rgba(0,0,0,.35) !important;
    transition: all .2s ease !important;
}
.ta-back-to-top:hover {
    transform: translateY(-2px) !important;
    background: #162436 !important;
    border-color: #38bdf8 !important;
    color: #38bdf8 !important;
    box-shadow: 0 6px 20px rgba(56, 189, 248, 0.25) !important;
}
.ta-back-to-top span { display: none !important; }

/* ================================================================
 * TradeALGO Desk Skin — shared visual system for every page.
 * Keep page content/functionality intact; make every research/workflow
 * page visually belong to the same dark Trading Desk product.
 * ================================================================ */
html, body,
[data-testid="stApp"],
[data-testid="stAppViewContainer"],
[data-testid="stAppViewContainer"] > section,
.stApp {
    background:#05090e !important;
    color:#f4f7fb !important;
}
[data-testid="stAppViewContainer"] {
    background:
        radial-gradient(circle at 78% 0%,rgba(25,86,160,.09),transparent 25%),
        linear-gradient(180deg,#05090e 0%,#070d14 55%,#05090e 100%) !important;
}
[data-testid="stMain"],
[data-testid="stMainBlockContainer"] {
    background:transparent !important;
}
.block-container {
    max-width:1500px !important;
    padding:1rem 1.35rem 4rem !important;
    background:transparent !important;
}
h1,h2,h3,h4,h5,h6,
[data-testid="stMarkdownContainer"] p,
[data-testid="stMarkdownContainer"] li,
[data-testid="stCaptionContainer"] {
    color:#f4f7fb;
}
[data-testid="stCaptionContainer"] {
    color:#7f8d9d !important;
}
a { color:#6ea8ff; }
hr { border-color:#182532 !important; }

/* Common desk panels/cards */
.ab-card,
[data-testid="stExpander"],
[data-testid="stMetric"],
.st-key-top_menu_drawer {
    border:1px solid #213344 !important;
    border-radius:14px !important;
    background:linear-gradient(145deg,#0d1721,#0a121b) !important;
    box-shadow:0 12px 32px rgba(0,0,0,.14) !important;
}
.ab-card { color:#c7d0db; }
.ab-card h4 { color:#f4f7fb; }
.ab-card p { color:#8f9dad; }

/* Expanders */
[data-testid="stExpander"] summary,
[data-testid="stExpander"] summary p {
    color:#dfe7ef !important;
}
[data-testid="stExpander"] > details > div {
    background:#0a121b !important;
    border-top:1px solid #1b2937 !important;
}

/* Inputs/selectors */
[data-baseweb="input"] > div,
[data-baseweb="select"] > div,
[data-baseweb="textarea"] > div,
[data-testid="stNumberInput"] > div > div,
[data-testid="stTextInput"] > div > div,
[data-testid="stTextArea"] > div > div {
    background:#0b141e !important;
    border-color:#263749 !important;
    color:#e7edf5 !important;
}
input, textarea {
    color:#e7edf5 !important;
    background:#0b141e !important;
    caret-color:#2f7df6 !important;
}
[data-baseweb="select"] *,
[data-baseweb="input"] *,
[data-baseweb="textarea"] * {
    color:#dfe7ef !important;
}
[data-baseweb="popover"],
[data-baseweb="menu"] {
    background:#0b141e !important;
    border-color:#263749 !important;
}
[data-baseweb="menu"] li:hover { background:#142131 !important; }

/* Buttons */
.stButton > button,
[data-testid="stFormSubmitButton"] > button,
.stDownloadButton > button {
    border:1px solid #304357 !important;
    border-radius:10px !important;
    background:#0f1924 !important;
    color:#dfe7ef !important;
    font-weight:700 !important;
    transition:all .16s ease !important;
}
.stButton > button:hover,
[data-testid="stFormSubmitButton"] > button:hover,
.stDownloadButton > button:hover {
    border-color:#2f7df6 !important;
    background:#142235 !important;
    color:#fff !important;
    transform:translateY(-1px);
}
.stButton > button[kind="primary"],
[data-testid="stFormSubmitButton"] > button[kind="primary"] {
    background:#2378f3 !important;
    border-color:#2378f3 !important;
    color:#fff !important;
}
.stButton > button[kind="primary"]:hover,
[data-testid="stFormSubmitButton"] > button[kind="primary"]:hover {
    background:#2f87ff !important;
    border-color:#2f87ff !important;
}

/* Tabs/radios/checkboxes */
[data-baseweb="tab-list"] {
    gap:4px !important;
    background:#090f16 !important;
    border:1px solid #182532 !important;
    border-radius:10px !important;
    padding:4px !important;
}
[data-baseweb="tab"] {
    color:#8f9dad !important;
    border-radius:7px !important;
}
[data-baseweb="tab"][aria-selected="true"] {
    color:#fff !important;
    background:#142235 !important;
}
[data-testid="stRadio"] label,
[data-testid="stCheckbox"] label,
[data-testid="stToggle"] label,
[data-testid="stSelectbox"] label,
[data-testid="stNumberInput"] label,
[data-testid="stTextInput"] label,
[data-testid="stTextArea"] label,
[data-testid="stSlider"] label,
[data-testid="stMultiSelect"] label {
    color:#aeb9c7 !important;
}

/* Tables/dataframes */
[data-testid="stDataFrame"],
[data-testid="stTable"] {
    border:1px solid #213344 !important;
    border-radius:12px !important;
    overflow:hidden !important;
}
[data-testid="stDataFrame"] * { border-color:#1b2937 !important; }

/* Alerts/status blocks */
[data-testid="stAlert"] {
    border-radius:12px !important;
    background:#0b151f !important;
    border-color:#26384a !important;
}
[data-testid="stStatusWidget"] {
    background:#0b151f !important;
    border-color:#26384a !important;
}

/* Desk-style page title band */
.ta-page-head {
    border:1px solid #203143;
    border-radius:16px;
    margin:0 0 14px;
    padding:22px 24px;
    background:
        radial-gradient(circle at 85% 50%,rgba(37,99,235,.18),transparent 28%),
        linear-gradient(105deg,#0b121a 0%,#0c1724 55%,#07111d 100%);
    box-shadow:0 18px 45px rgba(0,0,0,.16);
}
.ta-page-head .kicker {
    display:inline-flex;
    padding:6px 10px;
    border:1px solid #28445b;
    border-radius:999px;
    background:#0c1a27;
    color:#b9c7d7;
    font-size:.63rem;
    font-weight:800;
    letter-spacing:.08em;
    text-transform:uppercase;
}
.ta-page-head h1 {
    margin:10px 0 5px;
    font-size:2rem;
    line-height:1.08;
    letter-spacing:-.045em;
}
.ta-page-head p {
    margin:0;
    color:#8f9dad;
    font-size:.82rem;
}

/* Sidebar appearance control */
[data-testid="stSidebar"] .stToggle {
    margin-bottom:4px !important;
}

/* ==========================================================================
   TRADEALGO PREMIUM STRATEGY SELECTION & CARDS (DARK DESK)
   ========================================================================== */
.st-key-strategy_mode {
    margin-top: 6px;
    margin-bottom: 22px;
}
.st-key-strategy_mode [data-testid="stWidgetLabel"] {
    display: none !important;
}
.st-key-strategy_mode div[role="radiogroup"] {
    display: flex !important;
    flex-direction: row !important;
    gap: 8px !important;
    background: #0D141F !important;
    padding: 6px !important;
    border-radius: 14px !important;
    border: 1px solid #1E2B3C !important;
    box-shadow: inset 0 2px 6px rgba(0, 0, 0, 0.25) !important;
    width: 100% !important;
}
.st-key-strategy_mode label[data-baseweb="radio"] {
    flex: 1 1 0 !important;
    display: flex !important;
    align-items: center !important;
    justify-content: center !important;
    padding: 11px 16px !important;
    border-radius: 10px !important;
    background: transparent !important;
    border: 1px solid transparent !important;
    box-shadow: none !important;
    cursor: pointer !important;
    transition: all 0.2s cubic-bezier(0.16, 1, 0.3, 1) !important;
    margin: 0 !important;
    text-align: center !important;
}
.st-key-strategy_mode label[data-baseweb="radio"]:hover {
    background: rgba(255, 255, 255, 0.045) !important;
    border-color: rgba(255, 255, 255, 0.08) !important;
}
.st-key-strategy_mode label[data-baseweb="radio"]:has(input:checked) {
    background: linear-gradient(135deg, rgba(32, 217, 160, 0.16) 0%, rgba(47, 125, 246, 0.16) 100%), #141E2B !important;
    border-color: #20D9A0 !important;
    box-shadow: 0 4px 16px rgba(32, 217, 160, 0.15), 0 1px 3px rgba(0, 0, 0, 0.3) !important;
}
.st-key-strategy_mode label[data-baseweb="radio"] [data-testid="stRadioItem"] {
    display: none !important;
}
.st-key-strategy_mode label[data-baseweb="radio"] div[data-testid="stMarkdownContainer"] p {
    font-size: 0.94rem !important;
    font-weight: 700 !important;
    color: #8E9EAF !important;
    margin: 0 !important;
    text-align: center !important;
    letter-spacing: -0.01em !important;
}
.st-key-strategy_mode label[data-baseweb="radio"]:has(input:checked) div[data-testid="stMarkdownContainer"] p {
    color: #FFFFFF !important;
    font-weight: 850 !important;
    text-shadow: 0 0 14px rgba(32, 217, 160, 0.4) !important;
}

/* Tick Options (Cards) */
.st-key-strategy_kind {
    margin-top: 4px;
    margin-bottom: 24px;
}
.st-key-strategy_kind [data-testid="stWidgetLabel"] {
    display: none !important;
}
.st-key-strategy_kind div[role="radiogroup"] {
    display: flex !important;
    flex-direction: column !important;
    gap: 12px !important;
    width: 100% !important;
}
.st-key-strategy_kind label[data-baseweb="radio"] {
    position: relative !important;
    display: flex !important;
    align-items: flex-start !important;
    width: 100% !important;
    padding: 16px 20px !important;
    border-radius: 14px !important;
    background: linear-gradient(180deg, #151F2C 0%, #101622 100%) !important;
    border: 1px solid #223245 !important;
    box-shadow: 0 4px 18px rgba(0, 0, 0, 0.22) !important;
    cursor: pointer !important;
    transition: all 0.22s cubic-bezier(0.16, 1, 0.3, 1) !important;
    margin: 0 !important;
}
.st-key-strategy_kind label[data-baseweb="radio"]:hover {
    background: linear-gradient(180deg, #1B2838 0%, #131A26 100%) !important;
    border-color: #388BFD !important;
    transform: translateY(-2px) !important;
    box-shadow: 0 8px 26px rgba(56, 139, 253, 0.16), 0 2px 6px rgba(0, 0, 0, 0.3) !important;
}
.st-key-strategy_kind label[data-baseweb="radio"]:has(input:checked) {
    background: linear-gradient(145deg, rgba(32, 217, 160, 0.08) 0%, rgba(47, 125, 246, 0.05) 50%, #131C28 100%) !important;
    border-color: #20D9A0 !important;
    border-width: 1.5px !important;
    box-shadow: 0 0 0 1px rgba(32, 217, 160, 0.35), 0 8px 28px rgba(32, 217, 160, 0.16), 0 2px 8px rgba(0, 0, 0, 0.4) !important;
}
.st-key-strategy_kind label[data-baseweb="radio"] div[data-testid="stRadioItem"] {
    margin-top: 3px !important;
    margin-right: 16px !important;
    flex-shrink: 0 !important;
}
.st-key-strategy_kind label[data-baseweb="radio"] div[data-testid="stRadioItem"] > div {
    border-color: #3D4F65 !important;
    transition: all 0.18s ease !important;
}
.st-key-strategy_kind label[data-baseweb="radio"]:hover div[data-testid="stRadioItem"] > div {
    border-color: #388BFD !important;
}
.st-key-strategy_kind label[data-baseweb="radio"]:has(input:checked) div[data-testid="stRadioItem"] > div {
    border-color: #20D9A0 !important;
    background-color: transparent !important;
}
.st-key-strategy_kind label[data-baseweb="radio"]:has(input:checked) div[data-testid="stRadioItem"] > div > div {
    background-color: #20D9A0 !important;
    box-shadow: 0 0 10px rgba(32, 217, 160, 0.7) !important;
}
.st-key-strategy_kind label[data-baseweb="radio"] div[data-testid="stMarkdownContainer"] p {
    font-size: 1.04rem !important;
    font-weight: 750 !important;
    color: #F1F5F9 !important;
    letter-spacing: -0.015em !important;
    line-height: 1.35 !important;
    margin-bottom: 5px !important;
}
.st-key-strategy_kind label[data-baseweb="radio"]:has(input:checked) div[data-testid="stMarkdownContainer"] p {
    color: #FFFFFF !important;
}
.st-key-strategy_kind label[data-baseweb="radio"] div[data-testid="stRadioCaption"],
.st-key-strategy_kind label[data-baseweb="radio"] div[data-testid="stRadioCaption"] p {
    font-size: 0.88rem !important;
    line-height: 1.55 !important;
    color: #8E9EAF !important;
    font-weight: 400 !important;
    margin: 0 !important;
}
.st-key-strategy_kind label[data-baseweb="radio"]:has(input:checked) div[data-testid="stRadioCaption"] p {
    color: #CBD5E1 !important;
}

/* Dedicated Layout Cards (Upload & Config) */
.ta-vision-header-card {
    padding: 22px 24px;
    background: linear-gradient(135deg, rgba(32, 217, 160, 0.05) 0%, rgba(47, 125, 246, 0.08) 100%), #131A26;
    border: 1px solid #233448;
    border-radius: 16px;
    margin-bottom: 22px;
    box-shadow: 0 6px 20px rgba(0, 0, 0, 0.22);
}
.ta-vision-badge {
    display: inline-block;
    padding: 4px 10px;
    background: rgba(32, 217, 160, 0.15);
    border: 1px solid rgba(32, 217, 160, 0.35);
    border-radius: 999px;
    color: #20D9A0;
    font-size: 0.70rem;
    font-weight: 800;
    letter-spacing: 0.08em;
    margin-bottom: 10px;
}
.ta-vision-title {
    font-size: 1.35rem;
    font-weight: 850;
    color: #F8FAFC;
    letter-spacing: -0.025em;
    margin-bottom: 6px;
}
.ta-vision-desc {
    font-size: 0.88rem;
    line-height: 1.6;
    color: #94A3B8;
}
.ta-preset-callout {
    display: flex;
    align-items: center;
    gap: 12px;
    padding: 12px 18px;
    background: rgba(32, 217, 160, 0.06);
    border: 1px solid rgba(32, 217, 160, 0.25);
    border-radius: 12px;
    margin-bottom: 14px;
}
.ta-callout-pill {
    padding: 3px 8px;
    background: #16C784;
    color: #062316;
    font-size: 0.70rem;
    font-weight: 900;
    border-radius: 6px;
    letter-spacing: 0.04em;
    white-space: nowrap;
}
.ta-callout-text {
    font-size: 0.88rem;
    color: #D1FAE5;
    font-weight: 500;
}
.ta-vision-result-card {
    padding: 16px 20px;
    background: rgba(32, 217, 160, 0.07);
    border: 1px solid rgba(32, 217, 160, 0.3);
    border-radius: 12px;
    margin-top: 14px;
    margin-bottom: 16px;
}
.ta-vision-result-badge {
    color: #20D9A0;
    font-size: 0.72rem;
    font-weight: 800;
    letter-spacing: 0.06em;
    margin-bottom: 4px;
}
.ta-vision-result-text {
    font-size: 0.92rem;
    color: #F1F5F9;
    line-height: 1.5;
}

/* ---------- Clean-site pass (phase 2): readable text, one nav, mobile ---------- */
[data-testid="stCaptionContainer"], .ab-card p, .ta-page-head p,
.ab-strip .lab, [data-testid="stMetricLabel"], .ab-menu-status,
.ta-sidebar-tag, .st-key-utility_bar .ta-utility-tag, [data-baseweb="tab"] {
    color:#9fb0c3 !important;
}
.ab-strip .lab, [data-testid="stMetricLabel"], .ab-menu-status,
.ta-sidebar-tag, .st-key-utility_bar .ta-utility-tag, .ta-page-head .kicker,
.ab-pill { font-size:.75rem !important; }
.ta-guest-label {
    display:inline-flex; align-items:center; gap:6px;
    margin:8px 0 2px 40px; padding:4px 10px;
    border:1px solid #26384a; border-radius:999px;
    background:rgba(37,99,235,.10); color:#c7d6e8;
    font-size:.78rem; font-weight:700; white-space:nowrap;
}
.st-key-top_menu_drawer .ta-guest-label { margin:6px 0 10px; }
[data-testid="stSidebar"] [data-testid="stExpander"] summary {
    min-height:44px; align-items:center; font-weight:800;
}
@media (max-width:768px) {
    html, body { overflow-x:hidden !important; }
    [data-testid="stSidebar"] {
        width:min(86vw,320px) !important;
        min-width:min(86vw,320px) !important;
        max-width:min(86vw,320px) !important;
        z-index:100001 !important;
    }
    [data-testid="stSidebar"] > div:first-child {
        width:min(86vw,320px) !important;
        min-width:min(86vw,320px) !important;
        max-width:min(86vw,320px) !important;
    }
    [data-testid="stMainBlockContainer"] { max-width:100vw !important; }
    [data-testid="stSidebar"] [data-testid="stPageLink"] a,
    .st-key-top_menu_drawer [data-testid="stPageLink"] a { min-height:48px !important; }
    .stButton > button, .stDownloadButton > button,
    [data-testid="stFormSubmitButton"] > button,
    .stTabs [data-baseweb="tab"],
    [data-testid="stExpander"] summary { min-height:44px !important; }
    .ta-back-to-top { width:44px !important; height:44px !important; }
    /* KPI / metric rows: two columns on phones instead of one long stack */
    [data-testid="stHorizontalBlock"]:has([data-testid="stMetric"]) {
        flex-wrap:wrap !important;
    }
    [data-testid="stHorizontalBlock"]:has([data-testid="stMetric"]) > div {
        flex:1 1 44% !important; min-width:44% !important;
    }
    .ab-pills { flex-wrap:wrap !important; overflow-x:visible !important; }
    .st-key-utility_bar [data-testid="stHorizontalBlock"] { flex-wrap:wrap !important; }
}

/* ================================================================
 * Formatting pass: one spacing/type scale for every page.
 * Fixes left-edge clipping, header overlap, tiny dim labels,
 * tab/button truncation and badge overlap on 360px + desktop.
 * ================================================================ */
*, *::before, *::after { box-sizing:border-box; }
html, body { overflow-x:clip !important; }
[data-testid="stAppViewContainer"], [data-testid="stMain"] { min-width:0 !important; }
.block-container, [data-testid="stMainBlockContainer"], .stMainBlockContainer {
    max-width:1440px !important;
    padding:1rem clamp(.85rem,2.5vw,1.75rem) 4.5rem !important;
    margin-left:auto !important; margin-right:auto !important;
}
[data-testid="stHorizontalBlock"] { min-width:0 !important; }
[data-testid="stColumn"], [data-testid="stVerticalBlock"] { min-width:0 !important; }
[data-testid="stMarkdownContainer"] p, [data-testid="stMarkdownContainer"] li {
    font-size:.95rem; line-height:1.55; overflow-wrap:break-word;
}
h1 { font-size:clamp(1.55rem,3.2vw,2.15rem) !important; line-height:1.15 !important; overflow-wrap:break-word; }
h2 { font-size:clamp(1.25rem,2.4vw,1.6rem) !important; line-height:1.2 !important; overflow-wrap:break-word; }
h3 { font-size:1.08rem !important; line-height:1.3 !important; }
[data-testid="stCaptionContainer"], .stCaption {
    color:#a7b6c8 !important; font-size:.85rem !important; line-height:1.5 !important;
}
label, [data-testid="stWidgetLabel"] p {
    color:#c3cfdd !important; font-size:.88rem !important; line-height:1.4 !important;
}
/* Header / utility bar: brand and actions wrap, never overlap */
.st-key-utility_bar { padding:.55rem .8rem !important; border-radius:14px !important; }
.st-key-utility_bar [data-testid="stHorizontalBlock"] {
    flex-wrap:wrap !important; row-gap:.45rem !important; align-items:center !important;
}
.st-key-utility_bar .ta-utility-brand {
    flex:1 1 190px !important; min-width:0 !important; height:auto !important; overflow:visible !important;
}
.st-key-utility_bar .ta-utility-tag { font-size:.75rem !important; letter-spacing:.14em !important; color:#9fb0c3 !important; }
.st-key-utility_bar .st-key-utility_actions {
    flex:0 1 auto !important; margin-left:auto !important;
}
.st-key-utility_bar .st-key-utility_actions [data-testid="stHorizontalBlock"] {
    flex-wrap:wrap !important; justify-content:flex-end !important; row-gap:.35rem !important;
}
.st-key-utility_bar [data-testid="stPageLink"] a {
    min-height:44px !important; padding:.5rem .7rem !important; border-radius:10px !important;
    white-space:nowrap !important; font-size:.9rem !important;
}
.st-key-desk_header { padding:.35rem 0 0 !important; }
.ab-pills { display:flex !important; flex-wrap:wrap !important; gap:.45rem !important; overflow:visible !important; }
.ab-pill { font-size:.78rem !important; padding:.32rem .65rem !important; white-space:nowrap !important; }
/* Sidebar: native collapse behaviour, readable links, no strip over content */
[data-testid="stSidebar"] > div:first-child { padding:.85rem .65rem 1.25rem !important; }
[data-testid="stSidebar"] [data-testid="stPageLink"] a {
    min-height:42px !important; font-size:.92rem !important; line-height:1.35 !important;
}
[data-testid="stSidebar"] [data-testid="stPageLink"] a p {
    white-space:normal !important; overflow-wrap:break-word !important; font-size:.92rem !important;
}
.ab-menu-status, .ta-sidebar-tag { font-size:.78rem !important; color:#9fb0c3 !important; }
/* Streamlit chrome/badges must not sit on content */
[data-testid="stDecoration"], [data-testid="stAppDeployButton"],
[class*="viewerBadge"], [class*="ViewerBadge"] { display:none !important; }
.ta-back-to-top { right:16px !important; bottom:76px !important; width:44px !important; height:44px !important; }
/* Buttons/tabs: full text, no ellipsis truncation */
.stButton > button, .stDownloadButton > button,
[data-testid="stFormSubmitButton"] > button {
    min-height:44px !important; height:auto !important; padding:.55rem 1rem !important;
    white-space:normal !important; overflow:visible !important; text-overflow:clip !important;
    font-size:.92rem !important; line-height:1.35 !important; border-radius:10px !important;
}
.stButton > button p, .stDownloadButton > button p {
    white-space:normal !important; overflow:visible !important; text-overflow:clip !important; margin:0 !important;
}
.stTabs [data-baseweb="tab-list"] {
    overflow-x:auto !important; flex-wrap:nowrap !important; scrollbar-width:thin;
}
.stTabs [data-baseweb="tab"] {
    flex:0 0 auto !important; min-height:44px !important; padding:.55rem .9rem !important;
    font-size:.9rem !important; white-space:nowrap !important; color:#a7b6c8 !important;
}
.stTabs [data-baseweb="tab"][aria-selected="true"] { color:#fff !important; }
/* Inputs: values never clipped on the left */
.stTextInput input, .stNumberInput input, .stTextArea textarea,
.stDateInput input, .stTimeInput input {
    min-height:44px !important; padding:.55rem .8rem !important; font-size:.95rem !important;
}
[data-baseweb="select"] > div { min-height:44px !important; font-size:.95rem !important; }
/* Metrics, cards, tables */
[data-testid="stMetric"] { padding:14px 16px !important; border-radius:14px !important; min-width:0 !important; }
[data-testid="stMetricLabel"] { font-size:.78rem !important; color:#9fb0c3 !important; }
[data-testid="stMetricValue"] { font-size:clamp(1.25rem,2.6vw,1.7rem) !important; overflow-wrap:break-word; }
.ab-card, [data-testid="stExpander"] { border-radius:14px !important; }
.ab-card { padding:16px 18px !important; }
.ab-card p { font-size:.92rem !important; line-height:1.55 !important; color:#a7b6c8 !important; }
[data-testid="stDataFrame"], [data-testid="stTable"] {
    max-width:100% !important; overflow-x:auto !important; font-size:.9rem !important;
}
[data-testid="stTable"] table { font-size:.9rem !important; }
[data-testid="stTable"] th, [data-testid="stTable"] td { padding:.55rem .7rem !important; line-height:1.4 !important; }
.ta-page-head { padding:20px 22px !important; border-radius:16px !important; overflow:hidden; }
.ta-page-head .kicker { font-size:.75rem !important; }
.ta-page-head p { font-size:.92rem !important; line-height:1.55 !important; color:#a7b6c8 !important; }
[class*="st-key-workflow_step_"] > button {
    width:min(148px,42vw) !important; min-width:min(148px,42vw) !important; max-width:min(148px,42vw) !important;
}
@media (max-width:768px) {
    .block-container, [data-testid="stMainBlockContainer"] {
        padding:.75rem .8rem 4.5rem !important; max-width:100vw !important;
    }
    .st-key-utility_bar .ta-utility-brand { flex-basis:150px !important; }
    .st-key-utility_bar [data-testid="stPageLink"] a { padding:.5rem .55rem !important; font-size:.88rem !important; }
    .stTextInput input, .stNumberInput input, .stTextArea textarea { font-size:16px !important; }
    [data-testid="collapsedControl"], [data-testid="stSidebarCollapsedControl"] {
        top:.55rem !important; left:.55rem !important; z-index:100002 !important;
        background:rgba(12,20,31,.92) !important; border:1px solid #26384a !important; border-radius:10px !important;
    }
}
@media (max-width:430px) {
    .st-key-utility_bar .ta-utility-name { font-size:.98rem !important; }
}

/* Sidebar toggle + landscape phones (fix/sidebar-landscape).
   Streamlit renders the collapsed-sidebar control inside stHeader, so the
   header must never be display:none/height-clipped or the sidebar can
   never be reopened on a phone. Keep the bar invisible but the toggle
   visible, tappable and above the utility bar at every width. */
header[data-testid="stHeader"] {
    display:block !important; height:2.75rem !important; min-height:2.75rem !important;
    background:transparent !important; pointer-events:none !important;
    overflow:visible !important; z-index:100003 !important;
}
[data-testid="collapsedControl"], [data-testid="stSidebarCollapsedControl"] {
    display:flex !important; visibility:visible !important; opacity:1 !important;
    position:fixed !important; top:.55rem !important; left:.55rem !important;
    width:44px !important; height:44px !important; min-width:44px !important;
    align-items:center !important; justify-content:center !important;
    z-index:100004 !important; pointer-events:auto !important; cursor:pointer !important;
    background:rgba(12,20,31,.94) !important; border:1px solid #26384a !important;
    border-radius:10px !important; color:#f4f7fb !important;
}
[data-testid="collapsedControl"] button, [data-testid="stSidebarCollapsedControl"] button,
[data-testid="stSidebarCollapseButton"] button {
    width:44px !important; height:44px !important; min-height:44px !important;
    pointer-events:auto !important; cursor:pointer !important; color:#f4f7fb !important;
}
/* Room for the floating toggle so it never covers the brand */
.st-key-utility_bar { margin-left:52px !important; }
@media (min-width:769px) { .st-key-utility_bar { margin-left:0 !important; } }
/* Landscape phones: use the full width, compact chrome, big chart.
   No orientation lock exists in CSS; this makes the rotated layout
   actually use landscape instead of a squeezed portrait column. */
@media (orientation:landscape) and (max-height:540px) {
    .block-container, [data-testid="stMainBlockContainer"] {
        max-width:100vw !important; width:100% !important;
        padding:.5rem .8rem 2.5rem !important;
    }
    [data-testid="stSidebar"] {
        width:min(62vw,300px) !important; min-width:min(62vw,300px) !important;
        max-width:min(62vw,300px) !important; z-index:100001 !important;
    }
    [data-testid="stSidebar"] > div:first-child {
        width:min(62vw,300px) !important; height:100dvh !important;
    }
    .st-key-utility_bar { padding:.3rem .6rem !important; margin-left:52px !important; }
    .st-key-top_menu_drawer { max-height:calc(100dvh - 70px) !important; overflow-y:auto !important; }
    [data-testid="stVegaLiteChart"], [data-testid="stArrowVegaLiteChart"],
    .vega-embed, .vega-embed canvas, .vega-embed svg {
        width:100% !important; max-width:100% !important;
    }
    .vega-embed canvas, .vega-embed svg { height:auto !important; max-height:80dvh !important; }
    h1 { font-size:1.35rem !important; } h2 { font-size:1.15rem !important; }
    /* Controls must spread, not squeeze 3-across over the slider */
    [data-testid="stHorizontalBlock"] { flex-wrap:wrap !important; row-gap:.6rem !important; }
    [data-testid="stColumn"] { flex:1 1 220px !important; min-width:min(220px,100%) !important; }
    [data-testid="stSlider"] { min-width:min(260px,100%) !important; padding-bottom:.4rem !important; }
    .ta-back-to-top { bottom:16px !important; }
}
</style>
"""



LIGHT_CSS = """
<style>
:root {
    color-scheme: light;
}

/* ---------- App surfaces ---------- */
html, body, [data-testid="stAppViewContainer"], [data-testid="stApp"] {
    background: #f6f8fb !important;
    color: #172033 !important;
}
[data-testid="stHeader"] {
    background: rgba(246,248,251,.94) !important;
    border-bottom: 1px solid #e2e8f0 !important;
}
[data-testid="stToolbar"] {
    background: transparent !important;
}
.block-container {
    color: #172033 !important;
}

/* ---------- Typography ---------- */
h1, h2, h3, h4, h5, h6,
p, label, [data-testid="stMarkdownContainer"],
[data-testid="stText"], [data-testid="stCaptionContainer"] {
    color: #172033;
}
.stCaption, [data-testid="stCaptionContainer"] {
    color: #64748b !important;
}
a {
    color: #2563eb !important;
}

/* ---------- Sidebar / navigation ---------- */
[data-testid="stSidebar"] {
    background: #ffffff !important;
    border-right: 1px solid #dbe3ee !important;
}
[data-testid="stSidebar"] > div:first-child {
    background: #ffffff !important;
}
[data-testid="stSidebar"] > div:first-child::-webkit-scrollbar-thumb { background:#cbd5e1; }
.ab-menu-head {
    background:linear-gradient(180deg,#ffffff 88%,rgba(255,255,255,.94) 100%) !important;
    backdrop-filter:blur(10px);
}
.ab-menu-head {
    border-bottom-color: #e2e8f0 !important;
}
.ab-menu-brand {
    color: #172033 !important;
}
.ab-menu-brand span {
    color: #059669 !important;
}
.ab-menu-status, .ab-menu-section {
    color: #64748b !important;
}
[data-testid="stSidebar"] [data-testid="stPageLink"] a {
    color: #334155 !important;
}
[data-testid="stSidebar"] [data-testid="stPageLink"] a:hover {
    background: #eef4ff !important;
    color: #1d4ed8 !important;
}
[data-testid="stSidebar"] [data-testid="stPageLink"] a[aria-current="page"] {
    background: #e8f0ff !important;
    border-left-color: #2563eb !important;
    color: #1d4ed8 !important;
}
[data-testid="stSidebar"] [data-testid="stPageLink"] a p {
    color: inherit !important;
}

/* ---------- Utility / header ---------- */
[data-testid="stHorizontalBlock"] {
    color: #172033;
}
.st-key-utility_bar {
    background: #ffffff !important;
    border-color: #dbe3ee !important;
}
.st-key-utility_bar [data-testid="stCaptionContainer"] {
    color: #475569 !important;
}
.st-key-desk_header {
    color: #172033 !important;
}
.ab-brand {
    color: #172033 !important;
}
.ab-brand span {
    color: #059669 !important;
}
.ab-pill {
    border-color: #cbd5e1 !important;
}

/* ---------- Cards / panels ---------- */
.ab-card, .ab-hero, .ab-check, .ab-strip,
[data-testid="stMetric"],
[data-testid="stExpander"],
[data-testid="stVerticalBlockBorderWrapper"],
[data-testid="stForm"] {
    background: #ffffff !important;
    border-color: #dbe3ee !important;
    color: #172033 !important;
}
.ab-card h4, .ab-card p,
.ab-check b, .ab-check .txt,
.ab-strip .lab {
    color: #172033 !important;
}
.ab-check .txt span {
    color: #64748b !important;
}
.ab-strip .val {
    color: #172033 !important;
}
[data-testid="stMetricLabel"] {
    color: #64748b !important;
}
[data-testid="stMetricValue"] {
    color: #172033 !important;
}
[data-testid="stMetricDelta"] {
    color: #475569 !important;
}

/* ---------- Buttons ---------- */
.stButton > button,
.stDownloadButton > button,
[data-testid="stFormSubmitButton"] > button {
    background: #ffffff !important;
    color: #172033 !important;
    border: 1px solid #cbd5e1 !important;
    box-shadow: 0 1px 2px rgba(15,23,42,.04) !important;
}
.stButton > button:hover,
.stDownloadButton > button:hover,
[data-testid="stFormSubmitButton"] > button:hover {
    background: #f1f5f9 !important;
    border-color: #94a3b8 !important;
    color: #0f172a !important;
}
.stButton > button:focus-visible,
.stDownloadButton > button:focus-visible {
    outline: 2px solid rgba(37,99,235,.28) !important;
    outline-offset: 2px !important;
}
/* Preserve semantic trading buttons. */
.st-key-pr_buy button {
    background: #16a34a !important;
    color: #ffffff !important;
    border-color: #16a34a !important;
}
.st-key-pr_close button {
    background: #dc2626 !important;
    color: #ffffff !important;
    border-color: #dc2626 !important;
}

/* ---------- Inputs ---------- */
.stTextInput input,
.stNumberInput input,
.stTextArea textarea,
.stDateInput input,
.stTimeInput input {
    background: #ffffff !important;
    color: #172033 !important;
    border-color: #cbd5e1 !important;
    caret-color: #2563eb !important;
}
.stTextInput input::placeholder,
.stNumberInput input::placeholder,
.stTextArea textarea::placeholder {
    color: #94a3b8 !important;
}
[data-baseweb="select"] > div {
    background: #ffffff !important;
    color: #172033 !important;
    border-color: #cbd5e1 !important;
}
[data-baseweb="select"] input,
[data-baseweb="select"] [role="combobox"] {
    color: #172033 !important;
}
[data-baseweb="select"] svg {
    fill: #64748b !important;
}
[data-baseweb="popover"],
[data-baseweb="menu"],
[data-baseweb="modal"] {
    background: #ffffff !important;
    color: #172033 !important;
    border-color: #dbe3ee !important;
}
[data-baseweb="menu"] li {
    color: #172033 !important;
}
[data-baseweb="menu"] li:hover,
[data-baseweb="option"]:hover {
    background: #eef4ff !important;
}
[data-baseweb="tag"] {
    background: #e8f0ff !important;
    color: #1d4ed8 !important;
}
[data-testid="stSlider"] [role="slider"] {
    background: #2563eb !important;
}

/* ---------- Tabs / expanders / alerts ---------- */
.stTabs [data-baseweb="tab-list"] {
    border-bottom-color: #dbe3ee !important;
}
.stTabs [data-baseweb="tab"] {
    color: #64748b !important;
}
.stTabs [aria-selected="true"] {
    color: #1d4ed8 !important;
}
[data-testid="stExpander"] summary,
[data-testid="stExpander"] summary p {
    color: #172033 !important;
}
[data-testid="stAlert"] {
    border-color: #dbe3ee !important;
}

/* ---------- Dataframes / tables ---------- */
[data-testid="stDataFrame"] {
    background: #ffffff !important;
    border-color: #dbe3ee !important;
}
[data-testid="stDataFrame"] iframe {
    background: #ffffff !important;
}

/* ---------- Code ---------- */
code, pre {
    background: #eef2f7 !important;
    color: #172033 !important;
    border-color: #dbe3ee !important;
}

/* ---------- Workflow cards ---------- */
[class*="st-key-workflow_step_"] > button {
    background: #ffffff !important;
    color: #172033 !important;
    border-color: #dbe3ee !important;
    box-shadow: 0 2px 8px rgba(15,23,42,.05) !important;
}
[class*="st-key-workflow_step_"] > button:hover {
    background: #f8fbff !important;
    border-color: #2563eb !important;
    box-shadow: 0 10px 24px rgba(15,23,42,.10) !important;
}
[class*="st-key-workflow_step_"] > button::after {
    background: linear-gradient(180deg, rgba(255,255,255,.98), rgba(241,246,252,.99)) !important;
    color: #526176 !important;
    border-color: #cbd5e1 !important;
    box-shadow: 0 10px 26px rgba(15,23,42,.14) !important;
}
[class*="st-key-workflow_step_"] > button:disabled {
    background: #e8f0ff !important;
    color: #1d4ed8 !important;
    border-color: #93c5fd !important;
}

/* ---------- Mobile menu drawer ---------- */
.st-key-mobile_menu_drawer {
    background: linear-gradient(180deg,#ffffff 0%,#f6f8fb 100%) !important;
    border-color: #dbe3ee !important;
    box-shadow: 0 24px 70px rgba(15,23,42,.16) !important;
}
.st-key-mobile_menu_drawer [data-testid="stPageLink"] a {
    color: #334155 !important;
}
.st-key-mobile_menu_drawer [data-testid="stPageLink"] a:hover {
    background: #eef4ff !important;
}

/* ---------- Scrollbars / floating controls ---------- */
html {
    scrollbar-width: thin;
    scrollbar-color: #94a3b8 #eef2f7;
}
html::-webkit-scrollbar-track {
    background: #eef2f7;
}
html::-webkit-scrollbar-thumb {
    background: #94a3b8;
    border: 2px solid #eef2f7;
}
html::-webkit-scrollbar-thumb:hover {
    background: #64748b;
}
.ta-workflow, .ab-strip, .stTabs [data-baseweb="tab-list"],
[data-testid="stDataFrame"] {
    scrollbar-color: #94a3b8 #eef2f7;
}
#algobot-scroll-progress {
    background: linear-gradient(90deg, #2563eb, #16a34a) !important;
    box-shadow: 0 0 8px rgba(37,99,235,.22) !important;
}
.ta-back-to-top {
    width: 36px !important;
    height: 36px !important;
    border-radius: 50% !important;
    background: #ffffff !important;
    color: #172033 !important;
    border: 1px solid #cbd5e1 !important;
    box-shadow: 0 4px 16px rgba(15,23,42,.12) !important;
}
.ta-back-to-top:hover {
    background: #f1f5f9 !important;
    color: #2563eb !important;
}
.ta-back-to-top span { display: none !important; }
@media (max-width:768px) {
    .ta-back-to-top { right:16px !important; bottom:16px !important; }
}

/* Sidebar appearance control */
[data-testid="stSidebar"] .stToggle {
    margin-bottom: 4px !important;
}

/* Light mode adaptations for strategy cards */
.st-key-strategy_mode div[role="radiogroup"] {
    background: #EDF2F7 !important;
    border-color: #E2E8F0 !important;
}
.st-key-strategy_mode label[data-baseweb="radio"]:hover {
    background: rgba(0, 0, 0, 0.04) !important;
}
.st-key-strategy_mode label[data-baseweb="radio"]:has(input:checked) {
    background: #FFFFFF !important;
    border-color: #059669 !important;
    box-shadow: 0 2px 8px rgba(0, 0, 0, 0.08) !important;
}
.st-key-strategy_mode label[data-baseweb="radio"] div[data-testid="stMarkdownContainer"] p {
    color: #64748B !important;
}
.st-key-strategy_mode label[data-baseweb="radio"]:has(input:checked) div[data-testid="stMarkdownContainer"] p {
    color: #0F172A !important;
    font-weight: 800 !important;
}
.st-key-strategy_kind label[data-baseweb="radio"] {
    background: #FFFFFF !important;
    border-color: #E2E8F0 !important;
    box-shadow: 0 2px 8px rgba(0, 0, 0, 0.04) !important;
}
.st-key-strategy_kind label[data-baseweb="radio"]:hover {
    background: #F8FAFC !important;
    border-color: #2563EB !important;
    box-shadow: 0 6px 18px rgba(37, 99, 235, 0.10) !important;
}
.st-key-strategy_kind label[data-baseweb="radio"]:has(input:checked) {
    background: linear-gradient(145deg, rgba(5, 150, 105, 0.05) 0%, #FFFFFF 100%) !important;
    border-color: #059669 !important;
    box-shadow: 0 0 0 1px #059669, 0 6px 20px rgba(5, 150, 105, 0.12) !important;
}
.st-key-strategy_kind label[data-baseweb="radio"] div[data-testid="stMarkdownContainer"] p {
    color: #1E293B !important;
}
.st-key-strategy_kind label[data-baseweb="radio"] div[data-testid="stRadioCaption"] p {
    color: #64748B !important;
}
.st-key-strategy_kind label[data-baseweb="radio"]:has(input:checked) div[data-testid="stRadioCaption"] p {
    color: #475569 !important;
}
.ta-vision-header-card {
    background: #FFFFFF !important;
    border-color: #E2E8F0 !important;
    box-shadow: 0 4px 16px rgba(0, 0, 0, 0.06) !important;
}
.ta-vision-title {
    color: #0F172A !important;
}
.ta-vision-desc {
    color: #475569 !important;
}
.ta-preset-callout {
    background: #ECFDF5 !important;
    border-color: #A7F3D0 !important;
}
.ta-callout-text {
    color: #065F46 !important;
}
.ta-vision-result-card {
    background: #F0FDF4 !important;
    border-color: #BBF7D0 !important;
}
.ta-vision-result-text {
    color: #166534 !important;
}
</style>
"""




# Canva final design (19 Dec 2026, https://canva.link/29qxx6sljig6frd):
# navy #172033 background, white cards, blue #2563EB primary, green #20D9A0
# accent, amber paper banner. Applied last so it wins over older layers.
CANVA_CSS = """
<style>
:root{--ta-navy:#172033;--ta-blue:#2563EB;--ta-green:#20D9A0;--ta-card:#FFFFFF;
--ta-ink:#172033;--ta-muted:#B9C6D8;--ta-amber:#FEF3C7}
.stApp{background:var(--ta-navy) !important;color:#E8EEF7 !important}
.stApp::before,.stApp::after{display:none !important;content:none !important}
[data-testid="stAppViewContainer"],[data-testid="stMain"]{background:var(--ta-navy) !important}
.block-container{max-width:1200px !important;padding:.75rem 1rem 7.5rem !important}
body,.stMarkdown,p,li{font-size:16px !important;line-height:1.55 !important}
h1{font-size:28px !important} h2{font-size:24px !important} h3{font-size:20px !important}
[data-testid="stCaptionContainer"],.stCaption{font-size:13px !important;color:var(--ta-muted) !important}
label,[data-testid="stWidgetLabel"] p{font-size:14px !important;font-weight:600 !important}
/* White cards like the Canva slides */
[data-testid="stMetric"],[data-testid="stExpander"],[data-testid="stForm"],
.st-key-utility_bar,.st-key-desk_header,.st-key-top_menu_drawer{
 background:var(--ta-card) !important;color:var(--ta-ink) !important;
 border:1px solid #E2E8F0 !important;border-radius:16px !important;
 padding:12px 14px !important;box-shadow:0 4px 18px rgba(0,0,0,.18) !important}
[data-testid="stMetric"] * ,.st-key-utility_bar *,.st-key-desk_header *{color:var(--ta-ink) !important}
[data-testid="stMetricValue"]{font-size:24px !important;font-weight:800 !important}
[data-testid="stMetricLabel"]{font-size:12px !important;text-transform:uppercase;letter-spacing:.04em}
/* Inputs + buttons */
.stButton>button,.stDownloadButton>button{background:var(--ta-blue) !important;color:#fff !important;
 border:0 !important;border-radius:12px !important;min-height:44px !important;
 font-size:15px !important;font-weight:700 !important;white-space:normal !important}
.stButton>button[kind="secondary"]{background:#EAF0FE !important;color:var(--ta-blue) !important}
input,textarea,[data-baseweb="select"]>div{background:#fff !important;color:var(--ta-ink) !important;
 border-radius:12px !important;min-height:44px !important;font-size:16px !important}
[data-testid="stDataFrame"]{background:#fff !important;border-radius:12px !important;overflow:auto !important}
/* Pills actually look like pills */
.ab-pill{display:inline-flex !important;align-items:center;padding:4px 12px !important;
 border-radius:999px !important;font-size:12px !important;font-weight:800 !important;
 background:#E7FBF3 !important;color:#047857 !important;border:1px solid #A7F3D0 !important}
.ab-pill.blue{background:#EAF0FE !important;color:#1D4ED8 !important;border-color:#BFDBFE !important}
.ab-pill.amber{background:var(--ta-amber) !important;color:#92400E !important;border-color:#FDE68A !important}
/* Drawer: title had no CSS (overlap); now styled, links full width */
.ta-drawer-title{font-size:18px !important;font-weight:800;color:var(--ta-ink) !important;line-height:1.3}
.ta-drawer-subtitle{font-size:13px !important;color:#475569 !important;margin:2px 0 8px}
.st-key-top_menu_drawer [data-testid="stPageLink"] a{min-height:44px !important;
 display:flex !important;align-items:center;color:var(--ta-ink) !important;border-radius:10px !important}
.st-key-top_menu_drawer [data-testid="stPageLink"] a:hover{background:#EAF0FE !important}
/* Compact one-row header: brand left, theme+menu right, no stacked links */
.st-key-utility_bar{padding:10px 16px !important;min-height:56px !important}
.st-key-utility_bar [data-testid="stHorizontalBlock"]{flex-direction:row !important;
 flex-wrap:nowrap !important;align-items:center !important;gap:8px !important}
.st-key-utility_actions{margin-left:auto !important}
.st-key-utility_actions [data-testid="stHorizontalBlock"]{flex-direction:row !important;
 flex-wrap:nowrap !important;align-items:center !important;justify-content:flex-end !important}
.ta-utility-brand{display:flex !important;align-items:center !important;gap:10px !important}
.ta-utility-tag{font-size:11px !important;letter-spacing:.06em;white-space:nowrap !important}
.st-key-desk_header{padding:12px 16px !important;margin-top:8px !important}
.st-key-desk_header h2{margin:0 !important}
/* Sidebar laptop view like Canva slides 30-35.
   Laptop screenshot bug: nav labels broke letter-by-letter ("Ho w Tra deA...")
   because layered CSS squeezed the link text into a narrow flex column.
   Pin the sidebar width and keep icon+label on one readable row. */
[data-testid="stSidebar"]{background:#111A2B !important}
@media (min-width:769px){
 [data-testid="stSidebar"][aria-expanded="true"]{width:260px !important;min-width:260px !important;max-width:260px !important}
 [data-testid="stSidebar"][aria-expanded="true"]>div:first-child{width:260px !important;min-width:260px !important}
}
[data-testid="stSidebar"] [data-testid="stSidebarUserContent"]{padding:.75rem .6rem 1rem !important}
[data-testid="stSidebar"] [data-testid="stVerticalBlock"]{gap:.15rem !important}
[data-testid="stSidebar"] [data-testid="stPageLink"]{width:100% !important;margin:1px 0 !important}
[data-testid="stSidebar"] [data-testid="stPageLink"] a{color:#E8EEF7 !important;min-height:40px !important;
 display:flex !important;flex-direction:row !important;flex-wrap:nowrap !important;align-items:center !important;
 gap:8px !important;width:100% !important;padding:7px 10px !important;box-sizing:border-box !important}
[data-testid="stSidebar"] [data-testid="stPageLink"] a span:first-child{flex:0 0 auto !important;width:auto !important;min-width:0 !important;margin:0 !important}
[data-testid="stSidebar"] [data-testid="stPageLink"] a p{flex:1 1 auto !important;min-width:0 !important;
 white-space:normal !important;word-break:normal !important;overflow-wrap:normal !important;
 font-size:14px !important;line-height:1.3 !important;margin:0 !important}
[data-testid="stSidebar"] a[aria-current="page"]{background:var(--ta-blue) !important;color:#fff !important;border-radius:10px !important}
.ab-menu-head{padding:10px 12px !important;margin-bottom:6px !important}
.ab-menu-section{margin:10px 6px 3px !important}
/* Cards: compact, consistent padding; no cavernous empty space */
[data-testid="stVerticalBlock"]{gap:.75rem !important}
[data-testid="stHorizontalBlock"]{gap:.75rem !important}
[data-testid="stMetric"]{padding:10px 12px !important}
[data-testid="stExpander"] details{padding:2px 4px !important}
[data-testid="stForm"]{padding:12px 14px !important}
/* Fixed chrome never covers content */
.ta-back-to-top{display:none !important;bottom:96px !important;right:16px !important;z-index:999 !important;
 background:var(--ta-blue) !important;color:#fff !important;border-radius:999px !important;
 padding:10px 14px !important;min-height:44px !important}
@media (max-width:700px){
 [data-testid="stHorizontalBlock"]{flex-direction:column !important;gap:12px !important}
 [data-testid="stColumn"]{width:100% !important;flex:1 1 100% !important;min-width:0 !important}
 .block-container{padding:.75rem .75rem 7.5rem !important}
 h1{font-size:24px !important} h2{font-size:21px !important}
}
/* Card polish (19 Dec screenshot: step cards were tall empty boxes, text
   stuck to the top, cards touching each other). One shared card style for
   metric / step / info cards on every page: height follows content (no
   min-height), balanced padding, consistent 14px gaps, title/body spacing
   tight, and content vertically centred if a row stretches the card. */
.ab-card,[data-testid="stVerticalBlockBorderWrapper"],[data-testid="stMetric"],
[data-testid="stExpander"],[data-testid="stForm"],.ab-check,.ab-strip{
 background:#FFFFFF !important;color:#172033 !important;
 border:1px solid #D9E2EE !important;border-radius:14px !important;
 height:auto !important;min-height:0 !important;margin:0 !important;
 padding:14px 16px !important;box-shadow:0 2px 10px rgba(0,0,0,.14) !important}
.ab-card{display:flex !important;flex-direction:column !important;
 justify-content:center !important;gap:6px !important}
[data-testid="stVerticalBlockBorderWrapper"]>[data-testid="stVerticalBlock"]{
 gap:6px !important;justify-content:center !important}
.ab-card h2,.ab-card h3,.ab-card h4,
[data-testid="stVerticalBlockBorderWrapper"] h2,
[data-testid="stVerticalBlockBorderWrapper"] h3,
[data-testid="stVerticalBlockBorderWrapper"] h4{margin:0 !important;
 font-size:18px !important;line-height:1.3 !important;color:#172033 !important}
.ab-card p,[data-testid="stVerticalBlockBorderWrapper"] p{margin:0 !important;
 font-size:15px !important;line-height:1.5 !important;color:#334155 !important}
[data-testid="stHorizontalBlock"]{gap:14px !important}
[data-testid="stHorizontalBlock"]:has([data-testid="stVerticalBlockBorderWrapper"]),
[data-testid="stHorizontalBlock"]:has(.ab-card){align-items:flex-start !important}
[data-testid="stMain"] [data-testid="stVerticalBlock"]{gap:14px !important}
[data-testid="stMetric"]{padding:12px 14px !important}
[data-testid="stMetricLabel"] p{color:#475569 !important}
[data-testid="stMetricValue"]{color:#172033 !important;line-height:1.25 !important}
[data-testid="stMetricDelta"]{color:#475569 !important}
/* Contrast: white card = dark text, dark surface = light text. Captions and
   labels inherit the surface they sit on instead of one global grey. */
[data-testid="stCaptionContainer"]{color:#C3D0E0 !important}
.ab-card [data-testid="stCaptionContainer"],
[data-testid="stVerticalBlockBorderWrapper"] [data-testid="stCaptionContainer"],
[data-testid="stForm"] [data-testid="stCaptionContainer"],
[data-testid="stExpander"] [data-testid="stCaptionContainer"],
.st-key-utility_bar [data-testid="stCaptionContainer"],
.st-key-top_menu_drawer [data-testid="stCaptionContainer"]{color:#475569 !important}
[data-testid="stForm"] label,[data-testid="stForm"] [data-testid="stWidgetLabel"] p,
[data-testid="stExpander"] summary,[data-testid="stExpander"] summary p{color:#172033 !important}
[data-testid="stSidebar"] p,[data-testid="stSidebar"] label,
[data-testid="stSidebar"] [data-testid="stCaptionContainer"]{color:#D7E1EF !important}
.ab-check b{color:#172033 !important}
.ab-check .txt,.ab-check .txt span{color:#334155 !important}
.ab-strip .lab{color:#475569 !important}
.ab-strip .val{color:#172033 !important}
/* Buttons: text always readable on its own background. Secondary was pale
   blue-on-pale-blue; the ☰ Menu buttons looked faint/washed out. */
.stButton>button[kind="secondary"],.stDownloadButton>button[kind="secondary"]{
 background:#EAF0FE !important;color:#1D4ED8 !important;
 border:1px solid #93B4F5 !important;font-weight:800 !important;opacity:1 !important}
.stButton>button[kind="secondary"]:hover{background:#D8E6FD !important;color:#1E40AF !important}
.st-key-top_menu,.st-key-desk_menu_button,.st-key-desk_top_menu,
.st-key-top_menu_drawer,.st-key-desk_menu_drawer,.st-key-mobile_menu_drawer{
 display:none !important}
.st-key-top_menu button,.st-key-desk_menu_button button,.st-key-desk_top_menu button{
 background:#2563EB !important;color:#FFFFFF !important;
 border:2px solid #1D4ED8 !important;font-weight:800 !important;
 font-size:15px !important;opacity:1 !important;
 box-shadow:0 2px 8px rgba(37,99,235,.35) !important}
.st-key-top_menu button:hover,.st-key-desk_menu_button button:hover,
.st-key-desk_top_menu button:hover{background:#1D4ED8 !important;color:#FFFFFF !important}
.st-key-top_menu button p,.st-key-desk_menu_button button p,
.st-key-desk_top_menu button p{color:#FFFFFF !important}
</style>
"""

# Glassmorphism layer (reel-inspired: dark dashboard, purple-to-teal
# gradient mesh, translucent panes of glass). Final CSS layer so it wins
# over the older stacked passes without rewriting every page.
GLASS_CSS = """
<style>
:root{--glass-bg:rgba(11,18,38,.62);--glass-bg2:rgba(23,32,51,.72);
--glass-line:rgba(255,255,255,.16);--glass-ink:#F2F6FF;--glass-muted:#C3CFE3}
.stApp,[data-testid="stAppViewContainer"]{
 background:
  radial-gradient(900px 520px at 12% -10%,rgba(124,58,237,.38),transparent 60%),
  radial-gradient(820px 520px at 92% 0%,rgba(20,184,166,.30),transparent 60%),
  radial-gradient(700px 600px at 55% 110%,rgba(37,99,235,.28),transparent 65%),
  linear-gradient(160deg,#070B18 0%,#0B1226 55%,#07131C 100%) !important;
 background-attachment:fixed !important;color:var(--glass-ink) !important}
[data-testid="stMain"]{background:transparent !important}
body,.stMarkdown,p,li,label{color:var(--glass-ink) !important}
[data-testid="stCaptionContainer"],.stCaption{color:var(--glass-muted) !important}
/* Glass panes: EVERY card surface, not just metrics. The white-card
   layer above also targets .ab-card / bordered containers / check+strip
   rows; if glass misses a selector that card stays solid white. */
[data-testid="stMetric"],[data-testid="stExpander"],[data-testid="stForm"],
.st-key-utility_bar,.st-key-desk_header,.ab-card,.ab-check,.ab-strip,
.ab-hero,.ab-nav-card,.profile-hero,.profile-section,.profile-stat,
.ta-vision-header-card,.ta-vision-result-card,.ta-preset-callout,
.ab-menu-head,[data-testid="stChatMessage"],[data-testid="stTable"],
[data-testid="stVerticalBlockBorderWrapper"],
[data-testid="stAlert"],[data-testid="stDataFrame"]{
 background:linear-gradient(150deg,var(--glass-bg2),var(--glass-bg)) !important;
 -webkit-backdrop-filter:blur(14px) saturate(150%);backdrop-filter:blur(14px) saturate(150%);
 border:1px solid var(--glass-line) !important;border-radius:18px !important;
 box-shadow:0 12px 34px rgba(0,0,0,.38),inset 0 1px 0 rgba(255,255,255,.14) !important;
 color:var(--glass-ink) !important;padding:12px 14px !important}
[data-testid="stMetric"] *,[data-testid="stExpander"] *,.st-key-utility_bar *,
.st-key-desk_header *,.ab-card *,[data-testid="stVerticalBlockBorderWrapper"] *,
.ab-check *,.ab-strip *,.ab-hero *,.ab-nav-card *,.profile-hero *,
.profile-section *,.profile-stat *,.ta-vision-header-card *,
.ta-vision-result-card *,.ta-preset-callout *,[data-testid="stAlert"] *,
[data-testid="stChatMessage"] *{color:var(--glass-ink) !important}
/* Light-mode layer below paints white surfaces; glass is final, so its
   surfaces stay dark navy translucent in both modes -- no white cards. */
[data-testid="stSidebar"]>div:first-child,[data-baseweb="modal"],
[data-baseweb="menu"],code,pre,[data-testid="stCodeBlock"]{
 background:rgba(11,18,38,.82) !important;color:var(--glass-ink) !important;
 border:1px solid var(--glass-line) !important;border-radius:14px !important;
 -webkit-backdrop-filter:blur(14px);backdrop-filter:blur(14px)}
[data-baseweb="menu"] li,[data-baseweb="option"]{
 background:transparent !important;color:var(--glass-ink) !important}
[data-testid="stTabs"] [data-baseweb="tab-list"]{
 background:rgba(11,18,38,.55) !important;border-radius:12px !important}
.profile-chip{background:rgba(59,130,246,.18) !important;color:#BFDBFE !important;
 border:1px solid rgba(59,130,246,.5) !important;border-radius:999px !important}
/* No floating back-to-top button (removed 19 Dec): hide any stale copy. */
.ta-back-to-top{display:none !important}
.block-container{padding-bottom:2.5rem !important}
.ab-card p,[data-testid="stVerticalBlockBorderWrapper"] p,
.ab-check .txt,.ab-check .txt span,.ab-strip .lab,
[data-testid="stMetricLabel"] p,[data-testid="stMetricDelta"]{
 color:var(--glass-muted) !important}
.ab-check b,.ab-strip .val,[data-testid="stMetricValue"]{color:#FFFFFF !important}
/* Expanders (feed diagnostics / token refresh): Streamlit paints its own
   summary + details backgrounds; force them transparent glass with light
   text and a light chevron, never dark-on-dark. */
[data-testid="stExpander"] details,[data-testid="stExpander"] summary,
[data-testid="stExpanderDetails"]{
 background:transparent !important;color:var(--glass-ink) !important}
[data-testid="stExpander"] summary p,[data-testid="stExpander"] summary span,
[data-testid="stExpander"] summary svg{color:var(--glass-ink) !important;
 fill:var(--glass-ink) !important}
[data-testid="stExpander"] summary:hover{background:rgba(255,255,255,.08) !important}
[data-testid="stExpander"] [data-testid="stCaptionContainer"],
[data-testid="stExpander"] label{color:var(--glass-muted) !important}
/* Desktop sidebar: collapsed toggle must be unmissable glass, never
   clipped by the zero-height header or hidden under the gradient. */
header[data-testid="stHeader"]{display:block !important;overflow:visible !important;
 background:transparent !important;pointer-events:none !important;z-index:100003 !important}
[data-testid="collapsedControl"],[data-testid="stSidebarCollapsedControl"]{
 display:flex !important;visibility:visible !important;opacity:1 !important;
 position:fixed !important;top:.6rem !important;left:.6rem !important;
 width:44px !important;height:44px !important;min-width:44px !important;
 align-items:center !important;justify-content:center !important;
 z-index:100004 !important;pointer-events:auto !important;cursor:pointer !important;
 background:rgba(17,24,48,.78) !important;color:#FFFFFF !important;
 border:1px solid rgba(255,255,255,.35) !important;border-radius:12px !important;
 -webkit-backdrop-filter:blur(12px);backdrop-filter:blur(12px);
 box-shadow:0 8px 22px rgba(0,0,0,.4) !important}
[data-testid="collapsedControl"] button,[data-testid="stSidebarCollapsedControl"] button,
[data-testid="stSidebarCollapseButton"] button{
 width:44px !important;height:44px !important;min-height:44px !important;
 color:#FFFFFF !important;pointer-events:auto !important;cursor:pointer !important}
[data-testid="collapsedControl"] svg,[data-testid="stSidebarCollapsedControl"] svg{
 color:#FFFFFF !important;fill:#FFFFFF !important}
[data-testid="stMetric"]{transition:transform .18s ease,border-color .18s ease}
[data-testid="stMetric"]:hover{transform:translateY(-2px);border-color:rgba(255,255,255,.32) !important}
[data-testid="stMetricValue"]{font-variant-numeric:tabular-nums}
/* Sidebar + header glass */
[data-testid="stSidebar"]{
 background:linear-gradient(180deg,rgba(17,24,48,.72),rgba(8,18,32,.78)) !important;
 -webkit-backdrop-filter:blur(16px) saturate(150%);backdrop-filter:blur(16px) saturate(150%);
 border-right:1px solid var(--glass-line) !important}
[data-testid="stSidebar"] [data-testid="stPageLink"] a{border-radius:12px !important;
 border:1px solid transparent !important}
[data-testid="stSidebar"] [data-testid="stPageLink"] a:hover{
 background:rgba(255,255,255,.09) !important;border-color:var(--glass-line) !important}
[data-testid="stSidebar"] a[aria-current="page"]{
 background:linear-gradient(120deg,rgba(124,58,237,.75),rgba(20,184,166,.65)) !important;
 border-color:rgba(255,255,255,.28) !important;color:#fff !important}
/* Inputs + buttons */
input,textarea,[data-baseweb="select"]>div{
 background:rgba(10,16,34,.55) !important;color:var(--glass-ink) !important;
 border:1px solid var(--glass-line) !important;border-radius:12px !important;
 -webkit-backdrop-filter:blur(10px);backdrop-filter:blur(10px)}
.stButton>button,.stDownloadButton>button{
 background:linear-gradient(120deg,#2563EB,#14B8A6) !important;color:#fff !important;
 border:1px solid rgba(255,255,255,.28) !important;border-radius:12px !important;
 box-shadow:0 8px 22px rgba(37,99,235,.35) !important;min-height:44px !important}
.stButton>button[kind="secondary"]{
 background:rgba(255,255,255,.09) !important;color:var(--glass-ink) !important;
 -webkit-backdrop-filter:blur(10px);backdrop-filter:blur(10px)}
/* Pills + drawer */
.ab-pill{background:rgba(32,217,160,.16) !important;color:#7CF2C8 !important;
 border:1px solid rgba(32,217,160,.45) !important}
.ab-pill.blue{background:rgba(59,130,246,.18) !important;color:#BFDBFE !important;
 border-color:rgba(59,130,246,.5) !important}
.ab-pill.amber{background:rgba(245,158,11,.18) !important;color:#FDE68A !important;
 border-color:rgba(245,158,11,.5) !important}
.ta-drawer-subtitle{color:var(--glass-muted) !important}
[data-testid="stTabs"] [role="tab"]{border-radius:12px 12px 0 0 !important}
@media (max-width:700px){
 [data-testid="stMetric"],[data-testid="stExpander"],[data-testid="stForm"],
 .st-key-utility_bar,.ab-card,.profile-hero,.profile-section,[data-testid="stVerticalBlockBorderWrapper"]{
  -webkit-backdrop-filter:blur(10px) saturate(140%);backdrop-filter:blur(10px) saturate(140%)}
}
@media (prefers-reduced-motion:reduce){[data-testid="stMetric"]{transition:none}}
/* --- Glass final fix (19 Dec live verify) ---
   Menu/back-to-top are not rendered by current code, but a stale cached
   ui module on Streamlit Cloud can still emit them (Backtest showed
   the Menu button, both pages showed the up-arrow). Hide by widget key + class +
   container so no copy, from any module version, can ever appear. */
.st-key-top_menu,.st-key-desk_menu_button,.st-key-desk_top_menu,
.st-key-top_menu_drawer,.st-key-desk_menu_drawer,.st-key-mobile_menu_drawer,
[data-testid="stElementContainer"]:has(.ta-back-to-top),
a.ta-back-to-top,.ta-back-to-top{
 display:none !important;visibility:hidden !important;pointer-events:none !important}
/* Expander labels: CANVA layer set summary text #172033 (dark) for white
   cards; on dark glass that is dark-on-dark. Cover every descendant
   Streamlit may wrap the label in (p/span/div/markdown container/svg). */
[data-testid="stExpander"] details>summary,
[data-testid="stExpander"] summary *,
[data-testid="stExpander"] summary [data-testid="stMarkdownContainer"],
[data-testid="stExpander"] summary [data-testid="stMarkdownContainer"] p{
 color:#F2F6FF !important;fill:#F2F6FF !important;font-weight:700 !important;
 background:transparent !important}
[data-testid="stExpander"] details,[data-testid="stExpanderDetails"]{
 background:transparent !important;color:#F2F6FF !important}
/* Sidebar toggle: header is height:0 in the base layer, which can clip
   newer Streamlit collapsed controls. Give the header real height (bar
   itself stays transparent/inert) and keep both toggle testids fixed,
   visible and tappable at phone and desktop widths. */
header[data-testid="stHeader"]{height:2.75rem !important;min-height:2.75rem !important}
[data-testid="collapsedControl"],[data-testid="stSidebarCollapsedControl"],
[data-testid="stSidebarCollapseButton"]{
 visibility:visible !important;opacity:1 !important;pointer-events:auto !important;
 z-index:100005 !important}
[data-testid="collapsedControl"],[data-testid="stSidebarCollapsedControl"]{
 display:flex !important;position:fixed !important;top:.55rem !important;left:.55rem !important;
 width:44px !important;height:44px !important;min-width:44px !important;
 align-items:center !important;justify-content:center !important;
 background:rgba(17,24,48,.85) !important;color:#FFFFFF !important;
 border:1px solid rgba(255,255,255,.35) !important;border-radius:12px !important;
 -webkit-backdrop-filter:blur(12px);backdrop-filter:blur(12px);
 box-shadow:0 8px 22px rgba(0,0,0,.4) !important}
@media (max-width:768px){.st-key-utility_bar{margin-left:52px !important}}
@media (min-width:769px){
 [data-testid="stSidebar"][aria-expanded="true"]{width:260px !important;
  min-width:260px !important;max-width:260px !important;visibility:visible !important}
 .st-key-utility_bar{margin-left:0 !important}}

/* --- Sidebar visible final (19 Dec live desktop 1920) ---
   Streamlit >=1.48 renamed the collapsed toggle to
   stExpandSidebarButton; the old collapsedControl /
   stSidebarCollapsedControl selectors are dead, so the toggle was
   unstyled inside a pointer-events:none, height:0 header and
   invisible. A persisted collapsed state also beats
   initial_sidebar_state="expanded": Streamlit pushes the sidebar
   off-screen with a negative margin / transform. Desktop: sidebar
   is always visible at 260px whatever the persisted state says.
   Phone: native drawer, opened by a fixed 44px glass toggle. */
header[data-testid="stHeader"]{display:block !important;height:2.75rem !important;
 min-height:2.75rem !important;background:transparent !important;
 overflow:visible !important;pointer-events:none !important;z-index:100003 !important}
[data-testid="stExpandSidebarButton"],[data-testid="collapsedControl"],
[data-testid="stSidebarCollapsedControl"]{
 display:flex !important;visibility:visible !important;opacity:1 !important;
 position:fixed !important;top:.55rem !important;left:.55rem !important;
 width:44px !important;height:44px !important;min-width:44px !important;
 min-height:44px !important;align-items:center !important;
 justify-content:center !important;z-index:100006 !important;
 pointer-events:auto !important;cursor:pointer !important;
 background:rgba(17,24,48,.88) !important;color:#FFFFFF !important;
 border:1px solid rgba(255,255,255,.35) !important;border-radius:12px !important;
 -webkit-backdrop-filter:blur(12px);backdrop-filter:blur(12px);
 box-shadow:0 8px 22px rgba(0,0,0,.4) !important}
[data-testid="stExpandSidebarButton"] button,[data-testid="stExpandSidebarButton"] svg,
[data-testid="collapsedControl"] button,[data-testid="collapsedControl"] svg,
[data-testid="stSidebarCollapsedControl"] button,
[data-testid="stSidebarCollapsedControl"] svg{
 color:#FFFFFF !important;fill:#FFFFFF !important;
 pointer-events:auto !important;cursor:pointer !important}
[data-testid="stSidebarCollapseButton"],
[data-testid="stSidebarCollapseButton"] button,
[data-testid="stSidebarCollapseButton"] svg{
 visibility:visible !important;opacity:1 !important;
 pointer-events:auto !important;color:#FFFFFF !important;fill:#FFFFFF !important}
@media (min-width:769px){
 section[data-testid="stSidebar"],[data-testid="stSidebar"]{
  display:block !important;visibility:visible !important;opacity:1 !important;
  transform:none !important;margin-left:0 !important;left:0 !important;
  width:260px !important;min-width:260px !important;max-width:260px !important;
  flex:0 0 260px !important}
 [data-testid="stSidebar"]>div:first-child{
  width:260px !important;min-width:260px !important;max-width:260px !important;
  transform:none !important;margin-left:0 !important;visibility:visible !important}
 [data-testid="stSidebarContent"],[data-testid="stSidebarUserContent"],
 [data-testid="stSidebarHeader"]{visibility:visible !important;opacity:1 !important}
 /* Sidebar is forced visible on desktop, so the expand toggle would
    only sit on top of the brand; it stays for phones (drawer). */
 [data-testid="stExpandSidebarButton"],[data-testid="collapsedControl"],
 [data-testid="stSidebarCollapsedControl"]{display:none !important}
}
@media (max-width:768px){
 [data-testid="stSidebar"][aria-expanded="true"]{
  transform:none !important;margin-left:0 !important;left:0 !important;
  width:min(86vw,320px) !important;min-width:min(86vw,320px) !important;
  max-width:min(86vw,320px) !important;visibility:visible !important;
  z-index:100001 !important}
 [data-testid="stSidebar"][aria-expanded="true"]>div:first-child{
  width:min(86vw,320px) !important;min-width:min(86vw,320px) !important;
  max-width:min(86vw,320px) !important;transform:none !important;
  margin-left:0 !important;visibility:visible !important}
 .st-key-utility_bar{margin-left:52px !important}
}
/* Logo + sidebar brand final (19 Dec screenshots: broken logo image with
   clipped alt text in the header; sidebar tagline wrapping to two lines,
   Guest pill overflowing the brand card, excess empty space).
   Inline SVG logo always renders; brand name appears once. */
.ta-logo-svg{width:38px !important;height:38px !important;flex:0 0 38px !important;display:block !important}
.st-key-utility_bar .ta-utility-brand{height:auto !important;overflow:visible !important;align-items:center !important;flex-wrap:nowrap !important}
.st-key-utility_bar .ta-utility-name{white-space:nowrap !important;line-height:1.15 !important}
.st-key-utility_bar .ta-utility-tag{white-space:nowrap !important;line-height:1.3 !important}
.st-key-desk_header h2{line-height:1.25 !important;overflow:visible !important}
.ab-menu-head{padding:10px 12px !important;margin:0 0 8px !important;box-sizing:border-box !important;max-width:100% !important;overflow:hidden !important}
.ta-sidebar-brand{display:flex !important;align-items:center !important;gap:9px !important;flex-wrap:nowrap !important;min-width:0 !important}
.ta-sidebar-mark{width:32px !important;height:32px !important;flex:0 0 32px !important;display:block !important}
.ta-sidebar-mark .ta-logo-svg{width:32px !important;height:32px !important;flex-basis:32px !important}
.ta-sidebar-word{white-space:nowrap !important;font-size:1.15rem !important;line-height:1.15 !important}
.ta-sidebar-tag{margin:5px 0 0 41px !important;font-size:.58rem !important;letter-spacing:.13em !important;white-space:nowrap !important;line-height:1.3 !important}
.ab-menu-head .ta-guest-label{display:inline-flex !important;max-width:calc(100% - 41px) !important;box-sizing:border-box !important;margin:8px 0 0 41px !important;padding:3px 9px !important;font-size:.72rem !important;white-space:nowrap !important;overflow:hidden !important;text-overflow:ellipsis !important}
.ta-auth-logo-image{display:flex !important;align-items:center !important;gap:12px !important;font-size:1.6rem !important;font-weight:900 !important;color:#172033 !important;white-space:nowrap !important}
.ta-auth-logo-image .ta-logo-svg{width:52px !important;height:52px !important;flex:0 0 52px !important}
.ta-auth-loading-card .ta-logo-svg{width:84px !important;height:84px !important;margin:0 auto 18px !important;animation:taLogoPulse 1.8s ease-in-out infinite}
@media (max-width:430px){.st-key-utility_bar .ta-logo-svg{width:34px !important;height:34px !important;flex-basis:34px !important}}
/* --- Sidebar menu final (19 Dec: cards overlap while scrolling, fonts
   too small, Guest pill clipped at the right edge). The brand card was
   position:sticky, so nav rows slid underneath it; it now sits in
   normal flow. One readable scale: links 16px, group headings 13px,
   tagline 11px, Guest pill 13px and fully inside the card. --- */
[data-testid="stSidebar"]>div:first-child{height:100dvh !important;
 overflow-y:auto !important;overflow-x:hidden !important;
 scrollbar-width:thin !important;scrollbar-color:#3D5878 transparent !important}
[data-testid="stSidebar"]>div:first-child::-webkit-scrollbar{width:8px !important}
[data-testid="stSidebar"]>div:first-child::-webkit-scrollbar-thumb{
 background:#3D5878 !important;border-radius:999px !important}
[data-testid="stSidebar"] [data-testid="stSidebarUserContent"]{
 padding:16px 14px 28px !important;box-sizing:border-box !important}
[data-testid="stSidebar"] [data-testid="stVerticalBlock"]{gap:4px !important}
[data-testid="stSidebar"] [data-testid="stElementContainer"]{
 margin:0 !important;position:static !important}
.ab-menu-head{position:static !important;top:auto !important;z-index:auto !important;
 padding:16px !important;margin:0 0 14px !important;overflow:visible !important}
.ta-sidebar-brand{gap:10px !important}
.ta-sidebar-mark,.ta-sidebar-mark .ta-logo-svg{width:36px !important;height:36px !important;flex-basis:36px !important}
.ta-sidebar-word{font-size:20px !important;line-height:1.2 !important}
.ta-sidebar-tag{margin:7px 0 0 !important;font-size:11px !important;
 letter-spacing:.1em !important;line-height:1.35 !important;color:#A9BCD6 !important}
.ab-menu-head .ta-guest-label{display:inline-flex !important;align-items:center !important;
 width:auto !important;max-width:100% !important;box-sizing:border-box !important;
 margin:11px 0 0 !important;padding:5px 12px !important;font-size:13px !important;
 line-height:1.35 !important;white-space:nowrap !important;
 overflow:visible !important;text-overflow:clip !important}
.ab-menu-section{display:flex !important;align-items:center !important;gap:10px !important;
 margin:20px 4px 8px !important;font-size:13px !important;font-weight:800 !important;
 letter-spacing:.08em !important;line-height:1.3 !important;color:#A9BCD6 !important}
[data-testid="stSidebar"] [data-testid="stPageLink"]{
 width:100% !important;margin:0 0 4px !important}
[data-testid="stSidebar"] [data-testid="stPageLink"] a{
 min-height:46px !important;padding:10px 12px !important;gap:10px !important;
 border-radius:12px !important;box-sizing:border-box !important}
[data-testid="stSidebar"] [data-testid="stPageLink"] a{
 width:100% !important;max-width:100% !important;min-width:0 !important;
 overflow:visible !important}
[data-testid="stSidebar"] [data-testid="stPageLink"] a p{
 font-size:16px !important;line-height:1.35 !important;font-weight:550 !important;
 min-width:0 !important;white-space:normal !important;overflow:visible !important;
 text-overflow:clip !important;overflow-wrap:break-word !important;
 word-break:normal !important}
[data-testid="stSidebar"] [data-testid="stPageLink"] a span:first-child{
 font-size:17px !important;line-height:1.35 !important}
[data-testid="stSidebar"] a[aria-current="page"] p{color:#FFFFFF !important;font-weight:800 !important}
/* Advanced sidebar final: no nested card. The Advanced group renders as a
   plain section like every other group; any sidebar expander is flattened
   to the same single surface so links never clip inside a second border. */
[data-testid="stSidebar"] [data-testid="stExpander"]{
 margin-top:16px !important;border:0 !important;background:transparent !important;
 box-shadow:none !important;backdrop-filter:none !important;
 -webkit-backdrop-filter:none !important;border-radius:0 !important}
[data-testid="stSidebar"] [data-testid="stExpander"] details,
[data-testid="stSidebar"] [data-testid="stExpanderDetails"]{
 padding:0 !important;border:0 !important;background:transparent !important;
 box-shadow:none !important}
[data-testid="stSidebar"] [data-testid="stExpander"] summary{
 min-height:46px !important;padding:10px 12px !important;box-sizing:border-box !important}
[data-testid="stSidebar"] [data-testid="stExpander"] summary p{
 font-size:16px !important;line-height:1.35 !important}
[data-testid="stSidebar"] [data-testid="stCaptionContainer"]{
 margin-top:16px !important;padding:0 4px !important;
 font-size:13px !important;line-height:1.45 !important}
[data-testid="stSidebar"] [data-testid="stCaptionContainer"] p{
 font-size:13px !important;line-height:1.45 !important;margin:0 !important}
@media (max-width:768px){
 [data-testid="stSidebar"] [data-testid="stSidebarUserContent"]{padding:16px 14px 32px !important}
 [data-testid="stSidebar"] [data-testid="stPageLink"] a{min-height:48px !important}
}

/* --- Sidebar collapse + top space final (19 Dec screenshot: huge empty
   space above the brand card; sidebar could not close on desktop
   because the force-visible layer pinned it open). Brand card now sits
   at the very top (native sidebar header/content top padding removed),
   and the native collapse/expand toggle works at every width: open =
   260px desktop / drawer phone, closed = slid out with the small glass
   expand toggle fixed top-left to reopen it. --- */
[data-testid="stSidebar"]>div:first-child{padding-top:0 !important;margin-top:0 !important}
[data-testid="stSidebarHeader"]{min-height:0 !important;height:auto !important;
 padding:8px 10px 0 !important;margin:0 !important}
[data-testid="stSidebarContent"]{padding-top:0 !important;margin-top:0 !important}
[data-testid="stSidebar"] [data-testid="stSidebarUserContent"]{
 padding:8px 14px 28px !important;margin-top:0 !important}
.ab-menu-head{margin-top:0 !important}
[data-testid="stSidebarCollapseButton"]{display:flex !important;
 width:36px !important;height:36px !important;min-width:36px !important;
 align-items:center !important;justify-content:center !important;
 background:rgba(255,255,255,.08) !important;border-radius:10px !important;
 border:1px solid rgba(255,255,255,.22) !important;cursor:pointer !important}
@media (min-width:769px){
 [data-testid="stSidebar"][aria-expanded="true"]{
  transform:none !important;margin-left:0 !important;left:0 !important;
  width:260px !important;min-width:260px !important;max-width:260px !important;
  flex:0 0 260px !important;visibility:visible !important;opacity:1 !important;
  transition:margin-left .25s ease !important}
 [data-testid="stSidebar"][aria-expanded="true"]>div:first-child{
  width:260px !important;min-width:260px !important;max-width:260px !important;
  transform:none !important;margin-left:0 !important;visibility:visible !important}
 [data-testid="stSidebar"][aria-expanded="false"]{
  transform:none !important;margin-left:-260px !important;
  width:260px !important;min-width:260px !important;max-width:260px !important;
  flex:0 0 260px !important;visibility:hidden !important;
  transition:margin-left .25s ease,visibility .25s !important}
 [data-testid="stSidebar"][aria-expanded="false"]>div:first-child{
  width:260px !important;min-width:260px !important;max-width:260px !important;
  transform:none !important;margin-left:0 !important}
 /* Expand toggle must show on desktop too once collapsed. */
 [data-testid="stExpandSidebarButton"],[data-testid="collapsedControl"],
 [data-testid="stSidebarCollapsedControl"]{display:flex !important}
}
@media (max-width:768px){
 [data-testid="stSidebar"][aria-expanded="false"]{
  transform:translateX(-110%) !important;margin-left:0 !important;
  visibility:hidden !important;transition:transform .25s ease,visibility .25s !important}
 [data-testid="stSidebar"][aria-expanded="true"]{
  transition:transform .25s ease !important}
 [data-testid="stSidebar"] [data-testid="stSidebarUserContent"]{padding:8px 14px 32px !important}
}

/* --- Collapse button always visible final (19 Dec live: collapse button
   invisible even on hover). Streamlit's native collapse control is
   hover-only (opacity 0 until sidebar hover) and earlier layers only
   styled the wrapper, so it never showed. Pin it as a 40px glass
   button at the sidebar top-right whenever the sidebar is open, at
   every width; when closed, the expand toggle stays fixed top-left. */
[data-testid="stSidebar"][aria-expanded="true"] [data-testid="stSidebarHeader"]{
 display:flex !important;visibility:visible !important;opacity:1 !important;
 justify-content:flex-end !important;align-items:center !important;
 min-height:44px !important;overflow:visible !important;pointer-events:auto !important}
[data-testid="stSidebar"][aria-expanded="true"] [data-testid="stSidebarCollapseButton"]{
 display:flex !important;visibility:visible !important;opacity:1 !important;
 position:fixed !important;top:8px !important;left:208px !important;
 width:40px !important;height:40px !important;min-width:40px !important;
 min-height:40px !important;align-items:center !important;
 justify-content:center !important;z-index:100007 !important;
 pointer-events:auto !important;cursor:pointer !important;
 background:rgba(37,99,235,.55) !important;color:#FFFFFF !important;
 border:1px solid rgba(255,255,255,.45) !important;border-radius:11px !important;
 -webkit-backdrop-filter:blur(12px);backdrop-filter:blur(12px);
 box-shadow:0 8px 22px rgba(0,0,0,.45) !important}
[data-testid="stSidebar"][aria-expanded="true"] [data-testid="stSidebarCollapseButton"] button{
 display:flex !important;visibility:visible !important;opacity:1 !important;
 width:100% !important;height:100% !important;min-width:0 !important;
 min-height:0 !important;align-items:center !important;justify-content:center !important;
 pointer-events:auto !important;cursor:pointer !important;
 background:transparent !important;color:#FFFFFF !important;border:0 !important}
[data-testid="stSidebar"][aria-expanded="true"] [data-testid="stSidebarCollapseButton"] svg{
 display:block !important;visibility:visible !important;opacity:1 !important;
 width:20px !important;height:20px !important;
 color:#FFFFFF !important;fill:#FFFFFF !important;pointer-events:none !important}
[data-testid="stSidebar"][aria-expanded="false"] [data-testid="stSidebarCollapseButton"]{
 display:none !important}
[data-testid="stExpandSidebarButton"],[data-testid="collapsedControl"],
[data-testid="stSidebarCollapsedControl"]{
 display:flex !important;visibility:visible !important;opacity:1 !important;
 position:fixed !important;top:8px !important;left:8px !important;
 width:44px !important;height:44px !important;min-width:44px !important;
 min-height:44px !important;z-index:100007 !important;
 pointer-events:auto !important;cursor:pointer !important}
[data-testid="stExpandSidebarButton"] svg,[data-testid="collapsedControl"] svg,
[data-testid="stSidebarCollapsedControl"] svg{
 display:block !important;visibility:visible !important;opacity:1 !important;
 width:20px !important;height:20px !important;color:#FFFFFF !important;fill:#FFFFFF !important}
@media (max-width:768px){
 [data-testid="stSidebar"][aria-expanded="true"] [data-testid="stSidebarCollapseButton"]{
  left:calc(min(86vw,320px) - 52px) !important}
}
/* --- Radio/checkbox option cards final (19 Dec screenshot: Backtest
   strategy list was a confusing text wall -- no separation between
   options and the selected one was hard to spot). Every option is its
   own glass card: bold 16px title, lighter 14px description, clear
   gap, hover lift, and a blue border + glow on the selected card.
   Shared by every page (ui.GLASS_CSS renders last) and duplicated in
   the desk's final block, which renders after it there. */
[data-testid="stMain"] [data-testid="stRadio"] div[role="radiogroup"]{
 display:flex !important;flex-direction:column !important;gap:12px !important}
[data-testid="stMain"] [data-testid="stRadio"] div[role="radiogroup"] label[data-baseweb="radio"],
[data-testid="stMain"] [data-testid="stCheckbox"] label[data-baseweb="checkbox"]{
 display:flex !important;align-items:flex-start !important;gap:12px !important;
 width:100% !important;box-sizing:border-box !important;margin:0 !important;
 padding:14px 16px !important;cursor:pointer !important;
 background:linear-gradient(150deg,rgba(23,32,51,.72),rgba(11,18,38,.62)) !important;
 -webkit-backdrop-filter:blur(14px) saturate(150%);backdrop-filter:blur(14px) saturate(150%);
 border:1px solid rgba(255,255,255,.16) !important;border-radius:16px !important;
 box-shadow:0 8px 24px rgba(0,0,0,.30),inset 0 1px 0 rgba(255,255,255,.12) !important;
 transition:border-color .15s ease,background .15s ease,transform .15s ease,box-shadow .15s ease !important}
[data-testid="stMain"] [data-testid="stCheckbox"]{margin-bottom:12px !important}
[data-testid="stMain"] [data-testid="stRadio"] div[role="radiogroup"] label[data-baseweb="radio"]:hover,
[data-testid="stMain"] [data-testid="stCheckbox"] label[data-baseweb="checkbox"]:hover{
 border-color:rgba(96,165,250,.65) !important;transform:translateY(-1px) !important;
 background:linear-gradient(150deg,rgba(30,45,74,.80),rgba(15,26,52,.70)) !important}
[data-testid="stMain"] [data-testid="stRadio"] div[role="radiogroup"] label[data-baseweb="radio"]:has(input:checked),
[data-testid="stMain"] [data-testid="stCheckbox"] label[data-baseweb="checkbox"]:has(input:checked){
 border-color:#3B82F6 !important;
 background:linear-gradient(150deg,rgba(37,99,235,.34),rgba(20,184,166,.16)) !important;
 box-shadow:0 0 0 1px #3B82F6,0 10px 28px rgba(37,99,235,.35),inset 0 1px 0 rgba(255,255,255,.18) !important}
[data-testid="stMain"] [data-testid="stRadio"] div[role="radiogroup"] label[data-baseweb="radio"]:has(input:focus-visible),
[data-testid="stMain"] [data-testid="stCheckbox"] label[data-baseweb="checkbox"]:has(input:focus-visible){
 outline:2px solid #60A5FA !important;outline-offset:2px !important}
[data-testid="stMain"] [data-testid="stRadio"] div[role="radiogroup"] label[data-baseweb="radio"]:has(input:disabled),
[data-testid="stMain"] [data-testid="stCheckbox"] label[data-baseweb="checkbox"]:has(input:disabled){
 opacity:.55 !important;cursor:not-allowed !important;transform:none !important}
[data-testid="stMain"] [data-testid="stRadio"] label div[data-testid="stMarkdownContainer"] p,
[data-testid="stMain"] [data-testid="stCheckbox"] label div[data-testid="stMarkdownContainer"] p{
 font-size:16px !important;font-weight:700 !important;line-height:1.35 !important;
 color:#FFFFFF !important;margin:0 !important}
[data-testid="stMain"] [data-testid="stRadio"] label div[data-testid="stRadioCaption"],
[data-testid="stMain"] [data-testid="stRadio"] label div[data-testid="stRadioCaption"] p,
[data-testid="stMain"] [data-testid="stCheckbox"] label div[data-testid="stCheckboxCaption"],
[data-testid="stMain"] [data-testid="stCheckbox"] label div[data-testid="stCheckboxCaption"] p{
 font-size:14px !important;font-weight:400 !important;line-height:1.5 !important;
 color:#C3CFE3 !important;margin:4px 0 0 !important}
@media (max-width:700px){
 [data-testid="stMain"] [data-testid="stRadio"] div[role="radiogroup"]{gap:10px !important}
 [data-testid="stMain"] [data-testid="stRadio"] div[role="radiogroup"] label[data-baseweb="radio"],
 [data-testid="stMain"] [data-testid="stCheckbox"] label[data-baseweb="checkbox"]{
  padding:12px 14px !important}
}
@media (prefers-reduced-motion:reduce){
 [data-testid="stMain"] [data-testid="stRadio"] div[role="radiogroup"] label[data-baseweb="radio"],
 [data-testid="stMain"] [data-testid="stCheckbox"] label[data-baseweb="checkbox"]{
  transition:none !important}
}
/* --- Component patterns final (19 Dec: Himanshu asked to study UI
   component sites and adapt the good patterns). Patterns adapted in
   plain CSS for Streamlit -- no React code copied: shadcn/ui (MIT)
   sidebar nav + pill tabs + KPI stat cards, Aceternity UI (free tier,
   personal/commercial use) card spotlight + glowing border + bento
   hover lift, Magic UI (MIT) magic-card radial glow + border beam
   accent. Kept light for phone: hover-only, reduced-motion safe. */
/* Spotlight / magic-card glow on cards */
[data-testid="stMain"] [data-testid="stMetric"],
[data-testid="stMain"] .ab-card,
[data-testid="stMain"] [data-testid="stVerticalBlockBorderWrapper"]{
 transition:transform .18s ease,border-color .18s ease,box-shadow .18s ease !important}
[data-testid="stMain"] [data-testid="stMetric"]:hover,
[data-testid="stMain"] .ab-card:hover,
[data-testid="stMain"] [data-testid="stVerticalBlockBorderWrapper"]:hover{
 transform:translateY(-2px) !important;border-color:rgba(96,165,250,.55) !important;
 background:
  radial-gradient(420px 180px at 50% -40px,rgba(59,130,246,.28),transparent 70%),
  linear-gradient(150deg,rgba(23,32,51,.78),rgba(11,18,38,.68)) !important;
 box-shadow:0 16px 38px rgba(0,0,0,.42),0 0 0 1px rgba(96,165,250,.25),inset 0 1px 0 rgba(255,255,255,.16) !important}
/* KPI stat cards (shadcn dashboard pattern): accent beam on top,
   small caps label, big tabular value */
[data-testid="stMain"] [data-testid="stMetric"]{
 border-top:2px solid rgba(59,130,246,.75) !important}
[data-testid="stMain"] [data-testid="stMetricValue"]{
 font-variant-numeric:tabular-nums !important;letter-spacing:-.01em !important}
[data-testid="stMain"] [data-testid="stMetricLabel"] p{
 text-transform:uppercase !important;letter-spacing:.06em !important;
 font-size:12px !important;font-weight:700 !important;color:#9FB3CC !important}
/* Pill tabs (shadcn Tabs pattern) */
[data-testid="stMain"] [data-testid="stTabs"] [data-baseweb="tab-list"]{
 display:inline-flex !important;gap:4px !important;padding:4px !important;
 border-radius:999px !important;border:1px solid rgba(255,255,255,.16) !important;
 background:rgba(11,18,38,.62) !important;
 -webkit-backdrop-filter:blur(12px);backdrop-filter:blur(12px)}
[data-testid="stMain"] [data-testid="stTabs"] [data-baseweb="tab"]{
 border-radius:999px !important;padding:8px 16px !important;min-height:40px !important;
 color:#C3CFE3 !important;font-weight:600 !important;transition:all .15s ease !important}
[data-testid="stMain"] [data-testid="stTabs"] [data-baseweb="tab"]:hover{
 color:#FFFFFF !important;background:rgba(255,255,255,.08) !important}
[data-testid="stMain"] [data-testid="stTabs"] [data-baseweb="tab"][aria-selected="true"]{
 color:#FFFFFF !important;
 background:linear-gradient(120deg,#2563EB,#14B8A6) !important;
 box-shadow:0 6px 18px rgba(37,99,235,.40) !important}
[data-testid="stMain"] [data-testid="stTabs"] [data-baseweb="tab-highlight"],
[data-testid="stMain"] [data-testid="stTabs"] [data-baseweb="tab-border"]{
 display:none !important}
/* Sidebar nav (shadcn Sidebar pattern): rounded rows, hover slide,
   active row gradient pill */
[data-testid="stSidebar"] [data-testid="stPageLink"] a{
 border-radius:12px !important;transition:all .15s ease !important}
[data-testid="stSidebar"] [data-testid="stPageLink"] a:hover{
 background:rgba(255,255,255,.08) !important;transform:translateX(2px) !important}
[data-testid="stSidebar"] [data-testid="stPageLink"] a[aria-current="page"]{
 background:linear-gradient(120deg,rgba(37,99,235,.55),rgba(20,184,166,.35)) !important;
 border:1px solid rgba(96,165,250,.55) !important;
 box-shadow:0 6px 18px rgba(37,99,235,.30) !important}
/* Custom sidebar toggle final (19 Dec live: native collapse button
   element hi nahi hai sidebar me -- config showSidebarNavigation=false
   + stSidebarNav display:none ke saath native chrome render nahi hota,
   isliye CSS pin karne se kuch nahi dikha). ui.setup() ab apna glass
   toggle button lagata hai; ye class sidebar ko band/kholti hai. */
html.ta-sidebar-closed [data-testid="stSidebar"]{
 margin-left:-260px !important;visibility:hidden !important;
 transition:margin-left .25s ease,visibility .25s !important}
html.ta-sidebar-closed [data-testid="stSidebar"]>div:first-child{
 visibility:hidden !important}
@media (max-width:768px){
 html.ta-sidebar-closed [data-testid="stSidebar"]{
  transform:translateX(-110%) !important;margin-left:0 !important}
}
[data-testid="stElementContainer"].st-key-algobot_sidebar_toggle{display:none !important}
#ta-sidebar-toggle{
 position:fixed !important;top:8px !important;left:208px !important;
 width:40px !important;height:40px !important;z-index:100008 !important;
 display:flex !important;align-items:center !important;justify-content:center !important;
 background:rgba(37,99,235,.55) !important;color:#FFFFFF !important;
 border:1px solid rgba(255,255,255,.45) !important;border-radius:11px !important;
 -webkit-backdrop-filter:blur(12px);backdrop-filter:blur(12px);
 box-shadow:0 8px 22px rgba(0,0,0,.45) !important;cursor:pointer !important;
 font-size:20px !important;font-weight:800 !important;line-height:1 !important;
 transition:left .25s ease,background .15s ease !important}
#ta-sidebar-toggle:hover{background:rgba(37,99,235,.80) !important}
html.ta-sidebar-closed #ta-sidebar-toggle{left:8px !important}
@media (max-width:768px){
 #ta-sidebar-toggle{left:calc(min(86vw,320px) - 52px) !important}
 html.ta-sidebar-closed #ta-sidebar-toggle{left:8px !important}
}
@media (prefers-reduced-motion:reduce){
 [data-testid="stMain"] [data-testid="stMetric"],
 [data-testid="stMain"] .ab-card,
 [data-testid="stMain"] [data-testid="stVerticalBlockBorderWrapper"],
 [data-testid="stSidebar"] [data-testid="stPageLink"] a,
 #ta-sidebar-toggle{transition:none !important}
}
/* Backtest Step 1 tabs final (20 Dec screenshot: the three strategy
   sources as a vertical radio list confused people). The segmented
   control renders as three big horizontal tabs on one row, selected
   tab gradient like the pill tabs; on phone they stack full-width. */
.st-key-strategy_mode_tabs [data-testid="stSegmentedControl"],
.st-key-strategy_mode_tabs [data-testid="stButtonGroup"]{
 display:flex !important;flex-wrap:wrap !important;gap:10px !important;width:100% !important}
.st-key-strategy_mode_tabs [data-testid="stSegmentedControl"]>div,
.st-key-strategy_mode_tabs [data-testid="stButtonGroup"]>div{
 display:flex !important;flex-wrap:wrap !important;gap:10px !important;width:100% !important;
 background:transparent !important;border:none !important;box-shadow:none !important}
.st-key-strategy_mode_tabs button{
 flex:1 1 180px !important;min-height:52px !important;padding:12px 16px !important;
 border-radius:14px !important;border:1px solid rgba(255,255,255,.18) !important;
 background:linear-gradient(150deg,rgba(23,32,51,.72),rgba(11,18,38,.62)) !important;
 color:#C3CFE3 !important;font-size:16px !important;font-weight:700 !important;
 -webkit-backdrop-filter:blur(14px) saturate(150%);backdrop-filter:blur(14px) saturate(150%);
 box-shadow:0 10px 26px rgba(0,0,0,.35),inset 0 1px 0 rgba(255,255,255,.14) !important;
 transition:all .15s ease !important}
.st-key-strategy_mode_tabs button:hover{
 color:#FFFFFF !important;border-color:rgba(96,165,250,.55) !important;transform:translateY(-1px) !important}
.st-key-strategy_mode_tabs button[aria-pressed="true"],
.st-key-strategy_mode_tabs button[data-testid="stBaseButton-segmented_controlActive"]{
 color:#FFFFFF !important;border-color:#3B82F6 !important;
 background:linear-gradient(120deg,#2563EB,#14B8A6) !important;
 box-shadow:0 8px 22px rgba(37,99,235,.45),0 0 0 1px #3B82F6 !important}
@media (max-width:640px){
 .st-key-strategy_mode_tabs button{flex:1 1 100% !important;min-height:48px !important}
}
@media (prefers-reduced-motion:reduce){
 .st-key-strategy_mode_tabs button{transition:none !important}
}
/* Radio cards DOM-proof final (20 Dec live: strategy options still a
   plain list after PR #39 -- newer Streamlit DOM no longer puts
   data-baseweb="radio" on the option label, so the card rule matched
   nothing). Match the option label every way it can appear: BaseWeb
   label, stRadioOption testid, or any label wrapping a radio input. */
[data-testid="stMain"] [data-testid="stRadio"] div[role="radiogroup"]{
 display:flex !important;flex-direction:column !important;gap:12px !important}
[data-testid="stMain"] [data-testid="stRadio"] div[role="radiogroup"]>label,
[data-testid="stMain"] [data-testid="stRadio"] [data-testid="stRadioOption"],
[data-testid="stMain"] [data-testid="stCheckbox"]>label,
[data-testid="stMain"] [data-testid="stCheckbox"] [data-testid="stCheckboxOption"]{
 display:flex !important;align-items:flex-start !important;gap:12px !important;
 width:100% !important;box-sizing:border-box !important;margin:0 !important;
 padding:14px 16px !important;cursor:pointer !important;
 background:linear-gradient(150deg,rgba(23,32,51,.72),rgba(11,18,38,.62)) !important;
 -webkit-backdrop-filter:blur(14px) saturate(150%);backdrop-filter:blur(14px) saturate(150%);
 border:1px solid rgba(255,255,255,.16) !important;border-radius:16px !important;
 box-shadow:0 8px 24px rgba(0,0,0,.30),inset 0 1px 0 rgba(255,255,255,.12) !important;
 transition:border-color .15s ease,background .15s ease,transform .15s ease,box-shadow .15s ease !important}
[data-testid="stMain"] [data-testid="stRadio"] div[role="radiogroup"]>label:hover,
[data-testid="stMain"] [data-testid="stCheckbox"]>label:hover{
 border-color:rgba(96,165,250,.65) !important;transform:translateY(-1px) !important;
 background:linear-gradient(150deg,rgba(30,45,74,.80),rgba(15,26,52,.70)) !important}
[data-testid="stMain"] [data-testid="stRadio"] div[role="radiogroup"]>label:has(input[type="radio"]:checked),
[data-testid="stMain"] [data-testid="stCheckbox"]>label:has(input[type="checkbox"]:checked){
 border-color:#3B82F6 !important;
 background:linear-gradient(150deg,rgba(37,99,235,.34),rgba(20,184,166,.16)) !important;
 box-shadow:0 0 0 1px #3B82F6,0 10px 28px rgba(37,99,235,.35),inset 0 1px 0 rgba(255,255,255,.18) !important}
[data-testid="stMain"] [data-testid="stRadio"] div[role="radiogroup"]>label p,
[data-testid="stMain"] [data-testid="stCheckbox"]>label p{
 font-size:16px !important;font-weight:700 !important;line-height:1.35 !important;
 color:#FFFFFF !important;margin:0 !important}
[data-testid="stMain"] [data-testid="stRadio"] [data-testid="stRadioCaption"],
[data-testid="stMain"] [data-testid="stRadio"] [data-testid="stRadioCaption"] p,
[data-testid="stMain"] [data-testid="stCheckbox"] [data-testid="stCheckboxCaption"],
[data-testid="stMain"] [data-testid="stCheckbox"] [data-testid="stCheckboxCaption"] p{
 font-size:14px !important;font-weight:400 !important;line-height:1.5 !important;
 color:#C3CFE3 !important;margin:4px 0 0 !important}
/* Sidebar toggle on top final (20 Dec live: toggle covered, click
   nahi hota -- Streamlit sidebar/header stack above z-index 100008).
   Pin it above every Streamlit layer and force pointer events. */
#ta-sidebar-toggle{
 z-index:2147483000 !important;pointer-events:auto !important;
 visibility:visible !important;opacity:1 !important}
/* Premium logo + cards final (20 Dec: Himanshu asked for a better logo
   and better cards). Logo gets a soft glow; cards get a gradient edge
   light, deeper glass, consistent radius/padding and tighter type. */
.ta-logo-svg{
 filter:drop-shadow(0 6px 16px rgba(37,99,235,.45)) drop-shadow(0 2px 6px rgba(20,184,166,.35)) !important}
[data-testid="stMain"] [data-testid="stMetric"],
[data-testid="stMain"] .ab-card,
[data-testid="stMain"] [data-testid="stVerticalBlockBorderWrapper"],
[data-testid="stMain"] [data-testid="stExpander"],
[data-testid="stMain"] [data-testid="stForm"]{
 border-radius:18px !important;
 border:1px solid rgba(147,197,253,.28) !important;
 background:
  radial-gradient(520px 200px at 50% -60px,rgba(59,130,246,.20),transparent 70%),
  linear-gradient(155deg,rgba(29,43,79,.78),rgba(11,18,38,.66)) !important;
 -webkit-backdrop-filter:blur(16px) saturate(160%);backdrop-filter:blur(16px) saturate(160%);
 box-shadow:0 18px 42px rgba(0,0,0,.42),0 0 0 1px rgba(255,255,255,.05),
  inset 0 1px 0 rgba(255,255,255,.20),inset 0 -1px 0 rgba(20,184,166,.14) !important}
[data-testid="stMain"] [data-testid="stMetric"]{padding:16px 18px !important}
[data-testid="stMain"] [data-testid="stMetricValue"]{
 font-size:1.7rem !important;font-weight:800 !important;color:#FFFFFF !important;
 text-shadow:0 2px 14px rgba(59,130,246,.35) !important}
[data-testid="stMain"] h1,[data-testid="stMain"] h2,[data-testid="stMain"] h3{
 letter-spacing:-.015em !important;color:#FFFFFF !important}
[data-testid="stMain"] h3{font-size:1.25rem !important;font-weight:800 !important;
 margin-top:1.4rem !important;margin-bottom:.7rem !important}
[data-testid="stMain"] p{line-height:1.6 !important}
/* Tabs + selected cards + toggle final (20 Dec live PR #40: Step 1
   tabs wrapped 2+1 with unclear selected tab; strategy cards glass
   but selected card showed only the dot and HMA card was wider;
   sidebar toggle click did not close and covered the native button).
   Root causes: segmented buttons sit in wrapper divs, so flex on the
   button never sized the row; the selected-card rule matched only
   radiogroup>label while the card itself is the stRadioOption wrapper;
   toggle delegated clicks to hidden native chrome. */
.st-key-strategy_mode_tabs{width:100% !important;max-width:100% !important}
.st-key-strategy_mode_tabs [data-testid="stSegmentedControl"],
.st-key-strategy_mode_tabs [data-testid="stButtonGroup"],
.st-key-strategy_mode_tabs [data-testid="stSegmentedControl"]>div,
.st-key-strategy_mode_tabs [data-testid="stButtonGroup"]>div,
.st-key-strategy_mode_tabs div[role="group"]{
 display:flex !important;flex-wrap:nowrap !important;gap:10px !important;
 width:100% !important;max-width:100% !important;box-sizing:border-box !important}
.st-key-strategy_mode_tabs [data-testid="stSegmentedControl"]>div>*,
.st-key-strategy_mode_tabs [data-testid="stButtonGroup"]>div>*,
.st-key-strategy_mode_tabs div[role="group"]>*{
 flex:1 1 0 !important;min-width:0 !important;max-width:none !important}
.st-key-strategy_mode_tabs button{
 flex:1 1 0 !important;width:100% !important;min-width:0 !important;
 height:100% !important;white-space:normal !important}
.st-key-strategy_mode_tabs button p,
.st-key-strategy_mode_tabs button span{
 white-space:normal !important;overflow-wrap:break-word !important;
 text-align:center !important}
.st-key-strategy_mode_tabs button[aria-pressed="true"],
.st-key-strategy_mode_tabs button[aria-checked="true"],
.st-key-strategy_mode_tabs button[kind="primary"],
.st-key-strategy_mode_tabs button[data-testid="stBaseButton-segmented_controlActive"],
.st-key-strategy_mode_tabs button[data-testid$="segmented_controlActive"]{
 color:#FFFFFF !important;border:2px solid #60A5FA !important;
 background:linear-gradient(120deg,#2563EB,#14B8A6) !important;
 box-shadow:0 8px 22px rgba(37,99,235,.55),0 0 0 2px rgba(96,165,250,.65) !important}
.st-key-strategy_mode_tabs button[aria-pressed="true"] *,
.st-key-strategy_mode_tabs button[aria-checked="true"] *,
.st-key-strategy_mode_tabs button[kind="primary"] *,
.st-key-strategy_mode_tabs button[data-testid$="segmented_controlActive"] *{
 color:#FFFFFF !important;background:transparent !important}
@media (max-width:640px){
 .st-key-strategy_mode_tabs [data-testid="stSegmentedControl"]>div,
 .st-key-strategy_mode_tabs [data-testid="stButtonGroup"]>div,
 .st-key-strategy_mode_tabs div[role="group"]{flex-wrap:wrap !important}
 .st-key-strategy_mode_tabs [data-testid="stSegmentedControl"]>div>*,
 .st-key-strategy_mode_tabs [data-testid="stButtonGroup"]>div>*,
 .st-key-strategy_mode_tabs div[role="group"]>*{flex:1 1 100% !important}
}
[data-testid="stMain"] [data-testid="stRadio"],
[data-testid="stMain"] [data-testid="stRadio"] div[role="radiogroup"]{
 width:100% !important;max-width:100% !important;box-sizing:border-box !important}
[data-testid="stMain"] [data-testid="stRadio"] div[role="radiogroup"]{
 align-items:stretch !important}
[data-testid="stMain"] [data-testid="stRadio"] div[role="radiogroup"]>label,
[data-testid="stMain"] [data-testid="stRadio"] [data-testid="stRadioOption"],
[data-testid="stMain"] [data-testid="stCheckbox"]>label,
[data-testid="stMain"] [data-testid="stCheckbox"] [data-testid="stCheckboxOption"]{
 align-self:stretch !important;flex:0 0 auto !important;
 width:100% !important;max-width:100% !important;min-width:0 !important}
[data-testid="stMain"] [data-testid="stRadio"] [data-testid="stRadioOption"]>label,
[data-testid="stMain"] [data-testid="stCheckbox"] [data-testid="stCheckboxOption"]>label{
 display:flex !important;align-items:flex-start !important;gap:12px !important;
 width:100% !important;min-width:0 !important;box-sizing:border-box !important}
[data-testid="stMain"] [data-testid="stRadio"] div[role="radiogroup"]>label:has(input[type="radio"]:checked),
[data-testid="stMain"] [data-testid="stRadio"] [data-testid="stRadioOption"]:has(input[type="radio"]:checked),
[data-testid="stMain"] [data-testid="stRadio"] [data-testid="stRadioOption"][aria-checked="true"],
[data-testid="stMain"] [data-testid="stRadio"] div[role="radiogroup"]>label[aria-checked="true"],
[data-testid="stMain"] [data-testid="stCheckbox"]>label:has(input[type="checkbox"]:checked),
[data-testid="stMain"] [data-testid="stCheckbox"] [data-testid="stCheckboxOption"]:has(input[type="checkbox"]:checked){
 border:2px solid #3B82F6 !important;
 background:linear-gradient(150deg,rgba(37,99,235,.42),rgba(20,184,166,.22)) !important;
 box-shadow:0 0 0 2px rgba(59,130,246,.75),0 12px 30px rgba(37,99,235,.45),
  inset 0 1px 0 rgba(255,255,255,.22) !important}
/* Toggle fresh-load final (20 Dec live PR #42: fresh load/reload
   home par button tiny clipped sliver, click nahi; dusre page theek).
   Button sidebar ke andar top-right hai (left:206), isliye is final
   rule me max z-index + poori geometry lock hai -- Desk ki late CSS
   layer z-index 100008 par gira kar sidebar se button dhak deti thi.
   Ye rule har layer me sabse aakhir me aati hai aur JS bhi inline
   !important pin karta hai, taaki fresh load par bhi poora 44px
   button dikhe aur clickable rahe. Closed: bahar top-left. */
#ta-sidebar-toggle{left:206px !important;top:10px !important;width:44px !important;height:44px !important;
 min-width:44px !important;min-height:44px !important;z-index:2147483000 !important;
 pointer-events:auto !important;visibility:visible !important;opacity:1 !important;
 transform:none !important;clip-path:none !important;margin:0 !important;padding:0 !important;
 box-sizing:border-box !important;overflow:visible !important;
 background:linear-gradient(135deg,#2563EB,#14B8A6) !important;border-radius:13px !important}
html.ta-sidebar-closed #ta-sidebar-toggle{left:10px !important;top:10px !important}
@media (max-width:768px){
 #ta-sidebar-toggle{left:calc(min(86vw,320px) - 54px) !important;top:10px !important}
 html.ta-sidebar-closed #ta-sidebar-toggle{left:10px !important;top:10px !important}
}
/* Header final (20 Dec: theme toggle removed, logo bigger, sidebar
   button inside menu bar when open / outside when closed). */
.st-key-utility_bar .ta-logo-svg{width:56px !important;height:56px !important;flex:0 0 56px !important}
.st-key-utility_bar .ta-utility-name{font-size:26px !important;font-weight:900 !important;letter-spacing:-.02em !important}
.st-key-utility_bar .ta-utility-tag{font-size:11px !important;letter-spacing:.14em !important}
@media (max-width:430px){.st-key-utility_bar .ta-logo-svg{width:44px !important;height:44px !important;flex-basis:44px !important}
 .st-key-utility_bar .ta-utility-name{font-size:21px !important}}
/* Daily P&L report + download buttons final: download buttons default to
   kind="secondary", whose pale background survived while glass text turned
   white -- white-on-white. Every download button is blue gradient with
   white text, inner text nodes included. */
.stDownloadButton>button,.stDownloadButton>button[kind="secondary"],
.stDownloadButton>button[kind="primary"]{
 background:linear-gradient(120deg,#2563EB,#14B8A6) !important;color:#fff !important;
 border:1px solid rgba(255,255,255,.32) !important;border-radius:12px !important;
 box-shadow:0 8px 22px rgba(37,99,235,.4) !important;min-height:44px !important;
 font-weight:800 !important;opacity:1 !important}
.stDownloadButton>button p,.stDownloadButton>button span,
.stDownloadButton>button div{color:#fff !important}
.stDownloadButton>button:hover{
 background:linear-gradient(120deg,#1D4ED8,#0D9488) !important;color:#fff !important}
.ta-pnl-report{background:linear-gradient(150deg,rgba(23,32,51,.78),rgba(11,18,38,.66)) !important;
 border:1px solid rgba(147,197,253,.28) !important;border-radius:18px !important;
 padding:18px !important;margin:12px 0 !important;
 box-shadow:0 14px 34px rgba(2,6,23,.42),inset 0 1px 0 rgba(255,255,255,.14) !important;
 -webkit-backdrop-filter:blur(16px) saturate(160%);backdrop-filter:blur(16px) saturate(160%)}
.ta-pnl-title{color:#F2F6FF !important;font-size:18px !important;font-weight:800 !important;
 margin-bottom:14px !important}
.ta-pnl-grid{display:grid !important;grid-template-columns:repeat(auto-fit,minmax(150px,1fr)) !important;
 gap:12px !important}
.ta-pnl-card{background:rgba(255,255,255,.06) !important;
 border:1px solid rgba(255,255,255,.14) !important;border-radius:14px !important;
 padding:14px 16px !important}
.ta-pnl-lab{color:#C3CFE3 !important;font-size:12px !important;font-weight:700 !important;
 letter-spacing:.06em !important;text-transform:uppercase !important;margin-bottom:6px !important}
.ta-pnl-val{color:#F2F6FF !important;font-size:22px !important;font-weight:800 !important;
 font-variant-numeric:tabular-nums !important}
.ta-pnl-val.up{color:#34D399 !important}
.ta-pnl-val.down{color:#F87171 !important}
.ta-pnl-val.warn{color:#FBBF24 !important}
@media (max-width:700px){.ta-pnl-grid{grid-template-columns:repeat(2,1fr) !important}}
/* Sweep fixes final (20 Dec live 28-page sweep, 22 pass):
   Journal+Feedback form labels dark-on-dark, Feedback select text
   truncate, Agent Simulation table last column clipped, sidebar
   long labels pill overflow. Ye block sabse aakhir me hai taaki
   purani layers ise daba na sakein. Phone rules bhi saath. */
[data-testid="stMain"] [data-testid="stWidgetLabel"],
[data-testid="stMain"] [data-testid="stWidgetLabel"] p,
[data-testid="stMain"] [data-testid="stWidgetLabel"] label,
[data-testid="stMain"] label[data-testid="stWidgetLabel"],
[data-testid="stForm"] label,[data-testid="stForm"] [data-testid="stWidgetLabel"] p{
 color:#F2F6FF !important;opacity:1 !important;font-weight:600 !important}
[data-testid="stMain"] [data-testid="stSelectbox"] div[data-baseweb="select"]>div{
 min-height:44px !important;height:auto !important;white-space:normal !important}
[data-testid="stMain"] [data-testid="stSelectbox"] div[data-baseweb="select"] span,
[data-testid="stMain"] [data-testid="stSelectbox"] div[data-baseweb="select"] div{
 white-space:normal !important;overflow:visible !important;text-overflow:clip !important;
 line-height:1.35 !important;color:#F2F6FF !important}
[data-testid="stDataFrame"],[data-testid="stTable"]{
 overflow-x:auto !important;max-width:100% !important}
[data-testid="stDataFrame"]>div{min-width:0 !important}
[data-testid="stSidebar"] [data-testid="stPageLink"] a{
 max-width:100% !important;box-sizing:border-box !important;overflow:hidden !important}
[data-testid="stSidebar"] [data-testid="stPageLink"] a p,
[data-testid="stSidebar"] [data-testid="stPageLink"] a span{
 white-space:normal !important;overflow-wrap:anywhere !important;
 text-overflow:clip !important;min-width:0 !important;line-height:1.3 !important}
@media (max-width:768px){
 [data-testid="stMain"] [data-testid="stSelectbox"] div[data-baseweb="select"]>div{min-height:48px !important}
 [data-testid="stDataFrame"]{font-size:13px !important}
}

/* Select/table clip final (20 Dec live recheck after PR #45: raw CSS
   gaya, labels pass, lekin Feedback select abhi bhi "Trading Desk
   (hon..." kata aur Agent table last column values kate).
   Jad: select teen narrow columns me tha aur baseweb value node par
   nowrap/ellipsis jeet raha tha; dataframe container par
   overflow-x:auto glide canvas ko kaat raha tha. Layout page par
   chauda kiya, yahan har select DOM variant par wrap force hai aur
   dataframe apna internal scroll khud sambhalega. */
[data-testid="stMain"] [data-testid="stSelectbox"]{min-width:0 !important}
[data-testid="stMain"] [data-testid="stSelectbox"] div[data-baseweb="select"],
[data-testid="stMain"] [data-testid="stSelectbox"] [role="combobox"]{
 width:100% !important;min-width:0 !important;height:auto !important}
[data-testid="stMain"] [data-testid="stSelectbox"] div[data-baseweb="select"]>div{
 height:auto !important;min-height:44px !important;flex-wrap:wrap !important;
 align-items:center !important;overflow:visible !important}
[data-testid="stMain"] [data-testid="stSelectbox"] div[data-baseweb="select"] div,
[data-testid="stMain"] [data-testid="stSelectbox"] div[data-baseweb="select"] span,
[data-testid="stMain"] [data-testid="stSelectbox"] [role="combobox"] div,
[data-testid="stMain"] [data-testid="stSelectbox"] [role="combobox"] span{
 white-space:normal !important;overflow:visible !important;
 text-overflow:clip !important;overflow-wrap:break-word !important;
 height:auto !important;max-height:none !important;line-height:1.35 !important}
[data-testid="stDataFrame"]{
 overflow-x:visible !important;max-width:100% !important;box-sizing:border-box !important}
[data-testid="stDataFrame"]>div{max-width:100% !important;min-width:0 !important;
 box-sizing:border-box !important}

/* Phone-width audit final (20 Dec code audit): portrait phone par
   non-metric form columns squeeze ho rahe the (sirf metric rows aur
   landscape wrap the), stTable wide hone par body overflow clip se
   last columns unreachable the, code/chart bhi bahar ja sakte the. */
@media (max-width:640px){
 [data-testid="stMain"] [data-testid="stHorizontalBlock"]{
  flex-wrap:wrap !important;row-gap:.6rem !important}
 [data-testid="stMain"] [data-testid="stHorizontalBlock"]>[data-testid="stColumn"]{
  flex:1 1 100% !important;min-width:100% !important}
 [data-testid="stMain"] [data-testid="stHorizontalBlock"]:has([data-testid="stMetric"])>[data-testid="stColumn"]{
  flex:1 1 44% !important;min-width:44% !important}
 [data-testid="stTable"]{display:block !important;overflow-x:auto !important;
  max-width:100% !important;-webkit-overflow-scrolling:touch}
 [data-testid="stCodeBlock"],[data-testid="stMain"] pre{
  overflow-x:auto !important;max-width:100% !important}
 [data-testid="stPlotlyChart"],[data-testid="stVegaLiteChart"],
 [data-testid="stArrowVegaLiteChart"],.vega-embed{
  max-width:100% !important;overflow-x:auto !important}
 [data-testid="stMain"] img{max-width:100% !important;height:auto !important}
}

/* Sidebar labels final (20 Dec testing: desktop par labels truncate).
   Link height auto, label poora wrap, ellipsis kabhi nahi. */
[data-testid="stSidebar"] [data-testid="stPageLink"] a{
 height:auto !important;min-height:46px !important;overflow:visible !important;
 align-items:flex-start !important}
[data-testid="stSidebar"] [data-testid="stPageLink"] a p,
[data-testid="stSidebar"] [data-testid="stPageLink"] a span{
 white-space:normal !important;overflow:visible !important;
 text-overflow:clip !important;overflow-wrap:break-word !important;
 word-break:normal !important;max-width:100% !important;height:auto !important;
 max-height:none !important;line-height:1.35 !important}
</style>
"""

WORKFLOW_STEPS = [
    ("guide", "How TradeALGO Works", "pages/17_How_TradeALGO_Works.py"),
    ("strategy", "Strategy Builder", "pages/10_Strategy_Builder.py"),
    ("ai", "AI Strategy Agent", "pages/20_AI_Strategy_Agent.py"),
    ("backtest", "Backtest", "pages/05_Backtest.py"),
    ("auto", "Auto Tester", "pages/12_Auto_Tester.py"),
    ("reality", "Reality Check", "pages/06_Reality_check.py"),
    ("paper", "Paper Trading", "pages/15_Paper_Trading.py"),
    ("sandbox", "Upstox Sandbox", "pages/13_Upstox_Sandbox.py"),
    ("rehearsal", "Sandbox Rehearsal", "pages/16_Sandbox_Rehearsal.py"),
    ("live", "Live Trading", "pages/11_Live_Trading.py"),
]

def page_link(path: str, label: str, icon: str | None = None, use_container_width: bool = True) -> None:
    """Render an internal link, with an AppTest-safe fallback for unregistered pages."""
    try:
        st.page_link(path, label=label, icon=icon, use_container_width=use_container_width)
    except Exception as exc:
        # Streamlit AppTest can execute a page outside the main navigation registry.
        # Keep the UI testable without changing normal Cloud/local navigation.
        if exc.__class__.__name__ == "StreamlitPageNotFoundError":
            href = path.replace(" ", "%20")
            st.markdown(f'<a href="/{href}" target="_self">{escape(label)}</a>', unsafe_allow_html=True)
        else:
            raise

def safe_switch_page(path: str) -> None:
    """Safely switch page, with an AppTest-safe fallback when called outside navigation registry."""
    try:
        st.switch_page(path)
    except Exception as exc:
        if exc.__class__.__name__ == "StreamlitPageNotFoundError":
            st.session_state["_target_page"] = path
        else:
            raise


def _menu() -> None:
    """Trader-friendly sidebar navigation shared by every page."""
    # dashboard.py is the registered Streamlit entrypoint on Cloud AND locally
    # (run_windows.bat runs `streamlit run dashboard.py`). Trading_Desk.py is
    # NOT a registered page so st.page_link("Trading_Desk.py") throws on Cloud.
    home_page = "dashboard.py"
    with st.sidebar:
        st.markdown(
            f'''<div class="ab-menu-head">
                <div class="ta-sidebar-brand">
                    <span class="ta-sidebar-mark">{_LOGO_SVG}</span>
                    <span class="ta-sidebar-word">Trade<span>ALGO</span></span>
                </div>
                <div class="ta-sidebar-tag">TEST · ANALYZE · IMPROVE</div>
                <div class="ta-guest-label">👤 Guest · Paper account</div>
            </div>''',
            unsafe_allow_html=True,
        )
        sections = [
            ("Start Here", [
                ("🗺️", "How TradeALGO Works", "pages/17_How_TradeALGO_Works.py"),
                ("🧭", "How to Build a Strategy", "pages/18_How_to_Build_a_Strategy.py"),
            ]),
            ("Trade Desk", [
                ("🏠", "Trading Desk", home_page),
                ("🧮", "Position Size", "pages/01_Position_size.py"),
                ("📒", "Journal & Report", "pages/02_Journal_and_report.py"),
            ]),
            ("Practice", [
                ("🎯", "Practice Room", "pages/03_Practice_room.py"),
                ("⏳", "Option Breakeven & Ruin", "pages/04_Option_breakeven_and_ruin.py"),
            ]),
            ("Research", [
                ("📊", "Backtest", "pages/05_Backtest.py"),
                ("🎛️", "Dynamic Options", "pages/24_Dynamic_Options.py"),
                ("🛡️", "Reality Check", "pages/06_Reality_check.py"),
                ("🧪", "Test Lab", "pages/07_Test_lab.py"),
                ("🔎", "Market Research Agent", "pages/09_Market_research_agent.py"),
            ]),
            ("Automation", [
                ("🧠", "Strategy Builder", "pages/10_Strategy_Builder.py"),
                ("🤖", "AI Strategy Agent", "pages/20_AI_Strategy_Agent.py"),
                ("⚙️", "Auto Tester", "pages/12_Auto_Tester.py"),
                ("🔬", "Strategy Scanner", "pages/14_Strategy_Scanner.py"),
                ("📝", "Paper Trading", "pages/15_Paper_Trading.py"),
                ("🎬", "Sandbox Rehearsal", "pages/16_Sandbox_Rehearsal.py"),
                ("🏦", "Upstox Sandbox", "pages/13_Upstox_Sandbox.py"),
                ("📲", "Signal Alerts", "pages/19_Signal_Alerts.py"),
                ("📈", "Live Markets", "pages/22_Live_Markets.py"),
            ]),
            ("More", [
                ("👤", "My Profile", "pages/21_Profile.py"),
                ("💬", "Feedback", "pages/08_Feedback.py"),
            ]),
            # Advanced / execution pages: a plain section like every other
            # group (not an expander card -- the nested border clipped
            # "Agent Simulation Lab" / "Swarm Simulation Lab" at the right).
            ("Advanced", [
                ("⚡", "Tick Engine", "pages/25_Tick_Engine.py"),
                ("🧬", "Agent Simulation Lab", "pages/26_Agent_Simulation_Lab.py"),
                ("🐝", "Swarm Simulation Lab", "pages/27_Swarm_Simulation_Lab.py"),
                ("🔌", "OpenAlgo Execution", "pages/23_OpenAlgo_Execution.py"),
                ("🔒", "Live Trading (locked)", "pages/11_Live_Trading.py"),
            ]),
        ]
        for section, links in sections:
            st.markdown(f'<div class="ab-menu-section">{escape(section)}</div>', unsafe_allow_html=True)
            for icon_, label, path in links:
                page_link(path, label=f"{icon_}  {label}", use_container_width=True)
        st.caption("🔒 Live orders are locked · fake money only")


def is_hinglish() -> bool:
    """Return the user's current UI language preference."""
    return bool(st.session_state.get("tradealgo_hinglish", False))


def language_toggle() -> None:
    """Compact global language switch."""
    current = is_hinglish()
    value = st.toggle(
        "HI",
        value=current,
        key="tradealgo_hinglish",
        help="Switch between English and Hinglish",
    )
    if value != current:
        st.session_state["tradealgo_hinglish"] = value
        st.rerun()


def _toggle_sidebar() -> None:
    """Toggle the custom TradeALGO sidebar visibility."""
    st.session_state["tradealgo_sidebar_open"] = not st.session_state.get(
        "tradealgo_sidebar_open", True
    )


def _apply_theme_from_toggle(key: str) -> None:
    """Apply a theme toggle before Streamlit reruns the app."""
    st.session_state["tradealgo_theme"] = (
        "dark" if st.session_state.get(key, True) else "light"
    )


def theme_toggle() -> None:
    """Compact global dark/light mode switch."""
    current_dark = is_dark_mode()
    st.toggle(
        "Dark",
        value=current_dark,
        key="tradealgo_theme_toggle",
        help="Switch between dark and light mode",
        on_change=_apply_theme_from_toggle,
        args=("tradealgo_theme_toggle",),
    )



def setup(title: str, icon: str = "📈", layout: str = "wide") -> None:
    """First call on every page: page settings, styling, and the password screen if one is set."""
    st.set_page_config(page_title=f"{title} | TradeALGO", page_icon=icon, layout=layout, initial_sidebar_state="expanded")
    st.session_state.setdefault("tradealgo_theme", "dark")
    st.session_state.setdefault("tradealgo_sidebar_open", True)
    st.markdown(CSS, unsafe_allow_html=True)
    # Sidebar visibility is Streamlit-native only. A custom display:none
    # here left phone users with no way to reopen it.
    if not is_dark_mode():
        st.markdown(LIGHT_CSS, unsafe_allow_html=True)
    st.markdown(CANVA_CSS, unsafe_allow_html=True)
    st.markdown(GLASS_CSS, unsafe_allow_html=True)
    _menu()
    _install_sidebar_toggle()
    password_gate()
    # Navigation is the sidebar only (no ☰ Menu button, no back-to-top
    # floating button -- both removed 19 Dec). initial_sidebar_state=
    # "expanded": "auto" left desktop with no sidebar when a collapsed
    # state was persisted; expanded opens it on load at every width and
    # the glass toggle collapses/reopens it (phone included).




def pill(text: str, tone: str = "green") -> str:
    return f'<span class="ab-pill {escape(tone)}">{escape(text)}</span>'


def menu_button() -> None:
    """Kept for API compatibility; renders nothing.

    The ☰ Menu button + drawer were removed (19 Dec): navigation is the
    sidebar only. Keeping the function means a page script running against
    a cached ui module (or vice versa) can never crash on a missing name.
    """
    return None


def header(title: str, subtitle: str = "", mode: Optional[str] = None) -> None:
    """Render a clean utility bar followed by the trading-desk header."""
    pills = [pill("NO LIVE ORDERS", "green")]
    if mode:
        tone = {
            "practice": "amber",
            "backtest": "blue",
            "journal": "green",
            "research": "blue",
        }.get(mode.split(":")[0], "blue")
        pills.insert(0, pill(mode.split(":", 1)[-1].upper(), tone))
    pills.append(pill("HOSTED" if is_hosted() else "LOCAL", "blue"))

    # One consistent horizontal action bar. Nothing is fixed over the page,
    # so it never creates a large empty area or overlaps Streamlit's toolbar.
    # Profile/Feedback are routed through the page_link() wrapper (not raw
    # st.page_link) so they get the same AppTest-safe fallback as every other
    # nav link — a direct st.page_link call here previously broke every
    # single page under Streamlit's AppTest harness (see page_link()'s
    # docstring above), which is also what GitHub Actions CI runs.
    with st.container(
        key="utility_bar",
        horizontal=True,
        vertical_alignment="center",
        horizontal_alignment="left",
        gap="small",
        border=True,
    ):
        st.markdown(
            f'''<div class="ta-utility-brand" aria-label="TradeALGO">
                {_LOGO_SVG}
                <div class="ta-utility-wordmark">
                    <div class="ta-utility-name">Trade<span>ALGO</span></div>
                    <div class="ta-utility-tag">GUEST · PAPER ACCOUNT</div>
                </div>
            </div>''',
            unsafe_allow_html=True,
        )

    with st.container(key="desk_header"):
        st.markdown(
            f'<div class="ab-pills" style="justify-content:flex-end">{"".join(pills)}</div>',
            unsafe_allow_html=True,
        )

        st.markdown(f"## {title}")
        if subtitle:
            st.caption(subtitle)



def ticker(items: Iterable) -> None:
    """A strip of live-style numbers. Each item is (label, value, tone) with tone 'up', 'down', 'warn' or None."""
    cells = "".join(
        f'<div><div class="lab">{escape(str(label))}</div>'
        f'<div class="val {escape(tone or "")}">{escape(str(value))}</div></div>'
        for label, value, tone in items)
    st.markdown(f'<div class="ab-strip">{cells}</div>', unsafe_allow_html=True)


def card(title: str, body: str, icon: str = "") -> str:
    return f'<div class="ab-card"><h4>{escape(icon)} {escape(title)}</h4><p>{escape(body)}</p></div>'


def check_row(status: str, title: str, detail: str) -> None:
    """One audit-style line with a coloured status pill."""
    tone = {"PASS": "green", "WARN": "amber", "FAIL": "red", "SKIP": "blue"}.get(status, "blue")
    st.markdown(f'<div class="ab-check">{pill(status, tone)}<div class="txt"><b>{escape(title)}</b> '
                f'<span style="display:block">{escape(detail)}</span></div></div>', unsafe_allow_html=True)


def tone(value: float) -> str:
    return "up" if value > 0 else ("down" if value < 0 else "")


def inr(value: float, sign: bool = False) -> str:
    """Rupees with Indian-style thousands? Plain thousands separators keep it simple and unambiguous."""
    prefix = "+" if sign and value > 0 else ""
    return f"{prefix}₹{value:,.0f}" if value >= 0 else f"-₹{abs(value):,.0f}"


def show_chart(chart) -> None:
    """Draw an Altair chart full width, on any Streamlit version."""
    if chart is None:
        st.caption("Nothing to draw yet.")
        return
    try:
        st.altair_chart(chart, width="stretch")
    except TypeError:                                   # older Streamlit
        st.altair_chart(chart, use_container_width=True)


def show_table(frame, **kwargs) -> None:
    try:
        st.dataframe(frame, width="stretch", **kwargs)
    except TypeError:
        st.dataframe(frame, use_container_width=True, **kwargs)



def workflow_nav(current_key: str, complete: bool = False) -> None:
    """Render the workflow as large, horizontally scrollable navigation cards."""
    index = next((i for i, item in enumerate(WORKFLOW_STEPS) if item[0] == current_key), 0)
    total = len(WORKFLOW_STEPS)
    # Fixed-width buttons inside a no-wrap horizontal container preserve the
    # large workflow-card appearance while allowing sideways scrolling.
    with st.container(
        horizontal=True,
        wrap=False,
        horizontal_alignment="left",
        gap="small",
        border=True,
    ):
        workflow_icons = ["🗺️", "🧠", "🤖", "📊", "🧪", "🛡️", "📝", "🏦", "🎬", "🚀"]
        for i, (_, name, path) in enumerate(WORKFLOW_STEPS):
            label = f"{workflow_icons[i]}\nSTEP {i+1:02d}\n{name}"
            if st.button(
                label,
                key=f"workflow_step_{i}",
                disabled=(i == index),
                type="primary" if i == index else "secondary",
                width=170,
            ):
                safe_switch_page(path)

    st.caption(
        f"Step {index+1} of {total} · scroll sideways to see all steps · "
        "click any step to open its page"
    )

    prev_step = WORKFLOW_STEPS[index - 1] if index > 0 else None
    next_step = WORKFLOW_STEPS[index + 1] if index < total - 1 else None
    left, right = st.columns(2)
    with left:
        if prev_step:
            if st.button(
                f"⬅️  Previous: {prev_step[1]}",
                key=f"workflow_prev_{current_key}",
                width="stretch",
            ):
                safe_switch_page(prev_step[2])
    with right:
        if next_step:
            if st.button(
                f"Next: {next_step[1]}  ➡️",
                key=f"workflow_next_{current_key}",
                width="stretch",
            ):
                safe_switch_page(next_step[2])
        else:
            st.success("✅ Workflow complete — you have reached Live Trading.")

def footer_note(text: str = "Practice and research tool. Not advice. Paper and sandbox only \u2014 live orders are locked, and broker keys are never shown in the app.") -> None:
    st.markdown(f'<p style="color:#8B98A9;font-size:.85rem;line-height:1.5;margin-top:2rem">{escape(text)} &nbsp;·&nbsp; algobot v{escape(__version__)}</p>',
                unsafe_allow_html=True)
