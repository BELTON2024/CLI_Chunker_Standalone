#!/usr/bin/env python3
"""
CLI_Chunker_Flask.py
Description:    Flask web interface for CLI_Chunker. Imports CLI_Chunker as a module.
                No subprocess calls. Runs on port 5051.
                SINGLE-FILE BUILD: CSS/JS/HTML are embedded directly in this file —
                no templates/ or static/ folders required. Combined with the
                standalone CLI_Chunker.py, the whole package is just 2 files.
                Sections are split into separate tabs (Chunk / Projects / Unchunk /
                History / Settings) reachable via the mobile-responsive hamburger
                drawer, instead of one long stacked page.
                Path inputs (target directory, chunk file, output directory) have
                Browse buttons backed by /api/browse — a server-side directory
                listing with Internal/SD storage-root quick-jump chips and an
                extension filter, merged in from a more advanced CLI_Chunker_Flask.py
                v1.1.0 that existed outside the originally-provided package.
Version:        2.2.0
Date:           2026-07-12
Author:         Elton Boehnen
Contact:        eltonboehnen@gmail.com | boehnenelton2024.pages.dev | github.com/boehnenelton
RELATIONAL_ID:  b6e1d94a-7c3f-4a08-9d52-1e6f8c0a3b95
"""

import os
import sys
from pathlib import Path
from io import StringIO
from contextlib import redirect_stdout
from flask import Flask, render_template_string, redirect, url_for, request, flash, get_flashed_messages, jsonify

# ── Import CLI_Chunker as module ───────────────────────────────────────────────
FLASK_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(FLASK_DIR))
import CLI_Chunker as CC

app = Flask(__name__)
app.secret_key = "cli-chunker-flask-dev-key"

DEBUG_MODE = False  # Toggle in config when needed

# ── Browse root config (Internal / SD quick-jump) ──────────────────────────────
# Adopted from CLI_Chunker_Flask.py v1.1.0 (2026-07-04) — lets the browse
# overlay quick-jump between storage roots instead of always starting at home.
BROWSE_ROOTS_FILE = FLASK_DIR / "data" / "browse_roots.104a.bejson"
BROWSE_ROOTS_FIELDS = [
    {"name": "storage_type", "type": "string"},
    {"name": "path",         "type": "string"},
    {"name": "is_enabled",   "type": "boolean"},
]
BROWSE_ROOTS_DEFAULT_VALUES = [
    ["Internal", "/storage/emulated/0", True],
    ["SD",       "/storage/sdcard1",    False],
]

def _ensure_browse_roots():
    if not BROWSE_ROOTS_FILE.exists():
        BROWSE_ROOTS_FILE.parent.mkdir(parents=True, exist_ok=True)
        doc = CC.BEJSONCore.bejson_core_create_104a(
            "StoragePathConfig", BROWSE_ROOTS_FIELDS, BROWSE_ROOTS_DEFAULT_VALUES
        )
        CC.BEJSONCore.bejson_core_atomic_write(str(BROWSE_ROOTS_FILE), doc)

def load_browse_roots():
    _ensure_browse_roots()
    try:
        doc = CC.BEJSONCore.bejson_core_load_file(str(BROWSE_ROOTS_FILE))
        rows = doc.get("Values", [])
        return [{"label": r[0], "path": r[1], "enabled": bool(r[2])} for r in rows]
    except Exception:
        return [{"label": r[0], "path": r[1], "enabled": bool(r[2])} for r in BROWSE_ROOTS_DEFAULT_VALUES]

# ── Helper: capture stdout from CC functions ───────────────────────────────────
def capture(fn, *args, **kwargs):
    buf = StringIO()
    with redirect_stdout(buf):
        fn(*args, **kwargs)
    return buf.getvalue().strip()

def flash_output(output):
    category = "error" if any(w in output for w in ("Error", "ERROR", "CRITICAL")) else "success"
    flash(output, category)

# ── Context helpers ─────────────────────────────────────────────────────────────
def load_registry():
    if not CC.REGISTRY_FILE.exists():
        return []
    try:
        doc = CC.BEJSONCore.bejson_core_load_file(str(CC.REGISTRY_FILE))
        rows = doc.get("Values", [])
        return [{"idx": i, "name": r[0], "path": r[1], "last": r[2]}
                for i, r in enumerate(rows, 1)]
    except Exception:
        return []

