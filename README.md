# 🏏 MatchMate AI: your live match companion

> **Watching the match is easy. Understanding everything happening in it isn't.**
> MatchMate opens beside the live video and explains the game as it unfolds, so fans never have to leave the match to Google a question.


**[Try MatchMate AI – Open Live Demo](https://matchmate-ai.streamlit.app/)**  

**[Explore the Technical Architecture](docs/ARCHITECTURE.md)**


> ⚠️ **Prototype note:** all match data is **simulated** and every player is **fictional**. This is an independent project inspired by fantasy-sports live screens. It uses no official logos or assets.

![MatchMate AI: live video with the companion rail open](docs/screenshots/01-live-match.png)

---

## Table of contents
1. [The problem](#1-the-problem)
2. [The solution](#2-the-solution)
3. [Features](#3-features)
4. [Screenshots](#4-screenshots)
5. [How it works](#5-how-it-works)
6. [Tech stack and why](#6-tech-stack-and-why)
7. [Key design decisions](#7-key-design-decisions)
8. [Project structure](#8-project-structure)
9. [Run it locally](#9-run-it-locally)
10. [Configuration](#10-configuration)
11. [Deploy for free](#11-deploy-for-free)
12. [Demo script](#12-demo-script-60-90-seconds)
13. [Testing and troubleshooting](#13-testing-and-troubleshooting)
14. [Limitations and roadmap](#14-limitations-and-roadmap)
15. [Responsible AI and disclosure](#15-responsible-ai-and-disclosure)

---

## 1. The problem
New and casual fans follow the score, but not the *game*. A wicket falls and they wonder why it matters. A bowler changes and they don't know why. The commentator says "dew" or "required rate" and they're lost.

So they leave the match. They open a new tab and search: *how is the pitch today? will dew matter? what does required run rate mean?* By the time they find an answer, two overs have gone. The explanations exist, but they are scattered across several apps and none of them knows what is happening **right now** in the match being watched.

## 2. The solution
**MatchMate AI** is a live companion that sits in a side panel next to the video, like live chat on a streaming app. It knows the current match situation (score, overs, batters, bowler, pitch, dew, what just changed) and combines it with a cricket knowledge base to give short, plain-language answers.

- **For beginners:** simple words, every term explained.
- **For experienced fans:** tactical and statistical depth.
- **Proactive:** after a wicket, four or six it surfaces a short insight before the fan has to ask.

## 3. Features
| Feature | What it does |
|---|---|
| **Video plus companion rail** | A video stage (placeholder for the live player) with a side panel that opens and closes, so the fan never leaves the match. |
| **Match-aware answers** | Every answer uses the live match state. Ask, advance the match, ask again, and the answer reflects what changed. |
| **RAG knowledge base** | Answers are grounded in 10 cricket guides (rules, run rates, phases, pitch, dew, tactics, fielding, fantasy tips). |
| **Beginner / Expert modes** | Same question, different depth and vocabulary. |
| **Proactive insight cards** | A wicket, four or six triggers a card with what happened and why it matters. |
| **Structured answers** | Always **What happened → Why it matters → What to watch next**, so answers can be scanned in seconds. |
| **Transparent sources** | An expander shows which guides and match numbers each answer used. Dev view adds files and similarity scores. |
| **"Assume mode" for decisions** | Asked *why did the captain do that?*, MatchMate says it can't know the real reason and offers **likely reasons** based on typical practice and conditions. |
| **Honest about what it doesn't have** | No live weather feed in a simulated match, so it says so instead of inventing one. |
| **Never breaks** | If Gemini is busy or unavailable, the app retries, tries a fallback model, then uses a built-in offline answer in the same format. |
| **Scorecard and commentary** | Full scorecard and ball-by-ball commentary tabs. |
| **Match simulator** | Next ball, Four, Six, Wicket and Reset controls stand in for a live data feed. |

## 4. Screenshots
| Live match and companion | Proactive insight after a wicket |
|---|---|
| ![Live match](docs/screenshots/01-live-match.png) | ![Insight card](docs/screenshots/02-wicket-insight.png) |

| Answer with sources | Companion closed (full-width video) |
|---|---|
| ![Answer and sources](docs/screenshots/03-answer-sources.png) | ![Companion closed](docs/screenshots/04-companion-closed.png) |

| Scorecard |
|---|
| ![Scorecard](docs/screenshots/05-scorecard.png) |

## 5. How it works
```
Fan question
   │
   ├─► RAG retriever (TF-IDF) ──────► most relevant cricket knowledge chunks
   │
   ├─► Match engine (pure Python) ──► exact facts: score, required rate, wickets in hand,
   │                                  phase, win chance, and what changed since the last question
   │
   └─► AI engine ──► prompt = rules + MATCH FACTS + CHANGES + KNOWLEDGE + question
                      │
                      ├─► Gemini ──► three-part answer
                      └─► (busy / no key) retry → fallback model → offline answer
```
Full diagrams are in **[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)**.

## 6. Tech stack and why
| Layer | Choice | Why |
|---|---|---|
| UI | **Streamlit** | Pure Python, fast to build, free one-click hosting. Custom HTML/CSS gives it a fantasy-app look. |
| Language | **Python 3.10+** | One language for the UI, match logic, retrieval and AI calls. |
| LLM | **Google Gemini API** (`google-genai`) | Free tier for prototyping, fast Flash-class models, simple SDK. |
| Retrieval | **TF-IDF + cosine similarity** (`scikit-learn`) | A real, explainable RAG retriever with no vector database. Right-sized for a small curated knowledge base. |
| Knowledge base | **Plain `.txt` files** | Easy to read, edit and verify. One blank line starts a new chunk. |
| Match data | **JSON** | Simple simulated match that mirrors what a sports API would return. |
| Config | **python-dotenv / Streamlit secrets** | Keeps the API key out of the code and out of GitHub. |
| Hosting | **Streamlit Community Cloud** | Free public URL straight from the GitHub repo. |

## 7. Key design decisions
1. **Python does the maths, the LLM explains.** Required run rate, balls left, wickets in hand, win chance and "what changed" are all computed in code and handed to the model as facts. Language models can make arithmetic mistakes, and a wrong "runs needed" would destroy trust.
2. **Real RAG, kept simple.** Retrieved chunks are injected into the prompt and shown to the fan. The retrieval is visible, which is the point.
3. **Proactive insights are not LLM calls.** They are generated from the match state in Python, so they are instant, free and always numerically correct. The AI is used only when the fan asks to understand more.
4. **Honesty over confidence.** Decisions get "likely reasons", missing data gets "no feed here", and win chance is labelled an *indicative heuristic* (it compares the required rate with a rate based on wickets in hand), not a trained model.
5. **Graceful degradation.** The demo never dies in front of a user. Busy models are retried, a fallback model can be configured, and a question-aware offline answer keeps the same structure.
6. **Right-sized for a one-day build.** No vector database, no agent framework, no multi-sport scope. One cricket scenario, done properly.

## 8. Project structure
```
MatchMate-AI/
├── app.py                         # Streamlit page: video stage, match centre, companion rail
├── check_gemini.py                # Diagnoses key/model problems
├── modules/
│   ├── match_context.py           # Match state, apply_ball, derived stats, win chance, insights, suggestions
│   ├── rag.py                     # Chunking, TF-IDF index, search, query expansion, source labels
│   ├── ai_engine.py               # Prompt, Gemini call with retry/fallback, intent routing, offline answers
│   └── ui.py                      # CSS and HTML for the cards, video stage and insight card
├── data/
│   ├── sample_match.json          # Simulated match and ball script
│   └── cricket_knowledge/*.txt    # RAG knowledge base (10 guides)
├── tests/test_core.py             # Engine, retrieval, insight and answer tests
├── docs/
│   ├── ARCHITECTURE.md            # Diagrams and design notes
│   └── screenshots/               # Images used in this README
├── .streamlit/config.toml         # Theme
├── .env.example                   # Template for local configuration
└── requirements.txt
```

## 9. Run it locally
**You need:** Python 3.10+, Git and (recommended) VS Code with the Python extension.

```bash
# 1. Get the code
git clone https://github.com/AdityaGangwal/MatchMate-AI.git
cd MatchMate-AI

# 2. Create and activate a virtual environment
python -m venv venv
venv\Scripts\activate            # Windows
# source venv/bin/activate       # Mac / Linux

# 3. Install dependencies
pip install -r requirements.txt

# 4. Add your Gemini key (see Configuration)
copy .env.example .env           # Windows   (cp .env.example .env on Mac/Linux)

# 5. Check everything, then run
python tests/test_core.py
streamlit run app.py
```
The app opens at http://localhost:8501. Without a key it still works in **offline demo mode**.

## 10. Configuration
Create a file named `.env` in the project root (never commit it):

| Variable | Required | Purpose |
|---|---|---|
| `GEMINI_API_KEY` | Recommended | Free key from [Google AI Studio](https://aistudio.google.com/apikey). Without it the app uses offline answers. |
| `GEMINI_MODEL` | Optional | Model name available to your key. If unset, the default in `modules/ai_engine.py` is used. Leave the line out rather than empty. |
| `GEMINI_FALLBACK_MODEL` | Optional | A second model to try if the main one stays busy. |

Model names change over time. Run `python check_gemini.py` to test your key and list the models it can use.

## 11. Deploy for free
1. Push the repo to GitHub (`.env` and `secrets.toml` are git-ignored).
2. Go to [share.streamlit.io](https://share.streamlit.io), sign in with GitHub and choose **Create app**.
3. Pick the repo, branch `main` and main file `app.py`.
4. In **Advanced settings → Secrets** add:
   ```toml
   GEMINI_API_KEY = "your-key"
   GEMINI_MODEL = "your-model-name"
   ```
5. Deploy, then open the public URL in an incognito window and run the demo script.

Free apps sleep after a period of inactivity, so open the link shortly before sharing it.

## 12. Demo script (60-90 seconds)
1. Open the app and tap **"What does required run rate mean?"** to see a plain-language answer.
2. Expand **"What this answer is based on"** to show the retrieved guides and match numbers (the RAG evidence).
3. Press **Wicket**. A **MatchMate insight** card appears in the rail.
4. Tap **"Why is this wicket so important?"** The answer starts with what changed since the last question.
5. Switch **Beginner / Expert** and ask again. Ask **"Why did the captain bring on spin?"** to show the "likely reasons" behaviour.
6. Toggle the companion closed to show the full-width video.

## 13. Testing and troubleshooting
```bash
python tests/test_core.py      # engine maths, retrieval, insights, structured and intent-aware answers
python check_gemini.py         # confirms the key works and lists available models
```
| Symptom | Likely cause and fix |
|---|---|
| Answers look generic / "offline" in Dev view | Key missing, wrong model name or Gemini busy. Run `check_gemini.py`. |
| `404 model no longer available` | Set `GEMINI_MODEL` to a model your key can use. |
| `503 high demand` | Temporary. The app retries automatically; set `GEMINI_FALLBACK_MODEL` for extra safety. |
| Changes in `.env` ignored | Restart Streamlit (Ctrl+C, then run again). |
| Scripts disabled in PowerShell | `Set-ExecutionPolicy -Scope Process Bypass` then activate the venv again. |

## 14. Limitations and roadmap
**Limitations**
- Simulated match and fictional players; no live data feed.
- The video area is a placeholder; a real product would embed the licensed player.
- Win chance is a simple heuristic, not a trained model.
- TF-IDF cannot see synonyms (a small expansion table helps). The knowledge base is small and should be verified against the MCC Laws of Cricket and ICC playing conditions before real use.
- Fantasy tips are general information, not selection or betting advice.

**Roadmap**
- Connect a real sports data API through the same match-state interface.
- Live weather and pitch-report feeds.
- Replace TF-IDF with embeddings and a vector store.
- Add football using the same architecture (new knowledge base plus a football engine).
- Voice questions and a compact mobile header.
- A proper evaluation set to track answer quality.

## 15. Responsible AI and disclosure
- The assistant never invents match numbers; it only explains numbers computed in code.
- Questions about intent (for example a captain's decision) are answered as informed guesses and labelled as such.
- AI assistants were used during development for brainstorming, drafting the knowledge base and debugging. The knowledge base should be checked against official sources.
- Gemini answers are generated text and can be imperfect.

---
*Built as a one-day prototype for a live sports companion concept.*
