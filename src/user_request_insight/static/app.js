const state = {
  batches: [],
  dataset: null,
  filteredRequests: [],
};

const elements = {
  uploadForm: document.getElementById("uploadForm"),
  csvFile: document.getElementById("csvFile"),
  batchId: document.getElementById("batchId"),
  clusterCount: document.getElementById("clusterCount"),
  batchFilter: document.getElementById("batchFilter"),
  levelFilter: document.getElementById("levelFilter"),
  intentFilter: document.getElementById("intentFilter"),
  languageFilter: document.getElementById("languageFilter"),
  sceneFilter: document.getElementById("sceneFilter"),
  clusterFilter: document.getElementById("clusterFilter"),
  solutionFilter: document.getElementById("solutionFilter"),
  priorityFilter: document.getElementById("priorityFilter"),
  keywordFilter: document.getElementById("keywordFilter"),
  resetFilters: document.getElementById("resetFilters"),
  statusArea: document.getElementById("statusArea"),
  metricsArea: document.getElementById("metricsArea"),
  clustersOverview: document.getElementById("clustersOverview"),
  opportunitiesPool: document.getElementById("opportunitiesPool"),
  questionAlbum: document.getElementById("questionAlbum"),
  clusterCountText: document.getElementById("clusterCountText"),
  opportunityCountText: document.getElementById("opportunityCountText"),
  questionCountText: document.getElementById("questionCountText"),
};

const filterSelects = [
  ["levelFilter", "competency_tag_v2"],
  ["intentFilter", "intent_leaf"],
  ["languageFilter", "locallang"],
  ["sceneFilter", "sceneid"],
  ["clusterFilter", "problem_cluster_name"],
  ["solutionFilter", "solution_path"],
  ["priorityFilter", "priority"],
];

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

function setStatus(message, isError = false) {
  elements.statusArea.innerHTML = `<span class="${isError ? "error" : ""}">${escapeHtml(message)}</span>`;
}

async function fetchJson(url, options) {
  const response = await fetch(url, options);
  if (!response.ok) {
    let detail = `${response.status} ${response.statusText}`;
    try {
      const payload = await response.json();
      detail = payload.detail || detail;
    } catch (error) {
      detail = response.statusText || detail;
    }
    throw new Error(detail);
  }
  return response.json();
}

async function loadBatches() {
  try {
    const batches = await fetchJson("/api/batches");
    state.batches = Array.isArray(batches) ? batches : [];
    renderBatchOptions();
    if (state.batches.length > 0) {
      await loadDataset(state.batches[0].batch_id);
    } else {
      setStatus("暂无批次，请上传周度 CSV。");
      renderEmptyDashboard();
    }
  } catch (error) {
    setStatus(`读取批次失败：${error.message}`, true);
    renderEmptyDashboard();
  }
}

function renderBatchOptions() {
  const options = ['<option value="">选择批次</option>'];
  for (const batch of state.batches) {
    const batchId = batch.batch_id || "";
    const label = batch.date_min && batch.date_max
      ? `${batchId}（${batch.date_min} - ${batch.date_max}）`
      : batchId;
    options.push(`<option value="${escapeHtml(batchId)}">${escapeHtml(label)}</option>`);
  }
  elements.batchFilter.innerHTML = options.join("");
}

async function loadDataset(batchId) {
  if (!batchId) {
    state.dataset = null;
    renderEmptyDashboard();
    return;
  }

  try {
    setStatus(`正在加载批次 ${batchId}...`);
    const dataset = await fetchJson(`/api/datasets/${encodeURIComponent(batchId)}`);
    state.dataset = dataset;
    elements.batchFilter.value = batchId;
    populateFilters(dataset.requests || []);
    applyFilters();
    setStatus(`已加载批次 ${batchId}`);
  } catch (error) {
    setStatus(`加载批次失败：${error.message}`, true);
    renderEmptyDashboard();
  }
}

async function uploadCsv(event) {
  event.preventDefault();
  const formData = new FormData();
  formData.append("file", elements.csvFile.files[0]);
  formData.append("batch_id", elements.batchId.value.trim());
  formData.append("cluster_count", elements.clusterCount.value || "12");

  try {
    setStatus("正在上传并分析 CSV...");
    const dataset = await fetchJson("/api/upload", {
      method: "POST",
      body: formData,
    });
    state.dataset = dataset;
    await loadBatches();
    if (dataset.batch?.batch_id) {
      await loadDataset(dataset.batch.batch_id);
    }
    elements.uploadForm.reset();
    elements.clusterCount.value = "12";
    setStatus("上传完成，已刷新洞察结果。");
  } catch (error) {
    setStatus(`上传失败：${error.message}`, true);
  }
}

