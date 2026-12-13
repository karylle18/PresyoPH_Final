// The browser sends messages to Python. Keep API keys on the server.
const form = document.querySelector("#chat");
const input = document.querySelector("#message");
const messages = document.querySelector("#messages");
const status = document.querySelector("#status");
const reset = document.querySelector("#reset");
const send = document.querySelector("#send");

function setBusy(busy) {
  reset.disabled = busy;
  send.disabled = busy;
}

function addMessage(role, message) {
  const row = document.createElement("article");
  row.className = role;
  // Plain text keeps user and model text from becoming executable HTML.
  row.textContent = (role === "user" ? "You: " : "PresyoPH: ") + message;
  messages.append(row);
}

async function request(path, body) {
  const options = body === undefined ? {} : {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  };
  const response = await fetch(path, options);
  const result = await response.json();
  if (!response.ok) {
    throw new Error(typeof result.detail === "string" ? result.detail : "Check the request and try again.");
  }
  return result;
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const message = input.value.trim();
  if (!message || send.disabled) return;
  setBusy(true);
  status.textContent = "Waiting for a reply…";
  try {
    const result = await request("/api/chat", { message });
    addMessage("user", message);
    addMessage("assistant", result.answer);
    input.value = "";
    // Showing the tools used proves the answer came from the data or documents.
    status.textContent = result.tools.length ? "Tools used: " + result.tools.join(", ") : "Reply received (no tool used).";
  } catch (error) {
    status.textContent = error.message;
  } finally {
    setBusy(false);
  }
});

reset.addEventListener("click", async () => {
  setBusy(true);
  try {
    await request("/api/reset", {});
    messages.replaceChildren();
    input.value = "";
    status.textContent = "New conversation started.";
  } catch (error) {
    status.textContent = error.message;
  } finally {
    setBusy(false);
  }
});

request("/api/session").then((session) => {
  for (const message of session.messages) addMessage(message.role, message.content);
  status.textContent = session.configured ? "Ready" : "Add your Gemini API key to .env to begin.";
  setBusy(false);
}).catch((error) => {
  status.textContent = error.message + " Refresh the page to reconnect.";
});

// Example question buttons fill the message box.
document.querySelectorAll(".example").forEach((button) => {
  button.addEventListener("click", () => {
    input.value = button.textContent;
    input.focus();
  });
});
