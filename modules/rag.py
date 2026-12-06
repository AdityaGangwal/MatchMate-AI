"""RAG retrieval: split knowledge files into paragraph chunks, index with TF-IDF,
return the top-k most similar chunks for a question (cosine similarity)."""
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

ROOT = Path(__file__).resolve().parent.parent

LABELS = {
    "cricket_basics": "Cricket basics", "run_rates": "Run-rate guide", "phases": "T20 phases guide",
    "pitch_conditions": "Pitch conditions guide", "dew": "Dew and conditions guide",
    "bowling_tactics": "Bowling tactics guide", "field_placements": "Field placement guide",
    "batting_tactics": "Batting tactics guide", "rules": "Laws and rules guide", "fantasy_tips": "Fantasy tips",
}


# Tiny query expansion: TF-IDF cannot see synonyms, so we nudge a few cricket terms (README: next step = embeddings)
EXPAND = {
    "wicket": "wickets in hand required run rate",
    "chase": "required run rate target",
    "realistic": "required run rate wickets in hand",
    "situation": "required run rate wickets in hand",
    "changed": "required run rate",
    "bowler": "bowling tactics yorker slower ball bowlers",
    "next over": "death overs phases important",
    "weather": "dew wet ball evening conditions",
    "forecast": "dew conditions evening",
    "rain": "duckworth lewis stern rain overs",
    "pitch": "pitch dry slow turn spin surface",
    "toss": "bowl first dew chase",
}


class Retriever:
    def __init__(self, folder=None):
        folder = Path(folder) if folder else ROOT / "data" / "cricket_knowledge"
        self.chunks = []
        for f in sorted(folder.glob("*.txt")):
            for para in f.read_text(encoding="utf-8").split("\n\n"):
                if len(para.strip()) > 40:
                    self.chunks.append({"source": f.stem, "label": LABELS.get(f.stem, f.stem.replace("_", " ").title()), "text": para.strip()})
        if not self.chunks:
            raise RuntimeError(f"No knowledge found in {folder}")
        self.vec = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), sublinear_tf=True)
        self.matrix = self.vec.fit_transform([c["text"] for c in self.chunks])

    def search(self, query, k=3, min_score=0.05):
        extra = " ".join(v for k_, v in EXPAND.items() if k_ in query.lower())
        sims = cosine_similarity(self.vec.transform([f"{query} {extra}"]), self.matrix)[0]
        top = sims.argsort()[::-1][:k]
        return [{**self.chunks[i], "score": round(float(sims[i]), 3)} for i in top if sims[i] >= min_score]