def load_history():
    if not CC.HISTORY_FILE.exists():
        return []
    try:
        doc  = CC.BEJSONCore.bejson_core_load_file(str(CC.HISTORY_FILE))
        rows = doc.get("Values", [])
        return [{"idx": i, "ts": r[0], "name": r[1], "path": r[-1]}
                for i, r in enumerate(rows, 1)]
    except Exception:
        return []

def schema_label(schema_value):
    return "Chunked-104 (104a)" if schema_value == "104" else "Legacy 104db"

# ── Embedded CSS (was static/app.css) ──────────────────────────────────────────
CSS_STYLES = """
*, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }
html { -webkit-text-size-adjust: 100%; }
body {
  font-family: 'Inter', system-ui, sans-serif;
  font-size: 14px;
  line-height: 1.5;
  background: #000000;
  color: #FFFFFF;
  min-height: 100dvh;
  overflow-x: hidden;
}
:root {
  --red:        #DE2626;
  --red-dark:   #b81e1e;
  --black:      #000000;
  --white:      #FFFFFF;
  --grey-900:   #111111;
  --grey-800:   #1a1a1a;
  --grey-700:   #2a2a2a;
  --grey-600:   #3a3a3a;
  --grey-400:   #888888;
  --grey-200:   #cccccc;
  --topbar-h:   48px;
  --drawer-w:   272px;
  --pad:        14px;
  --radius:     4px;
  --transition: 0.18s ease;
}
.app-shell { display: flex; flex-direction: column; min-height: 100dvh; padding-bottom: env(safe-area-inset-bottom); }
.topbar {
  position: sticky; top: 0; z-index: 100; display: flex; align-items: center;
  height: var(--topbar-h); background: #000000; border-bottom: 2px solid var(--red);
  padding: 0 12px; gap: 10px;
}
.topbar-title { font-size: 15px; font-weight: 600; color: var(--white); flex: 1; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.hamburger { display: flex; flex-direction: column; justify-content: space-between; width: 28px; height: 20px; background: none; border: none; cursor: pointer; padding: 0; flex-shrink: 0; }
.hamburger span { display: block; height: 2px; background: var(--white); border-radius: 2px; transition: background var(--transition); }
.hamburger:hover span { background: var(--red); }
.drawer-overlay { display: none; position: fixed; inset: 0; background: rgba(0,0,0,0.65); z-index: 200; }
.drawer-overlay.open { display: block; }
.drawer {
  position: fixed; top: 0; left: 0; width: var(--drawer-w); height: 100dvh;
  background: var(--grey-900); border-right: 2px solid var(--red); z-index: 300;
  display: flex; flex-direction: column; transform: translateX(-100%);
  transition: transform 0.22s ease; overflow-y: auto; padding-bottom: env(safe-area-inset-bottom);
}
.drawer.open { transform: translateX(0); }
.drawer-header { display: flex; align-items: center; justify-content: space-between; padding: 14px 16px; border-bottom: 1px solid var(--grey-700); flex-shrink: 0; }
.drawer-title { font-size: 14px; font-weight: 700; color: var(--red); font-family: 'Source Code Pro', monospace; letter-spacing: 0.03em; }
.drawer-close { background: none; border: none; color: var(--grey-400); font-size: 18px; cursor: pointer; padding: 2px 6px; border-radius: var(--radius); }
.drawer-close:hover { color: var(--white); background: var(--grey-700); }
.drawer-section-label { font-size: 10px; font-weight: 600; text-transform: uppercase; letter-spacing: 0.1em; color: var(--grey-400); padding: 12px 16px 4px; }
.drawer-item {
  display: flex; align-items: center; gap: 10px; padding: 11px 16px; color: var(--grey-200);
  text-decoration: none; font-size: 14px; font-weight: 500; border-left: 3px solid transparent;
  transition: background var(--transition), color var(--transition), border-color var(--transition);
}
.drawer-item:hover { background: var(--grey-800); color: var(--white); }
.drawer-item--active { background: var(--grey-800); color: var(--white); border-left-color: var(--red); }
.drawer-icon { font-size: 15px; opacity: 0.7; width: 18px; text-align: center; }
.drawer-footer { margin-top: auto; padding: 12px 16px; font-size: 11px; color: var(--grey-400); border-top: 1px solid var(--grey-700); }
.flash-container { display: flex; flex-direction: column; gap: 4px; padding: 8px var(--pad); }
.flash { display: flex; align-items: flex-start; gap: 10px; padding: 10px 12px; border-radius: var(--radius); font-size: 13px; }
.flash-pre { flex: 1; font-family: 'Source Code Pro', monospace; font-size: 12px; white-space: pre-wrap; word-break: break-word; background: none; border: none; color: inherit; }
.flash-close { background: none; border: none; cursor: pointer; font-size: 14px; opacity: 0.6; flex-shrink: 0; color: inherit; }
.flash-close:hover { opacity: 1; }
.flash--success { background: #0f2b0f; color: #6fcf6f; border: 1px solid #2d5a2d; }
.flash--error   { background: #2b0f0f; color: #f87171; border: 1px solid #5a2d2d; }
.main-content { flex: 1; }
.panel { display: flex; flex-direction: column; gap: 12px; padding: var(--pad); max-width: 680px; margin: 0 auto; width: 100%; }
.card { background: var(--grey-900); border: 1px solid var(--grey-700); border-radius: var(--radius); padding: 14px; display: flex; flex-direction: column; gap: 10px; }
.card-title { font-size: 11px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.08em; color: var(--red); display: flex; align-items: center; gap: 6px; }
.card-title-meta { font-size: 10px; font-weight: 400; text-transform: none; letter-spacing: 0; color: var(--grey-400); }
.card-body { font-size: 13px; color: var(--grey-200); line-height: 1.5; }
.stack-form { display: flex; flex-direction: column; gap: 8px; }
.inline-action { display: inline; }
.input {
  background: var(--grey-800); border: 1px solid var(--grey-600); border-radius: var(--radius);
  color: var(--white); font-family: 'Source Code Pro', monospace; font-size: 13px;
  padding: 8px 10px; outline: none; width: 100%; transition: border-color var(--transition);
}
.input:focus { border-color: var(--red); }
.input--sm { font-size: 12px; padding: 5px 8px; width: auto; flex: 1; min-width: 0; }
.btn {
  display: inline-flex; align-items: center; justify-content: center; padding: 8px 16px;
  border: none; border-radius: var(--radius); font-family: 'Inter', sans-serif; font-size: 13px;
  font-weight: 600; cursor: pointer; white-space: nowrap; text-decoration: none; transition: background var(--transition);
}
.btn--primary   { background: var(--red);      color: var(--white); }
.btn--primary:hover { background: var(--red-dark); }
.btn--secondary { background: var(--grey-700); color: var(--white); }
.btn--secondary:hover { background: var(--grey-600); }
.btn--ghost { background: transparent; color: var(--grey-200); border: 1px solid var(--grey-600); }
.btn--ghost:hover { background: var(--grey-800); color: var(--white); }
.btn--danger { background: #6b1111; color: var(--white); }
.btn--danger:hover { background: #8b1515; }
.btn--sm { padding: 5px 10px; font-size: 12px; }
.project-list { display: flex; flex-direction: column; }
.project-row { display: flex; align-items: flex-start; gap: 10px; padding: 10px 0; border-bottom: 1px solid var(--grey-800); flex-wrap: wrap; }
.project-row:last-child { border-bottom: none; }
.project-row-main { flex: 1; min-width: 0; }
.project-row-name { font-size: 14px; font-weight: 600; font-family: 'Source Code Pro', monospace; color: var(--white); }
.project-row-meta { font-size: 11px; color: var(--grey-400); margin-top: 2px; word-break: break-all; }
.project-row-actions { display: flex; gap: 6px; flex-wrap: wrap; flex-shrink: 0; }
.history-list { display: flex; flex-direction: column; }
.history-row { display: flex; align-items: flex-start; gap: 10px; padding: 8px 0; border-bottom: 1px solid var(--grey-800); flex-wrap: wrap; }
.history-row:last-child { border-bottom: none; }
.history-row-main { flex: 1; min-width: 0; }
.history-row-name { font-size: 13px; font-weight: 600; font-family: 'Source Code Pro', monospace; color: var(--white); }
.history-row-meta { font-size: 11px; color: var(--grey-400); word-break: break-all; margin-top: 2px; }
.history-row-unchunk { display: flex; gap: 6px; flex-wrap: wrap; align-items: center; flex-shrink: 0; }
.empty-state { display: flex; flex-direction: column; align-items: center; text-align: center; padding: 32px 16px; gap: 8px; }
.empty-state-icon  { font-size: 32px; opacity: 0.25; }
.empty-state-title { font-size: 15px; font-weight: 600; color: var(--white); }
.empty-state-body  { font-size: 13px; color: var(--grey-400); }
.schema-row { display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap; padding: 10px 0; }
.schema-current { font-family: 'Source Code Pro', monospace; font-size: 14px; font-weight: 600; color: var(--white); }
.schema-current-label { font-size: 11px; color: var(--grey-400); margin-top: 2px; }
.input-row { display: flex; gap: 8px; align-items: stretch; }
.input-row .input { flex: 1; min-width: 0; }
.btn--browse { flex-shrink: 0; }
.browse-overlay {
  display: none; position: fixed; inset: 0; background: rgba(0,0,0,0.65); z-index: 400;
  align-items: flex-end; justify-content: center;
}
.browse-overlay.open { display: flex; }
.browse-modal {
  background: var(--grey-900); border-top: 2px solid var(--red); width: 100%; max-width: 480px;
  max-height: 80dvh; display: flex; flex-direction: column; border-radius: var(--radius) var(--radius) 0 0;
  padding-bottom: env(safe-area-inset-bottom);
}
@media (min-width: 640px) {
  .browse-overlay { align-items: center; }
  .browse-modal { border: 1px solid var(--grey-700); border-top: 2px solid var(--red); border-radius: var(--radius); max-height: 70dvh; }
}
.browse-modal-header {
  display: flex; align-items: center; justify-content: space-between; padding: 12px 14px;
  border-bottom: 1px solid var(--grey-700); font-size: 14px; font-weight: 700; color: var(--white); flex-shrink: 0;
}
.browse-current-path {
  padding: 8px 14px; font-family: 'Source Code Pro', monospace; font-size: 11px; color: var(--grey-400);
  word-break: break-all; border-bottom: 1px solid var(--grey-800); flex-shrink: 0;
}
.browse-list { flex: 1; overflow-y: auto; padding: 4px 0; }
.browse-roots { display: flex; gap: 6px; flex-wrap: wrap; padding: 8px 14px; border-bottom: 1px solid var(--grey-800); flex-shrink: 0; }
.browse-root-chip {
  background: var(--grey-800); border: 1px solid var(--grey-600); color: var(--grey-200);
  border-radius: 999px; padding: 4px 12px; font-size: 12px; font-weight: 600; cursor: pointer;
}
.browse-root-chip:hover { background: var(--grey-700); color: var(--white); border-color: var(--red); }
.browse-row {
  display: flex; align-items: center; gap: 8px; padding: 10px 14px; font-size: 13px; color: var(--grey-200);
  cursor: pointer; border-bottom: 1px solid var(--grey-800);
}
.browse-row:hover { background: var(--grey-800); color: var(--white); }
.browse-row--empty { color: var(--grey-400); cursor: default; }
.browse-row--empty:hover { background: none; color: var(--grey-400); }
.browse-modal-footer { padding: 10px 14px; border-top: 1px solid var(--grey-700); flex-shrink: 0; }
.browse-modal-footer .btn { width: 100%; }
::-webkit-scrollbar       { width: 5px; }
::-webkit-scrollbar-track { background: var(--grey-900); }
::-webkit-scrollbar-thumb { background: var(--grey-600); border-radius: 3px; }
@media (min-width: 640px) {
  :root { --pad: 20px; }
  body  { font-size: 15px; }
}
"""

