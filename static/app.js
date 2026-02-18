/* ===================================================================
   Kindle Highlights → Instagram  |  app.js
   =================================================================== */

"use strict";

// ---------------------------------------------------------------------------
// State
// ---------------------------------------------------------------------------
const state = {
  books: [],
  highlights: [],
  selectedIds: new Set(),
  activeBookId: null,   // null = "All"
  searchQuery: "",
  currentView: "highlights",
  generatedContent: null, // last generate result
  activeLang: "en",       // "en" | "es"
  activeCardStyle: "gradient",
  activeTone: "inspirational",
};

// ---------------------------------------------------------------------------
// DOM references
// ---------------------------------------------------------------------------
const $ = (id) => document.getElementById(id);

const els = {
  bookList:          $("book-list"),
  bookCount:         $("book-count"),
  totalCount:        $("total-count"),
  sidebarEmpty:      $("sidebar-empty"),
  highlightsGrid:    $("highlights-grid"),
  highlightCount:    $("highlight-count-label"),
  emptyState:        $("empty-state"),
  searchInput:       $("search-input"),
  selectionBar:      $("selection-bar"),
  selectedCount:     $("selected-count"),
  toast:             $("toast"),
  modalOverlay:      $("modal-overlay"),
  modalSelectedCount:$("modal-selected-count"),
  selectedPreview:   $("selected-preview"),
  resultSection:     $("results-section"),
  resultCaption:     $("result-caption"),
  resultHashtags:    $("result-hashtags"),
  langToggle:        $("lang-toggle"),
  igCard:            $("ig-card"),
  igQuoteText:       $("ig-quote-text"),
  igBookTitle:       $("ig-book-title"),
  igBookAuthor:      $("ig-book-author"),
  modalRight:        $("modal-right"),
  generateBtn:       $("generate-btn"),
  generateBtnText:   $("generate-btn-text"),
  generateSpinner:   $("generate-spinner"),
  historyList:       $("history-list"),
  historyEmpty:      $("history-empty"),
  viewHighlights:    $("view-highlights"),
  viewHistory:       $("view-history"),
};

// ---------------------------------------------------------------------------
// API helpers
// ---------------------------------------------------------------------------
async function api(method, path, body) {
  const opts = { method, headers: {} };
  if (body) {
    opts.headers["Content-Type"] = "application/json";
    opts.body = JSON.stringify(body);
  }
  const res = await fetch(path, opts);
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || res.statusText);
  }
  return res.json();
}

const GET    = (path)        => api("GET", path);
const POST   = (path, body)  => api("POST", path, body);
const DELETE = (path)        => api("DELETE", path);

// ---------------------------------------------------------------------------
// Data loading
// ---------------------------------------------------------------------------
async function loadBooks() {
  state.books = await GET("/api/books");
  renderSidebar();
}

async function loadHighlights() {
  const params = new URLSearchParams();
  if (state.activeBookId !== null) params.set("book_id", state.activeBookId);
  if (state.searchQuery)           params.set("search", state.searchQuery);
  state.highlights = await GET(`/api/highlights?${params}`);
  renderHighlights();
}

async function loadHistory() {
  const history = await GET("/api/history");
  renderHistory(history);
}

// ---------------------------------------------------------------------------
// Sidebar render
// ---------------------------------------------------------------------------
function renderSidebar() {
  const books = state.books;
  const total  = books.reduce((s, b) => s + b.highlight_count, 0);

  els.bookCount.textContent  = books.length;
  els.totalCount.textContent = total;

  // Remove previous book entries (keep "All books" as first child)
  const allItem = els.bookList.querySelector('[data-id="all"]');
  els.bookList.innerHTML = "";
  els.bookList.appendChild(allItem);

  books.forEach((b) => {
    const li = document.createElement("li");
    li.className = "book-item" + (state.activeBookId === b.id ? " active" : "");
    li.dataset.id = b.id;
    li.innerHTML = `
      <span class="book-name" title="${esc(b.title)}">${esc(b.title)}</span>
      <span class="book-badge">${b.highlight_count}</span>`;
    els.bookList.appendChild(li);
  });

  if (books.length === 0) {
    els.sidebarEmpty.style.display = "block";
  } else {
    els.sidebarEmpty.style.display = "none";
  }

  // Update "All" active state
  allItem.className = "book-item" + (state.activeBookId === null ? " active" : "");
}

