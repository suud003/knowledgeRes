# User Request Insight Workbench Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a local Web App that uploads weekly AI assistant request CSVs, filters system/noise inputs, clusters real user questions, supports detailed filtering, and surfaces user needs plus AI feature opportunities.

**Architecture:** Add a focused Python package, `user_request_insight`, under `src/`. The backend is FastAPI, stores JSON/CSV snapshots under `data/raw/user_request_insight_workbench/`, and serves a lightweight static frontend. Deterministic processing is in Python; model-analysis fields are represented by a local heuristic analyzer in v1 and designed for later model-provider replacement.

**Tech Stack:** Python 3.10+, pandas, FastAPI, uvicorn, python-multipart, scikit-learn, pytest, vanilla HTML/CSS/JavaScript.

---

## File Structure

- Modify: `pyproject.toml`
  - Add runtime dependencies: `pandas`, `fastapi`, `uvicorn`, `python-multipart`, `scikit-learn`.
  - Add script: `user-request-insight = "user_request_insight.server:main"`.
  - Add package to hatch build include/package lists.
- Create: `src/user_request_insight/__init__.py`
  - Package marker and version.
- Create: `src/user_request_insight/models.py`
  - Dataclasses / typed dictionaries for batches, filters, cluster summaries, opportunities, and dataset response objects.
- Create: `src/user_request_insight/filters.py`
  - Deterministic noise and system-template filters.
- Create: `src/user_request_insight/processor.py`
  - CSV validation, normalization, deterministic category tagging, real-request extraction, and aggregate metrics.
- Create: `src/user_request_insight/clustering.py`
  - TF-IDF + K-means coarse clustering and representative question extraction.
- Create: `src/user_request_insight/analyzer.py`
  - v1 heuristic analyzer for underlying user needs, solution path, priority, and AI feature opportunities.
- Create: `src/user_request_insight/storage.py`
  - Batch snapshot persistence and dataset loading.
- Create: `src/user_request_insight/server.py`
  - FastAPI app, upload endpoint, batch listing, dataset endpoint, export endpoint, and static frontend serving.
- Create: `src/user_request_insight/static/index.html`
  - Single-page workbench shell.
- Create: `src/user_request_insight/static/styles.css`
  - Quiet dashboard styling.
- Create: `src/user_request_insight/static/app.js`
  - Upload, fetch, filter, render, search, and export interactions.
- Create: `tests/user_request_insight/test_filters.py`
- Create: `tests/user_request_insight/test_processor.py`
- Create: `tests/user_request_insight/test_clustering.py`
- Create: `tests/user_request_insight/test_analyzer.py`
- Create: `tests/user_request_insight/test_storage.py`
- Create: `tests/user_request_insight/test_server.py`
- Create: `docs/user-request-insight-workbench.md`
  - Usage instructions for weekly upload and local server launch.

---

### Task 1: Package Dependencies And Scaffold

**Files:**
- Modify: `pyproject.toml`
- Create: `src/user_request_insight/__init__.py`
- Create: `tests/user_request_insight/test_package.py`

- [ ] **Step 1: Write package import test**

Create `tests/user_request_insight/test_package.py`:

```python
from user_request_insight import __version__


def test_package_exports_version() -> None:
    assert __version__ == "0.1.0"
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```powershell
$env:PYTHONUTF8='1'; python -m pytest tests/user_request_insight/test_package.py -q
```

Expected: FAIL with `ModuleNotFoundError: No module named 'user_request_insight'`.

- [ ] **Step 3: Create package marker**

Create `src/user_request_insight/__init__.py`:

```python
"""Local user request insight workbench."""

__version__ = "0.1.0"
```

- [ ] **Step 4: Update project metadata**

Modify `pyproject.toml`:

```toml
dependencies = [
    "click>=8.1.0",
    "pyyaml>=6.0",
    "httpx>=0.27.0",
    "mcp>=1.0.0",
    "rich>=13.0.0",
    "trafilatura>=1.6.0",
    "beautifulsoup4>=4.12.0",
    "openpyxl>=3.1.0",
    "python-docx>=1.1.0",
    "playwright>=1.40.0",
    "pdfplumber>=0.10.0",
    "pypdf>=4.0.0",
    "pandas>=2.2.0",
    "fastapi>=0.115.0",
    "uvicorn>=0.30.0",
    "python-multipart>=0.0.9",
    "scikit-learn>=1.5.0",
]
```

Add the script under `[project.scripts]`:

```toml
user-request-insight = "user_request_insight.server:main"
```

Update hatch build includes:

```toml
[tool.hatch.build.targets.sdist]
include = ["src/pa", "src/md_to_excel_mcp", "src/excel_to_md_mcp", "src/md_to_xmind_mcp", "src/pdf_to_md_mcp", "src/user_request_insight"]

[tool.hatch.build.targets.wheel]
packages = ["src/pa", "src/md_to_excel_mcp", "src/excel_to_md_mcp", "src/md_to_xmind_mcp", "src/pdf_to_md_mcp", "src/user_request_insight"]
```

- [ ] **Step 5: Run test to verify it passes**

Run:

```powershell
$env:PYTHONUTF8='1'; python -m pytest tests/user_request_insight/test_package.py -q
```

Expected: PASS.

- [ ] **Step 6: Commit**

```powershell
git add pyproject.toml src/user_request_insight/__init__.py tests/user_request_insight/test_package.py
git commit -m "feat: scaffold user request insight package"
```

---

### Task 2: Filtering Rules

**Files:**
- Create: `src/user_request_insight/filters.py`
- Create: `tests/user_request_insight/test_filters.py`

- [ ] **Step 1: Write filtering tests**

Create `tests/user_request_insight/test_filters.py`:

```python
from user_request_insight.filters import classify_filter_reason, is_real_user_request


def test_filters_empty_and_low_information_inputs() -> None:
    assert classify_filter_reason("") == "empty"
    assert classify_filter_reason("hi") == "low_information"
    assert classify_filter_reason("yes") == "low_information"
    assert classify_filter_reason("1") == "low_information"
    assert not is_real_user_request("help me")