# ── Embedded JS (was static/app.js) ────────────────────────────────────────────
JS_SCRIPT = """
function openDrawer() {
  var drawer  = document.getElementById('drawer');
  var overlay = document.getElementById('drawer-overlay');
  if (drawer)  drawer.classList.add('open');
  if (overlay) overlay.classList.add('open');
  document.body.style.overflow = 'hidden';
}
function closeDrawer() {
  var drawer  = document.getElementById('drawer');
  var overlay = document.getElementById('drawer-overlay');
  if (drawer)  drawer.classList.remove('open');
  if (overlay) overlay.classList.remove('open');
  document.body.style.overflow = '';
}
document.addEventListener('keydown', function(e) {
  if (e.key === 'Escape') closeDrawer();
});
(function() {
  var flashes = document.querySelectorAll('.flash');
  for (var i = 0; i < flashes.length; i++) {
    (function(el) {
      setTimeout(function() {
        if (el && el.parentElement) el.remove();
      }, 8000);
    })(flashes[i]);
  }
})();

/* ── Server-side browse overlay (backed by /api/browse) ─────────────── */
var _browseTargetInput = null;
var _browseMode = 'dir';

function openBrowse(inputId, mode) {
  _browseTargetInput = document.getElementById(inputId);
  _browseMode = mode || 'dir';
  document.getElementById('browse-overlay').classList.add('open');
  document.getElementById('browse-modal-footer').style.display = (_browseMode === 'dir') ? '' : 'none';
  document.body.style.overflow = 'hidden';
  var startPath = (_browseTargetInput && _browseTargetInput.value) ? _browseTargetInput.value : '';
  loadBrowsePath(startPath);
}

function closeBrowse() {
  document.getElementById('browse-overlay').classList.remove('open');
  document.body.style.overflow = '';
}

function loadBrowsePath(path) {
  var url = '/api/browse?mode=' + encodeURIComponent(_browseMode);
  if (path) url += '&path=' + encodeURIComponent(path);
  fetch(url).then(function(r) { return r.json(); }).then(function(data) {
    if (!data.ok) {
      var list = document.getElementById('browse-list');
      list.innerHTML = '<div class="browse-row browse-row--empty">' + (data.error || 'Could not read that path.') + '</div>';
      return;
    }
    renderBrowseList(data);
  }).catch(function() {
    var list = document.getElementById('browse-list');
    list.innerHTML = '<div class="browse-row browse-row--empty">Could not read that path.</div>';
  });
}

function renderBrowseRoots(roots) {
  var wrap = document.getElementById('browse-roots');
  wrap.innerHTML = '';
  roots.filter(function(r) { return r.enabled; }).forEach(function(root) {
    var chip = document.createElement('button');
    chip.type = 'button';
    chip.className = 'browse-root-chip';
    chip.textContent = root.label;
    chip.onclick = (function(p) { return function() { loadBrowsePath(p); }; })(root.path);
    wrap.appendChild(chip);
  });
}

function renderBrowseList(data) {
  document.getElementById('browse-current-path').textContent = data.current_path;
  renderBrowseRoots(data.roots || []);
  var list = document.getElementById('browse-list');
  list.innerHTML = '';

  if (data.parent_path) {
    var up = document.createElement('div');
    up.className = 'browse-row';
    up.innerHTML = '&#8593; .. (up one level)';
    up.onclick = (function(p) { return function() { loadBrowsePath(p); }; })(data.parent_path);
    list.appendChild(up);
  }

  if (!data.entries.length) {
    var empty = document.createElement('div');
    empty.className = 'browse-row browse-row--empty';
    empty.textContent = _browseMode === 'file' ? 'No files here.' : 'No subfolders here.';
    list.appendChild(empty);
  }

  data.entries.forEach(function(entry) {
    var row = document.createElement('div');
    row.className = 'browse-row';
    row.innerHTML = (entry.is_dir ? '&#128193; ' : '&#128196; ') + entry.name;
    if (entry.is_dir) {
      row.onclick = (function(p) { return function() { loadBrowsePath(p); }; })(entry.path);
    } else {
      row.onclick = (function(p) { return function() { selectBrowsePath(p); }; })(entry.path);
    }
    list.appendChild(row);
  });
}

function selectBrowsePath(path) {
  if (_browseTargetInput) _browseTargetInput.value = path;
  closeBrowse();
}

function selectCurrentBrowseDir() {
  var current = document.getElementById('browse-current-path').textContent;
  selectBrowsePath(current);
}
"""

