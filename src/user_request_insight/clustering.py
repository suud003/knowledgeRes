"""Coarse TF-IDF clustering for user request questions."""

from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import replace

import numpy as np
from sklearn.cluster import KMeans
from sklearn.feature_extraction.text import TfidfVectorizer

from user_request_insight.models import ClusterSummary, RequestRecord


def safe_cluster_count(row_count: int, requested: int) -> int:
    if row_count <= 0:
        return 0
    if row_count == 1:
        return 1
    return max(1, min(requested, row_count))


def cluster_questions(
    records: list[RequestRecord], cluster_count: int = 12
) -> tuple[list[RequestRecord], list[ClusterSummary]]:
    if not records:
        return [], []

    texts = [_record_text(record) for record in records]
    distinct_text_count = len({text for text in texts if text})
    if distinct_text_count == 0:
        return _single_cluster(records)

    count = min(safe_cluster_count(len(records), cluster_count), distinct_text_count)

    try:
        vectorizer = TfidfVectorizer(
            max_features=2000,
            analyzer="char_wb",
            ngram_range=(2, 4),
            min_df=1,
        )
        matrix = vectorizer.fit_transform(texts)
    except ValueError:
        return _single_cluster(records)

    count = min(count, _distinct_vector_count(matrix))
    model = KMeans(n_clusters=count, n_init=10, random_state=42)
    labels = model.fit_predict(matrix)

    label_to_cluster_id = {
        label: index + 1 for index, label in enumerate(sorted(set(int(label) for label in labels)))
    }
    grouped: dict[int, list[RequestRecord]] = defaultdict(list)
    clustered_records: list[RequestRecord] = []

    for record, label in zip(records, labels, strict=True):
        cluster_id = label_to_cluster_id[int(label)]
        name = _cluster_name(cluster_id)
        clustered = replace(
            record,
            problem_cluster_id=cluster_id,
            problem_cluster_name=name,
        )
        clustered_records.append(clustered)
        grouped[cluster_id].append(record)

    feature_names = vectorizer.get_feature_names_out()
    summaries = [
        ClusterSummary(
            cluster_id=cluster_id,
            name=_cluster_name(cluster_id),
            rows=len(cluster_records),
            representative_questions=_representative_questions(cluster_records),
            keywords=_top_keywords(matrix, labels, label_to_cluster_id, cluster_id, feature_names),
        )
        for cluster_id, cluster_records in sorted(grouped.items())
    ]
    return clustered_records, summaries


def _single_cluster(records: list[RequestRecord]) -> tuple[list[RequestRecord], list[ClusterSummary]]:
    cluster_id = 1
    name = _cluster_name(cluster_id)
    clustered_records = [
        replace(record, problem_cluster_id=cluster_id, problem_cluster_name=name) for record in records
    ]
    return clustered_records, [
        ClusterSummary(
            cluster_id=cluster_id,
            name=name,
            rows=len(records),
            representative_questions=_representative_questions(records),
            keywords=[],
        )
    ]


def _record_text(record: RequestRecord) -> str:
    return record.content_norm.strip() or record.content.strip()


def _cluster_name(cluster_id: int) -> str:
    return f"问题簇 {cluster_id}"


def _representative_questions(records: list[RequestRecord], limit: int = 5) -> list[dict[str, object]]:
    display_texts = [_display_text(record) for record in records]
    non_empty_texts = [text for text in display_texts if text]
    if not non_empty_texts:
        return [{"question": "（空内容）", "count": len(records)}]

    counts = Counter(non_empty_texts)
    return [
        {"question": question, "count": count}
        for question, count in counts.most_common(limit)
    ]


def _display_text(record: RequestRecord) -> str:
    return record.content.strip() or record.content_norm.strip()


def _distinct_vector_count(matrix) -> int:
    dense = matrix.toarray()
    if dense.size == 0:
        return 0
    return int(len(np.unique(dense, axis=0)))


def _top_keywords(
    matrix,
    labels,
    label_to_cluster_id: dict[int, int],
    cluster_id: int,
    feature_names,
    limit: int = 8,
) -> list[str]:
    row_indexes = [
        index
        for index, label in enumerate(labels)
        if label_to_cluster_id[int(label)] == cluster_id
    ]
    if not row_indexes:
        return []

    weights = matrix[row_indexes].mean(axis=0).A1
    ranked_indexes = weights.argsort()[::-1]
    keywords: list[str] = []
    seen: set[str] = set()
    for index in ranked_indexes:
        if weights[index] <= 0:
            continue
        keyword = str(feature_names[index]).strip()
        if not keyword or keyword in seen:
            continue
        keywords.append(keyword)
        seen.add(keyword)
        if len(keywords) == limit:
            break
    return keywords