def test_filters_image_and_video_system_templates() -> None:
    assert classify_filter_reason(
        "please extract the main content of this image and generate a combined object for me."
    ) == "system_template"
    assert classify_filter_reason(
        "help me extract an emote from the video and generate a character animation."
    ) == "system_template"
    assert classify_filter_reason("请提取这张图片的主体内容并为我生成组合拼装") == "system_template"
    assert classify_filter_reason("帮我从视频里提取动作，并生成一段骨骼动画") == "system_template"


def test_keeps_real_questions() -> None:
    assert is_real_user_request("How do creators use visual programming to distribute equipment?")
    assert is_real_user_request("为什么试玩一分钟后检测报告显示有风险？")
```

- [ ] **Step 2: Run tests to verify they fail**

Run:

```powershell
$env:PYTHONUTF8='1'; python -m pytest tests/user_request_insight/test_filters.py -q
```

Expected: FAIL with missing `user_request_insight.filters`.

- [ ] **Step 3: Implement filters**

Create `src/user_request_insight/filters.py`:

```python
from __future__ import annotations

LOW_INFORMATION_INPUTS = {
    "",
    "hi",
    "hello",
    "help",
    "help me",
    "yes",
    "yeah",
    "ok",
    "okay",
    "more",
    "1",
    "2",
    "3",
    "是",
    "你好",
    "帮助",
    "帮帮我",
    "更多",
    "نعم",
    "مرحبا",
    "да",
    "si",
}

SYSTEM_TEMPLATE_NEEDLES = (
    "extract the main content",
    "extract an emote",
    "character animation",
    "combined object for me",
    "main content of this image",
    "from the video",
    "video and generate",
    "this image and generate",
    "please extract",
    "提取这张图片",
    "图片的主体",
    "从视频里提取",
    "生成一段骨骼动画",
    "生成角色动画",
    "主体内容并为我生成组合",
    "ana içeri",
    "изображ",
    "الفيديو",
    "المحتوى الرئيسي",
    "görsel",
    "hình ảnh",
    "gambar",
    "hauptinhalt",
    "extraire le contenu",
)


def normalize_text(value: object) -> str:
    return "" if value is None else " ".join(str(value).strip().lower().split())


def classify_filter_reason(content: object) -> str | None:
    text = normalize_text(content)
    if not text:
        return "empty"
    if text in LOW_INFORMATION_INPUTS or len(text) <= 2:
        return "low_information"
    if any(needle in text for needle in SYSTEM_TEMPLATE_NEEDLES):
        return "system_template"
    return None


def is_real_user_request(content: object) -> bool:
    return classify_filter_reason(content) is None
```

- [ ] **Step 4: Run tests to verify they pass**

Run:

```powershell
$env:PYTHONUTF8='1'; python -m pytest tests/user_request_insight/test_filters.py -q
```

Expected: PASS.

- [ ] **Step 5: Commit**

```powershell
git add src/user_request_insight/filters.py tests/user_request_insight/test_filters.py
git commit -m "feat: add user request filtering rules"
```

---

### Task 3: Models And CSV Processor

**Files:**
- Create: `src/user_request_insight/models.py`
- Create: `src/user_request_insight/processor.py`
- Create: `tests/user_request_insight/test_processor.py`

- [ ] **Step 1: Write processor tests**

Create `tests/user_request_insight/test_processor.py`:

```python
from pathlib import Path

import pandas as pd
import pytest

from user_request_insight.processor import REQUIRED_COLUMNS, ProcessingError, process_csv


def write_csv(path: Path, rows: list[dict[str, object]]) -> None:
    pd.DataFrame(rows).to_csv(path, index=False, encoding="utf-8-sig")


def base_row(**overrides: object) -> dict[str, object]:
    row: dict[str, object] = {
        "dt": 20260624,
        "dteventtime": "2026/6/24 12:00",
        "uid": 1,
        "vopenid": "v1",
        "competency_tag_v2": "中高能力",
        "locallang": "zh",
        "sceneid": 0,
        "chatsubscene": 0,
        "intent": '["intent","qa"]',
        "content": "如何用可视化编程分发装备？",
    }
    row.update(overrides)
    return row


def test_process_csv_filters_and_normalizes(tmp_path: Path) -> None:
    path = tmp_path / "requests.csv"
    write_csv(
        path,
        [
            base_row(content="如何用可视化编程分发装备？"),
            base_row(uid=2, content="hi"),
            base_row(uid=3, intent='["modgen"]', content="Generate a water well by combining objects."),
        ],
    )

    result = process_csv(path, batch_id="week-1")

    assert result.batch.batch_id == "week-1"
    assert result.batch.raw_rows == 3
    assert result.batch.real_rows == 2
    assert result.batch.filtered_rows == 1
    assert result.requests[0].intent_leaf == "qa"
    assert result.requests[0].solution_path == "model"
    assert result.requests[1].intent_leaf == "modgen"


def test_process_csv_reports_missing_columns(tmp_path: Path) -> None:
    path = tmp_path / "bad.csv"
    pd.DataFrame([{"content": "hello"}]).to_csv(path, index=False, encoding="utf-8-sig")

    with pytest.raises(ProcessingError) as exc:
        process_csv(path, batch_id="bad")

    assert "Missing required columns" in str(exc.value)
    assert REQUIRED_COLUMNS[0] in str(exc.value)
```

- [ ] **Step 2: Run tests to verify they fail**

Run:

```powershell
$env:PYTHONUTF8='1'; python -m pytest tests/user_request_insight/test_processor.py -q
```

Expected: FAIL with missing modules.

- [ ] **Step 3: Implement models**

Create `src/user_request_insight/models.py`:

```python
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Literal

SolutionPath = Literal["code", "model", "ops_config", "product_feature"]