# ── Single embedded page template (was base.html + projects.html) ─────────────
# active_tab drives both the drawer's active-state highlight and which section
# renders in <main>. Each tab is its own route/endpoint (see Routes below), so
# this behaves like a tabbed, mobile-responsive app rather than one long page.
PAGE_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover">
  <title>{{ title }} — CLI Chunker</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Source+Code+Pro:wght@400;600&display=swap" rel="stylesheet">
  <style>""" + CSS_STYLES + """</style>
</head>
<body>

<div id="drawer-overlay" class="drawer-overlay" onclick="closeDrawer()"></div>

<div id="browse-overlay" class="browse-overlay">
  <div class="browse-modal">
    <div class="browse-modal-header">
      <span>Browse</span>
      <button class="drawer-close" onclick="closeBrowse()">&#x2715;</button>
    </div>
    <div id="browse-current-path" class="browse-current-path"></div>
    <div id="browse-roots" class="browse-roots"></div>
    <div id="browse-list" class="browse-list"></div>
    <div id="browse-modal-footer" class="browse-modal-footer">
      <button type="button" class="btn btn--primary" onclick="selectCurrentBrowseDir()">Select This Folder</button>
    </div>
  </div>
</div>

<nav id="drawer" class="drawer">
  <div class="drawer-header">
    <span class="drawer-title">CLI Chunker</span>
    <button class="drawer-close" onclick="closeDrawer()">&#x2715;</button>
  </div>
  <div class="drawer-section-label">Project</div>
  <a href="{{ url_for('tab_chunk') }}" class="drawer-item {% if active_tab == 'chunk' %}drawer-item--active{% endif %}">
    <span class="drawer-icon">&#9998;</span> Chunk
  </a>
  <a href="{{ url_for('tab_projects') }}" class="drawer-item {% if active_tab == 'projects' %}drawer-item--active{% endif %}">
    <span class="drawer-icon">&#9783;</span> Projects
  </a>
  <a href="{{ url_for('tab_unchunk') }}" class="drawer-item {% if active_tab == 'unchunk' %}drawer-item--active{% endif %}">
    <span class="drawer-icon">&#8635;</span> Unchunk
  </a>
  <a href="{{ url_for('tab_history') }}" class="drawer-item {% if active_tab == 'history' %}drawer-item--active{% endif %}">
    <span class="drawer-icon">&#128337;</span> History
  </a>
  <div class="drawer-section-label">App</div>
  <a href="{{ url_for('tab_settings') }}" class="drawer-item {% if active_tab == 'settings' %}drawer-item--active{% endif %}">
    <span class="drawer-icon">&#9881;</span> Settings
  </a>
  <div class="drawer-footer">Elton Boehnen &middot; boehnenelton2024.pages.dev</div>