// ---------------------------------------------------------------------------
// Highlights render
// ---------------------------------------------------------------------------
function renderHighlights() {
  const h = state.highlights;
  els.highlightCount.textContent = `${h.length} highlight${h.length !== 1 ? "s" : ""}`;

  if (h.length === 0) {
    els.highlightsGrid.innerHTML = "";
    els.emptyState.style.display = "";
    return;
  }
  els.emptyState.style.display = "none";

  els.highlightsGrid.innerHTML = h.map((hl) => {
    const sel = state.selectedIds.has(hl.id);
    const loc  = hl.location_start
      ? `Loc. ${hl.location_start}${hl.location_end ? "–" + hl.location_end : ""}`
      : hl.page ? `p. ${hl.page}` : "";
    return `
      <div class="highlight-card${sel ? " selected" : ""}" data-id="${hl.id}">
        <div class="card-checkbox"></div>
        <p class="card-text">${esc(hl.text)}</p>
        <div class="card-meta">
          <div>
            <div class="card-book">${esc(hl.book_title)}</div>
            <div class="card-author">${esc(hl.author)}</div>
          </div>
          ${loc ? `<span class="card-loc">${loc}</span>` : ""}
        </div>
      </div>`;
  }).join("");
}

// ---------------------------------------------------------------------------
// History render
// ---------------------------------------------------------------------------
function renderHistory(history) {
  if (history.length === 0) {
    els.historyList.innerHTML = "";
    els.historyEmpty.style.display = "";
    return;
  }
  els.historyEmpty.style.display = "none";

  els.historyList.innerHTML = history.map((item) => {
    const date = new Date(item.created_at).toLocaleString();
    const translatedBlock = item.translated_caption ? `
      <div class="history-translated">
        <div class="history-translated-label">🇪🇸 Spanish</div>
        <div class="history-caption">${esc(item.translated_caption)}</div>
      </div>` : "";
    return `
      <div class="history-card" data-id="${item.id}">
        <div class="history-card-header">
          <span class="history-date">${date}</span>
          <button class="history-delete" data-id="${item.id}">Delete</button>
        </div>
        <div class="history-caption">${esc(item.original_caption)}</div>
        <div class="history-hashtags">${esc(item.hashtags)}</div>
        ${translatedBlock}
      </div>`;
  }).join("");
}

// ---------------------------------------------------------------------------
// Selection
// ---------------------------------------------------------------------------
function toggleSelect(id) {
  if (state.selectedIds.has(id)) {
    state.selectedIds.delete(id);
  } else {
    state.selectedIds.add(id);
  }
  updateSelectionUI();

  // Toggle card class without full re-render
  const card = els.highlightsGrid.querySelector(`[data-id="${id}"]`);
  if (card) card.classList.toggle("selected", state.selectedIds.has(id));
}

function clearSelection() {
  state.selectedIds.clear();
  updateSelectionUI();
  renderHighlights();
}

function updateSelectionUI() {
  const count = state.selectedIds.size;
  els.selectedCount.textContent = count;
  els.selectionBar.style.display = count > 0 ? "" : "none";
}

// ---------------------------------------------------------------------------
// Generate modal
// ---------------------------------------------------------------------------
function openGenerateModal() {
  const ids = [...state.selectedIds];
  els.modalSelectedCount.textContent = ids.length;

  // Build preview of selected highlights
  const selected = state.highlights.filter((h) => state.selectedIds.has(h.id));
  els.selectedPreview.innerHTML = selected.map((h) =>
    `<div class="preview-item">"${esc(h.text.slice(0, 80))}${h.text.length > 80 ? "…" : ""}"</div>`
  ).join("");

  // Reset results
  els.resultSection.style.display = "none";
  els.modalRight.style.display = "none";
  els.langToggle.style.display = "none";
  state.generatedContent = null;
  state.activeLang = "en";
  updateLangButtons();

  // Update card with first selected highlight
  if (selected.length > 0) {
    els.igQuoteText.textContent = selected[0].text.slice(0, 200);
    els.igBookTitle.textContent = selected[0].book_title;
    els.igBookAuthor.textContent = selected[0].author;
  }

  els.modalOverlay.style.display = "flex";
  document.body.style.overflow = "hidden";
}

