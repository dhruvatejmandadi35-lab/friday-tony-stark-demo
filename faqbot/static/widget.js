/*
 * FAQ Genie — embeddable chat widget
 * ==================================
 * A business adds ONE line to their site:
 *
 *   <script src="https://your-host/widget.js"
 *           data-business="acme_app"
 *           data-api="https://your-host"></script>
 *
 * …and a floating "Ask" bubble appears, wired to that business's FAQ.
 * Zero dependencies, no build step, self-contained styles.
 */
(function () {
  "use strict";

  const script = document.currentScript;
  const BUSINESS = script.getAttribute("data-business") || "acme_app";
  const API = (script.getAttribute("data-api") || "").replace(/\/$/, "") ||
    new URL(script.src).origin;
  const ACCENT = script.getAttribute("data-accent") || "#5b6cff";

  // ---- styles ----
  const css = `
    .faqg-bubble{position:fixed;bottom:24px;right:24px;width:60px;height:60px;
      border-radius:50%;background:${ACCENT};color:#fff;border:none;cursor:pointer;
      box-shadow:0 8px 24px rgba(0,0,0,.25);font-size:26px;z-index:2147483000;
      transition:transform .15s ease}
    .faqg-bubble:hover{transform:scale(1.08)}
    .faqg-panel{position:fixed;bottom:96px;right:24px;width:360px;max-width:calc(100vw - 32px);
      height:520px;max-height:calc(100vh - 120px);background:#fff;border-radius:16px;
      box-shadow:0 16px 48px rgba(0,0,0,.28);display:none;flex-direction:column;
      overflow:hidden;z-index:2147483000;font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif}
    .faqg-panel.faqg-open{display:flex}
    .faqg-head{background:${ACCENT};color:#fff;padding:14px 16px;font-weight:600;display:flex;
      align-items:center;justify-content:space-between}
    .faqg-head small{display:block;font-weight:400;opacity:.85;font-size:12px;margin-top:2px}
    .faqg-x{background:none;border:none;color:#fff;font-size:20px;cursor:pointer;line-height:1}
    .faqg-log{flex:1;overflow-y:auto;padding:16px;background:#f7f8fb}
    .faqg-msg{margin-bottom:12px;display:flex}
    .faqg-msg.faqg-user{justify-content:flex-end}
    .faqg-b{padding:10px 13px;border-radius:14px;max-width:80%;font-size:14px;line-height:1.45;
      white-space:pre-wrap;word-wrap:break-word}
    .faqg-bot .faqg-b{background:#fff;border:1px solid #e6e8ef;color:#1a1a2e;border-bottom-left-radius:4px}
    .faqg-user .faqg-b{background:${ACCENT};color:#fff;border-bottom-right-radius:4px}
    .faqg-chips{padding:0 16px 8px;display:flex;flex-wrap:wrap;gap:6px;background:#f7f8fb}
    .faqg-chip{background:#eef0f7;border:1px solid #e0e3ee;border-radius:14px;padding:6px 10px;
      font-size:12px;cursor:pointer;color:#3a3a55}
    .faqg-chip:hover{background:#e3e6f5}
    .faqg-form{display:flex;border-top:1px solid #e6e8ef;background:#fff}
    .faqg-input{flex:1;border:none;padding:14px;font-size:14px;outline:none}
    .faqg-send{background:${ACCENT};color:#fff;border:none;padding:0 18px;cursor:pointer;font-size:14px}
    .faqg-dots span{display:inline-block;width:6px;height:6px;margin:0 1px;border-radius:50%;
      background:#aab;animation:faqg-blink 1.2s infinite both}
    .faqg-dots span:nth-child(2){animation-delay:.2s}
    .faqg-dots span:nth-child(3){animation-delay:.4s}
    @keyframes faqg-blink{0%,80%,100%{opacity:.3}40%{opacity:1}}
  `;
  const style = document.createElement("style");
  style.textContent = css;
  document.head.appendChild(style);

  // ---- DOM ----
  const root = document.createElement("div");
  root.innerHTML = `
    <button class="faqg-bubble" aria-label="Open help chat">💬</button>
    <div class="faqg-panel" role="dialog" aria-label="FAQ assistant">
      <div class="faqg-head">
        <div><span class="faqg-title">Assistant</span><small>Powered by FAQ Genie</small></div>
        <button class="faqg-x" aria-label="Close">×</button>
      </div>
      <div class="faqg-log"></div>
      <div class="faqg-chips"></div>
      <form class="faqg-form">
        <input class="faqg-input" placeholder="Type your question…" autocomplete="off" />
        <button class="faqg-send" type="submit">Send</button>
      </form>
    </div>`;
  document.body.appendChild(root);

  const bubble = root.querySelector(".faqg-bubble");
  const panel = root.querySelector(".faqg-panel");
  const log = root.querySelector(".faqg-log");
  const chips = root.querySelector(".faqg-chips");
  const form = root.querySelector(".faqg-form");
  const input = root.querySelector(".faqg-input");
  const title = root.querySelector(".faqg-title");

  let loaded = false;

  function addMsg(text, who) {
    const wrap = document.createElement("div");
    wrap.className = "faqg-msg faqg-" + who;
    const b = document.createElement("div");
    b.className = "faqg-b";
    b.textContent = text;
    wrap.appendChild(b);
    log.appendChild(wrap);
    log.scrollTop = log.scrollHeight;
    return wrap;
  }

  function addTyping() {
    const wrap = document.createElement("div");
    wrap.className = "faqg-msg faqg-bot";
    wrap.innerHTML = `<div class="faqg-b faqg-dots"><span></span><span></span><span></span></div>`;
    log.appendChild(wrap);
    log.scrollTop = log.scrollHeight;
    return wrap;
  }

  async function ask(question) {
    addMsg(question, "user");
    const typing = addTyping();
    try {
      const res = await fetch(`${API}/api/${BUSINESS}/ask`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question }),
      });
      const data = await res.json();
      typing.remove();
      addMsg(data.answer || "Sorry, something went wrong.", "bot");
    } catch (e) {
      typing.remove();
      addMsg("I couldn't reach the assistant right now. Please try again.", "bot");
    }
  }

  async function init() {
    if (loaded) return;
    loaded = true;
    try {
      const info = await (await fetch(`${API}/api/${BUSINESS}/info`)).json();
      title.textContent = info.business || "Assistant";
      addMsg(info.greeting || "Hi! Ask me anything.", "bot");
      (info.sample_questions || []).forEach((q) => {
        const chip = document.createElement("button");
        chip.className = "faqg-chip";
        chip.textContent = q;
        chip.onclick = () => { chips.innerHTML = ""; ask(q); };
        chips.appendChild(chip);
      });
    } catch (e) {
      addMsg("Hi! Ask me anything.", "bot");
    }
  }

  function toggle() {
    const open = panel.classList.toggle("faqg-open");
    bubble.textContent = open ? "×" : "💬";
    if (open) { init(); input.focus(); }
  }

  bubble.onclick = toggle;
  root.querySelector(".faqg-x").onclick = toggle;
  form.onsubmit = (e) => {
    e.preventDefault();
    const q = input.value.trim();
    if (!q) return;
    input.value = "";
    chips.innerHTML = "";
    ask(q);
  };
})();
