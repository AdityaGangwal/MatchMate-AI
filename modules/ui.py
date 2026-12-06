"""All HTML/CSS for the Dream11-style match screen. (Inspired by fantasy-app live match screens;
no official logos or assets are used.) Every function returns a single-line HTML string."""
import html
import streamlit as st

CSS = """<style>
header[data-testid="stHeader"]{display:none}
.block-container{padding-top:0.6rem;max-width:1250px}
.mm-bar{background:linear-gradient(90deg,#B3121C,#D11F2A);color:#fff;border-radius:14px;padding:12px 18px;display:flex;justify-content:space-between;align-items:center;margin-bottom:10px}
.mm-bar b{font-size:20px;letter-spacing:.2px}.mm-bar span{font-size:12px;opacity:.9}
.mm-hero{background:linear-gradient(160deg,#1B1D2A,#2A2E45);color:#fff;border-radius:16px;padding:16px 18px}
.mm-meta{font-size:12px;color:#c9cce0;display:flex;gap:10px;align-items:center;flex-wrap:wrap}
.mm-live{background:#D11F2A;color:#fff;border-radius:6px;padding:2px 8px;font-weight:700;font-size:11px;animation:pulse 1.6s infinite}
@keyframes pulse{50%{opacity:.55}}
@media (prefers-reduced-motion:reduce){.mm-live{animation:none}}
.mm-teams{display:flex;justify-content:space-between;align-items:center;margin:14px 0 8px;gap:8px}
.mm-team{display:flex;align-items:center;gap:12px}.mm-team.r{flex-direction:row-reverse;text-align:right}
.mm-badge{width:46px;height:46px;border-radius:50%;display:grid;place-items:center;font-weight:800;font-size:13px;color:#fff}
.mm-badge.a{background:#1b6fd1}.mm-badge.b{background:#f0b429;color:#1B1D2A}
.mm-tn{font-size:13px;color:#c9cce0}.mm-big{font-size:38px;font-weight:800;line-height:1.05}.mm-big.dim{opacity:.6;font-size:28px}
.mm-ov{font-size:13px;color:#c9cce0}
.mm-need{background:#ffffff14;border-radius:10px;padding:8px 12px;font-size:15px;margin:8px 0;font-weight:600}
.mm-prob{margin-top:6px;font-size:12px;color:#c9cce0}
.mm-probbar{height:8px;border-radius:6px;background:#f0b429;overflow:hidden;margin:4px 0}
.mm-probbar i{display:block;height:100%;background:#2ecc71}
.mm-card{background:#fff;border-radius:14px;padding:12px 14px;margin-top:10px;border:1px solid #e6e8f0}
.mm-h{font-weight:700;font-size:14px;margin-bottom:6px;color:#1B1D2A}
.mm-over{display:flex;gap:8px;flex-wrap:wrap}
.mm-ball{width:34px;height:34px;border-radius:50%;display:grid;place-items:center;font-weight:700;font-size:14px;border:2px solid #d5d8e5;color:#5b5f78;background:#fff}
.mm-ball.f{border-color:#2ecc71;color:#1b8f4d;background:#eafaf1}.mm-ball.s{border-color:#f0b429;color:#9a6b00;background:#fff6dc}
.mm-ball.w{background:#D11F2A;border-color:#D11F2A;color:#fff}
table.mm-t{width:100%;border-collapse:collapse;font-size:14px}
table.mm-t th{text-align:right;color:#6b6f86;font-weight:600;font-size:12px;padding:4px 6px;border-bottom:1px solid #eceef5}
table.mm-t td{text-align:right;padding:6px;border-bottom:1px solid #f1f2f8}
table.mm-t th:first-child,table.mm-t td:first-child{text-align:left}
.mm-st{color:#D11F2A;font-weight:700}
.mm-com{display:flex;gap:10px;padding:8px 0;border-bottom:1px solid #f1f2f8;font-size:14px}
.mm-com .l{min-width:40px;font-weight:700;color:#6b6f86}
.mm-alert{background:#fff6dc;border-left:4px solid #f0b429;border-radius:8px;padding:10px 12px;margin-top:10px;font-size:14px}
.mm-chat-h{background:#1B1D2A;color:#fff;border-radius:14px 14px 0 0;padding:10px 14px;display:flex;justify-content:space-between;align-items:center}
.mm-chat-h small{color:#9fe3b7}
.mm-src{font-size:12px;color:#5b5f78}
.stButton>button{border-radius:999px}
.mm-stage{position:relative;border-radius:16px;overflow:hidden;aspect-ratio:16/8;min-height:230px;background:radial-gradient(ellipse at 50% 130%,#37a05a 0%,#1d6038 42%,#0b2616 100%);color:#fff}
.mm-stage:before{content:"";position:absolute;left:50%;top:32%;width:16%;height:60%;transform:translateX(-50%) perspective(300px) rotateX(38deg);background:linear-gradient(#d9c58f,#c4ae73);border-radius:4px;opacity:.55}
.mm-stage-top{position:absolute;top:10px;left:12px;right:12px;display:flex;justify-content:space-between;gap:8px;font-size:12px;align-items:center;flex-wrap:wrap;z-index:2}
.mm-chip{background:#0009;border-radius:999px;padding:3px 10px}
.mm-play{position:absolute;left:50%;top:44%;transform:translate(-50%,-50%);width:58px;height:58px;border-radius:50%;background:#ffffff26;display:grid;place-items:center;font-size:24px;border:2px solid #ffffff80}
.mm-bug{position:absolute;left:12px;bottom:44px;background:#1B1D2Aee;border-left:5px solid #D11F2A;border-radius:6px;padding:6px 12px;font-size:15px;display:flex;gap:10px;align-items:baseline;flex-wrap:wrap;z-index:2}
.mm-bug span{color:#c9cce0;font-size:12px}.mm-bug em{font-style:normal;color:#f0b429;font-size:13px;font-weight:600}
.mm-ticker{position:absolute;left:0;right:0;bottom:0;background:#000a;padding:8px 14px;font-size:13px;z-index:2}
.mm-insight{background:linear-gradient(135deg,#fff6dc,#fff);border:1px solid #f0d58a;border-left:5px solid #D11F2A;border-radius:12px;padding:10px 12px;margin:8px 0;font-size:14px}
.mm-insight small{color:#9a6b00;font-weight:700;letter-spacing:.4px}.mm-insight h4{margin:2px 0 4px;font-size:16px}
.mm-note{font-size:11px;color:#9fa3bd;margin-top:2px}
.mm-ping{display:inline-block;width:8px;height:8px;border-radius:50%;background:#2ecc71;margin-right:6px}
[data-testid="stChatMessage"]{border-radius:14px;padding:.55rem .8rem;margin-bottom:.4rem;background:#f4f5fa}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]){background:#ffe9ea}
.mm-rail-h{font-size:12px;color:#6b6f86;margin:6px 0 2px}
</style>"""


