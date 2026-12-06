"""Match engine: holds the simulated match state, applies one ball at a time,
and computes every derived number. Python does ALL the maths so the LLM never has to."""
import copy
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load_match(path=None):
    p = Path(path) if path else ROOT / "data" / "sample_match.json"
    s = json.loads(p.read_text(encoding="utf-8"))
    s.setdefault("events", [])
    for b in s["bowlers"]:
        b.setdefault("balls", 0)
        b.setdefault("runs", 0)
        b.setdefault("wkts", 0)
    return s


def is_over(s):
    return s["balls"] >= s["total_balls"] or s["runs"] >= s["target"] or s["wickets"] >= 10


def bowler_for(s, ball_index):
    over_idx = ball_index // 6
    return s["bowlers"][(over_idx + s.get("bowler_offset", 0)) % len(s["bowlers"])]


def _commentary(outcome, bat, bowler, new_name=None, r=0, b=0):
    if outcome == "W":
        return f"OUT! {bowler} gets {bat} for {r} ({b}). {new_name or 'The tail'} walks in."
    return {
        "0": f"Dot ball. {bowler} keeps it tight.",
        "1": f"{bat} works it away for a single.",
        "2": f"Two runs, sharp running from {bat}.",
        "3": f"Three! {bat} finds the gap and they come back for a third.",
        "4": f"FOUR! {bat} threads it through the field.",
        "6": f"SIX! {bat} launches {bowler} over the rope.",
    }.get(outcome, f"{outcome} run(s).")


def apply_ball(state, outcome):
    """Return a NEW state after one ball. outcome: '0','1','2','3','4','6' or 'W'."""
    if is_over(state):
        return state
    s = copy.deepcopy(state)
    over_idx, ball_no = s["balls"] // 6, s["balls"] % 6 + 1
    label = f"{over_idx}.{ball_no}"
    bw = bowler_for(s, s["balls"])
    s["balls"] += 1
    bat = s["batters"][s["striker"]]
    bat["balls"] += 1
    bw["balls"] += 1
    if outcome == "W":
        s["wickets"] += 1
        bw["wkts"] += 1
        s["out"].append({"name": bat["name"], "runs": bat["runs"], "balls": bat["balls"]})
        new_name = s["yet_to_bat"].pop(0) if s["yet_to_bat"] else None
        text = _commentary("W", bat["name"], bw["name"], new_name, bat["runs"], bat["balls"])
        s["batters"][s["striker"]] = {"name": new_name or "Tail-ender", "runs": 0, "balls": 0, "fours": 0, "sixes": 0}
    else:
        r = int(outcome)
        bat["runs"] += r
        bw["runs"] += r
        s["runs"] += r
        if r == 4:
            bat["fours"] += 1
        if r == 6:
            bat["sixes"] += 1
        text = _commentary(outcome, bat["name"], bw["name"])
        if r % 2 == 1:
            s["striker"] = 1 - s["striker"]
    if s["balls"] % 6 == 0:
        s["striker"] = 1 - s["striker"]
    s["events"].append({"label": label, "o": outcome, "text": text, "bowler": bw["name"]})
    return s


def result_text(s):
    if s["runs"] >= s["target"]:
        return f"{s['batting_team']} won by {10 - s['wickets']} wickets ({s['total_balls'] - s['balls']} balls left)"
    if s["wickets"] >= 10 or s["balls"] >= s["total_balls"]:
        return f"{s['bowling_team']} won by {s['target'] - 1 - s['runs']} runs"
    return None


def win_prob(s):
    """Rough, explainable chase heuristic (NOT a trained model). Labelled 'indicative' in the UI."""
    if s["runs"] >= s["target"]:
        return 100
    left = s["total_balls"] - s["balls"]
    if left <= 0 or s["wickets"] >= 10:
        return 0
    rrr = (s["target"] - s["runs"]) * 6 / left
    par = 5.5 + 0.9 * (10 - s["wickets"])  # sustainable rate rises with wickets in hand
    return int(round(100 / (1 + math.exp(0.55 * (rrr - par)))))


