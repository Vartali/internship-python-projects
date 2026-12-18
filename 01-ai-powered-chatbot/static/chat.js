(() => {
  const messagesEl = document.getElementById("chat-messages");
  const formEl = document.getElementById("chat-form");
  const inputEl = document.getElementById("user-input");
  const sessionLabelEl = document.getElementById("session-id-label");
  const newSessionBtn = document.getElementById("new-session-btn");
  const chips = document.querySelectorAll(".chip");

  function createSessionId() {
    return "sess-" + Math.random().toString(36).slice(2, 10);
  }

  let sessionId = localStorage.getItem("chatbot_session_id") || createSessionId();
  localStorage.setItem("chatbot_session_id", sessionId);
  sessionLabelEl.textContent = sessionId;

  function appendMessage(sender, text, metaText = "") {
    const wrapper = document.createElement("div");
    wrapper.className = `message ${sender}`;

    const bubble = document.createElement("div");
    bubble.className = "bubble";
    bubble.textContent = text;
    wrapper.appendChild(bubble);

    if (metaText) {
      const meta = document.createElement("div");
      meta.className = "meta";
      meta.textContent = metaText;
      wrapper.appendChild(meta);
    }

    messagesEl.appendChild(wrapper);
    messagesEl.scrollTop = messagesEl.scrollHeight;
  }

  async function sendMessage(text) {
    const trimmed = text.trim();
    if (!trimmed) return;

    appendMessage("user", trimmed);
    inputEl.value = "";
    inputEl.disabled = true;

    try {
      const response = await fetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: trimmed, session_id: sessionId }),
      });
      const data = await response.json();
      if (!response.ok) {
        appendMessage("bot", data.error || "Sorry, something went wrong.");
      } else {
        const meta = `intent: ${data.intent} • confidence: ${(data.confidence * 100).toFixed(1)}% • engine: ${data.engine} • ${data.response_time_ms} ms`;
        const fullReply = data.follow_up_hint
          ? `${data.reply}\n\nTip: ${data.follow_up_hint}`
          : data.reply;
        appendMessage("bot", fullReply, meta);
      }
    } catch (err) {
      appendMessage("bot", "Network error: unable to reach the Flask server.");
    } finally {
      inputEl.disabled = false;
      inputEl.focus();
    }
  }

  formEl.addEventListener("submit", (e) => {
    e.preventDefault();
    sendMessage(inputEl.value);
  });

  chips.forEach((chip) => {
    chip.addEventListener("click", () => {
      sendMessage(chip.dataset.prompt || chip.textContent);
    });
  });

  newSessionBtn.addEventListener("click", () => {
    sessionId = createSessionId();
    localStorage.setItem("chatbot_session_id", sessionId);
    sessionLabelEl.textContent = sessionId;
    messagesEl.innerHTML = "";
    appendMessage(
      "bot",
      "Started a fresh conversation session. How can I help you today?",
      "intent: greeting • engine: system"
    );
  });
})();