@dataclass(frozen=True)
class BatchSummary:
    batch_id: str
    raw_rows: int
    real_rows: int
    filtered_rows: int
    date_min: str
    date_max: str

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True)
class RequestRecord:
    row_id: int
    content: str
    content_norm: str
    competency_tag_v2: str
    locallang: str
    sceneid: str
    chatsubscene: str
    intent_leaf: str
    product_category: str
    tendency_cluster: str
    user_need_theme: str
    solution_path: SolutionPath
    priority: str
    filter_reason: str | None = None
    problem_cluster_id: int | None = None
    problem_cluster_name: str | None = None

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True)
class ClusterSummary:
    cluster_id: int
    name: str
    rows: int
    representative_questions: list[dict[str, object]]
    keywords: list[str] = field(default_factory=list)
    underlying_need: str = ""
    solution_path: SolutionPath = "model"
    priority: str = "三级"

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True)
class Opportunity:
    title: str
    evidence_count: int
    solution_path: SolutionPath
    priority: str
    description: str
    evidence_questions: list[str]

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True)
class ProcessedDataset:
    batch: BatchSummary
    requests: list[RequestRecord]
    filtered_counts: dict[str, int]

    def to_dict(self) -> dict[str, object]:
        return {
            "batch": self.batch.to_dict(),
            "requests": [request.to_dict() for request in self.requests],
            "filtered_counts": self.filtered_counts,
        }
```

- [ ] **Step 4: Implement processor**

Create `src/user_request_insight/processor.py`:

```python
from __future__ import annotations

import ast
from collections import Counter
from pathlib import Path

import pandas as pd

from user_request_insight.filters import classify_filter_reason, normalize_text
from user_request_insight.models import BatchSummary, ProcessedDataset, RequestRecord, SolutionPath

REQUIRED_COLUMNS = [
    "dt",
    "dteventtime",
    "uid",
    "vopenid",
    "competency_tag_v2",
    "locallang",
    "sceneid",
    "chatsubscene",
    "intent",
    "content",
]


class ProcessingError(ValueError):
    pass


def parse_intent(raw: object) -> list[str]:
    text = "" if pd.isna(raw) else str(raw).strip()
    if not text or text == r"\N":
        return [r"\N"]
    try:
        parsed = ast.literal_eval(text)
    except (SyntaxError, ValueError):
        return [text]
    if isinstance(parsed, list):
        return [str(item) for item in parsed]
    return [text]


def intent_leaf(raw: object) -> str:
    parts = [part for part in parse_intent(raw) if part and part != "intent"]
    if not parts:
        return "intent_only"
    if parts == [r"\N"]:
        return r"\N"
    return "+".join(sorted(dict.fromkeys(parts)))


def validate_columns(df: pd.DataFrame) -> None:
    missing = [column for column in REQUIRED_COLUMNS if column not in df.columns]
    if missing:
        raise ProcessingError(f"Missing required columns: {', '.join(missing)}")


def product_category(intent: str, text: str) -> str:
    if not text:
        return "空内容/无效输入"
    if "modgen" in intent or "generate" in text or "组合" in text or "拼装" in text:
        return "组合物生成/拼装创作"
    if "modsearch" in intent:
        return "素材搜索/推荐"
    if "mocap" in intent or "动作" in text or "animation" in text:
        return "动作提取/骨骼动画"
    if "performance" in text or "性能" in text:
        return "编辑器操作/规则咨询"
    if "qa" in intent:
        return "知识问答/规则查询"
    return "其他/未归类"


def tendency_cluster(intent: str, text: str) -> str:
    if "visual programming" in text or "可视化编程" in text or "装备" in text:
        return "可视化编程与装备配置"
    if "performance" in text or "性能" in text:
        return "性能负载与优化"
    if "modgen" in intent:
        return "组合物/道具资产生成"
    if "qa" in intent:
        return "规则问答与编辑器概念"
    return "其他长尾诉求"


def solution_path_for(category: str, cluster: str) -> SolutionPath:
    if cluster in {"性能负载与优化"}:
        return "code"
    if category in {"组合物生成/拼装创作", "动作提取/骨骼动画"}:
        return "product_feature"
    if cluster in {"可视化编程与装备配置"}:
        return "model"
    return "model"


def priority_for(row_count_hint: int, path: SolutionPath) -> str:
    if row_count_hint >= 1000 or path == "code":
        return "一级"
    if path in {"model", "product_feature"}:
        return "二级"
    return "三级"


def process_csv(path: Path, batch_id: str) -> ProcessedDataset:
    df = pd.read_csv(path, encoding="utf-8-sig")
    validate_columns(df)

    filtered_counts: Counter[str] = Counter()
    records: list[RequestRecord] = []
    real_index = 0

    for source_index, row in df.iterrows():
        content = "" if pd.isna(row["content"]) else str(row["content"])
        reason = classify_filter_reason(content)
        if reason is not None:
            filtered_counts[reason] += 1
            continue
        text = normalize_text(content)
        leaf = intent_leaf(row["intent"])
        category = product_category(leaf, text)
        cluster = tendency_cluster(leaf, text)
        path_value = solution_path_for(category, cluster)
        real_index += 1
        records.append(
            RequestRecord(
                row_id=int(source_index),
                content=content,
                content_norm=text,
                competency_tag_v2=str(row["competency_tag_v2"]),
                locallang=str(row["locallang"]),
                sceneid=str(row["sceneid"]),
                chatsubscene=str(row["chatsubscene"]),
                intent_leaf=leaf,
                product_category=category,
                tendency_cluster=cluster,
                user_need_theme=cluster,
                solution_path=path_value,
                priority=priority_for(real_index, path_value),
            )
        )

    date_min = str(df["dt"].min())
    date_max = str(df["dt"].max())
    batch = BatchSummary(
        batch_id=batch_id,
        raw_rows=int(len(df)),
        real_rows=len(records),
        filtered_rows=sum(filtered_counts.values()),
        date_min=date_min,
        date_max=date_max,
    )
    return ProcessedDataset(batch=batch, requests=records, filtered_counts=dict(filtered_counts))
```

- [ ] **Step 5: Run processor tests**

Run:

```powershell
$env:PYTHONUTF8='1'; python -m pytest tests/user_request_insight/test_processor.py -q
```

Expected: PASS.

- [ ] **Step 6: Commit**

```powershell
git add src/user_request_insight/models.py src/user_request_insight/processor.py tests/user_request_insight/test_processor.py
git commit -m "feat: process uploaded request csv"
```

---

### Task 4: Clustering

**Files:**
- Create: `src/user_request_insight/clustering.py`
- Create: `tests/user_request_insight/test_clustering.py`

- [ ] **Step 1: Write clustering tests**

Create `tests/user_request_insight/test_clustering.py`:

```python
from user_request_insight.clustering import cluster_questions
from user_request_insight.models import RequestRecord


