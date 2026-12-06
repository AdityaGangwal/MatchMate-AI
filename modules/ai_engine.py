"""Builds the prompt (match facts + retrieved knowledge + question) and calls Gemini.
Answers always follow three parts: What happened / Why it matters / What to watch next.
If Gemini is unavailable the app tells the user why and uses a question-aware offline answer
built from the same retrieved chunks and match facts."""
import math
import os
import re
import time
from pathlib import Path

try:
    from dotenv import load_dotenv
    # Always read the .env in the project folder, and override any stale terminal value
    load_dotenv(Path(__file__).resolve().parent.parent / ".env", override=True)
except Exception:
    pass

from . import match_context as mc

DEFAULT_MODEL = "gemini-4-hydrogen"

STYLES = {
    "Beginner": "very simple language, no jargon; define any cricket term you use, as if explaining to a friend new to cricket",
    "Expert": "tactical and statistical depth; assume the fan knows cricket well",
}

SYSTEM = """You are MatchMate, a live cricket companion shown beside the video in a fantasy sports app.
- Answer the fan's actual question. Do not repeat generic text.
- For any number about this match, use ONLY the MATCH FACTS. Never calculate or invent stats.
- Use KNOWLEDGE for concepts and tactics. If it does not cover the question, say so briefly.
- If asked about live weather, a live pitch report or news that is not in MATCH FACTS, say that this simulated
  match has no such feed, then share what MATCH FACTS and KNOWLEDGE do say about pitch and dew.
- If CHANGES SINCE LAST QUESTION shows a change, lead with it.
- For WHY questions about a decision (captain's choice, bowling change, field setting) you cannot know the real reason.
  Say so briefly, then give likely reasons based on typical cricket practice and the conditions, using words like
  "likely", "typically" or "one possible reason". Never state a captain's intent as fact.
- Style: {style}.
- Reply in EXACTLY this format, one or two short sentences per part, 100 words max in total:
**What happened:** ...

**Why it matters:** ...

**What to watch next:** ..."""


def _model():
    return (os.getenv("GEMINI_MODEL") or "").strip() or DEFAULT_MODEL


def _key():
    key = os.getenv("GEMINI_API_KEY")
    if key and key.strip():
        return key.strip()
    try:
        import streamlit as st
        k = st.secrets.get("GEMINI_API_KEY")
        return k.strip() if k else None
    except Exception:
        return None


def ai_status():
    return f"Gemini ({_model()})" if _key() else "Offline demo mode (no API key)"


# ---------------- question understanding (used by the offline path) ----------------
STOP = set("the a an is are of to and in on for what why how does do this that it be can i me my you we".split())
SPECULATIVE = ("why did", "why was", "why has", "why is the captain", "captain", "chose", "choose", "decision", "introduced")


def _tok(t):
    return [w[:-1] if len(w) > 3 and w.endswith("s") else w for w in re.findall(r"[a-z]+", t.lower()) if w not in STOP]


def is_speculative(question):
    q = question.lower()
    return any(k in q for k in SPECULATIVE)


def detect_intent(question):
    s = question.lower()
    if any(k in s for k in ("weather", "rain", "forecast", "temperature", "humid", "wind")):
        return "weather"
    if is_speculative(s):
        return "decision"
    if any(k in s for k in ("win chance", "chance", "probab", "who will win", "who wins", "winning")):
        return "winchance"
    if any(k in s for k in ("who is batting", "who's batting", "who is bowling", "who's bowling", "at the crease", "current bowler", "striker")):
        return "players"
    if any(k in s for k in ("pitch", "dew", "surface", "conditions")):
        return "conditions"
    if any(k in s for k in ("what's the score", "what is the score", "score now", "how many runs", "balls left", "runs needed", "where do we stand")):
        return "score"
    return "concept"


