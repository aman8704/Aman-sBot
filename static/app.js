const form = document.querySelector("#chat-form");
const input = document.querySelector("#message-input");
const messages = document.querySelector("#messages");
const status = document.querySelector("#status");
const sendButton = document.querySelector("#send-button");

let conversationId = null;

function addMessage(text, role) {
  const article = document.createElement("article");
  const paragraph = document.createElement("p");
  article.className = `message ${role}`;
  paragraph.textContent = text;
  article.append(paragraph);
  messages.append(article);
  messages.scrollTop = messages.scrollHeight;
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const message = input.value.trim();
  if (!message) return;

  addMessage(message, "user");
  input.value = "";
  input.focus();
  sendButton.disabled = true;
  status.textContent = "AmansBot is thinking...";

  try {
    const response = await fetch("/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message, conversation_id: conversationId }),
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || "Could not get a response.");

    conversationId = data.conversation_id;
    addMessage(data.answer, "assistant");
    status.textContent = "";
  } catch (error) {
    status.textContent = error.message || "Something went wrong. Please try again.";
  } finally {
    sendButton.disabled = false;
  }
});
