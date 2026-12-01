import logging
from typing import List, Optional, Tuple

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.core.config import get_settings

logger = logging.getLogger(__name__)


class SemanticEmbeddingEngine:
    """
    Computes semantic similarity using HuggingFace SentenceTransformers when locally cached/available,
    with an ultra-fast scikit-learn TF-IDF (1-2 gram) cosine similarity engine as fallback.
    """

    def __init__(self) -> None:
        self._model = None
        self._mode = "tfidf"
        self._initialized = False

    def _lazy_init(self) -> None:
        if self._initialized:
            return
        self._initialized = True
        settings = get_settings()
        if not settings.ENABLE_LOCAL_EMBEDDINGS:
            self._mode = "tfidf"
            return

        try:
            from sentence_transformers import SentenceTransformer

            # Attempt local cache first so offline/test environments never block on network download
            self._model = SentenceTransformer(settings.EMBEDDING_MODEL, local_files_only=True)
            self._mode = f"sentence-transformers:{settings.EMBEDDING_MODEL}"
            logger.info("Loaded cached SentenceTransformer model: %s", settings.EMBEDDING_MODEL)
        except Exception as exc:
            logger.info("Using scikit-learn TF-IDF semantic similarity fallback (%s)", exc)
            self._model = None
            self._mode = "tfidf-cosine"

    @property
    def engine_name(self) -> str:
        self._lazy_init()
        return self._mode

    def similarity(self, text_a: str, text_b: str) -> float:
        """Returns cosine similarity scaled to [0.0, 1.0]."""
        if not text_a or not text_b or not text_a.strip() or not text_b.strip():
            return 0.0
        scores = self.rank_documents(text_a, [text_b])
        return scores[0] if scores else 0.0

    def rank_documents(self, query: str, documents: List[str]) -> List[float]:
        """Returns cosine similarity scores in [0.0, 1.0] for each document against query."""
        if not query or not query.strip() or not documents:
            return [0.0 for _ in documents]

        self._lazy_init()

        if self._model is not None:
            try:
                embeddings = self._model.encode([query] + documents, normalize_embeddings=True)
                q_vec = embeddings[0:1]
                doc_vecs = embeddings[1:]
                sims = np.dot(doc_vecs, q_vec.T).flatten()
                return [float(max(0.0, min(1.0, s))) for s in sims]
            except Exception as exc:
                logger.warning("SentenceTransformer encoding failed, falling back to TF-IDF: %s", exc)

        # Scikit-learn TF-IDF cosine similarity (unigrams + bigrams)
        corpus = [query] + [doc if doc.strip() else "empty" for doc in documents]
        try:
            vectorizer = TfidfVectorizer(
                stop_words="english",
                ngram_range=(1, 2),
                max_features=5000,
                sublinear_tf=True,
            )
            matrix = vectorizer.fit_transform(corpus)
            sims = cosine_similarity(matrix[0:1], matrix[1:]).flatten()
            return [float(max(0.0, min(1.0, s))) for s in sims]
        except ValueError:
            return [0.0 for _ in documents]


embedding_engine = SemanticEmbeddingEngine()