function populateFilters(requests) {
  for (const [elementId, field] of filterSelects) {
    const values = uniqueValues(requests.map((request) => request[field]));
    renderSelectOptions(elements[elementId], values);
  }
  elements.keywordFilter.value = "";
}

function renderSelectOptions(select, values) {
  const options = ['<option value="">全部</option>'];
  for (const value of values) {
    options.push(`<option value="${escapeHtml(value)}">${escapeHtml(value)}</option>`);
  }
  select.innerHTML = options.join("");
}

function uniqueValues(values) {
  return [...new Set(values.map((value) => String(value ?? "").trim()).filter(Boolean))]
    .sort((a, b) => a.localeCompare(b, "zh-CN"));
}

function applyFilters() {
  const requests = state.dataset?.requests || [];
  const keyword = elements.keywordFilter.value.trim().toLowerCase();

  state.filteredRequests = requests.filter((request) => {
    const matchesSelects = filterSelects.every(([elementId, field]) => {
      const selected = elements[elementId].value;
      return !selected || String(request[field] ?? "") === selected;
    });
    const content = String(request.content || "").toLowerCase();
    return matchesSelects && (!keyword || content.includes(keyword));
  });

  renderDashboard();
}

function resetFilters() {
  for (const [elementId] of filterSelects) {
    elements[elementId].value = "";
  }
  elements.keywordFilter.value = "";
  applyFilters();
}

function renderDashboard() {
  if (!state.dataset) {
    renderEmptyDashboard();
    return;
  }
  renderMetrics();
  renderClusters();
  renderOpportunities();
  renderQuestionAlbum();
}

function renderEmptyDashboard() {
  elements.metricsArea.innerHTML = emptyState("暂无数据");
  elements.clustersOverview.innerHTML = emptyState("上传 CSV 或选择批次后查看问题簇。");
  elements.opportunitiesPool.innerHTML = emptyState("上传 CSV 或选择批次后查看功能机会。");
  elements.questionAlbum.innerHTML = emptyState("上传 CSV 或选择批次后查看重复问题。");
  elements.clusterCountText.textContent = "";
  elements.opportunityCountText.textContent = "";
  elements.questionCountText.textContent = "";
}

function renderMetrics() {
  const batch = state.dataset.batch || {};
  const metrics = [
    ["原始请求", batch.raw_rows ?? 0],
    ["真实诉求", batch.real_rows ?? 0],
    ["已过滤", batch.filtered_rows ?? 0],
    ["当前筛选", state.filteredRequests.length],
    ["功能机会", (state.dataset.opportunities || []).length],
  ];
  elements.metricsArea.innerHTML = metrics
    .map(([label, value]) => `
      <article class="metric">
        <div class="metric-label">${escapeHtml(label)}</div>
        <div class="metric-value">${escapeHtml(value)}</div>
      </article>
    `)
    .join("");
}

function renderClusters() {
  const visibleClusterIds = new Set(
    state.filteredRequests.map((request) => request.problem_cluster_id).filter((value) => value !== null && value !== undefined),
  );
  const clusters = (state.dataset.clusters || []).filter((cluster) => {
    if (!visibleClusterIds.size) {
      return state.filteredRequests.length === 0 ? false : true;
    }
    return visibleClusterIds.has(cluster.cluster_id);
  });

  elements.clusterCountText.textContent = `${clusters.length} 个问题簇`;
  elements.clustersOverview.innerHTML = clusters.length
    ? clusters.map(renderClusterCard).join("")
    : emptyState("当前筛选下没有匹配的问题簇。");
}

function renderClusterCard(cluster) {
  const keywords = (cluster.keywords || []).map((word) => `<span class="tag">${escapeHtml(word)}</span>`).join("");
  return `
    <article class="item-card">
      <h3>${escapeHtml(cluster.name || "未命名问题簇")}</h3>
      <p class="meta">${escapeHtml(cluster.rows ?? 0)} 条请求 · ${escapeHtml(cluster.solution_path || "未分类")} · ${escapeHtml(cluster.priority || "未定级")}</p>
      <p>${escapeHtml(cluster.underlying_need || "暂无归因说明")}</p>
      <div class="tag-row">${keywords || '<span class="tag">暂无关键词</span>'}</div>
    </article>
  `;
}