def _best_sentences(chunks, question, n=2):
    """Pick the n sentences (across retrieved chunks) that overlap most with the question."""
    if not chunks:
        return None, None
    qt = set(_tok(question))
    cands = []
    for rank, c in enumerate(chunks):
        for si, sent in enumerate(re.split(r"(?<=[.!?])\s+", c["text"].strip())):
            cands.append((len(qt & set(_tok(sent))), -rank, -si, sent, c["source"]))
    cands.sort(reverse=True)
    top = cands[:n] if cands[0][0] > 0 else [x for x in cands if x[1] == 0][-n:][::-1] or cands[:n]
    top = sorted(top, key=lambda x: (-x[1], -x[2]))
    return " ".join(x[3] for x in top), top[0][4]


WATCH = {
    "run_rates": lambda d: f"Compare the two rates: at {d['rrr']} needed against {d['crr']} scored, the chase only stays alive if the batters speed up.",
    "phases": lambda d: f"An over of {math.ceil(d['rrr'])} or more keeps the chase on track; a single-figure over would hurt.",
    "dew": lambda d: "Watch whether bowlers keep losing grip on the wet ball; if yorkers start missing, batters gain.",
    "pitch_conditions": lambda d: "Watch whether the ball turns or grips off the surface; slow pitches reward singles as much as sixes.",
    "bowling_tactics": lambda d: "Watch for yorkers, slower balls and wide lines; the bowler wants to stop the batters getting under the ball.",
    "batting_tactics": lambda d: f"Watch whether the set batter keeps the strike while the new batter settles; {d['wickets_in_hand']} wickets are left to play with.",
    "field_placements": lambda d: "Watch where the deep fielders stand; the captain will move them after every boundary.",
    "rules": lambda d: "Watch for wides and no-balls, since each one gives the batting side an extra run and a free hit may follow.",
    "fantasy_tips": lambda d: "Watch who is set at the crease and who bowls the last overs; both change fantasy value quickly.",
    "cricket_basics": lambda d: f"Keep an eye on the balls left: {d['balls_left']} remain, so every ball counts.",
}


def watch_next(d, source=None):
    if d["result"]:
        return "The match is over. Reset the simulation to run the chase again."
    if source in WATCH:
        return WATCH[source](d)
    if d["rrr"] >= 12:
        return f"Look for a boundary in the next over. At {d['rrr']} an over, every dot ball hurts."
    if d["rrr"] <= 8:
        return "The chase looks controlled, so the key thing to watch is wickets rather than runs."
    return "Watch the balance between singles and boundaries, and whether the set batter stays in."


def offline_answer(d, chunks, mode, changes, question="", match=None):
    intent = detect_intent(question)
    changed = not changes.startswith("No change")
    facts = (f"{d['score']} after {d['overs']} overs: {d['runs_needed']} needed from {d['balls_left']} balls "
             f"(required rate {d['rrr']} vs current {d['crr']}), {d['wickets_in_hand']} wickets in hand.")
    why, source = _best_sentences(chunks, question)
    watch = None

    if intent == "weather":
        cond = f" The match data records: pitch {match['pitch'].lower()}; {match['dew'].lower()}." if match else ""
        happened = "This is a simulated match, so there is no live weather feed here; a real product would get it from a weather service." + cond
        why = why or "Weather matters mostly through dew and rain, which change how the ball behaves."
        watch = WATCH["dew"](d)
    elif intent == "conditions" and match:
        happened = f"For this match the data says: pitch is {match['pitch'].lower()}; {match['dew'].lower()} at {match['venue']}."
    elif intent == "players" and match:
        bt = " and ".join(f"{b['name']} {b['runs']}({b['balls']})" for b in match["batters"])
        happened = f"At the crease: {bt}. Bowling: {d['bowler']['name']} ({d['bowler']['type']})."
        why = "The batter on strike and the bowler's style decide which shots are on and which are risky."
        watch = "Watch whether the set batter keeps the strike and how the bowler changes pace."
    elif intent == "winchance":
        other = match["bowling_team"] if match else "the fielding side"
        happened = f"Indicative win chance: {match['batting_team'] if match else 'batting side'} {d['win_prob']}%, {other} {100 - d['win_prob']}%."
        why = mc.WIN_NOTE
        watch = "Watch the next boundary or wicket: either one moves this estimate noticeably."
    elif intent == "score":
        happened = facts
    elif changed:
        happened = changes.split(" Recent:")[0]
    else:
        happened = f"Right now: {d['runs_needed']} needed from {d['balls_left']} balls (required rate {d['rrr']} vs current {d['crr']})."

    if mode == "Expert":
        happened += f" Phase: {d['phase']}. Indicative win chance {d['win_prob']}%."
    if not why:
        why = ("I don't have notes on that yet. I can explain run rates, pitch and dew, wickets, bowling and batting tactics, "
               "field placements and the basic rules.")
    if intent == "decision":
        why = "We can't know the captain's real reason, but a likely one is this: " + why
    watch = watch or watch_next(d, source)
    return f"**What happened:** {happened}\n\n**Why it matters:** {why}\n\n**What to watch next:** {watch}"


