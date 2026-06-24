# User Request Insight Workbench Design

## Purpose

Build a local Web App for weekly analysis of AI assistant user request data. The tool should help product design work, not just reporting: upload a weekly CSV, filter and browse real user questions, cluster requests, infer the underlying user problem, decide whether the solution should be code, model analysis, operations configuration, or product functionality, and surface new AI feature opportunities.

The first version prioritizes product insight and data exploration. Week-over-week trend tracking is reserved in the data model and UI, but does not need a complete trend dashboard in the first implementation.

## Confirmed Direction

The selected approach is a local Web App with a Python analysis backend and an interactive frontend workbench.

Python handles deterministic work:

- CSV upload, field validation, encoding handling, and batch creation.
- System-template filtering, empty-content filtering, and low-information input filtering.
- User-level, intent, language, scene, and subscene normalization.
- Frequency statistics, representative question extraction, keyword search, and export.
- Text vectorization and K-means coarse clustering.
- Snapshot storage for weekly uploads.

Model analysis handles semantic and product-judgment work:

- Naming problem clusters.
- Explaining what users are fundamentally trying to solve.
- Classifying solution path as code, model analysis, operations configuration, or product feature.
- Extracting new AI feature opportunities.
- Suggesting taxonomy additions, merges, renames, and noise labels.
- Generating product opportunity cards with evidence.

## First-Version Scope

The first version must include:

- Web upload for weekly CSV files.
- Upload progress and parse status.
- Field validation for required columns.
- A stable filter for system-provided template inputs, including image-subject extraction and video-action extraction defaults.
- Filtering for empty requests, pure greetings, pure confirmation, and pure option selections.
- Interactive filters for batch, date range, user level, intent, language, scene, subscene, problem cluster, user-need theme, solution path, demand status, and priority.
- Dashboard metrics for raw requests, retained real requests, filtered requests, cluster count, new need count, and solution-path distribution.
- Problem-cluster overview.
- User-question album with frequency and representative questions.
- User-need cards that explain the underlying problem and recommended product handling.
- AI feature opportunity pool.
- Taxonomy-adjustment suggestions.
- Export for filtered questions and AI feature opportunity lists.

The first version should reserve but not fully implement:

- Multi-week trend charts.
- Fully automated large-model analysis over the entire raw dataset.
- Multi-user collaboration.
- Permission management.
- Database service deployment.
- Formal production release process.

## Data Flow

1. User uploads a CSV in the Web App.
2. Backend validates the file.
3. Backend creates a weekly/batch snapshot.
4. Backend filters noise and system templates.
5. Backend normalizes deterministic fields.
6. Backend creates text features and runs K-means for coarse clustering.
7. Backend extracts representative questions and frequency stats.
8. Backend produces a structured analysis dataset.
9. Optional model-analysis step enriches clusters with semantic labels, underlying needs, solution paths, AI feature opportunities, and taxonomy recommendations.
10. Frontend reads the generated dataset and renders the workbench.

## Required CSV Assumptions

The current data shape includes these columns:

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

The backend should fail with a clear validation message if required columns are missing.

## Filtering Rules

The tool must filter these from real-player-demand analysis:

- Empty content.
- Pure greetings and generic help, such as "hi", "hello", "help", "help me", and equivalent multilingual forms.
- Pure confirmation or option replies, such as "yes", "ok", "1", "2", "more", and equivalent multilingual forms.
- System-provided template text for image subject extraction and combined-object generation.
- System-provided template text for video action extraction and character animation generation.

Filtered rows should not disappear from the dataset completely. They should remain counted in upload diagnostics and batch statistics, but they should not appear in user-question album, demand ranking, cluster samples, or AI feature opportunity evidence.

## Workbench Layout

The first version has a single main workbench page with:

- A left filter rail.
- A top metric strip.
- Problem-cluster overview.
- Underlying-user-need cards.
- User-question album.
- AI feature opportunity pool.
- Taxonomy-adjustment suggestions.
- Export controls.

### Left Filter Rail

Filters:

- Batch/week.
- Date range.
- Show only new questions.
- User level.
- Language.
- Scene.
- Subscene.
- Intent.
- Problem cluster.
- User-need theme.
- Solution path.
- Demand status.
- Priority.

### Main Panels

