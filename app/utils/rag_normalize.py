"""Retrieval-augmented normalization using FAISS.

Builds a vector index of known Roman-Urdu phrases and their Urdu translations.
When an unknown word can't be found in the dictionary, retrieves the most
similar known word and uses its translation as a hint.
"""

from typing import Dict, List, Optional, Tuple

import numpy as np

from app.utils.roman_urdu_map import ROMAN_TO_URDU

from app.config import get_settings

_SEED_PATH = get_settings().rag_seed_path

_char_ngram_index = None
_index_phrases: List[str] = []
_index_translations: List[str] = []


def _char_ngrams(text: str, n: int = 3) -> List[str]:
    text = text.lower()
    return [text[i : i + n] for i in range(len(text) - n + 1)]


INDEX_FORMAT = "rag-charngram-tfidf-v2"
INDEX_VERSION: Optional[str] = None  # format + hash of the phrases; set by build_index()


def _build_tfidf_vocab(
    phrases: List[str], n: int = 3
) -> Tuple[Dict[str, int], np.ndarray, np.ndarray]:
    """Character n-gram TF-IDF vectors. Returns (vocab, matrix, idf); the same idf is used for queries (B4)."""
    from collections import Counter

    ngram_docs = [_char_ngrams(p, n) for p in phrases]
    df = Counter()
    for doc in ngram_docs:
        df.update(set(doc))

    vocab: Dict[str, int] = {}
    for ngram in df:
        if ngram not in vocab:
            vocab[ngram] = len(vocab)

    n_phrases = len(phrases)
    n_vocab = len(vocab)
    tfidf = np.zeros((n_phrases, n_vocab), dtype=np.float32)
    idf = np.zeros(n_vocab, dtype=np.float32)
    for ngram, idx in vocab.items():
        idf[idx] = np.log((n_phrases + 1) / (df[ngram] + 1)) + 1

    for i, doc in enumerate(ngram_docs):
        counts = Counter(doc)
        total = max(len(doc), 1)
        for ngram, count in counts.items():
            idx = vocab[ngram]
            tfidf[i, idx] = (count / total) * idf[idx]

    norms = np.linalg.norm(tfidf, axis=1, keepdims=True)
    norms[norms == 0] = 1
    tfidf /= norms

    return vocab, tfidf, idf


def build_index():
    """Build the FAISS index from the Roman-Urdu dictionary."""
    global _char_ngram_index, _index_phrases, _index_translations, INDEX_VERSION

    phrases = list(ROMAN_TO_URDU.keys())
    translations = [ROMAN_TO_URDU[p] for p in phrases]

    if _SEED_PATH.exists():
        import json

        with _SEED_PATH.open("r", encoding="utf-8") as f:
            extra = json.load(f)
        for roman, urdu in extra.items():
            if roman not in ROMAN_TO_URDU:
                phrases.append(roman)
                translations.append(urdu)

    if not phrases:
        return
    order = sorted(range(len(phrases)), key=lambda i: phrases[i])  # same build every time
    phrases = [phrases[i] for i in order]
    translations = [translations[i] for i in order]
    import hashlib

    digest = hashlib.sha256("\n".join(f"{a}\t{b}" for a, b in zip(phrases, translations)).encode()).hexdigest()[:12]
    INDEX_VERSION = f"{INDEX_FORMAT}-{digest}"

    _index_phrases = phrases
    _index_translations = translations

    try:
        import faiss

        vocab, tfidf, idf = _build_tfidf_vocab(phrases)
        dim = tfidf.shape[1]
        index = faiss.IndexFlatIP(dim)
        index.add(tfidf)
        _char_ngram_index = (vocab, index, idf)
    except ImportError:
        _char_ngram_index = None


def search_similar(query: str, top_k: int = 3, min_similarity: float = 0.5) -> List[Tuple[str, str, float]]:
    """Find the most similar known phrases to the query.

    Returns list of (roman_phrase, urdu_translation, similarity_score).
    """
    if _char_ngram_index is None:
        if _index_phrases:
            return []
        build_index()
        if _char_ngram_index is None:
            return []

    query_ngrams = _char_ngrams(query)
    if not query_ngrams:
        return []

    from collections import Counter

    counts = Counter(query_ngrams)
    total = max(len(query_ngrams), 1)
    vocab, index, idf = _char_ngram_index
    vec = np.zeros((1, idf.shape[0]), dtype=np.float32)
    for ngram, count in counts.items():
        if ngram in vocab:
            idx = vocab[ngram]
            vec[0, idx] = (count / total) * idf[idx]  # same weights as the index

    norm = np.linalg.norm(vec)
    if norm > 0:
        vec /= norm

    scores, indices = index.search(vec, min(top_k, len(_index_phrases)))

    results = []
    for score, idx in zip(scores[0], indices[0]):
        if idx < 0 or score < min_similarity:
            continue
        results.append(
            (_index_phrases[idx], _index_translations[idx], float(score))
        )
    return results


def suggest_translation(unknown_word: str) -> Optional[str]:
    """Suggest a translation for an unknown word using retrieval."""
    results = search_similar(unknown_word, top_k=1, min_similarity=0.6)
    if results:
        return results[0][1]
    return None
