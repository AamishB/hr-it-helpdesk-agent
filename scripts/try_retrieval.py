"""Print top matches with similarity scores, to sanity-check and tune retrieval."""
from app.rag.retriever import retrieve

QUESTIONS = [
    "How many leave days can I carry forward to next year?",
    "Do I need a medical certificate if I'm sick for 3 days?",
    "Can I work from Dubai for two weeks?",
    "My laptop broke and the warranty is over, what happens?",
    "How long must my password be?",
    "How much adoption leave do I get?",      # gap: nearly answered
    "Is 26 January a holiday?",                # gap: list not published
    "What's the weather in Pune today?",       # off-topic
]

for q in QUESTIONS:
    print(f"\nQ: {q}")
    for r in retrieve(q, top_k=3, min_similarity=0.0):
        print(f"   {r.similarity:.3f}  {r.citation}")