def inject_css():
    st.markdown(CSS, unsafe_allow_html=True)


def e(x):
    return html.escape(str(x))


def topbar():
    return ('<div class="mm-bar"><b>🏏 MatchMate AI</b><span>Fantasy live match centre · prototype · '
            'simulated data, fictional players</span></div>')


def hero(m, d):
    fi = m["first_innings"]
    need = (f"{m['batting_team']} need {d['runs_needed']} runs in {d['balls_left']} balls"
            if not d["result"] else d["result"])
    return (
        '<div class="mm-hero">'
        f'<div class="mm-meta"><span class="mm-live">LIVE</span><span>{e(m["title"])}</span><span>{e(m["venue"])}</span></div>'
        '<div class="mm-teams">'
        f'<div class="mm-team"><div class="mm-badge a">{e(m["batting_short"])}</div><div>'
        f'<div class="mm-tn">{e(m["batting_team"])}</div><div class="mm-big">{e(d["score"])}</div>'
        f'<div class="mm-ov">{e(d["overs"])} ov · target {m["target"]}</div></div></div>'
        f'<div class="mm-team r"><div class="mm-badge b">{e(m["bowling_short"])}</div><div>'
        f'<div class="mm-tn">{e(m["bowling_team"])}</div><div class="mm-big dim">{e(fi["score"])}</div>'
        f'<div class="mm-ov">{e(fi["overs"])} ov</div></div></div></div>'
        f'<div class="mm-need">{e(need)}</div>'
        f'<div class="mm-prob">Win chance (indicative): {e(m["batting_short"])} {d["win_prob"]}% · {e(m["bowling_short"])} {100 - d["win_prob"]}%'
        f'<div class="mm-probbar"><i style="width:{d["win_prob"]}%"></i></div>'
        '<div class="mm-note">Indicative estimate: compares the required rate with a rate based on wickets in hand. Not a trained prediction model.</div></div></div>')