function renderOpportunities() {
  const selectedSolution = elements.solutionFilter.value;
  const selectedPriority = elements.priorityFilter.value;
  const visibleClusterIds = new Set(
    state.filteredRequests.map((request) => request.problem_cluster_id).filter((value) => value !== null && value !== undefined),
  );
  const clusters = state.dataset.clusters || [];

  const opportunities = (state.dataset.opportunities || []).filter((opportunity, index) => {
    if (!state.filteredRequests.length || !visibleClusterIds.size) {
      return false;
    }
    if (selectedSolution && opportunity.solution_path !== selectedSolution) {
      return false;
    }
    if (selectedPriority && opportunity.priority !== selectedPriority) {
      return false;
    }

    const relatedCluster = findOpportunityCluster(opportunity, clusters, index);
    return relatedCluster ? visibleClusterIds.has(relatedCluster.cluster_id) : false;
  });

  elements.opportunityCountText.textContent = `${opportunities.length} 个机会`;
  elements.opportunitiesPool.innerHTML = opportunities.length
    ? opportunities.map(renderOpportunityCard).join("")
    : emptyState("当前筛选下没有匹配的功能机会。");
}

function findOpportunityCluster(opportunity, clusters, opportunityIndex) {
  const evidenceQuestions = new Set((opportunity.evidence_questions || []).map((question) => String(question)));
  const exactMatch = clusters.find((cluster) => {
    if (cluster.underlying_need && cluster.underlying_need === opportunity.description) {
      return true;
    }
    if (cluster.name && String(opportunity.title || "").includes(cluster.name)) {
      return true;
    }
    return (cluster.representative_questions || []).some((representative) => {
      const question = representative.question || representative.content;
      return question !== undefined && evidenceQuestions.has(String(question));
    });
  });
  if (exactMatch) {
    return exactMatch;
  }

  // API v1 opportunities do not carry cluster_id. The analyzer emits one opportunity
  // per cluster in cluster order, so index plus solution/priority is the stable fallback.
  const fallback = clusters[opportunityIndex];
  if (
    fallback
    && fallback.solution_path === opportunity.solution_path
    && fallback.priority === opportunity.priority
  ) {
    return fallback;
  }
  return null;
}

function renderOpportunityCard(opportunity) {
  const evidenceItems = (opportunity.evidence_questions || [])
    .slice(0, 5)
    .map((question) => `<li>${escapeHtml(question)}</li>`)
    .join("");
  return `
    <article class="item-card">
      <h3>${escapeHtml(opportunity.title || "未命名机会")}</h3>
      <p class="meta">${escapeHtml(opportunity.evidence_count ?? 0)} 条证据 · ${escapeHtml(opportunity.solution_path || "未分类")} · ${escapeHtml(opportunity.priority || "未定级")}</p>
      <p>${escapeHtml(opportunity.description || "暂无说明")}</p>
      <ul class="evidence-list">${evidenceItems}</ul>
    </article>
  `;
}

function renderQuestionAlbum() {
  const grouped = new Map();
  for (const request of state.filteredRequests) {
    const question = String(request.content || "").trim();
    if (!question) {
      continue;
    }
    grouped.set(question, (grouped.get(question) || 0) + 1);
  }

  const album = [...grouped.entries()].sort((a, b) => b[1] - a[1]);
  elements.questionCountText.textContent = `${album.length} 个重复问题`;
  elements.questionAlbum.innerHTML = album.length
    ? album.map(([question, count]) => `
      <article class="question-row">
        <div class="question-count">${escapeHtml(count)} 次</div>
        <div class="question-text">${escapeHtml(question)}</div>
      </article>
    `).join("")
    : emptyState("当前筛选下没有用户问题。");
}

function emptyState(text) {
  return `<div class="empty-state">${escapeHtml(text)}</div>`;
}

elements.uploadForm.addEventListener("submit", uploadCsv);
elements.batchFilter.addEventListener("change", (event) => loadDataset(event.target.value));
elements.resetFilters.addEventListener("click", resetFilters);
for (const [elementId] of filterSelects) {
  elements[elementId].addEventListener("change", applyFilters);
}
elements.keywordFilter.addEventListener("input", applyFilters);

loadBatches();
