// Side panel + live connection to the office server.
const $ = (s) => document.querySelector(s);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
let state = { agents: {}, videos: [], log: [], comments: [], config: {} };

const STATUS = {
  idea: "Идея", script: "Сценарий", rendering: "Монтаж", review: "Тексеруді күтеді",
  publishing: "Жүктелуде", published: "Жарияланды", failed: "Қате", rejected: "Қабылданбады",
};
const PLAT = { youtube: "YouTube", telegram: "Telegram", tiktok: "TikTok", instagram: "Instagram" };

function fire(name, detail) { dispatchEvent(new CustomEvent(name, { detail })); }
async function post(url, body) {
  await fetch(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body || {}) });
}

// ---------------------------------------------------------------- socket
function connect() {
  const ws = new WebSocket(`ws://${location.host}/ws`);
  ws.onmessage = (m) => {
    const ev = JSON.parse(m.data);
    switch (ev.type) {
      case "snapshot":
        state = ev.state; window.__officeState = state; fire("office:snapshot", state); renderAll(); break;
      case "agent":
        state.agents[ev.agent.id] = ev.agent; fire("office:agent", ev.agent); break;
      case "handoff":
        fire("office:handoff", ev); break;
      case "log":
        state.log.push(ev.entry); state.log = state.log.slice(-80); renderLog(); break;
      case "video": {
        const i = state.videos.findIndex((v) => v.id === ev.video.id);
        if (i >= 0) state.videos[i] = ev.video; else state.videos.push(ev.video);
        renderVideos(); fire("office:videos", state); break;
      }
      case "videos":
        state.videos = ev.videos; renderVideos(); fire("office:videos", state); break;
      case "comments":
        state.comments = ev.comments; renderComments(); break;
    }
  };
  ws.onclose = () => setTimeout(connect, 2000);
}
connect();

// ---------------------------------------------------------------- render
function renderAll() {
  renderChips(); renderVideos(); renderLog(); renderComments();
  $("#autopilot").checked = !!state.autopilot;
  if (document.activeElement !== $("#boss-note")) $("#boss-note").value = state.boss_note || "";
  const c = state.config || {};
  $("#yt-connect").classList.toggle("hidden", !(c.youtube_secret && !c.youtube));
}

function renderChips() {
  const c = state.config || {};
  const items = [
    ["🧠 AI ми", c.llm, c.llm ? "" : " (демо)"], ["🎞 Pexels", c.pexels], ["▶ YouTube", c.youtube],
    ["✈ Telegram", c.telegram], ["♪ TikTok", c.tiktok], ["◎ Instagram", c.instagram],
  ];
  $("#chips").innerHTML = items.map(([n, on, extra]) =>
    `<span class="chip ${on ? "on" : "off"}">${n} ${on ? "✓" : "✗"}${extra || ""}</span>`).join("");
}

function renderVideos() {
  const list = [...state.videos].reverse();
  if (!list.length) {
    $("#tab-videos").innerHTML = `<p class="meta">Әлі видео жоқ. «🎬 Жаңа видео жаса» батырмасын басыңыз.</p>`;
    return;
  }
  $("#tab-videos").innerHTML = list.map((v) => {
    const thumb = v.thumb ? `<img src="/media/${v.thumb}" data-open="${v.id}">`
      : `<div class="ph">${v.status === "failed" ? "⚠️" : "⏳"}</div>`;
    const plats = Object.entries(v.platforms || {}).filter(([, p]) => !p.skipped).map(([k, p]) =>
      p.ok ? `✅ ${p.url?.startsWith("http") ? `<a href="${esc(p.url)}" target="_blank">${PLAT[k]}</a>` : PLAT[k]}`
        : `❌ ${PLAT[k]}`).join(" · ");
    const st = v.stats ? ` · 👀 ${v.stats.viewCount || 0} · ❤ ${v.stats.likeCount || 0}` : "";
    const actions = v.status === "review"
      ? `<button data-approve="${v.id}">✅ Мақұлдау және жүктеу</button><button data-reject="${v.id}">✕</button>` : "";
    return `<div class="video">${thumb}<div>
      <div class="title">${esc(v.title)}</div>
      <div class="meta"><span class="badge ${v.status}">${STATUS[v.status] || v.status}</span>
        ${v.language ? " · " + v.language.toUpperCase() : ""}${v.duration ? " · " + v.duration + "с" : ""}${st}</div>
      ${plats ? `<div class="plat">${plats}</div>` : ""}
      ${v.error ? `<div class="err">${esc(v.error)}</div>` : ""}
      <div class="actions">${v.file ? `<button data-open="${v.id}">▶ Көру</button>` : ""}${actions}</div>
    </div></div>`;
  }).join("");
}