def over_tracker(m):
    n = m["balls"] % 6 or (6 if m["balls"] else 0)
    ev = m["events"][-n:] if n else []
    # when the over just finished and no new events exist, show nothing special
    balls = "".join(
        f'<span class="mm-ball {"w" if x["o"]=="W" else "s" if x["o"]=="6" else "f" if x["o"]=="4" else ""}">{e(x["o"])}</span>'
        for x in ev) or '<span class="mm-src">Press “Next ball” to start the over</span>'
    return f'<div class="mm-card"><div class="mm-h">This over</div><div class="mm-over">{balls}</div></div>'


def _sr(r, b):
    return f"{(r * 100 / b):.0f}" if b else "-"


def batters_table(m, d):
    rows = "".join(
        f'<tr><td>{"<span class=mm-st>●</span> " if i == m["striker"] else ""}{e(b["name"])}</td>'
        f'<td><b>{b["runs"]}</b></td><td>{b["balls"]}</td><td>{b["fours"]}</td><td>{b["sixes"]}</td><td>{_sr(b["runs"], b["balls"])}</td></tr>'
        for i, b in enumerate(m["batters"]))
    bw = d["bowler"]
    ov = f'{bw["balls"] // 6}.{bw["balls"] % 6}'
    return ('<div class="mm-card"><div class="mm-h">At the crease</div><table class="mm-t"><tr><th>Batter</th><th>R</th><th>B</th><th>4s</th><th>6s</th><th>SR</th></tr>'
            f'{rows}</table><div class="mm-src" style="margin-top:8px">Bowling: <b>{e(bw["name"])}</b> ({e(bw["type"])}) · '
            f'spell {ov} ov, {bw["runs"]} runs, {bw["wkts"]} wkt</div></div>')


def full_scorecard(m):
    out = "".join(f'<tr><td>{e(o["name"])}</td><td>{o["runs"]}</td><td>{o["balls"]}</td><td>out</td></tr>' for o in m["out"])
    cur = "".join(f'<tr><td>{e(b["name"])}</td><td>{b["runs"]}</td><td>{b["balls"]}</td><td>not out</td></tr>' for b in m["batters"])
    bw = "".join(f'<tr><td>{e(b["name"])} <span class="mm-src">({e(b["type"])})</span></td><td>{b["balls"] // 6}.{b["balls"] % 6}</td><td>{b["runs"]}</td><td>{b["wkts"]}</td></tr>' for b in m["bowlers"])
    return ('<div class="mm-card"><div class="mm-h">Batting</div><table class="mm-t"><tr><th>Batter</th><th>R</th><th>B</th><th></th></tr>'
            f'{out}{cur}</table></div><div class="mm-card"><div class="mm-h">Bowling (since simulation start)</div>'
            f'<table class="mm-t"><tr><th>Bowler</th><th>O</th><th>R</th><th>W</th></tr>{bw}</table></div>')


def commentary(m):
    if not m["events"]:
        return '<div class="mm-card"><span class="mm-src">No balls yet. Use the controls to start the simulation.</span></div>'
    rows = "".join(f'<div class="mm-com"><span class="l">{e(x["label"])}</span><span>{e(x["text"])}</span></div>' for x in reversed(m["events"][-25:]))
    return f'<div class="mm-card">{rows}</div>'



def insight_card(i):
    return (f'<div class="mm-insight"><small>🔔 MATCHMATE INSIGHT</small><h4>{e(i["title"])}</h4>{e(i["body"])}'
            f'<br><b>Why it matters:</b> {e(i["why"])}</div>')


def chat_header(status):
    return f'<div class="mm-chat-h"><b><span class="mm-ping"></span>MatchMate · live companion</b><small>AI: {e(status)}</small></div>'


def stage(m, d, rail_open):
    last = m["events"][-1] if m["events"] else None
    tick = f'{last["label"]}  {last["text"]}' if last else "Press Next ball to start the simulation"
    need = d["result"] or f'Need {d["runs_needed"]} off {d["balls_left"]}'
    rail = "💬 Companion open" if rail_open else "💬 Companion closed"
    return ('<div class="mm-stage"><div class="mm-stage-top"><span class="mm-live">LIVE</span>'
            '<span class="mm-chip">Simulated broadcast · placeholder for the live video player</span>'
            f'<span class="mm-chip">{rail}</span></div><div class="mm-play">▶</div>'
            f'<div class="mm-bug"><b>{e(m["batting_short"])}</b> {e(d["score"])} <span>{e(d["overs"])} ov · target {m["target"]}</span><em>{e(need)}</em></div>'
            f'<div class="mm-ticker">{e(tick)}</div></div>')