def record(row_id: int, content: str) -> RequestRecord:
    return RequestRecord(
        row_id=row_id,
        content=content,
        content_norm=content.lower(),
        competency_tag_v2="中高能力",
        locallang="zh",
        sceneid="0",
        chatsubscene="0",
        intent_leaf="qa",
        product_category="知识问答/规则查询",
        tendency_cluster="规则问答与编辑器概念",
        user_need_theme="规则问答与编辑器概念",
        solution_path="model",
        priority="二级",
    )


def test_cluster_questions_assigns_ids_and_representatives() -> None:
    records = [
        record(1, "如何用可视化编程分发装备"),
        record(2, "遍历数组积木是什么"),
        record(3, "为什么性能检测显示风险"),
        record(4, "怎么优化性能负载"),
    ]

    clustered, clusters = cluster_questions(records, cluster_count=2)

    assert len(clustered) == 4
    assert len(clusters) == 2
    assert all(item.problem_cluster_id is not None for item in clustered)
    assert all(cluster.representative_questions for cluster in clusters)
```

- [ ] **Step 2: Run tests to verify they fail**

Run:

```powershell
$env:PYTHONUTF8='1'; python -m pytest tests/user_request_insight/test_clustering.py -q
```

Expected: FAIL with missing module.

- [ ] **Step 3: Implement clustering**

Create `src/user_request_insight/clustering.py`:

```python
from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import replace

from sklearn.cluster import KMeans
from sklearn.feature_extraction.text import TfidfVectorizer

from user_request_insight.models import ClusterSummary, RequestRecord


def safe_cluster_count(row_count: int, requested: int) -> int:
    if row_count <= 1:
        return 1
    return max(1, min(requested, row_count))


def cluster_questions(
    records: list[RequestRecord],
    cluster_count: int = 12,
) -> tuple[list[RequestRecord], list[ClusterSummary]]:
    if not records:
        return [], []

    count = safe_cluster_count(len(records), cluster_count)
    texts = [record.content_norm or record.content for record in records]
    vectorizer = TfidfVectorizer(max_features=2000, ngram_range=(1, 2), min_df=1)
    matrix = vectorizer.fit_transform(texts)
    labels = KMeans(n_clusters=count, n_init=10, random_state=42).fit_predict(matrix)

    grouped: dict[int, list[RequestRecord]] = defaultdict(list)
    clustered: list[RequestRecord] = []
    for record, label in zip(records, labels, strict=True):
        updated = replace(
            record,
            problem_cluster_id=int(label),
            problem_cluster_name=f"问题簇 {int(label) + 1}",
        )
        clustered.append(updated)
        grouped[int(label)].append(updated)

    clusters: list[ClusterSummary] = []
    feature_names = vectorizer.get_feature_names_out()
    for label, items in sorted(grouped.items()):
        question_counts = Counter(item.content for item in items)
        representative = [
            {"question": question, "count": count}
            for question, count in question_counts.most_common(8)
        ]
        cluster_rows = matrix[[records.index(next(r for r in records if r.row_id == item.row_id)) for item in items]]
        weights = cluster_rows.sum(axis=0).A1
        top_indices = weights.argsort()[::-1][:8]
        keywords = [feature_names[index] for index in top_indices if weights[index] > 0]
        clusters.append(
            ClusterSummary(
                cluster_id=label,
                name=f"问题簇 {label + 1}",
                rows=len(items),
                representative_questions=representative,
                keywords=keywords,
            )
        )

    return clustered, clusters
```

- [ ] **Step 4: Run clustering tests**

Run:

```powershell
$env:PYTHONUTF8='1'; python -m pytest tests/user_request_insight/test_clustering.py -q
```

Expected: PASS.

- [ ] **Step 5: Commit**

```powershell
git add src/user_request_insight/clustering.py tests/user_request_insight/test_clustering.py
git commit -m "feat: add request clustering"
```

---

### Task 5: Heuristic Analyzer

**Files:**
- Create: `src/user_request_insight/analyzer.py`
- Create: `tests/user_request_insight/test_analyzer.py`

- [ ] **Step 1: Write analyzer tests**

Create `tests/user_request_insight/test_analyzer.py`:

```python
from user_request_insight.analyzer import analyze_clusters
from user_request_insight.models import ClusterSummary


def test_analyze_clusters_adds_need_and_opportunities() -> None:
    clusters = [
        ClusterSummary(
            cluster_id=0,
            name="问题簇 1",
            rows=120,
            keywords=["性能", "检测", "风险"],
            representative_questions=[{"question": "为什么性能检测显示有风险？", "count": 6}],
        ),
        ClusterSummary(
            cluster_id=1,
            name="问题簇 2",
            rows=80,
            keywords=["装备", "可视化编程"],
            representative_questions=[{"question": "如何分发装备？", "count": 9}],
        ),
    ]

    analyzed, opportunities = analyze_clusters(clusters)

    assert analyzed[0].underlying_need
    assert analyzed[0].solution_path == "code"
    assert opportunities
    assert any("性能" in item.title for item in opportunities)
```

- [ ] **Step 2: Run tests to verify they fail**

Run:

```powershell
$env:PYTHONUTF8='1'; python -m pytest tests/user_request_insight/test_analyzer.py -q
```

Expected: FAIL with missing analyzer.

- [ ] **Step 3: Implement analyzer**

Create `src/user_request_insight/analyzer.py`:

```python
from __future__ import annotations

from dataclasses import replace

from user_request_insight.models import ClusterSummary, Opportunity, SolutionPath


def infer_cluster(cluster: ClusterSummary) -> tuple[str, str, SolutionPath, str]:
    text = " ".join(cluster.keywords + [str(q["question"]) for q in cluster.representative_questions])
    if "性能" in text or "performance" in text or "风险" in text:
        return "性能诊断与优化", "用户想定位性能风险并获得可执行优化建议。", "code", "一级"
    if "装备" in text or "可视化" in text or "array" in text:
        return "可视化编程蓝图", "用户想把玩法逻辑转成编辑器积木和参数配置。", "model", "一级"
    if "生成" in text or "素材" in text or "吉他" in text or "龙舟" in text:
        return "可编辑资产生成", "用户想快速获得可编辑素材或组合物资产。", "product_feature", "二级"
    if "创作者" in text or "没人玩" in text:
        return "创作者成长诊断", "用户想提升地图质量、曝光和创作水平。", "ops_config", "二级"
    return "通用问题理解", "用户想理解规则或获得具体操作指引。", "model", "三级"