</nav>

<div class="app-shell">
  <header class="topbar">
    <button class="hamburger" onclick="openDrawer()"><span></span><span></span><span></span></button>
    <span class="topbar-title">{{ title }}</span>
  </header>

  {% with messages = get_flashed_messages(with_categories=true) %}
  {% if messages %}
  <div class="flash-container">
    {% for category, message in messages %}
    <div class="flash flash--{{ category }}">
      <pre class="flash-pre">{{ message }}</pre>
      <button onclick="this.parentElement.remove()" class="flash-close">&#x2715;</button>
    </div>
    {% endfor %}
  </div>
  {% endif %}
  {% endwith %}

  <main class="main-content">
  <section class="panel">

  {% if active_tab == 'chunk' %}
    <div class="card">
      <div class="card-title">Chunk Directory</div>
      <p class="card-body">
        Pack a directory into a single BEJSON archive. Overwrites the previous chunk for the same project.
        Currently using <strong>{{ schema_label(default_schema) }}</strong> as the default schema
        (change it in Settings).
      </p>
      <form action="{{ url_for('do_chunk') }}" method="post" class="stack-form">
        <div class="input-row">
          <input type="text" id="input-target-dir" name="target_dir" placeholder="Absolute path to directory" class="input" autocomplete="off" required>
          <button type="button" class="btn btn--secondary btn--browse" onclick="openBrowse('input-target-dir','dir')">Browse</button>
        </div>
        <button type="submit" class="btn btn--primary">Chunk</button>
      </form>
    </div>

  {% elif active_tab == 'projects' %}
    <div class="card">
      <div class="card-title">Registered Projects</div>
      {% if projects %}
      <div class="project-list">
        {% for p in projects %}
        <div class="project-row">
          <div class="project-row-main">
            <div class="project-row-name">{{ p.idx }}. {{ p.name }}</div>
            <div class="project-row-meta">{{ p.path }}</div>
            <div class="project-row-meta">Last chunked: {{ p.last }}</div>
          </div>
          <div class="project-row-actions">
            <form action="{{ url_for('do_chunk_index') }}" method="post" class="inline-action">
              <input type="hidden" name="idx" value="{{ p.idx }}">
              <button type="submit" class="btn btn--sm btn--secondary" title="Re-chunk from original path">&#8635; Chunk</button>
            </form>
            <form action="{{ url_for('do_expell') }}" method="post" class="inline-action"
                  onsubmit="return confirm('Remove {{ p.name }} from registry? Files on disk are kept.')">
              <input type="hidden" name="idx" value="{{ p.idx }}">
              <button type="submit" class="btn btn--sm btn--ghost" title="Remove from registry, keep files">Expell</button>
            </form>
            <form action="{{ url_for('do_delete') }}" method="post" class="inline-action"
                  onsubmit="return confirm('Delete {{ p.name }} and all its chunk files? This cannot be undone.')">
              <input type="hidden" name="idx" value="{{ p.idx }}">
              <button type="submit" class="btn btn--sm btn--danger" title="Delete registry entry and files">Delete</button>
            </form>
          </div>
        </div>
        {% endfor %}
      </div>
      {% else %}
      <div class="empty-state">
        <div class="empty-state-icon">&#9783;</div>
        <div class="empty-state-title">No projects yet</div>
        <div class="empty-state-body">Chunk a directory from the Chunk tab to register your first project.</div>
      </div>
      {% endif %}
    </div>

  {% elif active_tab == 'unchunk' %}
    <div class="card">
      <div class="card-title">Unchunk File</div>
      <p class="card-body">Restore a BEJSON archive (Chunked-104 or 104db — auto-detected) back to its original directory structure.</p>
      <form action="{{ url_for('do_unchunk') }}" method="post" class="stack-form">
        <div class="input-row">
          <input type="text" id="input-bejson-file" name="bejson_file" placeholder="Absolute path to chunk file" class="input" autocomplete="off" required>
          <button type="button" class="btn btn--secondary btn--browse" onclick="openBrowse('input-bejson-file','file')">Browse</button>
        </div>
        <div class="input-row">
          <input type="text" id="input-destination" name="destination" placeholder="Output directory (optional — defaults to Restored_Projects/)" class="input" autocomplete="off">
          <button type="button" class="btn btn--secondary btn--browse" onclick="openBrowse('input-destination','dir')">Browse</button>
        </div>
        <button type="submit" class="btn btn--secondary">Unchunk</button>
      </form>
    </div>

  {% elif active_tab == 'history' %}
    <div class="card">
      <div class="card-title">Recent History <span class="card-title-meta">(last 10)</span></div>
      {% if history %}
      <div class="history-list">
        {% for h in history %}
        <div class="history-row">
          <div class="history-row-main">
            <div class="history-row-name">{{ h.idx }}. {{ h.name }}</div>
            <div class="history-row-meta">{{ h.ts }} &middot; {{ h.path }}</div>
          </div>
          <form action="{{ url_for('do_unchunk_index') }}" method="post" class="inline-action history-row-unchunk">
            <input type="hidden" name="idx" value="{{ h.idx }}">
            <input type="text" id="input-hist-dest-{{ h.idx }}" name="destination" placeholder="Output dir (optional)" class="input input--sm" autocomplete="off">
            <button type="button" class="btn btn--sm btn--ghost" onclick="openBrowse('input-hist-dest-{{ h.idx }}','dir')">Browse</button>
            <button type="submit" class="btn btn--sm btn--ghost">Unchunk</button>
          </form>
        </div>
        {% endfor %}
      </div>
      {% else %}
      <div class="empty-state">
        <div class="empty-state-icon">&#128337;</div>
        <div class="empty-state-title">No history yet</div>
        <div class="empty-state-body">Chunk something first — history shows up here.</div>
      </div>
      {% endif %}
    </div>

  {% elif active_tab == 'settings' %}
    <div class="card">
      <div class="card-title">Default Chunk Schema</div>
      <p class="card-body">Persisted across runs until toggled again — mirrors <code>--toggle-schema</code> on the CLI.</p>
      <div class="schema-row">
        <div>
          <div class="schema-current">{{ schema_label(default_schema) }}</div>
          <div class="schema-current-label">Current default for the Chunk tab and --chunk with no override</div>
        </div>
        <form action="{{ url_for('do_toggle_schema') }}" method="post" class="inline-action">
          <button type="submit" class="btn btn--primary">Toggle</button>
        </form>
      </div>
    </div>
  {% endif %}

  </section>
  </main>