def answer(question, match, d, changes, chunks, mode, history):
    """Returns (text, engine, note). engine is 'gemini' or 'offline'; note explains why Gemini was not used."""
    key = _key()
    if not key:
        return offline_answer(d, chunks, mode, changes, question, match), "offline", "No GEMINI_API_KEY found (add it to .env or Streamlit secrets)."
    knowledge = "\n\n".join(f"[{c['label']}] {c['text']}" for c in chunks) or "No relevant knowledge found."
    hist = "\n".join(f"{m['role']}: {m['content']}" for m in history[-4:])
    prompt = (f"MATCH FACTS:\n{mc.context_text(match)}\n\nCHANGES SINCE LAST QUESTION:\n{changes}\n\n"
              f"KNOWLEDGE:\n{knowledge}\n\nRECENT CHAT:\n{hist}\n\nQUESTION: {question}")
    # note = None
    # models = [m for m in (_model(), (os.getenv("GEMINI_FALLBACK_MODEL") or "").strip()) if m]
    # for model in models:
    #     for attempt in range(3):  # short outages (503 / 429) are usually gone in a second or two
    #         try:
    #             from google import genai
    #             from google.genai import types
    #             client = genai.Client(api_key=key)  # keep a reference so the client is not closed early
    #             r = client.models.generate_content(
    #                 model=model, contents=prompt,
    #                 config=types.GenerateContentConfig(system_instruction=SYSTEM.format(style=STYLES[mode]), temperature=0.3))
    #             if r.text:
    #                 return r.text, "gemini", None
    #             note = "Gemini returned an empty answer."
    #             break
    #         except Exception as ex:
    #             note = f"{type(ex).__name__}: {str(ex)[:180]} (model: {model})"
    #             busy = any(t in str(ex) for t in ("503", "UNAVAILABLE", "429", "RESOURCE_EXHAUSTED", "overloaded"))
    #             if busy and attempt < 2:
    #                 time.sleep(1.5 * (attempt + 1))
    #                 continue
    #             break
    # return offline_answer(d, chunks, mode, changes, question, match), "offline", note

    note = None
    model = _model()

    for attempt in range(2):
        try:
            from google import genai
            from google.genai import types

            client = genai.Client(
                api_key=key,
                http_options=types.HttpOptions(timeout=5000)
            )

            try:
                r = client.models.generate_content(
                    model=model,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        system_instruction=SYSTEM.format(
                            style=STYLES[mode]
                        ),
                        temperature=0.3
                    )
                )

                if r.text:
                    return r.text, "gemini", None

                note = "Gemini returned an empty answer."
                break

            finally:
                client.close()

        except Exception as ex:
            note = f"{type(ex).__name__}: {str(ex)[:180]}"

            busy = any(
                t in str(ex)
                for t in (
                    "503", "UNAVAILABLE", "429",
                    "RESOURCE_EXHAUSTED", "overloaded"
                )
            )

            if busy and attempt == 0:
                time.sleep(1)
                continue

            break

    return offline_answer(
        d, chunks, mode, changes, question, match
    ), "offline", note
