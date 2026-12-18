const currentUser = requireAuth("tenant");

function initSidebar() {
  const links = document.querySelectorAll(".side-link");
  const sections = document.querySelectorAll(".dash-section");
  const title = document.getElementById("pageTitle");

  links.forEach((btn) => {
    btn.addEventListener("click", () => {
      const id = btn.dataset.section;
      links.forEach((b) => b.classList.toggle("active", b.dataset.section === id));
      sections.forEach((s) => s.classList.toggle("active", s.id === id));
      if (title) title.textContent = btn.textContent.trim();
    });
  });
}

async function loadTenantData() {
  if (!currentUser) return;
  const g = document.getElementById("userGreeting");
  if (g) g.textContent = `Welcome back, ${currentUser.full_name || "Tenant"}`;

  const [payments, pending, agreements, complaints, insights] = await Promise.all([
    apiRequest("/api/rent/payments").catch(() => []),
    apiRequest("/api/rent/pending").catch(() => []),
    apiRequest("/api/agreements").catch(() => []),
    apiRequest("/api/complaints").catch(() => []),
    apiRequest("/api/ai/insights").catch(() => null),
  ]);

  document.getElementById("statPending").textContent = formatINR(insights?.pending_rent ?? 0);
  document.getElementById("statAgreements").textContent = insights?.agreements_count ?? agreements.length;
  document.getElementById("statComplaints").textContent = insights?.open_complaints ?? complaints.length;

  const payEl = document.getElementById("paymentList");
  if (payEl) {
    payEl.innerHTML = payments.length
      ? payments.map((p) => `<div class="list-item"><div><strong>${p.month || "Rent"}</strong><small>${formatINR(p.amount_paid ?? p.amount)}</small></div><span class="status-pill paid">${p.status || "Paid"}</span></div>`).join("")
      : `<p class="muted-text">No payment history yet.</p>`;
  }

  const agEl = document.getElementById("agreementList");
  if (agEl) {
    agEl.innerHTML = agreements.length
      ? agreements.map((a) => `
        <div class="list-item">
          <div><strong>${a.title || "Agreement #" + a.id}</strong></div>
          <div class="item-actions">
            <button class="btn btn-outline btn-sm" onclick="analyzeAgreementById(${a.id})">Explain with AI</button>
            <button class="btn btn-cream btn-sm" onclick="downloadAgreement(${a.id})">Download PDF</button>
          </div>
        </div>`).join("")
      : `<p class="muted-text">No agreements yet.</p>`;
  }

  const compEl = document.getElementById("complaintList");
  if (compEl) {
    compEl.innerHTML = complaints.length
      ? complaints.map((c) => `<div class="list-item"><div><strong>${c.title}</strong><small>${c.description || ""}</small></div><span class="status-pill">${c.status || "open"}</span></div>`).join("")
      : `<p class="muted-text">No complaints submitted.</p>`;
  }

  loadNotifications("notificationList");
}

document.addEventListener("DOMContentLoaded", () => {
  initSidebar();
  sendChatMessage("dashChatForm", "dashChatInput", "dashChatBox");
  loadTenantData();

  document.getElementById("logoutBtn")?.addEventListener("click", logoutUser);

  document.getElementById("complaintForm")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const payload = {
      title: document.getElementById("compTitle").value.trim(),
      description: document.getElementById("compDesc").value.trim(),
    };
    await apiRequest("/api/complaints", { method: "POST", body: JSON.stringify(payload) });
    e.target.reset();
    document.getElementById("compMsg").textContent = "Complaint submitted!";
    loadTenantData();
  });

  document.getElementById("dashUploadForm")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const file = document.getElementById("dashAgreementFile").files[0];
    if (!file) return;
    const fd = new FormData();
    fd.append("file", file);
    fd.append("title", file.name);
    const out = document.getElementById("dashUploadResult");
    out.textContent = "Uploading PDF...";
    const res = await apiRequest("/api/agreements/upload", { method: "POST", body: fd });
    const id = res?.id || res?.agreement_id;
    if (id) await analyzeAgreementById(id, "dashUploadResult");
    loadTenantData();
  });
});