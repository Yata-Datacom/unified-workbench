"use strict";

const $ = (sel) => document.querySelector(sel);

function showBanner(text, isError) {
  const el = $("#source-banner");
  el.hidden = !text;
  el.textContent = text || "";
  el.classList.toggle("error", Boolean(isError));
}

function switchView(name) {
  document.querySelectorAll(".tab").forEach((t) =>
    t.classList.toggle("active", t.dataset.view === name));
  for (const v of ["devices", "reconcile", "modules"]) {
    $("#view-" + v).hidden = v !== name;
  }
  if (name === "reconcile") loadReconcile();
  if (name === "modules") loadModules();
}

async function getJSON(url) {
  const res = await fetch(url);
  const body = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(body.error || `HTTP ${res.status}`);
  return body;
}

function cell(text) {
  const td = document.createElement("td");
  td.textContent = text == null ? "" : String(text);
  return td;
}

async function loadInventory() {
  const params = new URLSearchParams();
  const source = $("#f-source").value;
  const vendor = $("#f-vendor").value;
  const role = $("#f-role").value;
  const q = $("#f-q").value.trim();
  if (source) params.set("source_tool", source);
  if (vendor) params.set("vendor", vendor);
  if (role) params.set("role", role);
  if (q) params.set("q", q);

  let data;
  try {
    data = await getJSON("/api/inventory?" + params.toString());
  } catch (err) {
    showBanner(err.message, true);
    return;
  }
  showBanner(`source: ${data.source} · ${data.path || "no file"}` +
    (data.warning ? ` · ⚠ ${data.warning}` : ""), false);

  $("#device-count").textContent =
    `${data.count} device(s) · shared doc updated ${data.updated_at || "?"}`;

  const tbody = $("#device-table tbody");
  tbody.textContent = "";
  for (const d of data.devices) {
    const tr = document.createElement("tr");
    tr.append(
      cell(d.hostname), cell(d.ip), cell(d.vendor), cell(d.model),
      cell(d.role), cell(d.source_tool), cell(d.source_id),
      cell(d.updated_at), cell(d.note));
    tbody.append(tr);
  }
  $("#device-empty").hidden = data.count > 0;
}

async function loadReconcile() {
  let data;
  try {
    data = await getJSON("/api/reconcile");
  } catch (err) {
    showBanner(err.message, true);
    return;
  }
  $("#reconcile-summary").textContent =
    `shared doc: ${data.shared_devices} device(s) · source: ${data.source}`;

  const host = $("#reconcile-tools");
  host.textContent = "";
  for (const tool of data.tools) {
    const card = document.createElement("div");
    card.className = "tool-card";

    const h3 = document.createElement("h3");
    h3.textContent = tool.tool.toUpperCase();
    card.append(h3);

    const status = document.createElement("div");
    status.className = "status " + tool.status;
    if (tool.status === "not_configured") {
      status.textContent = "未配置 (no local file configured)";
    } else if (tool.status === "error") {
      status.textContent = "error: " + tool.error;
    } else {
      status.textContent =
        `ok · ${tool.local_devices} local device(s) · path: ${tool.path}`;
    }
    card.append(status);

    if (tool.status === "ok") {
      const drift = tool.shared_only.length + tool.local_only.length +
        tool.mismatched.length;
      if (drift > 0) {
        const ul = document.createElement("ul");
        for (const s of tool.shared_only) {
          const li = document.createElement("li");
          li.textContent = `shared only: ${s.source_id}`;
          ul.append(li);
        }
        for (const l of tool.local_only) {
          const li = document.createElement("li");
          li.textContent = `local only: ${l.source_id}`;
          ul.append(li);
        }
        for (const m of tool.mismatched) {
          const li = document.createElement("li");
          const fields = (m.diffs || []).map((d) => d.field).join(", ");
          li.textContent = `drift: ${m.source_id} (fields: ${fields || "?"})`;
          ul.append(li);
        }
        const head = document.createElement("div");
        head.className = "drift-count";
        head.textContent = `${drift} drift item(s)`;
        card.append(head, ul);
      }
    }
    host.append(card);
  }
}

async function loadModules() {
  let data;
  try {
    data = await getJSON("/api/modules");
  } catch (err) {
    showBanner(err.message, true);
    return;
  }
  const host = $("#module-cards");
  host.textContent = "";
  for (const m of data.modules) {
    const card = document.createElement("div");
    card.className = "module-card";

    const h2 = document.createElement("h2");
    h2.textContent = m.name;
    const p = document.createElement("p");
    p.textContent = m.description;
    const a = document.createElement("a");
    a.href = m.url;
    a.target = "_blank";
    a.rel = "noopener noreferrer";
    a.textContent = "打开控制台";
    const url = document.createElement("span");
    url.className = "url";
    url.textContent = m.url;

    card.append(h2, p, a, url);
    host.append(card);
  }
}

document.querySelectorAll(".tab").forEach((t) =>
  t.addEventListener("click", () => switchView(t.dataset.view)));

for (const id of ["#f-source", "#f-vendor", "#f-role"]) {
  $(id).addEventListener("change", loadInventory);
}
$("#f-q").addEventListener("input", () => {
  clearTimeout(window.__qTimer);
  window.__qTimer = setTimeout(loadInventory, 250);
});

loadInventory();