def analyze_clusters(
    clusters: list[ClusterSummary],
) -> tuple[list[ClusterSummary], list[Opportunity]]:
    analyzed: list[ClusterSummary] = []
    opportunities: list[Opportunity] = []

    for cluster in clusters:
        name, need, path, priority = infer_cluster(cluster)
        updated = replace(
            cluster,
            name=name,
            underlying_need=need,
            solution_path=path,
            priority=priority,
        )
        analyzed.append(updated)
        opportunities.append(
            Opportunity(
                title=f"{name}助手",
                evidence_count=cluster.rows,
                solution_path=path,
                priority=priority,
                description=need,
                evidence_questions=[
                    str(item["question"]) for item in cluster.representative_questions[:5]
                ],
            )
        )

    return analyzed, opportunities
```

- [ ] **Step 4: Run analyzer tests**

Run:

```powershell
$env:PYTHONUTF8='1'; python -m pytest tests/user_request_insight/test_analyzer.py -q
```

Expected: PASS.

- [ ] **Step 5: Commit**

```powershell
git add src/user_request_insight/analyzer.py tests/user_request_insight/test_analyzer.py
git commit -m "feat: add request insight analyzer"
```

---

### Task 6: Snapshot Storage

**Files:**
- Create: `src/user_request_insight/storage.py`
- Create: `tests/user_request_insight/test_storage.py`

- [ ] **Step 1: Write storage tests**

Create `tests/user_request_insight/test_storage.py`:

```python
from pathlib import Path

from user_request_insight.models import BatchSummary, ProcessedDataset
from user_request_insight.storage import InsightStore


def test_store_saves_and_lists_batches(tmp_path: Path) -> None:
    store = InsightStore(tmp_path)
    dataset = ProcessedDataset(
        batch=BatchSummary(
            batch_id="week-1",
            raw_rows=10,
            real_rows=8,
            filtered_rows=2,
            date_min="20260601",
            date_max="20260607",
        ),
        requests=[],
        filtered_counts={"empty": 2},
    )

    store.save_dataset(dataset, clusters=[], opportunities=[])

    assert store.list_batches()[0]["batch_id"] == "week-1"
    loaded = store.load_dataset("week-1")
    assert loaded["batch"]["raw_rows"] == 10
```

- [ ] **Step 2: Run tests to verify they fail**

Run:

```powershell
$env:PYTHONUTF8='1'; python -m pytest tests/user_request_insight/test_storage.py -q
```

Expected: FAIL with missing storage.

- [ ] **Step 3: Implement storage**

Create `src/user_request_insight/storage.py`:

```python
from __future__ import annotations

import json
from pathlib import Path

from user_request_insight.models import ClusterSummary, Opportunity, ProcessedDataset

DEFAULT_STORE_DIR = Path("data/raw/user_request_insight_workbench")


