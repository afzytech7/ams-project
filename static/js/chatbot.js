/* AMS Assistant chatbot widget → POST /api/chat (Gemini or knowledge-base fallback) */
(function () {
  "use strict";
  const $ = (s) => document.querySelector(s);
  const widget = $("#chatWidget"), panel = $("#chatPanel"), fab = $("#chatFab");
  const msgs = $("#chatMsgs"), form = $("#chatForm"), input = $("#chatText");
  const history = []; // {role: "user"|"assistant", text}
  let greeted = false;

  function toggle(open) {
    panel.classList.toggle("open", open);
    fab.setAttribute("aria-expanded", open);
    panel.setAttribute("aria-hidden", !open);
    if (open && !greeted) {
      greeted = true;
      setTimeout(() => input.focus(), 350);
    }
  }
  fab.addEventListener("click", () => toggle(!panel.classList.contains("open")));
  $("#chatClose").addEventListener("click", () => toggle(false));
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && panel.classList.contains("open")) toggle(false);
  });

  function addMsg(text, who) {
    const div = document.createElement("div");
    div.className = "msg " + who;
    div.textContent = text;
    msgs.appendChild(div);
    msgs.scrollTop = msgs.scrollHeight;
    return div;
  }

  function send(text) {
    const message = (text || "").trim();
    if (!message) return;
    addMsg(message, "user");
    history.push({ role: "user", text: message });

    const typing = addMsg("", "bot typing");
    typing.innerHTML = "<i></i><i></i><i></i>";

    fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message, history: history.slice(0, -1) }),
    })
      .then((r) => r.json())
      .then((out) => {
        const reply = out.reply || "Sorry, I couldn't get a reply. Please call us on +91 98848 45678.";
        typing.remove();
        addMsg(reply, "bot");
        history.push({ role: "assistant", text: reply });
      })
      .catch(() => {
        typing.remove();
        const reply = "I'm having trouble connecting right now. Please call the admission office at +91 98848 45678 or fill the Admission Enquiry form on this page.";
        addMsg(reply, "bot");
        history.push({ role: "assistant", text: reply });
      });
  }

  form.addEventListener("submit", (e) => {
    e.preventDefault();
    send(input.value);
    input.value = "";
    input.focus();
  });

  document.querySelectorAll(".chat-quick button").forEach((btn) => {
    btn.addEventListener("click", () => send(btn.textContent.trim()));
  });
})();
