# MatchMate AI: architecture

This document explains how the prototype is put together. All diagrams are Mermaid, which GitHub renders automatically.

## 1. System overview
```mermaid
flowchart TB
    Fan(["Fan"]) --> UI
    subgraph App["Streamlit app (app.py)"]
        UI["UI layer: ui.py<br/>video stage, match centre, companion rail"]
        STATE[("Session state<br/>match, chat, insight, snapshot")]
    end
    subgraph Core["Python core (modules/)"]
        ENGINE["match_context.py<br/>apply_ball, derive, insight, suggestions"]
        RAG["rag.py<br/>TF-IDF index and cosine search"]
        AI["ai_engine.py<br/>prompt builder, intent router, retries, offline fallback"]
    end
    KB[("data/cricket_knowledge/*.txt<br/>10 guides")]
    MATCH[("data/sample_match.json<br/>simulated match")]
    GEM["Gemini API"]
    UI <--> STATE
    UI -- "ball events" --> ENGINE
    ENGINE --> STATE
    MATCH --> ENGINE
    UI -- "question" --> RAG
    KB --> RAG
    RAG -- "top chunks" --> AI
    STATE -- "match facts and changes" --> AI
    AI -- "prompt" --> GEM
    GEM -- "answer" --> AI
    AI -- "structured answer" --> UI
```

**Responsibilities**

| Module | Responsibility |
|---|---|
| `app.py` | Page layout, session state, button callbacks, chat flow. Contains no cricket logic. |
| `modules/match_context.py` | The single source of truth for the match. Applies one ball at a time and computes every number (required rate, current rate, balls left, wickets in hand, phase, win chance). Builds the "what changed" summary and proactive insight cards. |
| `modules/rag.py` | Loads the knowledge files, splits them into chunks, builds the TF-IDF index and returns the best chunks for a question. |
| `modules/ai_engine.py` | Builds the prompt, calls Gemini with retry and fallback, and produces question-aware offline answers when Gemini cannot be used. |
| `modules/ui.py` | HTML and CSS for the video stage, scoreboard, over tracker, tables, insight card and companion header. |

## 2. What happens when a fan asks a question
```mermaid
sequenceDiagram
    autonumber
    actor Fan
    participant UI as Streamlit UI
    participant ENG as Match engine
    participant RAG as Retriever
    participant AI as AI engine
    participant G as Gemini API
    Fan->>UI: Presses Wicket
    UI->>ENG: apply_ball(state, W)
    ENG-->>UI: new state and insight card (pure Python)
    Fan->>UI: Asks why is this wicket so important
    UI->>RAG: search(question)
    RAG-->>UI: top knowledge chunks
    UI->>ENG: derive(state) and describe_changes(snapshot, now)
    ENG-->>UI: exact numbers and what changed
    UI->>AI: answer(question, match, changes, chunks, mode)
    AI->>G: prompt with rules, facts, changes and knowledge
    alt Gemini replies
        G-->>AI: three-part answer
    else busy or unavailable
        AI->>AI: retry, then fallback model, then offline answer
    end
    AI-->>UI: What happened, Why it matters, What to watch next
    UI-->>Fan: Answer plus what it is based on
```

## 3. The RAG pipeline
```mermaid
flowchart LR
    A["10 knowledge files (.txt)"] --> B["Split on blank lines<br/>one paragraph is one chunk"]
    B --> C["TF-IDF vectors<br/>single words and two-word phrases"]
    Q["Question plus small query expansion"] --> D["Cosine similarity"]
    C --> D
    D --> E["Top chunks above a minimum score"]
    E --> F["Sent to Gemini inside the prompt<br/>or best sentences picked for offline answers"]
```
- **Why TF-IDF:** the knowledge base is small and curated, so a lightweight, explainable retriever is enough. It needs no vector database or API.
- **Known weakness:** TF-IDF matches words, not meaning. A small expansion table (for example "weather" adds "dew") covers common gaps. The next step is embeddings.

## 4. Prompt structure
The AI receives these labelled blocks, in this order:

1. **System rules:** answer the actual question; use only MATCH FACTS for numbers; use KNOWLEDGE for concepts; for "why did the captain..." questions give *likely* reasons and never state intent as fact; reply in exactly three parts under 100 words.
2. **MATCH FACTS:** score, overs, target, required and current rate, wickets in hand, phase, batters, bowler, pitch, dew, last balls.
3. **CHANGES SINCE LAST QUESTION:** previous versus current score, rate and win chance.
4. **KNOWLEDGE:** the retrieved chunks, each labelled with a readable source name.
5. **RECENT CHAT:** the last few messages.
6. **QUESTION** and the chosen style (Beginner or Expert).

## 5. Proactive insights (no AI call)
After each ball the engine compares the state before and after. For a wicket, four, six or the end of the match it builds an insight card directly in Python (title, exact numbers, a short "why it matters"). A button on the card sends the matching question to the AI only if the fan wants more. This keeps the live view instant, free and numerically exact.

## 6. Failure handling
```mermaid
flowchart TD
    Q["Question"] --> K{"API key present?"}
    K -- No --> OFF["Offline answer"]
    K -- Yes --> T["Call primary model"]
    T --> OK{"Reply received?"}
    OK -- Yes --> DONE["Gemini answer"]
    OK -- "503 or 429" --> R["Wait and retry, up to 3 tries"]
    R --> T
    OK -- "Other error or tries used up" --> F{"Fallback model set?"}
    F -- Yes --> T2["Try fallback model"]
    T2 --> OK2{"Reply received?"}
    OK2 -- Yes --> DONE
    OK2 -- No --> OFF
    F -- No --> OFF
    OFF --> SHOW["Same three-part format, no error shown to the fan"]
    DONE --> SHOW
```
The offline path routes the question by intent (weather, pitch and conditions, players, win chance, captain decisions, concepts) and picks the best-matching sentences from the retrieved chunks, so even without Gemini each answer responds to the question asked.

## 7. State model
| State | Where it lives | Notes |
|---|---|---|
| Match (score, batters, bowlers, events) | `st.session_state.match` | Replaced by a new copy after every ball, so earlier states are never mutated. |
| Chat history | `st.session_state.chat` | Includes the sources and facts used for each answer. |
| Snapshot | `st.session_state.snapshot` | Match numbers at the last question, used for "what changed". |
| Insight | `st.session_state.insight` | The latest proactive card, if any. |
| Retriever | `@st.cache_resource` | Built once per server process. |

## 8. Deployment
```mermaid
flowchart LR
    DEV["Local machine<br/>VS Code and .env"] -- "git push" --> GH["GitHub repository"]
    GH -- "auto deploy" --> SCC["Streamlit Community Cloud"]
    SEC["Secrets: GEMINI_API_KEY, GEMINI_MODEL"] --> SCC
    SCC --> URL["Public demo URL"]
    SCC -- "HTTPS" --> GEM["Gemini API"]
```
Secrets are never committed. Every `git push` to `main` redeploys the app.

## 9. Extension points
| To add | Change |
|---|---|
| Real live data | Replace `load_match` and `apply_ball` with an adapter that returns the same state shape. |
| Weather and pitch report | Add fields to the match state and feed them into the prompt. |
| Embeddings | Swap `TfidfVectorizer` in `rag.py` for an embedding model and vector index. The `search()` interface stays the same. |
| Football | Add `data/football_knowledge/` and a football match engine with the same `derive` and `insight` functions. |
| A new knowledge topic | Add a `.txt` file, with a blank line between paragraphs, and a label in `LABELS` in `rag.py`. |