function closeGenerateModal() {
  els.modalOverlay.style.display = "none";
  document.body.style.overflow = "";
}

async function generateContent() {
  setGenerating(true);
  try {
    const result = await POST("/api/generate", {
      highlight_ids: [...state.selectedIds],
      tone: state.activeTone,
      translate: $("translate-check").checked,
      card_style: state.activeCardStyle,
    });
    state.generatedContent = result;
    state.activeLang = "en";
    showResults(result);
  } catch (err) {
    showToast("Error: " + err.message, true);
  } finally {
    setGenerating(false);
  }
}

function showResults(result) {
  els.resultSection.style.display = "";
  els.modalRight.style.display = "";

  const hasTranslation = result.translated_caption;
  els.langToggle.style.display = hasTranslation ? "" : "none";

  els.resultCaption.value  = result.caption;
  els.resultHashtags.value = result.hashtags;

  // Update card quote with generated caption snippet
  const selected = state.highlights.filter((h) => state.selectedIds.has(h.id));
  if (selected.length > 0) {
    els.igQuoteText.textContent = selected[0].text.slice(0, 180);
    els.igBookTitle.textContent = selected[0].book_title;
    els.igBookAuthor.textContent = selected[0].author;
  }

  updateLangButtons();
}

function switchLang(lang) {
  state.activeLang = lang;
  const r = state.generatedContent;
  if (!r) return;
  if (lang === "en") {
    els.resultCaption.value  = r.caption;
    els.resultHashtags.value = r.hashtags;
  } else {
    els.resultCaption.value  = r.translated_caption  || r.caption;
    els.resultHashtags.value = r.translated_hashtags || r.hashtags;
  }
  updateLangButtons();
}

function updateLangButtons() {
  $("lang-en").classList.toggle("active", state.activeLang === "en");
  $("lang-es").classList.toggle("active", state.activeLang === "es");
}

function setGenerating(loading) {
  els.generateBtn.disabled       = loading;
  els.generateBtnText.style.display  = loading ? "none" : "";
  els.generateSpinner.style.display  = loading ? "" : "none";
}

// ---------------------------------------------------------------------------
// Card style
// ---------------------------------------------------------------------------
function setCardStyle(style) {
  state.activeCardStyle = style;
  els.igCard.className = `ig-card ${style}`;
  document.querySelectorAll(".card-style-tab").forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.style === style);
  });
}

// ---------------------------------------------------------------------------
// Copy helpers
// ---------------------------------------------------------------------------
async function copyText(text, btn) {
  try {
    await navigator.clipboard.writeText(text);
    const orig = btn.textContent;
    btn.textContent = "Copied!";
    btn.classList.add("copied");
    setTimeout(() => { btn.textContent = orig; btn.classList.remove("copied"); }, 1800);
  } catch {
    showToast("Copy failed — please copy manually.");
  }
}

// ---------------------------------------------------------------------------
// Toast
// ---------------------------------------------------------------------------
let toastTimer;
function showToast(msg, error = false) {
  clearTimeout(toastTimer);
  els.toast.textContent = msg;
  els.toast.style.background = error ? "#e74c3c" : "#1A1A1A";
  els.toast.classList.add("show");
  toastTimer = setTimeout(() => els.toast.classList.remove("show"), 3000);
}

// ---------------------------------------------------------------------------
// Upload
// ---------------------------------------------------------------------------
async function handleUpload(file) {
  if (!file) return;
  const formData = new FormData();
  formData.append("file", file);
  showToast("Uploading…");
  try {
    const res = await fetch("/api/upload", { method: "POST", body: formData });
    if (!res.ok) throw new Error((await res.json()).detail);
    const data = await res.json();
    showToast(data.message);
    await loadBooks();
    await loadHighlights();
  } catch (err) {
    showToast("Upload failed: " + err.message, true);
  }
}

