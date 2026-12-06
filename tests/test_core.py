"""Run with:  python tests/test_core.py   (no pytest needed)"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from modules import match_context as mc
from modules.rag import Retriever

m = mc.load_match()
d = mc.derive(m)
assert d["runs_needed"] == 44 and d["balls_left"] == 22 and d["rrr"] == 12.0, d
assert d["overs"] == "16.2"

m2 = mc.apply_ball(m, "6")
assert m2["runs"] == 148 and m2["balls"] == 99 and m["runs"] == 142  # original not mutated
m3 = mc.apply_ball(m2, "W")
assert m3["wickets"] == 5 and m3["batters"][m3["striker"]]["name"] == "Neel Prasad"

s = m
for o in m["script"] * 3:
    s = mc.apply_ball(s, o)
assert mc.is_over(s) and mc.derive(s)["result"]

r = Retriever()
assert r.search("how does dew affect bowling")[0]["source"] == "dew"
assert r.search("what does required run rate mean")[0]["source"] == "run_rates"
assert r.search("what is a free hit")[0]["source"] == "rules"
print("All core tests passed")

# --- v2: insight cards, structured answers, readable labels ---
from modules.ai_engine import offline_answer
b = mc.derive(m); mw = mc.apply_ball(m, "W"); a = mc.derive(mw)
ins = mc.insight(b, a, "W", mw)
assert ins and "Kabir" not in ins["body"] and "Arjun Rao" in ins["body"] and "43" not in ins["body"] and "21 balls" in ins["body"], ins
assert mc.insight(b, mc.derive(mc.apply_ball(m, "1")), "1", m) is None
ch = r.search("How does dew affect bowling?")
assert ch[0]["label"] == "Dew and conditions guide"
txt = offline_answer(a, ch, "Beginner", mc.describe_changes(b, a, mw["events"]))
assert all(k in txt for k in ("**What happened:**", "**Why it matters:**", "**What to watch next:**")), txt
print("v2 tests passed")
from modules.ai_engine import is_speculative
assert is_speculative("Why did the captain bring on the spinner?") and not is_speculative("What is a yorker?")
assert "likely one" in offline_answer(a, ch, "Beginner", "No change since the last question.", "Why did the captain choose spin?")
print("assume-mode tests passed")

# --- v3: question-aware offline answers ---
from modules.ai_engine import detect_intent
assert detect_intent("how is the weather for the match") == "weather"
assert detect_intent("how is the pitch today") == "conditions"
assert detect_intent("who is bowling now") == "players"
assert detect_intent("What does required run rate mean?") == "concept"
w = offline_answer(b, r.search("how is the weather", k=4), "Beginner", "No change since the last question.", "how is the weather", m)
assert "simulated" in w and "dew" in w.lower(), w
p1 = offline_answer(b, r.search("how is the pitch today", k=4), "Beginner", "No change since the last question.", "how is the pitch today", m)
assert "dry, slow" in p1 and "Mumbai" in p1
outs = {offline_answer(b, r.search(q, k=4), "Beginner", "No change since the last question.", q, m).split("**What to watch next:**")[1]
        for q in ["what does required run rate mean?", "how does dew affect bowling?", "what should the bowler try now?"]}
assert len(outs) == 3, outs   # watch-next lines differ per question
print("v3 tests passed")
