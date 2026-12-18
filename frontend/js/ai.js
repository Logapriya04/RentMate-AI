// Shared AI Chatbot (/api/ai/chat) & Agreement Analyzer (/api/ai/analyze-agreement)
async function sendChatMessage(formId, inputId, boxId) {
  const form = document.getElementById(formId);
  const input = document.getElementById(inputId);
  const box = document.getElementById(boxId);
  if (!form || !input || !box) return;

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const message = input.value.trim();
    if (!message) return;

    box.innerHTML += `<div class="chat-msg user">${message}</div>`;
    input.value = "";
    box.scrollTop = box.scrollHeight;

    try {
      const data = await apiRequest("/api/ai/chat", {
        method: "POST",
        body: JSON.stringify({ message }),
      });
      box.innerHTML += `<div class="chat-msg bot">${data.reply || data.response || "Done!"}</div>`;
    } catch (err) {
      box.innerHTML += `<div class="chat-msg bot">Error: ${err.message}</div>`;
    }
    box.scrollTop = box.scrollHeight;
  });
}

async function analyzeAgreementById(agreementId, outputElId = "dashUploadResult") {
  const out = document.getElementById(outputElId);
  if (out) out.textContent = "Analysing agreement with Groq AI...";
  try {
    const data = await apiRequest("/api/ai/analyze-agreement", {
      method: "POST",
      body: JSON.stringify({ agreement_id: agreementId }),
    });
    if (out) out.textContent = data.analysis || data.summary || JSON.stringify(data, null, 2);
  } catch (err) {
    if (out) out.textContent = `AI Error: ${err.message}`;
  }
}

async function downloadAgreement(agreementId) {
  try {
    const token = AuthStore.getToken();
    const res = await fetch(`${API_BASE_URL}/api/agreements/${agreementId}/download`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    });
    if (!res.ok) throw new Error("Download failed");
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `agreement-${agreementId}.pdf`;
    a.click();
    URL.revokeObjectURL(url);
  } catch (err) {
    alert(err.message);
  }
}