// ---------------------------------------------------------------------------
// View switching
// ---------------------------------------------------------------------------
function switchView(view) {
  state.currentView = view;
  els.viewHighlights.style.display = view === "highlights" ? "" : "none";
  els.viewHistory.style.display    = view === "history"    ? "" : "none";

  document.querySelectorAll(".nav-btn").forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.view === view);
  });

  if (view === "history") loadHistory();
}

// ---------------------------------------------------------------------------
// Utility
// ---------------------------------------------------------------------------
function esc(str) {
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

// ---------------------------------------------------------------------------
// Event listeners
// ---------------------------------------------------------------------------
function bindEvents() {
  // Upload
  $("clippings-upload").addEventListener("change", (e) => {
    handleUpload(e.target.files[0]);
    e.target.value = "";
  });

  // Nav
  document.querySelectorAll(".nav-btn").forEach((btn) => {
    btn.addEventListener("click", () => switchView(btn.dataset.view));
  });

  // Sidebar book selection (event delegation)
  els.bookList.addEventListener("click", (e) => {
    const item = e.target.closest(".book-item");
    if (!item) return;
    state.activeBookId = item.dataset.id === "all" ? null : Number(item.dataset.id);
    document.querySelectorAll(".book-item").forEach((li) => li.classList.remove("active"));
    item.classList.add("active");
    clearSelection();
    loadHighlights();
  });

  // Search
  let searchDebounce;
  els.searchInput.addEventListener("input", (e) => {
    clearTimeout(searchDebounce);
    searchDebounce = setTimeout(() => {
      state.searchQuery = e.target.value.trim();
      loadHighlights();
    }, 280);
  });

  // Highlight selection (event delegation)
  els.highlightsGrid.addEventListener("click", (e) => {
    const card = e.target.closest(".highlight-card");
    if (!card) return;
    toggleSelect(Number(card.dataset.id));
  });

  // Clear / open generate
  $("clear-selection").addEventListener("click", clearSelection);
  $("open-generate").addEventListener("click", openGenerateModal);

  // Modal close
  $("modal-close").addEventListener("click", closeGenerateModal);
  els.modalOverlay.addEventListener("click", (e) => {
    if (e.target === els.modalOverlay) closeGenerateModal();
  });
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") closeGenerateModal();
  });

  // Tone tabs
  document.querySelectorAll(".tone-tab").forEach((btn) => {
    btn.addEventListener("click", () => {
      state.activeTone = btn.dataset.tone;
      document.querySelectorAll(".tone-tab").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
    });
  });

  // Generate
  $("generate-btn").addEventListener("click", generateContent);

  // Language switch
  $("lang-en").addEventListener("click", () => switchLang("en"));
  $("lang-es").addEventListener("click", () => switchLang("es"));

  // Copy buttons
  $("copy-caption").addEventListener("click", () =>
    copyText(els.resultCaption.value, $("copy-caption"))
  );
  $("copy-hashtags").addEventListener("click", () =>
    copyText(els.resultHashtags.value, $("copy-hashtags"))
  );
  $("copy-all").addEventListener("click", async () => {
    const text = els.resultCaption.value + "\n\n" + els.resultHashtags.value;
    await copyText(text, $("copy-all"));
  });

  // Card style tabs
  document.querySelectorAll(".card-style-tab").forEach((btn) => {
    btn.addEventListener("click", () => setCardStyle(btn.dataset.style));
  });

  // History delete (event delegation)
  els.historyList.addEventListener("click", async (e) => {
    const btn = e.target.closest(".history-delete");
    if (!btn) return;
    const id = Number(btn.dataset.id);
    try {
      await DELETE(`/api/history/${id}`);
      await loadHistory();
      showToast("Deleted.");
    } catch (err) {
      showToast("Delete failed: " + err.message, true);
    }
  });
}

// ---------------------------------------------------------------------------
// Init
// ---------------------------------------------------------------------------
async function init() {
  bindEvents();
  await loadBooks();
  await loadHighlights();
}

init();
