# User Request Insight Workbench 使用说明

User Request Insight Workbench 是一个本地运行的用户请求洞察工作台，用来支持每周上传 AI 助手请求 CSV，过滤系统模板、寒暄、空内容等噪音输入，并把真实玩家/用户问题做粗粒度聚类。它的核心目标不是替代人工判断，而是把分散的用户原始提问整理成可浏览、可筛选、可复盘的需求线索。

工作台会展示三类结果：

- 用户问题专辑：保留真实问题原文，方便直接查看玩家怎么问。
- 问题簇与底层需求：把相近问题聚合起来，给出问题簇名称、代表问题、底层需求和优先级。
- AI 功能机会：从问题簇中提炼可能的 AI 能力、编辑器能力、配置流程或工程诊断方向。

## 启动方式

推荐使用项目环境启动，避免系统 Python 缺少 FastAPI、sklearn 等依赖：

```powershell
uv run python -m user_request_insight.server
```

启动后访问：

```text
http://127.0.0.1:8765/
```

如果当前环境已经安装了项目包，也可以使用已注册的 console script：

```powershell
user-request-insight
```

## 上传数据

1. 在页面中输入本次批次 ID，例如 `2026-W26`。
2. 选择本周导出的 CSV 文件。
3. 按需调整聚类数量；不填写或保持默认时为 `12`。
4. 点击 `上传 CSV`。

上传成功后，系统会处理 CSV、保存数据集，并刷新批次、问题簇、机会池和用户问题列表。

## CSV 字段要求

上传 CSV 必须包含以下列：

```text
dt
dteventtime
uid
vopenid
competency_tag_v2
locallang
sceneid
chatsubscene
intent
content
```

其中 `content` 是用户原始问题文本，`intent`、`locallang`、`sceneid`、`chatsubscene` 等字段会用于后续筛选和启发式分析。

## 数据存储路径

每个批次的处理结果会保存到本地：

```text
data/raw/user_request_insight_workbench/batches/<batch_id>/dataset.json
```

例如批次 ID 为 `2026-W26` 时，保存路径为：

```text
data/raw/user_request_insight_workbench/batches/2026-W26/dataset.json
```

## v1 分析方式

当前 v1 版本采用确定性和启发式结合的本地分析流程：

- 先用确定性规则过滤系统模板、低信息输入、空内容、寒暄等噪音。
- 再使用对中文更友好的 TF-IDF char n-gram 表征，加 KMeans 做粗粒度问题聚类。
- 然后通过启发式 analyzer 生成问题簇名称、底层需求、解决路径、优先级和 AI 功能机会。
- analyzer 是可替换模块，后续可以接入模型分析、RAG 或更复杂的需求分类器。

因此，v1 的聚类和机会判断适合作为每周需求洞察的第一轮分拣结果，仍建议由产品、策划或 AI 能力负责人复核。

## 前端筛选项

工作台前端支持按以下维度筛选：

- batch：批次。
- user level：用户层级。
- intent：用户意图。
- language：语言。
- scene：场景。
- problem cluster：问题簇。
- solution path：解决路径。
- priority：优先级。
- keyword：关键词，可搜索用户原始问题。

这些筛选项适合用于定位某一周、某类用户、某个场景或某条 AI 能力线索下的真实问题样本。

## 解决路径解释

`solution_path` 用来标记某类问题更可能进入哪条处理路线：

- `code`：可能需要工程修复、诊断能力、日志分析或性能/稳定性问题定位。
- `model`：模型、RAG、提示词或知识问答能力可以直接回答、引导或辅助解决。
- `product_feature`：可能代表新的 AI 能力、编辑器能力或工作流产品机会。
- `ops_config`：更偏配置、权限、推荐、创作者成长、运营流程或规则说明。

这个字段不是最终结论，而是帮助团队快速把问题分流给更合适的负责人。

## 每周更新流程

1. 从数据源导出本周新的 AI 助手请求 CSV。
2. 使用新的批次 ID 上传，例如 `2026-W26`。
3. 查看问题簇、用户问题专辑和 AI 功能机会。
4. 与上一批次列表对比，观察新增需求、持续高频问题和已收敛问题。
5. 当出现新的 AI 功能、新编辑器能力或新的需求类别时，调整 taxonomy 或 analyzer 规则。

建议批次 ID 使用稳定的周粒度命名，方便后续横向对比。

## 验证说明

功能测试建议使用项目环境运行：

```powershell
uv run --with pytest python -m pytest tests/user_request_insight -q
```

不要优先使用系统 Python，因为系统 Python 可能缺少 sklearn、FastAPI 等项目依赖。

完整仓库级 `python -m pytest -q` 当前存在一个已知的历史无关 collection 问题：`scripts/test_extractor.py` 会被 pytest 收集并报错。因此验证这个工作台时，应优先运行 `tests/user_request_insight` 范围内的 feature tests。