function renderLog() {
  const names = Object.fromEntries(Object.entries(state.agents).map(([k, a]) => [k, `${a.emoji} ${a.name}`]));
  $("#tab-log").innerHTML = [...state.log].reverse().map((e) => {
    const time = new Date(e.t * 1000).toLocaleTimeString("kk-KZ", { hour: "2-digit", minute: "2-digit" });
    return `<div class="log-row ${e.level}"><span class="who">${esc(names[e.agent] || e.agent)}</span>
      <span class="time">${time}</span><div>${esc(e.msg)}</div></div>`;
  }).join("") || `<p class="meta">Журнал бос.</p>`;
}

function renderComments() {
  const list = [...(state.comments || [])].reverse();
  $("#tab-comments").innerHTML = list.map((c) => `<div class="comment">
      <div><b>${esc(c.author)}</b> · <span class="meta">${esc(c.video)}</span></div>
      <div>${esc(c.text)}</div>
      ${c.reply && c.reply.toUpperCase() !== "SKIP" ? `<div class="reply">↳ ${esc(c.reply)}</div>` : ""}
      ${c.sent ? `<div class="meta">✅ Жіберілді</div>`
        : c.reply && c.reply.toUpperCase() !== "SKIP" ? `<button data-send="${esc(c.id)}">Жауапты жіберу</button>` : ""}
    </div>`).join("") || `<p class="meta">YouTube қосылып, видео жарияланғаннан кейін комменттер осында шығады.</p>`;
}

// ---------------------------------------------------------------- modal
function openVideo(id) {
  const v = state.videos.find((x) => x.id === id);
  if (!v?.file) return;
  $("#modal-video").src = `/media/${v.file}`;
  const scenes = (v.scenes || []).map((s) => `<li>${esc(s.text)}</li>`).join("");
  $("#modal-info").innerHTML = `<h2>${esc(v.title)}</h2>
    ${v.direction ? `<p><b>👔 Бастық:</b> ${esc(v.direction)}</p>` : ""}
    ${v.idea?.why ? `<p><b>💡 Неге:</b> ${esc(v.idea.why)}</p>` : ""}
    <p><b>✍️ Сценарий:</b></p><ol>${scenes}</ol>
    <p><b>Сипаттама:</b> ${esc(v.description)}</p><p>${esc((v.hashtags || []).join(" "))}</p>`;
  $("#modal").classList.remove("hidden");
}
$("#modal-close").onclick = () => { $("#modal").classList.add("hidden"); $("#modal-video").pause(); };

// ---------------------------------------------------------------- events
document.addEventListener("click", (e) => {
  const t = e.target.closest("[data-open],[data-approve],[data-reject],[data-send],[data-tab]");
  if (!t) return;
  if (t.dataset.open) openVideo(t.dataset.open);
  if (t.dataset.approve) post(`/api/videos/${t.dataset.approve}/approve`);
  if (t.dataset.reject) post(`/api/videos/${t.dataset.reject}/reject`);
  if (t.dataset.send) { post(`/api/comments/${encodeURIComponent(t.dataset.send)}/send`); t.disabled = true; }
  if (t.dataset.tab) {
    document.querySelectorAll(".tabs button").forEach((b) => b.classList.toggle("active", b === t));
    document.querySelectorAll(".tab").forEach((s) => s.classList.toggle("active", s.id === `tab-${t.dataset.tab}`));
  }
});
$("#btn-run").onclick = () => post("/api/run");
$("#btn-community").onclick = () => post("/api/community");
$("#autopilot").onchange = (e) => post("/api/autopilot", { on: e.target.checked });
$("#btn-note").onclick = () => post("/api/goal", { note: $("#boss-note").value });