Metric strip:

- Raw request count.
- Real request count after filtering.
- Filtered noise/template count.
- Problem cluster count.
- New AI feature opportunity count.
- Code-solved share.
- Model-analysis share.

Problem-cluster overview:

- Cluster name.
- Request count.
- Representative questions.
- Underlying user need.
- Solution path.
- Priority.

User-question album:

- Grouped by problem cluster or user-need theme.
- Shows high-frequency questions.
- Shows frequency count.
- Excludes system templates and low-information inputs.
- Supports filtering and keyword search.

AI feature opportunity pool:

- Feature opportunity title.
- Evidence questions.
- Affected user levels.
- Solution path.
- Suggested product form.
- Priority.
- Status.

Taxonomy-adjustment suggestions:

- Suggested new category.
- Suggested merge into existing category.
- Suggested rename.
- Suggested noise label.
- Evidence count.
- Example questions.

## Classification Model

Each retained request can receive these fields:

- `problem_cluster_id`
- `problem_cluster_name`
- `user_need_theme`
- `underlying_need`
- `solution_path`
- `ai_feature_opportunity`
- `demand_status`
- `priority`
- `evidence_score`

### Solution Path Values

- `code`: deterministic tool or editor behavior should solve it.
- `model`: language, vision, or multimodal model analysis should solve it.
- `ops_config`: operations content, templates, documentation, localization, or creator-education material should solve it.
- `product_feature`: a new or changed user-facing feature is needed.

Examples:

- "How do creators use visual programming to distribute equipment?" is code plus model: code can generate structured visual-programming blueprints, while model explains and maps user language to blocks.
- "Why does the performance report show risk but no specific issue?" is code plus product feature: diagnostics and report detail need product support.
- "Why is no one playing my map?" is model plus operations configuration: model can diagnose map quality and operations can provide creator-growth guidance.
- "Generate a water well or guitar" is model plus product feature: asset generation and editable-object creation are needed.

## K-Means Role

K-means is used only for coarse grouping, not final truth.

The recommended first implementation:

- Use TF-IDF vectors for the initial version to avoid external embedding dependencies.
- Normalize and filter text before vectorization.
- Run K-means with a configurable cluster count.
- Store cluster keywords and top representative questions.
- Let model analysis rename and interpret clusters after coarse grouping.

Future versions can replace or augment TF-IDF with embedding vectors.

## Model Analysis Role

Model analysis should run on cluster summaries and representative questions first, not all rows.

Input to model:

- Cluster ID.
- Cluster top keywords.
- Representative questions.
- User-level distribution.
- Intent distribution.
- Language distribution.
- Scene distribution.
- Week/batch metadata.

Output from model:

- Cluster display name.
- Underlying user need.
- Product interpretation.
- Solution path.
- AI feature opportunity.
- Taxonomy adjustment suggestion.
- Priority rationale.

This keeps cost and latency manageable while still allowing deeper semantic analysis.

## Weekly Update Behavior

When a new CSV is uploaded:

1. Create a new batch record.
2. Run the same deterministic processing.
3. Apply the existing taxonomy where possible.
4. Run K-means and detect unmatched or drifting clusters.
5. Generate taxonomy-adjustment suggestions.
6. Let the user accept, merge, rename, or mark suggestions as noise.
7. Persist accepted taxonomy changes for the next weekly upload.

The first version should store enough metadata to support future week-over-week comparison:

- Batch ID.
- Upload time.
- Date range in CSV.
- Raw row count.
- Retained row count.
- Filtered row count.
- Cluster counts.
- Accepted taxonomy version.

## Non-Goals

- Do not build a public SaaS product.
- Do not require external database setup in the first version.
- Do not require login or permissions in the first version.
- Do not run expensive model analysis on every individual request by default.
- Do not treat K-means labels as final product categories without model or human review.

## Open Implementation Decisions

The design leaves these choices for implementation planning:

- Whether to use FastAPI or Flask for the local backend.
- Whether frontend should be vanilla HTML/JS or a lightweight framework.
- Exact storage format for batch snapshots and taxonomy state.
- Exact model provider and prompt format for semantic analysis.

The recommendation for planning is FastAPI plus a lightweight frontend, with JSON/CSV snapshot files for first-version persistence.