class InsightStore:
    def __init__(self, root: Path = DEFAULT_STORE_DIR) -> None:
        self.root = root
        self.batches_dir = self.root / "batches"
        self.batches_dir.mkdir(parents=True, exist_ok=True)

    def batch_dir(self, batch_id: str) -> Path:
        return self.batches_dir / batch_id

    def save_dataset(
        self,
        dataset: ProcessedDataset,
        clusters: list[ClusterSummary],
        opportunities: list[Opportunity],
    ) -> None:
        target = self.batch_dir(dataset.batch.batch_id)
        target.mkdir(parents=True, exist_ok=True)
        payload = dataset.to_dict()
        payload["clusters"] = [cluster.to_dict() for cluster in clusters]
        payload["opportunities"] = [opportunity.to_dict() for opportunity in opportunities]
        (target / "dataset.json").write_text(
            json.dumps(payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def load_dataset(self, batch_id: str) -> dict[str, object]:
        path = self.batch_dir(batch_id) / "dataset.json"
        return json.loads(path.read_text(encoding="utf-8"))

    def list_batches(self) -> list[dict[str, object]]:
        batches: list[dict[str, object]] = []
        for path in sorted(self.batches_dir.glob("*/dataset.json"), reverse=True):
            payload = json.loads(path.read_text(encoding="utf-8"))
            batches.append(payload["batch"])
        return batches
```

- [ ] **Step 4: Run storage tests**

Run:

```powershell
$env:PYTHONUTF8='1'; python -m pytest tests/user_request_insight/test_storage.py -q
```

Expected: PASS.

- [ ] **Step 5: Commit**

```powershell
git add src/user_request_insight/storage.py tests/user_request_insight/test_storage.py
git commit -m "feat: persist insight batches"
```

---

### Task 7: FastAPI Backend

**Files:**
- Create: `src/user_request_insight/server.py`
- Create: `tests/user_request_insight/test_server.py`

- [ ] **Step 1: Write API tests**

Create `tests/user_request_insight/test_server.py`:

```python
from pathlib import Path

import pandas as pd
from fastapi.testclient import TestClient

from user_request_insight.server import create_app
from user_request_insight.storage import InsightStore


def test_upload_and_fetch_dataset(tmp_path: Path) -> None:
    csv_path = tmp_path / "requests.csv"
    pd.DataFrame(
        [
            {
                "dt": 20260624,
                "dteventtime": "2026/6/24 12:00",
                "uid": 1,
                "vopenid": "v1",
                "competency_tag_v2": "中高能力",
                "locallang": "zh",
                "sceneid": 0,
                "chatsubscene": 0,
                "intent": '["intent","qa"]',
                "content": "如何用可视化编程分发装备？",
            }
        ]
    ).to_csv(csv_path, index=False, encoding="utf-8-sig")

    app = create_app(InsightStore(tmp_path / "store"))
    client = TestClient(app)

    with csv_path.open("rb") as handle:
        response = client.post(
            "/api/upload",
            files={"file": ("requests.csv", handle, "text/csv")},
            data={"batch_id": "week-1"},
        )

    assert response.status_code == 200
    assert response.json()["batch"]["batch_id"] == "week-1"
    assert client.get("/api/batches").json()[0]["batch_id"] == "week-1"
    dataset = client.get("/api/datasets/week-1").json()
    assert dataset["batch"]["real_rows"] == 1
```

- [ ] **Step 2: Run tests to verify they fail**

Run:

```powershell
$env:PYTHONUTF8='1'; python -m pytest tests/user_request_insight/test_server.py -q
```

Expected: FAIL with missing server.

- [ ] **Step 3: Implement API server**

Create `src/user_request_insight/server.py`:

```python
from __future__ import annotations

import shutil
from pathlib import Path
from tempfile import NamedTemporaryFile

import uvicorn
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from user_request_insight.analyzer import analyze_clusters
from user_request_insight.clustering import cluster_questions
from user_request_insight.processor import ProcessingError, process_csv
from user_request_insight.storage import DEFAULT_STORE_DIR, InsightStore

STATIC_DIR = Path(__file__).parent / "static"


def create_app(store: InsightStore | None = None) -> FastAPI:
    app = FastAPI(title="User Request Insight Workbench")
    active_store = store or InsightStore(DEFAULT_STORE_DIR)

    if STATIC_DIR.exists():
        app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

    @app.get("/", response_class=HTMLResponse)
    def index() -> FileResponse:
        return FileResponse(STATIC_DIR / "index.html")

    @app.get("/api/batches")
    def batches() -> list[dict[str, object]]:
        return active_store.list_batches()

    @app.get("/api/datasets/{batch_id}")
    def dataset(batch_id: str) -> dict[str, object]:
        try:
            return active_store.load_dataset(batch_id)
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail="Batch not found") from exc

    @app.post("/api/upload")
    def upload(
        file: UploadFile = File(...),
        batch_id: str = Form(...),
        cluster_count: int = Form(12),
    ) -> JSONResponse:
        suffix = Path(file.filename or "upload.csv").suffix or ".csv"
        with NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            shutil.copyfileobj(file.file, tmp)
            tmp_path = Path(tmp.name)
        try:
            processed = process_csv(tmp_path, batch_id=batch_id)
            clustered_requests, clusters = cluster_questions(processed.requests, cluster_count)
            processed = type(processed)(
                batch=processed.batch,
                requests=clustered_requests,
                filtered_counts=processed.filtered_counts,
            )
            analyzed_clusters, opportunities = analyze_clusters(clusters)
            active_store.save_dataset(processed, analyzed_clusters, opportunities)
            payload = processed.to_dict()
            payload["clusters"] = [cluster.to_dict() for cluster in analyzed_clusters]
            payload["opportunities"] = [opportunity.to_dict() for opportunity in opportunities]
            return JSONResponse(payload)
        except ProcessingError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        finally:
            tmp_path.unlink(missing_ok=True)

    return app


app = create_app()


def main() -> None:
    uvicorn.run("user_request_insight.server:app", host="127.0.0.1", port=8765, reload=False)


if __name__ == "__main__":
    main()
```

- [ ] **Step 4: Run API tests**

Run:

```powershell
$env:PYTHONUTF8='1'; python -m pytest tests/user_request_insight/test_server.py -q
```

Expected: PASS.

- [ ] **Step 5: Commit**

```powershell
git add src/user_request_insight/server.py tests/user_request_insight/test_server.py
git commit -m "feat: add insight workbench api"
```

---

### Task 8: Static Frontend

**Files:**
- Create: `src/user_request_insight/static/index.html`
- Create: `src/user_request_insight/static/styles.css`
- Create: `src/user_request_insight/static/app.js`
- Create: `tests/user_request_insight/test_static_frontend.py`

- [ ] **Step 1: Write static frontend smoke test**

Create `tests/user_request_insight/test_static_frontend.py`:

```python
from pathlib import Path


STATIC = Path("src/user_request_insight/static")


def test_static_frontend_contains_required_controls() -> None:
    html = (STATIC / "index.html").read_text(encoding="utf-8")
    js = (STATIC / "app.js").read_text(encoding="utf-8")

    assert "上传 CSV" in html
    assert "用户层级" in html
    assert "用户意图" in html
    assert "解决路径" in html
    assert "用户问题专辑" in html
    assert "fetch('/api/upload'" in js or 'fetch("/api/upload"' in js
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```powershell
$env:PYTHONUTF8='1'; python -m pytest tests/user_request_insight/test_static_frontend.py -q
```

Expected: FAIL because static files do not exist.

- [ ] **Step 3: Create frontend HTML**

Create `src/user_request_insight/static/index.html` with this structure:

```html
<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>用户请求洞察工作台</title>
  <link rel="stylesheet" href="/static/styles.css">
</head>
<body>
  <main class="app">
    <header class="topbar">
      <div>
        <h1>用户请求洞察工作台</h1>
        <p>上传每周 CSV，筛选真实用户问题，查看问题聚类、本质诉求和 AI 功能机会。</p>
      </div>
      <form id="uploadForm" class="upload">
        <input id="batchId" name="batch_id" aria-label="批次，例如 2026-W26" required>
        <input id="csvFile" name="file" type="file" accept=".csv" required>
        <button type="submit">上传 CSV</button>
      </form>
    </header>

    <section class="layout">
      <aside class="filters">
        <h2>筛选条件</h2>
        <label>批次<select id="batchFilter"></select></label>
        <label>用户层级<select id="levelFilter"><option value="">全部</option></select></label>
        <label>用户意图<select id="intentFilter"><option value="">全部</option></select></label>
        <label>语言<select id="languageFilter"><option value="">全部</option></select></label>
        <label>场景<input id="sceneFilter" aria-label="sceneid"></label>
        <label>问题簇<select id="clusterFilter"><option value="">全部</option></select></label>
        <label>解决路径<select id="solutionFilter"><option value="">全部</option></select></label>
        <label>关键词<input id="keywordFilter" aria-label="搜索用户问题"></label>
        <button id="resetFilters" type="button">重置筛选</button>
      </aside>

      <section class="content">
        <div id="status" class="status">请上传 CSV 或选择已有批次。</div>
        <section id="metrics" class="metrics"></section>
        <section class="grid">
          <div class="panel"><h2>问题簇总览</h2><div id="clusters"></div></div>
          <div class="panel"><h2>AI 功能机会池</h2><div id="opportunities"></div></div>
        </section>
        <section class="panel">
          <h2>用户问题专辑</h2>
          <div id="questionAlbum"></div>
        </section>
      </section>
    </section>
  </main>
  <script src="/static/app.js"></script>
</body>
</html>
```

- [ ] **Step 4: Create frontend CSS**

Create `src/user_request_insight/static/styles.css`:

```css
* { box-sizing: border-box; }
body {
  margin: 0;
  background: #f6f7fb;
  color: #172033;
  font-family: "Microsoft YaHei", "PingFang SC", Arial, sans-serif;
}
.app { max-width: 1360px; margin: 0 auto; padding: 24px; }
.topbar {
  display: flex;
  justify-content: space-between;
  gap: 16px;
  align-items: flex-start;
  border-bottom: 1px solid #d9e0ea;
  padding-bottom: 18px;
}
h1, h2, h3 { letter-spacing: 0; }
h1 { margin: 0 0 6px; font-size: 30px; }
h2 { margin: 0 0 12px; font-size: 18px; }
p { margin: 0; color: #667085; }
.upload { display: flex; gap: 8px; flex-wrap: wrap; justify-content: flex-end; }
input, select, button {
  border: 1px solid #d9e0ea;
  border-radius: 8px;
  padding: 9px 10px;
  background: #fff;
}
button { background: #3164d4; color: #fff; cursor: pointer; }
.layout { display: grid; grid-template-columns: 280px minmax(0, 1fr); gap: 16px; margin-top: 18px; }
.filters, .panel, .status {
  background: #fff;
  border: 1px solid #d9e0ea;
  border-radius: 8px;
  padding: 16px;
}
.filters { align-self: start; position: sticky; top: 16px; }
.filters label { display: grid; gap: 6px; margin-bottom: 12px; color: #344054; font-size: 13px; }
.metrics { display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); gap: 10px; margin: 14px 0; }
.metric { background: #fff; border: 1px solid #d9e0ea; border-radius: 8px; padding: 14px; }
.metric b { display: block; font-size: 22px; margin-bottom: 4px; }
.grid { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; margin-bottom: 14px; }
.item { border-bottom: 1px solid #edf1f6; padding: 10px 0; }
.item:last-child { border-bottom: 0; }
.badge { display: inline-block; margin-right: 6px; padding: 2px 7px; border-radius: 999px; background: #eef2ff; font-size: 12px; color: #344054; }
@media (max-width: 980px) {
  .topbar, .layout, .grid, .metrics { grid-template-columns: 1fr; display: grid; }
  .filters { position: static; }
}
```

- [ ] **Step 5: Create frontend JavaScript**

Create `src/user_request_insight/static/app.js`:

```javascript
let currentDataset = null;
let filteredRequests = [];

const $ = (id) => document.getElementById(id);

function unique(values) {
  return Array.from(new Set(values.filter(Boolean))).sort();
}

function optionList(values) {
  return '<option value="">全部</option>' + values.map((v) => `<option value="${v}">${v}</option>`).join('');
}

function setStatus(text) {
  $('status').textContent = text;
}

function populateFilters(dataset) {
  const requests = dataset.requests || [];
  $('levelFilter').innerHTML = optionList(unique(requests.map((r) => r.competency_tag_v2)));
  $('intentFilter').innerHTML = optionList(unique(requests.map((r) => r.intent_leaf)));
  $('languageFilter').innerHTML = optionList(unique(requests.map((r) => r.locallang)));
  $('clusterFilter').innerHTML = optionList(unique(requests.map((r) => r.problem_cluster_name)));
  $('solutionFilter').innerHTML = optionList(unique(requests.map((r) => r.solution_path)));
}

function applyFilters() {
  if (!currentDataset) return;
  const keyword = $('keywordFilter').value.trim().toLowerCase();
  filteredRequests = currentDataset.requests.filter((r) => {
    return (!$('levelFilter').value || r.competency_tag_v2 === $('levelFilter').value)
      && (!$('intentFilter').value || r.intent_leaf === $('intentFilter').value)
      && (!$('languageFilter').value || r.locallang === $('languageFilter').value)
      && (!$('sceneFilter').value || r.sceneid === $('sceneFilter').value)
      && (!$('clusterFilter').value || r.problem_cluster_name === $('clusterFilter').value)
      && (!$('solutionFilter').value || r.solution_path === $('solutionFilter').value)
      && (!keyword || r.content.toLowerCase().includes(keyword));
  });
  render();
}

function renderMetrics() {
  const batch = currentDataset.batch;
  $('metrics').innerHTML = [
    ['原始请求', batch.raw_rows],
    ['真实诉求', batch.real_rows],
    ['过滤请求', batch.filtered_rows],
    ['当前筛选', filteredRequests.length],
    ['功能机会', (currentDataset.opportunities || []).length],
  ].map(([label, value]) => `<div class="metric"><b>${value}</b><span>${label}</span></div>`).join('');
}

function renderClusters() {
  const clusters = currentDataset.clusters || [];
  $('clusters').innerHTML = clusters.map((cluster) => `
    <div class="item">
      <h3>${cluster.name}</h3>
      <p><span class="badge">${cluster.rows} 条</span><span class="badge">${cluster.solution_path}</span><span class="badge">${cluster.priority}</span></p>
      <p>${cluster.underlying_need || ''}</p>
    </div>
  `).join('');
}

function renderOpportunities() {
  const items = currentDataset.opportunities || [];
  $('opportunities').innerHTML = items.map((item) => `
    <div class="item">
      <h3>${item.title}</h3>
      <p><span class="badge">${item.evidence_count} 条证据</span><span class="badge">${item.solution_path}</span><span class="badge">${item.priority}</span></p>
      <p>${item.description}</p>
    </div>
  `).join('');
}

function renderAlbum() {
  const counts = new Map();
  for (const request of filteredRequests) {
    const key = request.content;
    counts.set(key, (counts.get(key) || 0) + 1);
  }
  const rows = Array.from(counts.entries()).sort((a, b) => b[1] - a[1]).slice(0, 120);
  $('questionAlbum').innerHTML = rows.map(([question, count]) => `
    <div class="item"><span class="badge">${count} 次</span>${question}</div>
  `).join('');
}

function render() {
  renderMetrics();
  renderClusters();
  renderOpportunities();
  renderAlbum();
}

async function loadBatches() {
  const response = await fetch('/api/batches');
  const batches = await response.json();
  $('batchFilter').innerHTML = optionList(batches.map((batch) => batch.batch_id));
}

async function loadDataset(batchId) {
  if (!batchId) return;
  const response = await fetch(`/api/datasets/${batchId}`);
  currentDataset = await response.json();
  populateFilters(currentDataset);
  filteredRequests = currentDataset.requests || [];
  setStatus(`已加载批次 ${batchId}`);
  render();
}

$('uploadForm').addEventListener('submit', async (event) => {
  event.preventDefault();
  setStatus('正在上传并分析...');
  const form = new FormData();
  form.append('batch_id', $('batchId').value);
  form.append('file', $('csvFile').files[0]);
  const response = await fetch('/api/upload', { method: 'POST', body: form });
  if (!response.ok) {
    const error = await response.json();
    setStatus(`上传失败：${error.detail}`);
    return;
  }
  currentDataset = await response.json();
  await loadBatches();
  $('batchFilter').value = currentDataset.batch.batch_id;
  populateFilters(currentDataset);
  filteredRequests = currentDataset.requests || [];
  setStatus(`上传完成：${currentDataset.batch.batch_id}`);
  render();
});

for (const id of ['batchFilter', 'levelFilter', 'intentFilter', 'languageFilter', 'sceneFilter', 'clusterFilter', 'solutionFilter', 'keywordFilter']) {
  $(id).addEventListener('input', () => {
    if (id === 'batchFilter') loadDataset($(id).value);
    else applyFilters();
  });
}

$('resetFilters').addEventListener('click', () => {
  for (const id of ['levelFilter', 'intentFilter', 'languageFilter', 'sceneFilter', 'clusterFilter', 'solutionFilter', 'keywordFilter']) {
    $(id).value = '';
  }
  applyFilters();
});

loadBatches().catch(() => setStatus('后端未启动或批次列表读取失败。'));
```

- [ ] **Step 6: Run static frontend tests**

Run:

```powershell
$env:PYTHONUTF8='1'; python -m pytest tests/user_request_insight/test_static_frontend.py -q
```

Expected: PASS.

- [ ] **Step 7: Commit**

```powershell
git add src/user_request_insight/static/index.html src/user_request_insight/static/styles.css src/user_request_insight/static/app.js tests/user_request_insight/test_static_frontend.py
git commit -m "feat: add insight workbench frontend"
```

---

### Task 9: Documentation And End-To-End Verification

**Files:**
- Create: `docs/user-request-insight-workbench.md`

- [ ] **Step 1: Write usage documentation**

Create `docs/user-request-insight-workbench.md`:

```markdown
# User Request Insight Workbench

本地用户请求洞察工作台，用于每周上传 AI 小助手用户请求 CSV，筛选真实玩家诉求，查看问题聚类、用户问题专辑和 AI 功能机会。

## 启动

```powershell
$env:PYTHONUTF8='1'
python -m user_request_insight.server
```

打开：

```text
http://127.0.0.1:8765/
```

## 上传数据

1. 输入批次 ID，例如 `2026-W26`。
2. 选择 CSV 文件。
3. 点击 `上传 CSV`。
4. 等待解析完成。

CSV 必须包含：

- `dt`
- `dteventtime`
- `uid`
- `vopenid`
- `competency_tag_v2`
- `locallang`
- `sceneid`
- `chatsubscene`
- `intent`
- `content`

## 数据存储

分析结果保存在：

```text
data/raw/user_request_insight_workbench/batches/<batch_id>/dataset.json
```

## 第一版分析口径

- 代码过滤系统模板、空内容、低信息输入。
- 代码使用 TF-IDF 和 K-means 做问题粗聚类。
- 本地启发式分析器生成簇名称、本质诉求、解决路径和功能机会。
- 后续可以替换为真实模型分析。
```

- [ ] **Step 2: Run focused unit tests**

Run:

```powershell
$env:PYTHONUTF8='1'; python -m pytest tests/user_request_insight -q
```

Expected: PASS.

- [ ] **Step 3: Run local server smoke check**

Run server:

```powershell
$env:PYTHONUTF8='1'; Start-Process -WindowStyle Hidden -FilePath python -ArgumentList "-m user_request_insight.server"
```

Then verify:

```powershell
Invoke-WebRequest -Uri http://127.0.0.1:8765/ -UseBasicParsing | Select-Object StatusCode
```

Expected: `StatusCode` is `200`.

- [ ] **Step 4: Upload a tiny CSV manually through the browser**

Create a temporary CSV with two rows: one real question and one low-information input. Upload it as batch `smoke-test`. Verify:

- Raw request count is 2.
- Real request count is 1.
- Filtered request count is 1.
- User question album shows the real question.

- [ ] **Step 5: Commit**

```powershell
git add docs/user-request-insight-workbench.md
git commit -m "docs: document user request insight workbench"
```

---

## Self-Review Checklist

- Spec coverage:
  - Web upload: Task 7 and Task 8.
  - Field validation: Task 3 and Task 7.
  - System-template filtering: Task 2 and Task 3.
  - Interactive filters: Task 8.
  - K-means coarse clustering: Task 4.
  - Heuristic model-analysis layer / semantic analysis: Task 5.
  - Snapshot storage: Task 6.
  - Weekly update metadata: Task 6 and Task 9.
  - Documentation: Task 9.
- Undefined-work scan:
  - No steps rely on undefined future work.
  - The v1 analyzer is explicitly heuristic and replaceable.
- Type consistency:
  - `RequestRecord`, `ClusterSummary`, `Opportunity`, and `ProcessedDataset` are defined in Task 3 and reused consistently.
  - API payload fields match frontend field names.
