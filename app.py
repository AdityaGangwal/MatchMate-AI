import streamlit as st

from modules import match_context as mc
from modules import ui
from modules.ai_engine import ai_status, answer
from modules.rag import Retriever

st.set_page_config(page_title="MatchMate AI · Live match", page_icon="🏏", layout="wide")
ui.inject_css()


@st.cache_resource
def get_retriever():
    return Retriever()


ret = get_retriever()


def init():
    m = mc.load_match()
    st.session_state.match = m
    st.session_state.chat = []
    st.session_state.snapshot = mc.derive(m)
    st.session_state.cursor = 0
    st.session_state.insight = None
    st.session_state.pending = None


if "match" not in st.session_state:
    init()


def step(outcome=None):
    m = st.session_state.match
    if mc.is_over(m):
        return
    if outcome is None:
        script = m["script"]
        outcome = script[st.session_state.cursor % len(script)]
        st.session_state.cursor += 1
    before = mc.derive(m)
    new = mc.apply_ball(m, outcome)
    st.session_state.match = new
    # Proactive insight: plain Python, exact numbers, no LLM call per ball
    st.session_state.insight = mc.insight(before, mc.derive(new), outcome, new)


def ask(q):
    st.session_state.pending = q


m = st.session_state.match
d = mc.derive(m)

st.markdown(ui.topbar(), unsafe_allow_html=True)
_, tg = st.columns([3, 1.3])
rail_open = tg.toggle("✨ Open MatchMate companion", value=True, key="rail")

if rail_open:
    left, right = st.columns([1.7, 1], gap="medium")
else:
    left, right = st.container(), None

# ---------------- LEFT: video + match centre ----------------
with left:
    st.markdown(ui.stage(m, d, rail_open), unsafe_allow_html=True)
    done = mc.is_over(m)
    st.caption("Match simulation controls (stand-in for a live data feed)")
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.button("Next ball", on_click=step, disabled=done, type="primary", use_container_width=True)
    c2.button("Four", on_click=step, args=("4",), disabled=done, use_container_width=True)
    c3.button("Six", on_click=step, args=("6",), disabled=done, use_container_width=True)
    c4.button("Wicket", on_click=step, args=("W",), disabled=done, use_container_width=True)
    c5.button("Reset", on_click=init, use_container_width=True)
    t_live, t_card, t_com = st.tabs(["Match centre", "Scorecard", "Commentary"])
    with t_live:
        st.markdown(ui.hero(m, d) + ui.over_tracker(m) + ui.batters_table(m, d), unsafe_allow_html=True)
    with t_card:
        st.markdown(ui.full_scorecard(m), unsafe_allow_html=True)
    with t_com:
        st.markdown(ui.commentary(m), unsafe_allow_html=True)
    if not rail_open:
        st.info("The live companion is closed. Switch on “Open MatchMate companion” to ask questions beside the video.")

# ---------------- RIGHT: live companion rail ----------------
if right is not None:
    with right:
        st.markdown(ui.chat_header(ai_status()), unsafe_allow_html=True)
        ins = st.session_state.insight
        if ins:
            st.markdown(ui.insight_card(ins), unsafe_allow_html=True)
            st.button(ins["q"], key="insight_btn", on_click=ask, args=(ins["q"],), use_container_width=True)
        c_a, c_b = st.columns([2.2, 1])
        mode = c_a.radio("Explain like I'm a…", ["Beginner", "Expert"], horizontal=True, key="mode")
        dev = c_b.toggle("Dev view", key="dev", help="Show source files and similarity scores")

        box = st.container(height=360, border=True)          # messages live here (filled below)

        st.markdown('<div class="mm-rail-h">Suggested questions</div>', unsafe_allow_html=True)
        for i, sq in enumerate(mc.suggestions(d, m["events"])):
            st.button(sq, key=f"chip{i}", on_click=ask, args=(sq,), use_container_width=True)
        prompt = st.chat_input("Ask about this match…")       # sits directly under the messages

        q = st.session_state.pending or prompt
        st.session_state.pending = None
        if q:
            chunks = ret.search(q, k=4) or ret.search(f"{q} {d['phase']}", k=4)
            changes = mc.describe_changes(st.session_state.snapshot, d, m["events"][-3:])
            with st.spinner("Thinking…"):
                text, engine, note = answer(q, m, d, changes, chunks, mode, st.session_state.chat)
            st.session_state.ai_note = note if engine == "offline" else None
            facts = (f"{d['score']} after {d['overs']} ov · need {d['runs_needed']} off {d['balls_left']} · "
                     f"RRR {d['rrr']} · CRR {d['crr']} · win chance {d['win_prob']}% (indicative)")
            st.session_state.chat += [
                {"role": "user", "content": q},
                {"role": "assistant", "content": text, "sources": chunks[:3], "facts": facts, "engine": engine}]
            st.session_state.snapshot = d
            st.rerun()

        with box:
            if not st.session_state.chat:
                st.info("Watching the match is easy. Understanding everything in it isn't. "
                        "Tap a suggested question or type your own below.")
            for msg in st.session_state.chat:
                with st.chat_message(msg["role"]):
                    st.markdown(msg["content"])
                    if msg["role"] == "assistant":
                        with st.expander("📚 What this answer is based on"):
                            for s in msg["sources"]:
                                extra = f" · `{s['source']}.txt` · similarity {s['score']}" if dev else ""
                                st.caption(f"**{s['label']}**{extra}: {s['text'][:200]}…")
                            if not msg["sources"]:
                                st.caption("No knowledge guide matched this question.")
                            st.caption("**Match score data:** " + msg["facts"] + (f" · answered by: {msg['engine']}" if dev else ""))
