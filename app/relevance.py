import re
from collections import Counter

STOP = {"the","a","an","and","or","for","to","of","in","on","with","is","are","all","during","your"}
def tokens(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in STOP and len(w)>1}

def keyword_score(post: str, interests: list[str]) -> float:
    p=tokens(post)
    if not p or not interests: return 0.0
    it=tokens(" ".join(interests))
    return len(p & it) / max(1, len(it))

def semantic_score(post: str, interests: list[str]) -> float:
    """Optional local embedding similarity; deterministic lexical fallback if package/model unavailable."""
    try:
        from sentence_transformers import SentenceTransformer
        from sklearn.metrics.pairwise import cosine_similarity
        global _model
        try: model=_model
        except NameError:
            _model=SentenceTransformer("all-MiniLM-L6-v2"); model=_model
        a=model.encode([post], normalize_embeddings=True)
        b=model.encode([" ".join(interests)], normalize_embeddings=True)
        raw=float(cosine_similarity(a,b)[0][0])
        return max(0.0, min(1.0, raw))
    except Exception:
        # Fallback is intentionally explicit; this is not represented as a true embedding score.
        p=tokens(post); i=tokens(" ".join(interests))
        return len(p & i)/max(1,len(p | i))

def relevance(post: str, interests: list[str]) -> dict:
    k=keyword_score(post, interests); s=semantic_score(post, interests)
    score=0.35*k+0.65*s
    return {"keyword_score":round(k,4),"semantic_score":round(s,4),"score":round(score,4)}
