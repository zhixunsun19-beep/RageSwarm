(() => {
  "use strict";

  const state = {
    payload: null,
    selectedAgent: null,
    selectedEventId: null,
  };

  const $ = (id) => document.getElementById(id);

  function text(value) {
    if (value === null || value === undefined || value === "") return "N/A";
    return String(value);
  }

  function pct(rate) {
    if (rate === null || rate === undefined) return "N/A";
    return `${Math.round(Number(rate) * 1000) / 10}%`;
  }

  function metric(label, value) {
    const el = document.createElement("div");
    el.className = "metric";
    el.innerHTML = `<span class="label">${label}</span><span class="value">${text(value)}</span>`;
    return el;
  }

  function fillSelect(select, values, current) {
    const keep = select.value;
    select.innerHTML = "";
    const all = document.createElement("option");
    all.value = "";
    all.textContent = "All";
    select.appendChild(all);
    for (const v of values) {
      const opt = document.createElement("option");
      opt.value = v;
      opt.textContent = v;
      select.appendChild(opt);
    }
    select.value = current || keep || "";
  }

  function renderOverview(payload) {
    const box = $("overview");
    box.innerHTML = "";
    const o = payload.overview || {};
    const items = [
      ["Passed / Total", `${text(o.passed)} / ${text(o.total)}`],
      ["Active instances", (o.active || []).length],
      ["Handed off", (o.handed_off || []).length],
      ["Reworks", o.reworks],
      ["First-pass rate", pct(o.first_rate)],
      ["Rage level", o.level],
      ["Token total", o.token_total],
      ["Token known", o.token_known],
    ];
    for (const [label, value] of items) box.appendChild(metric(label, value));
  }

  function renderEmployees(payload) {
    const box = $("employees");
    box.innerHTML = "";
    const agents = payload.agents || {};
    const names = Object.keys(agents);
    if (!names.length) {
      box.innerHTML = '<p class="empty">No employees in this sample stream.</p>';
      return;
    }
    if (!state.selectedAgent || !agents[state.selectedAgent]) {
      state.selectedAgent = names[0];
    }
    for (const name of names) {
      const emp = agents[name];
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "employee";
      btn.setAttribute("role", "option");
      btn.setAttribute("aria-selected", String(name === state.selectedAgent));
      btn.dataset.agent = name;
      btn.innerHTML = `
        <div class="row">
          <span class="avatar" aria-hidden="true"></span>
          <strong>${name}</strong>
          <span class="status" data-status="${emp.status || "unknown"}">${text(emp.status)} <span class="sr-only">status</span></span>
        </div>
        <div class="row muted">
          <span>${text(emp.role)}</span>
          <span>score ${text(emp.score)}</span>
          <span>rage ${text(emp.level)}</span>
          <span>pass ${text(emp.passed)}/${text(emp.total)}</span>
        </div>
        <div class="muted">evidence: ${(emp.evidence_refs || []).join(", ") || "—"}</div>
      `;
      btn.addEventListener("click", () => {
        state.selectedAgent = name;
        renderEmployees(payload);
        renderEvidence(payload);
      });
      box.appendChild(btn);
    }
  }

  function eventMatches(filters, event) {
    if (filters.agent && event.agent_instance_id !== filters.agent) return false;
    if (filters.kind && event.kind !== filters.kind) return false;
    if (filters.task && event.task_id !== filters.task) return false;
    return true;
  }

  function renderTimeline(payload) {
    const events = payload.events || [];
    fillSelect(
      $("filter-agent"),
      [...new Set(events.map((e) => e.agent_instance_id).filter(Boolean))].sort()
    );
    fillSelect(
      $("filter-kind"),
      [...new Set(events.map((e) => e.kind).filter(Boolean))].sort()
    );
    fillSelect(
      $("filter-task"),
      [...new Set(events.map((e) => e.task_id).filter(Boolean))].sort()
    );

    const filters = {
      agent: $("filter-agent").value,
      kind: $("filter-kind").value,
      task: $("filter-task").value,
    };

    const list = $("timeline");
    list.innerHTML = "";
    const ignored = payload.ignored || {};
    const visible = events.filter((e) => eventMatches(filters, e));
    if (!visible.length) {
      list.innerHTML = '<li class="empty">No events match filters.</li>';
      return;
    }

    for (const event of visible) {
      const li = document.createElement("li");
      li.className = "event";
      li.tabIndex = 0;
      li.setAttribute("role", "button");
      li.dataset.eventId = event.event_id;
      if (event.event_id === state.selectedEventId) {
        li.setAttribute("aria-current", "true");
      }
      const reason = ignored[event.event_id];
      const bilingual =
        event.body_en || event.body_zh
          ? `<div class="bilingual">
              ${event.body_en ? `<p lang="en">${event.body_en}</p>` : ""}
              ${event.body_zh ? `<p class="zh" lang="zh-Hans">${event.body_zh}</p>` : ""}
            </div>`
          : "";
      li.innerHTML = `
        <div class="row">
          <span class="kind">${text(event.kind)}</span>
          <span class="muted">${text(event.timestamp || `seq ${event.seq}`)}</span>
        </div>
        <div class="row muted">
          <span>${text(event.agent_instance_id)}</span>
          <span>${text(event.task_id)}</span>
          <span>${text(event.event_id)}</span>
        </div>
        ${bilingual}
        ${reason ? `<p class="muted">ignored: ${reason}</p>` : ""}
      `;
      const select = () => {
        state.selectedEventId = event.event_id;
        renderTimeline(payload);
        renderEvidence(payload);
      };
      li.addEventListener("click", select);
      li.addEventListener("keydown", (ev) => {
        if (ev.key === "Enter" || ev.key === " ") {
          ev.preventDefault();
          select();
        }
      });
      list.appendChild(li);
    }
  }

  function findDefect(payload) {
    const tasks = payload.tasks || {};
    for (const [taskId, task] of Object.entries(tasks)) {
      for (const [criterion, defects] of Object.entries(task.defects || {})) {
        for (const [defectId, meta] of Object.entries(defects)) {
          return { taskId, criterion, defectId, meta, task };
        }
      }
    }
    return null;
  }

  function renderEvidence(payload) {
    const box = $("evidence");
    const events = payload.events || [];
    const selected =
      events.find((e) => e.event_id === state.selectedEventId) ||
      events.find((e) => e.kind === "review.failed") ||
      events.find((e) => e.body_en || e.expected || e.observed);

    const defect = findDefect(payload);
    const apology = payload.apologies || {};

    if (!selected && !defect) {
      box.innerHTML = '<p class="empty">No defect evidence in this stream.</p>';
      return;
    }

    const expected = selected?.expected ?? "—";
    const observed = selected?.observed ?? "—";
    const next = selected?.next_action || defect?.meta?.action || "—";
    const refs =
      (selected && selected.evidence_refs) ||
      (state.selectedAgent && payload.agents?.[state.selectedAgent]?.evidence_refs) ||
      [];

    const apologyText = selected && apology[selected.event_id]
      ? apology[selected.event_id]
      : Object.values(apology)[0] || "";

    box.innerHTML = `
      <div class="row"><strong>Selected</strong><span class="muted">${text(selected?.event_id)}</span></div>
      <p><strong>Expected</strong>: ${Array.isArray(expected) ? expected.join(", ") : text(expected)}</p>
      <p><strong>Observed</strong>: ${Array.isArray(observed) ? observed.join(", ") : text(observed)}</p>
      <p><strong>Evidence</strong>: ${refs.length ? refs.join(", ") : "—"}</p>
      <p><strong>Version</strong>: ${text(selected?.revision || defect?.task?.revision)}</p>
      <p><strong>Next</strong>: ${text(next)}</p>
      <p><strong>Verification</strong>: ${text(selected?.verified ?? "unverified")}</p>
      ${apologyText ? `<p role="status"><strong>Apology</strong>: ${apologyText}</p>` : ""}
    `;
  }

  function renderTokens(payload) {
    const box = $("tokens");
    box.innerHTML = "";
    const usage = payload.usage || {};
    const items = [
      ["Total", usage.total],
      ["Input", usage.input],
      ["Output", usage.output],
      ["Known subtotal", usage.known],
      ["Source", usage.source],
    ];
    for (const [label, value] of items) box.appendChild(metric(label, value));

    const agents = usage.agents || {};
    for (const [name, stats] of Object.entries(agents)) {
      box.appendChild(
        metric(
          `${name}`,
          `in ${text(stats.input)} / out ${text(stats.output)} / Σ ${text(stats.total)}`
        )
      );
    }

    $("token-note").textContent =
      "Token figures come from fixture usage.recorded events. Unknown stays N/A; zeros are real zeros. No fee controls.";
  }

  function renderChrome(payload) {
    const badge = $("mode-badge");
    const sample = Boolean(payload.sample);
    badge.dataset.mode = sample ? "sample" : "live";
    badge.textContent = sample
      ? `${payload.badge?.en || "SAMPLE REPLAY"} / ${payload.badge?.zh || "样例回放"}`
      : "LIVE / 真实";

    $("updated-at").textContent = `Last update: ${text(payload.last_updated)}`;
    const tasks = payload.tasks || {};
    const active = Object.entries(tasks)
      .filter(([, t]) => !["passed", "stopped", "frozen"].includes(t.status))
      .map(([id]) => id);
    $("active-task").textContent = `Active task: ${active.join(", ") || "—"}`;

    const controls = payload.controls || {};
    for (const [id, enabled] of [
      ["btn-pause", controls.pause_enabled],
      ["btn-stop", controls.stop_enabled],
    ]) {
      const btn = $(id);
      const on = Boolean(enabled);
      btn.disabled = !on;
      btn.setAttribute("aria-disabled", String(!on));
      btn.title = on ? "" : controls.reason || "Unavailable";
    }
    $("control-hint").textContent =
      controls.reason_zh || controls.reason || (sample ? "样例模式禁用真实控制。" : "");
  }

  function render(payload) {
    state.payload = payload;
    renderChrome(payload);
    renderOverview(payload);
    renderEmployees(payload);
    renderTimeline(payload);
    renderEvidence(payload);
    renderTokens(payload);
  }

  async function load() {
    const res = await fetch("/api/state", { headers: { Accept: "application/json" } });
    if (!res.ok) throw new Error(`state ${res.status}`);
    const payload = await res.json();
    render(payload);
  }

  function bindFilters() {
    for (const id of ["filter-agent", "filter-kind", "filter-task"]) {
      $(id).addEventListener("change", () => {
        if (state.payload) renderTimeline(state.payload);
      });
    }
  }

  bindFilters();
  load().catch((err) => {
    $("overview").innerHTML = `<p class="empty">Failed to load /api/state: ${err}</p>`;
  });
})();
