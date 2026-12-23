// HR/IT Helpdesk client: text and voice chat against the FastAPI backend.
const chat = document.getElementById("chat");
const form = document.getElementById("composer");
const input = document.getElementById("input");
const micBtn = document.getElementById("mic");
const sendBtn = form.querySelector(".send");
const statusEl = document.getElementById("status");
const appEl = document.getElementById("app");
const chips = document.querySelectorAll(".chip");

const sessionId = crypto.randomUUID(); // one conversation per page load
let recorder = null;
let chunks = [];

function escapeHtml(text) {
  const map = {
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    '"': "&quot;",
    "'": "&#39;",
  };
  return text.replace(/[&<>"']/g, (c) => map[c]);
}

// Minimal, safe markdown: escape everything first, then add only bold, bullets and paragraphs.
function renderAnswer(text) {
  let html = "";
  let inList = false;
  const sources = [];
  for (const raw of escapeHtml(text).split("\n")) {
    const line = raw.replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>");
    if (/^sources?:/i.test(raw.trim())) {
      sources.push(line);
      continue;
    }
    if (/^\s*[-•]\s+/.test(line)) {
      if (!inList) {
        html += "<ul>";
        inList = true;
      }
      html += `<li>${line.replace(/^\s*[-•]\s+/, "")}</li>`;
      continue;
    }
    if (inList) {
      html += "</ul>";
      inList = false;
    }
    if (line.trim()) html += `<p>${line}</p>`;
  }
  if (inList) html += "</ul>";
  if (sources.length)
    html += `<div class="sources">${sources.join("<br>")}</div>`;
  return html;
}

function addMessage(role, text, blocked = false) {
  if (role === "user") document.body.classList.add("chatting");
  const el = document.createElement("div");
  el.className = `msg ${role}${blocked ? " blocked" : ""}`;
  if (role === "agent") el.innerHTML = renderAnswer(text);
  else el.textContent = text;
  chat.appendChild(el);
  chat.scrollTop = chat.scrollHeight;
}

function setBusy(busy, label = "") {
  appEl.classList.toggle("busy", busy);
  input.disabled = busy;
  sendBtn.disabled = busy;
  micBtn.disabled = busy && !recorder;
  chips.forEach((chip) => {
    chip.disabled = busy;
  });
  statusEl.textContent = label;
}

async function sendText(text) {
  addMessage("user", text);
  setBusy(true, "Thinking…");
  try {
    const res = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message: text, session_id: sessionId }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error("request failed");
    addMessage("agent", data.answer, Boolean(data.blocked));
  } catch {
    addMessage("agent", "Sorry, something went wrong. Please try again.");
  }
  setBusy(false);
  input.focus();
}

async function sendVoice(blob) {
  setBusy(true, "Thinking…");
  const ext = blob.type.includes("ogg")
    ? "ogg"
    : blob.type.includes("mp4")
      ? "mp4"
      : "webm";
  const body = new FormData();
  body.append("audio", blob, `speech.${ext}`);
  body.append("session_id", sessionId);

  let data = null;
  try {
    const res = await fetch("/api/voice", { method: "POST", body });
    data = await res.json();
    if (!res.ok) throw new Error("request failed");
    if (data.transcript) addMessage("user", data.transcript);
    addMessage("agent", data.answer, Boolean(data.blocked));
  } catch {
    data = null;
    addMessage(
      "agent",
      "Sorry, I couldn't process that recording. Please try again.",
    );
  }
  setBusy(false);

  if (data?.audio_base64) {
    const audio = new Audio(`data:audio/wav;base64,${data.audio_base64}`);
    statusEl.textContent = "Speaking…";
    audio.onended = () => {
      statusEl.textContent = "";
    };
    audio.play().catch(() => {
      statusEl.textContent = "";
    });
  }
}

form.addEventListener("submit", (event) => {
  event.preventDefault();
  const text = input.value.trim();
  if (!text) return;
  input.value = "";
  sendText(text);
});

chips.forEach((chip) => {
  chip.addEventListener("click", () => sendText(chip.textContent.trim()));
});

micBtn.addEventListener("click", async () => {
  if (recorder) {
    recorder.stop(); // second click: stop and send
    return;
  }
  try {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    recorder = new MediaRecorder(stream);
    chunks = [];
    recorder.ondataavailable = (event) => chunks.push(event.data);
    recorder.onstop = () => {
      stream.getTracks().forEach((track) => track.stop()); // release the microphone
      const type = recorder.mimeType;
      recorder = null;
      micBtn.classList.remove("recording");
      micBtn.setAttribute("aria-label", "Speak your question");
      sendVoice(new Blob(chunks, { type }));
    };
    recorder.start();
    micBtn.classList.add("recording");
    micBtn.setAttribute("aria-label", "Stop recording and send");
    setBusy(true, "Listening… click the mic again to send.");
  } catch {
    statusEl.textContent =
      "Microphone not available. Check your browser's permissions.";
  }
});
