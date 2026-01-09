import math
import re
from collections import Counter, defaultdict
from functools import lru_cache
from typing import Dict, Iterable, List, Sequence, Tuple

import numpy as np
from sentence_transformers import SentenceTransformer
from sklearn.cluster import KMeans
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import silhouette_score
from transformers import (
    AutoModelForSequenceClassification,
    AutoTokenizer,
    TextClassificationPipeline,
)

from .config import get_settings

URL_RE = re.compile(r"https?://\\S+")
WHITESPACE_RE = re.compile(r"\\s+")


def clean_text(text: str) -> str:
    """Lightweight text normalization."""
    text = URL_RE.sub("", text or "")
    text = WHITESPACE_RE.sub(" ", text).strip()
    return text


@lru_cache(maxsize=1)
def _embedding_model() -> SentenceTransformer:
    settings = get_settings()
    return SentenceTransformer(settings.embedding_model)


@lru_cache(maxsize=1)
def _toxicity_pipeline() -> TextClassificationPipeline:
    settings = get_settings()
    model = AutoModelForSequenceClassification.from_pretrained(settings.toxicity_model)
    tokenizer = AutoTokenizer.from_pretrained(settings.toxicity_model)
    return TextClassificationPipeline(
        model=model, tokenizer=tokenizer, top_k=None, truncation=True
    )


def band_for_score(score: float) -> str:
    if score < 0.3:
        return "safe"
    if score < 0.7:
        return "borderline"
    return "toxic"


def label_for_video(score: float) -> str:
    if score < 0.25:
        return "Mostly civil"
    if score < 0.5:
        return "Some toxicity"
    if score < 0.75:
        return "Quite toxic"
    return "Highly toxic"


def embed_texts(texts: Sequence[str]) -> np.ndarray:
    model = _embedding_model()
    return np.array(model.encode(list(texts), normalize_embeddings=True))


def score_toxicity(texts: Sequence[str]) -> List[float]:
    pipe = _toxicity_pipeline()
    outputs = pipe(list(texts))
    scores: List[float] = []
    for out in outputs:
        # Many toxicity models output multiple labels; take probability of toxic/label containing "toxic"
        label_scores = {entry["label"].lower(): entry["score"] for entry in out}
        toxic_score = max(
            [score for name, score in label_scores.items() if "toxic" in name],
            default=label_scores.get("toxic", 0.0),
        )
        scores.append(float(toxic_score))
    return scores


def _select_k(embeddings: np.ndarray) -> int:
    """
    Choose k by maximizing silhouette score within [min_topics, max_topics].
    Uses a subsample for efficiency.
    """
    settings = get_settings()
    n = len(embeddings)
    if n <= 1:
        return 1

    ks = list(range(settings.min_topics, min(settings.max_topics, n) + 1))
    if len(ks) == 1:
        return ks[0]

    # Subsample to speed up scoring on large inputs.
    sample_size = min(2000, n)
    if sample_size < n:
        idx = np.random.choice(n, sample_size, replace=False)
        emb_sample = embeddings[idx]
    else:
        emb_sample = embeddings

    best_k = ks[0]
    best_score = -1.0
    for k in ks:
        try:
            km = KMeans(n_clusters=k, random_state=42, n_init="auto")
            labels = km.fit_predict(emb_sample)
            score = silhouette_score(emb_sample, labels)
            if score > best_score:
                best_score = score
                best_k = k
        except Exception:
            continue
    return best_k


def cluster_embeddings(
    texts: Sequence[str], embeddings: np.ndarray
) -> Tuple[List[int], Dict[int, str]]:
    """Assign topic ids and generate a label per topic."""
    n = len(texts)
    if n == 0:
        return [], {}
    if n == 1:
        return [0], {0: "General"}

    k = _select_k(embeddings)
    km = KMeans(n_clusters=k, random_state=42, n_init="auto")
    labels = km.fit_predict(embeddings).tolist()

    tfidf = TfidfVectorizer(
        max_features=3000,
        ngram_range=(1, 2),
        stop_words="english",
        min_df=2,
    )
    tfidf_matrix = tfidf.fit_transform(texts)
    feature_names = np.array(tfidf.get_feature_names_out())

    settings = get_settings()

    topic_labels: Dict[int, str] = {}
    for topic_id in range(k):
        mask = [i for i, l in enumerate(labels) if l == topic_id]
        if not mask:
            topic_labels[topic_id] = f"Topic {topic_id}"
            continue

        topic_tfidf = tfidf_matrix[mask].mean(axis=0)
        top_indices = np.asarray(topic_tfidf).ravel().argsort()[::-1]
        keywords = []
        for i in top_indices:
            term = feature_names[i]
            if not term or term.isdigit() or len(term) <= 2:
                continue
            keywords.append(term)
            if len(keywords) >= settings.topic_keywords:
                break
        topic_labels[topic_id] = ", ".join(keywords) or f"Topic {topic_id}"

    return labels, topic_labels


def summarize_comments(
    comments: Sequence[dict], topic_labels: Dict[int, str]
) -> Tuple[List[dict], List[dict], dict]:
    """Aggregate per-topic and overall toxicity stats."""
    by_topic: Dict[int, List[dict]] = defaultdict(list)
    for comment in comments:
        by_topic[comment["topicId"]].append(comment)

    topics = []
    for topic_id, items in by_topic.items():
        if not items:
            continue
        avg_toxicity = float(
            sum(c["toxicityScore"] for c in items) / max(1, len(items))
        )
        topics.append(
            {
                "topicId": topic_id,
                "label": topic_labels.get(topic_id, f"Topic {topic_id}"),
                "numComments": len(items),
                "avgToxicity": avg_toxicity,
            }
        )

    # Overall stats
    weights = [1.0 + math.log1p(c.get("likes", 0)) for c in comments]
    weighted_sum = sum(c["toxicityScore"] * w for c, w in zip(comments, weights))
    weight_total = sum(weights) or 1
    video_score = float(weighted_sum / weight_total)

    band_counts = Counter(c["toxicityBand"] for c in comments)
    total_comments = max(1, len(comments))
    distribution = {
        "safe": band_counts.get("safe", 0) / total_comments,
        "borderline": band_counts.get("borderline", 0) / total_comments,
        "toxic": band_counts.get("toxic", 0) / total_comments,
    }

    return (
        topics,
        comments,
        {
            "videoToxicityScore": video_score,
            "videoToxicityLabel": label_for_video(video_score),
            "bandDistribution": distribution,
        },
    )