</div>

<script>""" + JS_SCRIPT + """</script>
</body>
</html>"""

def render_tab(active_tab, title, **extra_context):
    return render_template_string(
        PAGE_TEMPLATE,
        active_tab=active_tab,
        title=title,
        default_schema=CC.load_default_schema(),
        schema_label=schema_label,
        **extra_context
    )

# ── Tab routes ──────────────────────────────────────────────────────────────────

@app.route("/")
def tab_chunk():
    return render_tab("chunk", "Chunk")

@app.route("/projects")
def tab_projects():
    return render_tab("projects", "Projects", projects=load_registry())

@app.route("/unchunk")
def tab_unchunk():
    return render_tab("unchunk", "Unchunk")

@app.route("/history")
def tab_history():
    return render_tab("history", "History", history=load_history()[:10])

@app.route("/settings")
def tab_settings():
    return render_tab("settings", "Settings")

@app.route("/api/browse", methods=["GET"])
def api_browse():
    """
    List directory contents for the path-picker overlay.
    Adopted from CLI_Chunker_Flask.py v1.1.0 — supports storage-root quick-jump
    and an extension filter, both more capable than the earlier draft version.
    Query params:
      path : absolute path to list. Defaults to first enabled root.
      mode : "dir"  -> only directories are listed/selectable (target_dir, destination)
             "file" -> directories are navigable, files matching `ext` are selectable
      ext  : filename suffix filter used when mode=file (e.g. ".bejson")
    """
    mode        = request.args.get("mode", "dir")
    ext_filter  = request.args.get("ext", "")
    roots       = load_browse_roots()
    raw_path    = request.args.get("path", "").strip()

    if not raw_path:
        enabled_roots = [r for r in roots if r["enabled"]]
        raw_path = enabled_roots[0]["path"] if enabled_roots else "/"

    try:
        current = Path(raw_path).resolve()
    except Exception:
        return jsonify({"ok": False, "error": f"Invalid path: {raw_path}"}), 400

    if not current.exists() or not current.is_dir():
        return jsonify({"ok": False, "error": f"Not a directory: {current}"}), 400

    entries = []
    try:
        with os.scandir(current) as scan:
            for item in scan:
                if item.name.startswith("."):
                    continue
                try:
                    is_dir = item.is_dir()
                except OSError:
                    continue
                if not is_dir and mode == "dir":
                    continue
                if not is_dir and mode == "file" and ext_filter and not item.name.endswith(ext_filter):
                    continue
                entries.append({"name": item.name, "path": str(Path(item.path)), "is_dir": is_dir})
    except PermissionError:
        return jsonify({"ok": False, "error": f"Permission denied: {current}"}), 403

    entries.sort(key=lambda e: (not e["is_dir"], e["name"].lower()))
    parent = str(current.parent) if current.parent != current else None

    return jsonify({
        "ok": True,
        "current_path": str(current),
        "parent_path": parent,
        "roots": roots,
        "entries": entries,
    })

# ── Chunk actions ────────────────────────────────────────────────────────────────
# Both actions explicitly resolve the persisted default schema via
# CC.load_default_schema() rather than relying on run_chunk()'s own hardcoded
# default parameter, so the web UI always matches whatever --toggle-schema
# last set on the CLI side.

@app.route("/chunk", methods=["POST"])
def do_chunk():
    target_dir = request.form.get("target_dir", "").strip()
    if not target_dir:
        flash("Target directory is required.", "error")
        return redirect(url_for("tab_chunk"))
    out = capture(CC.run_chunk, target_dir, schema=CC.load_default_schema())
    flash_output(out)
    return redirect(url_for("tab_chunk"))

@app.route("/chunk-index", methods=["POST"])
def do_chunk_index():
    idx = request.form.get("idx", "").strip()
    source_path = CC.resolve_registry_path(idx)
    if not source_path:
        flash(f"Project ID {idx} not found in registry.", "error")
        return redirect(url_for("tab_projects"))
    out = capture(CC.run_chunk, source_path, schema=CC.load_default_schema())
    flash_output(out)
    return redirect(url_for("tab_projects"))

# ── Unchunk actions ──────────────────────────────────────────────────────────────
# CC.run_unchunk auto-detects Chunked-104 vs 104db, so no schema param is needed here.

@app.route("/unchunk", methods=["POST"])
def do_unchunk():
    bejson_file = request.form.get("bejson_file", "").strip()
    destination = request.form.get("destination", "").strip() or None
    if not bejson_file:
        flash("BEJSON file path is required.", "error")
        return redirect(url_for("tab_unchunk"))
    out = capture(CC.run_unchunk, bejson_file, destination)
    flash_output(out)
    return redirect(url_for("tab_unchunk"))

@app.route("/unchunk-index", methods=["POST"])
def do_unchunk_index():
    idx         = request.form.get("idx", "").strip()
    destination = request.form.get("destination", "").strip() or None
    chunk_path  = CC.resolve_history_path(idx)
    if not chunk_path:
        flash(f"History ID {idx} not found.", "error")
        return redirect(url_for("tab_history"))
    out = capture(CC.run_unchunk, chunk_path, destination)
    flash_output(out)
    return redirect(url_for("tab_history"))

# ── Registry management ───────────────────────────────────────────────────────────

@app.route("/expell", methods=["POST"])
def do_expell():
    idx = request.form.get("idx", "").strip()
    out = capture(CC.expell_project, idx)
    flash_output(out)
    return redirect(url_for("tab_projects"))

@app.route("/delete", methods=["POST"])
def do_delete():
    idx = request.form.get("idx", "").strip()
    out = capture(CC.delete_project, idx)
    flash_output(out)
    return redirect(url_for("tab_projects"))

# ── Settings action ────────────────────────────────────────────────────────────────

@app.route("/toggle-schema", methods=["POST"])
def do_toggle_schema():
    out = capture(CC.toggle_default_schema)
    flash_output(out)
    return redirect(url_for("tab_settings"))

# ── Entry point ────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5051, debug=DEBUG_MODE)
