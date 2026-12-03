(function () {
  const panel = document.getElementById("assistantPanel");
  const form = document.getElementById("assistantForm");
  const input = document.getElementById("assistantInput");
  const messages = document.getElementById("assistantMessages");
  const error = document.getElementById("assistantError");
  const send = document.getElementById("assistantSend");
  if (!panel || !form || !input || !messages || !error || !send) return;
  let pendingDisplayMessage = "";

  function appendSafeFormattedText(target, text) {
    const pattern = /(\*\*[^*]+\*\*|\*[^*\n]+\*)/g;
    let cursor = 0;
    let match;
    while ((match = pattern.exec(text)) !== null) {
      if (match.index > cursor) target.appendChild(document.createTextNode(text.slice(cursor, match.index)));
      const strong = match[0].startsWith("**");
      const node = document.createElement(strong ? "strong" : "em");
      node.textContent = strong ? match[0].slice(2, -2) : match[0].slice(1, -1);
      target.appendChild(node);
      cursor = pattern.lastIndex;
    }
    if (cursor < text.length) target.appendChild(document.createTextNode(text.slice(cursor)));
  }

  function addMessage(text, role, action) {
    const welcome = document.getElementById("assistantWelcomeCard");
    if (role === "user" && welcome) welcome.remove();
    const item = document.createElement("div");
    item.className = "assistant-message assistant-message-" + role;
    const content = document.createElement("p");
    content.textContent = text;
    content.replaceChildren();
    appendSafeFormattedText(content, text);
    item.appendChild(content);

    let actionUrl = null;
    if (action && typeof action === "object" && action.url && action.label) {
      try {
        const parsed = new URL(action.url, window.location.href);
        if (parsed.origin === window.location.origin) actionUrl = parsed.href;
      } catch (_) { /* Ignore malformed action links. */ }
    }
    if (action && action.type === "form_fill" && ["title", "description"].includes(action.field) && typeof action.value === "string") {
      const applyButton = document.createElement("button");
      applyButton.type = "button";
      applyButton.className = "assistant-action-btn";
      applyButton.textContent = action.label || "Use this suggestion";
      applyButton.addEventListener("click", function () {
        const field = document.getElementById(action.field === "title" ? "id_title" : "id_description");
        if (!field) return;
        field.value = action.value;
        field.classList.remove("is-invalid");
        field.removeAttribute("aria-invalid");
        const fieldBox = field.closest(".rp-field");
        const feedback = fieldBox && fieldBox.querySelector(".invalid-feedback");
        if (feedback) feedback.textContent = "Draft updated. Replace every bracket with accurate details before submitting.";
        field.dispatchEvent(new Event("input", { bubbles: true }));
        field.focus();
        applyButton.textContent = "Added to your draft · review before submitting";
        applyButton.disabled = true;
      });
      const actContainer = document.createElement("div");
      actContainer.className = "assistant-action-container";
      actContainer.appendChild(applyButton);
      item.appendChild(actContainer);
    } else if (action && action.type === "choices" && Array.isArray(action.choices)) {
      const choiceGrid = document.createElement("div");
      choiceGrid.className = "assistant-choice-grid";
      action.choices.slice(0, 6).forEach(function (choice) {
        if (!choice || typeof choice.label !== "string" || typeof choice.prompt !== "string") return;
        const choiceButton = document.createElement("button");
        choiceButton.type = "button";
        choiceButton.className = "assistant-choice-btn";
        choiceButton.textContent = choice.label;
        choiceButton.addEventListener("click", function () {
          if (send.disabled) return;
          input.value = choice.prompt.slice(0, Number(input.maxLength) || 500);
          form.requestSubmit();
        });
        choiceGrid.appendChild(choiceButton);
      });
      if (choiceGrid.childElementCount) item.appendChild(choiceGrid);
    } else if (actionUrl) {
      const actContainer = document.createElement("div");
      actContainer.className = "assistant-action-container";
      const actLink = document.createElement("a");
      actLink.className = "assistant-action-btn";
      actLink.href = actionUrl;
      actLink.textContent = action.label;
      actContainer.appendChild(actLink);
      item.appendChild(actContainer);
    }

    messages.appendChild(item);
    messages.scrollTop = messages.scrollHeight;
  }

  function showTyping() {
    const item = document.createElement("div");
    item.className = "assistant-message assistant-message-bot assistant-typing";
    item.id = "assistantTyping";
    item.setAttribute("role", "status");

    const label = document.createElement("span");
    label.textContent = "RouteLync is thinking";
    item.appendChild(label);

    const dots = document.createElement("span");
    dots.className = "assistant-dots";
    for (let i = 0; i < 3; i++) {
      const dot = document.createElement("span");
      dot.className = "assistant-dot";
      dots.appendChild(dot);
    }
    item.appendChild(dots);

    messages.appendChild(item);
    messages.scrollTop = messages.scrollHeight;
  }

  function hideTyping() {
    const typing = document.getElementById("assistantTyping");
    if (typing) typing.remove();
  }

  // Bind Quick-Action Suggestion Chips
  function bindChips() {
    const chips = panel.querySelectorAll(".assistant-chip");
    chips.forEach(function (chip) {
      chip.addEventListener("click", function () {
        const prompt = chip.getAttribute("data-prompt");
        if (prompt && !send.disabled) {
          input.value = prompt;
          form.requestSubmit();
        }
      });
    });
  }
  bindChips();

  // Expose global helper for form copilot
  window.openAssistantWithPrompt = function (promptText, displayText) {
    if (window.bootstrap && window.bootstrap.Offcanvas) {
      const bsOffcanvas = window.bootstrap.Offcanvas.getOrCreateInstance(panel);
      bsOffcanvas.show();
    } else {
      const launcher = document.getElementById("assistantLauncher");
      if (launcher) launcher.click();
    }
    if (promptText && !send.disabled) {
      setTimeout(function () {
        pendingDisplayMessage = displayText || "Help me improve my complaint report";
        input.value = String(promptText).slice(0, Number(input.maxLength) || 500);
        form.requestSubmit();
      }, 400);
    }
  };

  // Welcome each citizen once per authenticated session, across pages and tabs.
  const welcomeKey = "routelync-assistant-welcomed:" + (panel.dataset.welcomeKey || "session");
  let needsWelcome = true;
  try {
    needsWelcome = !localStorage.getItem(welcomeKey);
    if (needsWelcome) localStorage.setItem(welcomeKey, "1");
  } catch (_) { /* Still welcome the citizen when storage is unavailable. */ }
  if (needsWelcome) {
    window.setTimeout(function () {
      if (window.bootstrap && window.bootstrap.Offcanvas) {
        const welcomeInstance = window.bootstrap.Offcanvas.getOrCreateInstance(panel);
        if (!panel.classList.contains("show")) welcomeInstance.show();
      }
    }, 650);
  }

  // Keep the floating launcher out of the way while its chat panel is open.
  panel.addEventListener("show.bs.offcanvas", function () { document.body.classList.add("assistant-open"); });
  panel.addEventListener("hidden.bs.offcanvas", function () { document.body.classList.remove("assistant-open"); });
  if (panel.classList.contains("show")) document.body.classList.add("assistant-open");

  input.addEventListener("keydown", function (event) {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      if (form.requestSubmit) form.requestSubmit();
    }
  });
  input.addEventListener("input", function () {
    input.style.height = "auto";
    input.style.height = Math.min(input.scrollHeight, 96) + "px";
  });

  form.addEventListener("submit", async function (event) {
    event.preventDefault();
    const message = input.value.trim();
    if (!message || send.disabled) return;

    error.hidden = true;
    error.textContent = "";
    addMessage(pendingDisplayMessage || message, "user");
    pendingDisplayMessage = "";
    input.value = "";
    input.disabled = true;
    send.disabled = true;
    showTyping();

    try {
      const csrf = form.querySelector("[name=csrfmiddlewaretoken]");
      const response = await fetch(panel.dataset.chatUrl, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-CSRFToken": csrf ? csrf.value : ""
        },
        body: JSON.stringify({ message: message })
      });
      let data = {};
      try { data = await response.json(); } catch (_) { /* handled below */ }
      hideTyping();
      if (!response.ok) throw new Error(data.error || "The assistant could not respond just now. Please try again.");
      if (typeof data.reply !== "string" || !data.reply.trim()) {
        throw new Error("The assistant returned an empty reply. Please try again.");
      }
      addMessage(
        data.reply,
        "bot",
        data.action
      );
    } catch (requestError) {
      hideTyping();
      error.textContent = requestError.message || "Sorry, I couldn't connect. Please try again.";
      error.hidden = false;
    } finally {
      input.disabled = false;
      send.disabled = false;
      input.focus();
    }
  });
})();