def derive(s):
    left = s["total_balls"] - s["balls"]
    need = s["target"] - s["runs"]
    cur = bowler_for(s, min(s["balls"], s["total_balls"] - 1))
    return {
        "score": f"{s['runs']}/{s['wickets']}",
        "overs": f"{s['balls'] // 6}.{s['balls'] % 6}",
        "runs_needed": max(need, 0),
        "balls_left": left,
        "rrr": round(need * 6 / left, 2) if left > 0 and need > 0 else 0.0,
        "crr": round(s["runs"] * 6 / s["balls"], 2) if s["balls"] else 0.0,
        "wickets_in_hand": 10 - s["wickets"],
        "phase": "powerplay" if s["balls"] < 36 else "middle overs" if s["balls"] < 96 else "death overs",
        "bowler": cur,
        "win_prob": win_prob(s),
        "result": result_text(s),
    }


def context_text(s):
    d = derive(s)
    bt = ", ".join(f"{b['name']} {b['runs']}({b['balls']})" for b in s["batters"])
    last = " | ".join(f"{e['label']}:{e['o']}" for e in s["events"][-6:]) or "none yet"
    return (f"{s['batting_team']} {d['score']} after {d['overs']} overs, chasing {s['target']} "
            f"(first innings {s['bowling_team']} {s['first_innings']['score']}). "
            f"Need {d['runs_needed']} from {d['balls_left']} balls. RRR {d['rrr']}, CRR {d['crr']}. "
            f"Wickets in hand: {d['wickets_in_hand']}. Phase: {d['phase']}. Indicative win chance: {d['win_prob']}%. "
            f"Batters: {bt}. Bowler: {d['bowler']['name']} ({d['bowler']['type']}). "
            f"Pitch: {s['pitch']}. Dew: {s['dew']}. Last balls: {last}. "
            f"Latest commentary: {s['events'][-1]['text'] if s['events'] else 'n/a'}. "
            f"Result: {d['result'] or 'in progress'}")


def describe_changes(old, new, recent):
    if not old or (old["score"] == new["score"] and old["overs"] == new["overs"]):
        return "No change since the last question."
    txt = " | ".join(e["text"] for e in recent) or "n/a"
    return (f"Score was {old['score']} ({old['overs']} ov), now {new['score']} ({new['overs']} ov). "
            f"Need was {old['runs_needed']} off {old['balls_left']}, now {new['runs_needed']} off {new['balls_left']}. "
            f"RRR moved {old['rrr']} -> {new['rrr']}; win chance {old['win_prob']}% -> {new['win_prob']}%. Recent: {txt}")


def suggestions(d, events):
    qs = ["What does required run rate mean?"]
    last = events[-1]["o"] if events else None
    if last == "W":
        qs.insert(0, "How does this wicket change the chase?")
    elif last in ("4", "6"):
        qs.insert(0, "How has the match situation changed?")
    elif d["rrr"] and d["rrr"] > 12:
        qs.insert(0, "Is this chase still realistic?")
    else:
        qs.insert(0, "Why is the next over important?")
    qs.append("What should the bowler try now?" if d["phase"] == "death overs" else "How does dew affect bowling?")
    return qs[:3]


WIN_NOTE = ("Indicative estimate: compares the required run rate with a rate that depends on wickets in hand. "
            "It is a simple heuristic, not a trained prediction model.")


def insight(before, after, outcome, m):
    """Proactive 'MatchMate insight' card, generated in plain Python (no LLM call, so numbers are always exact)."""
    team = m["batting_team"]
    if after["result"]:
        return {"kind": "end", "title": "Match over", "body": after["result"] + ".",
                "why": "Reset the simulation to replay the chase.", "q": "How did the match finish this way?"}
    if outcome == "W":
        o = m["out"][-1]
        return {"kind": "wicket", "title": "That wicket changes things!",
                "body": (f"{o['name']} is out for {o['runs']}. {team} now need {after['runs_needed']} from "
                         f"{after['balls_left']} balls with {after['wickets_in_hand']} wickets in hand."),
                "why": "A new batter needs a few balls to settle, which puts extra pressure on the set batter.",
                "q": "Why is this wicket so important?"}
    if outcome in ("4", "6"):
        word = "SIX!" if outcome == "6" else "FOUR!"
        return {"kind": "boundary", "title": word,
                "body": f"Required rate moves from {before['rrr']} to {after['rrr']}; {team} need {after['runs_needed']} from {after['balls_left']}.",
                "why": "Boundaries are what a chase runs on: each one lowers the rate the batters must keep up.",
                "q": "How has the match situation changed?"}
    return None
