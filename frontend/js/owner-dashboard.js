const currentUser = requireAuth("owner");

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

async function loadOwnerData() {
  if (!currentUser) return;
  const g = document.getElementById("userGreeting");
  if (g) g.textContent = `Welcome back, ${currentUser.full_name || "Owner"}`;

  try {
    const [props, tenants, payments, pending, agreements, complaints, insights] = await Promise.all([
      apiRequest("/api/properties").catch(() => []),
      apiRequest("/api/tenants").catch(() => []),
      apiRequest("/api/rent/payments").catch(() => []),
      apiRequest("/api/rent/pending").catch(() => []),
      apiRequest("/api/agreements").catch(() => []),
      apiRequest("/api/complaints").catch(() => []),
      apiRequest("/api/ai/insights").catch(() => null),
    ]);

    renderProperties(props);
    renderTenants(tenants);
    renderPayments(payments);
    renderPendingRent(pending);
    renderAgreements(agreements);
    renderComplaints(complaints);
    loadNotifications("notificationList");

    document.getElementById("statProperties").textContent = insights?.total_properties ?? props.length;
    document.getElementById("statTenants").textContent = tenants.length;
    document.getElementById("statPayments").textContent = formatINR(insights?.total_rent_collected ?? 0);
    document.getElementById("statComplaints").textContent = insights?.unresolved_complaints ?? complaints.length;
  } catch (err) {
    console.error(err);
  }
}

function renderProperties(items = []) {
  const el = document.getElementById("propertyList");
  if (!el) return;
  el.innerHTML = items.length
    ? items.map((p) => {
        const photoSrc = p.photo_url || p.photo || "";
        const imgUrl = photoSrc.startsWith("http")
          ? photoSrc
          : photoSrc
          ? `${API_BASE_URL}${photoSrc}`
          : "";
        return `
      <div class="list-item">
        <div style="display:flex; align-items:center; gap:14px;">
          ${
            imgUrl
              ? `<img src="${imgUrl}" alt="${p.title || "Property"}" style="width:64px; height:48px; object-fit:cover; border-radius:10px; border:1px solid rgba(168,85,247,0.4);" />`
              : `<div style="width:64px; height:48px; border-radius:10px; background:rgba(168,85,247,0.14); display:grid; place-items:center; color:#d8b4fe;"><i class="fa-solid fa-house"></i></div>`
          }
          <div>
            <strong>${p.title || p.name}</strong>
            <small>${p.location || p.address || ""} • ${formatINR(p.rent_amount ?? p.rent)}/mo</small>
          </div>
        </div>
        <div class="item-actions">
          <input type="file" id="prop-photo-${p.id}" accept="image/*" style="display:none;" onchange="uploadPropertyPhoto(${p.id}, this)" />
          <button class="btn btn-outline btn-sm" onclick="document.getElementById('prop-photo-${p.id}').click()">
            <i class="fa-solid fa-camera"></i> Upload Photo
          </button>
          <button class="btn btn-danger btn-sm" onclick="deleteProperty(${p.id})">Delete</button>
        </div>
      </div>`;
      }).join("")
    : `<p class="muted-text">No properties added yet.</p>`;
}

async function uploadPropertyPhoto(propertyId, inputEl) {
  const file = inputEl?.files?.[0];
  if (!file) return;

  const statusEl = document.getElementById("propStatus");
  if (statusEl) statusEl.textContent = "Uploading property photo...";

  try {
    const fd = new FormData();
    fd.append("file", file);

    await apiRequest(`/api/properties/${propertyId}/photo`, {
      method: "POST",
      body: fd,
    });

    if (statusEl) statusEl.textContent = "Property photo uploaded!";
    loadOwnerData();
  } catch (err) {
    if (statusEl) statusEl.textContent = `Photo upload error: ${err.message}`;
  } finally {
    inputEl.value = "";
  }
}

function renderTenants(items = []) {
  const el = document.getElementById("tenantList");
  if (!el) return;
  el.innerHTML = items.length
    ? items.map((t) => `
      <div class="list-item">
        <div>
          <strong>${t.full_name || t.name}</strong>
          <small>${t.email || ""} ${t.phone ? "• " + t.phone : ""}</small>
        </div>
        <div class="item-actions">
          <button class="btn btn-danger btn-sm" onclick="deleteTenant(${t.id})">Remove</button>
        </div>
      </div>`).join("")
    : `<p class="muted-text">No tenants added yet.</p>`;
}

function renderPayments(items = []) {
  const el = document.getElementById("paymentList");
  if (!el) return;
  el.innerHTML = items.length
    ? items.map((p) => `
      <div class="list-item">
        <div>
          <strong>${p.month || p.payment_month || "Payment"}</strong>
          <small>${formatINR(p.amount_paid ?? p.amount)}</small>
        </div>
        <span class="status-pill ${String(p.status).toLowerCase() === "paid" ? "paid" : ""}">${p.status || "pending"}</span>
      </div>`).join("")
    : `<p class="muted-text">No payments yet.</p>`;
}

function renderPendingRent(items = []) {
  const el = document.getElementById("pendingList");
  if (!el) return;
  el.innerHTML = items.length
    ? items.map((p) => `
      <div class="list-item">
        <div>
          <strong>${p.tenant_name || "Tenant"} — ${p.month || "Due"}</strong>
          <small>${formatINR(p.amount_due ?? p.amount)}</small>
        </div>
        <span class="status-pill">Pending</span>
      </div>`).join("")
    : `<p class="muted-text">No pending rent.</p>`;
}

function renderAgreements(items = []) {
  const el = document.getElementById("agreementList");
  if (!el) return;
  el.innerHTML = items.length
    ? items.map((a) => `
      <div class="list-item">
        <div>
          <strong>${a.title || a.filename || "Agreement #" + a.id}</strong>
          <small>ID: ${a.id}</small>
        </div>
        <div class="item-actions">
          <button class="btn btn-outline btn-sm" onclick="analyzeAgreementById(${a.id})">Analyze AI</button>
          <button class="btn btn-cream btn-sm" onclick="downloadAgreement(${a.id})">Download</button>
        </div>
      </div>`).join("")
    : `<p class="muted-text">No agreements uploaded.</p>`;
}

function renderComplaints(items = []) {
  const el = document.getElementById("complaintList");
  if (!el) return;
  el.innerHTML = items.length
    ? items.map((c) => `
      <div class="list-item">
        <div>
          <strong>${c.title}</strong>
          <small>${c.description || ""}</small>
        </div>
        <div class="item-actions">
          <select class="btn btn-outline btn-sm" onchange="updateComplaintStatus(${c.id}, this.value)">
            <option value="open" ${c.status === "open" ? "selected" : ""}>Open</option>
            <option value="in_progress" ${c.status === "in_progress" ? "selected" : ""}>In Progress</option>
            <option value="resolved" ${c.status === "resolved" ? "selected" : ""}>Resolved</option>
          </select>
        </div>
      </div>`).join("")
    : `<p class="muted-text">No complaints found.</p>`;
}

async function deleteProperty(id) {
  await apiRequest(`/api/properties/${id}`, { method: "DELETE" });
  loadOwnerData();
}
async function deleteTenant(id) {
  await apiRequest(`/api/tenants/${id}`, { method: "DELETE" });
  loadOwnerData();
}
async function updateComplaintStatus(id, status) {
  await apiRequest(`/api/complaints/${id}/status`, {
    method: "PUT",
    body: JSON.stringify({ status }),
  });
  loadOwnerData();
}

document.addEventListener("DOMContentLoaded", () => {
  initSidebar();
  sendChatMessage("dashChatForm", "dashChatInput", "dashChatBox");
  loadOwnerData();

  document.getElementById("logoutBtn")?.addEventListener("click", logoutUser);

  document.getElementById("propertyForm")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const payload = {
      title: document.getElementById("propTitle").value.trim(),
      location: document.getElementById("propLocation").value.trim(),
      rent_amount: Number(document.getElementById("propRent").value),
    };
    await apiRequest("/api/properties", { method: "POST", body: JSON.stringify(payload) });
    e.target.reset();
    document.getElementById("propStatus").textContent = "Property added!";
    loadOwnerData();
  });

  document.getElementById("tenantForm")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const payload = {
      full_name: document.getElementById("tenantName").value.trim(),
      email: document.getElementById("tenantEmail").value.trim(),
      phone: document.getElementById("tenantPhone").value.trim(),
    };
    await apiRequest("/api/tenants", { method: "POST", body: JSON.stringify(payload) });
    e.target.reset();
    document.getElementById("tenantMsg").textContent = "Tenant added!";
    loadOwnerData();
  });

  document.getElementById("paymentForm")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const payload = {
      month: document.getElementById("payMonth").value.trim(),
      amount_paid: Number(document.getElementById("payAmount").value),
      status: document.getElementById("payStatus").value.toLowerCase(),
    };
    await apiRequest("/api/rent/payments", { method: "POST", body: JSON.stringify(payload) });
    e.target.reset();
    document.getElementById("payMsg").textContent = "Payment recorded!";
    loadOwnerData();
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
    loadOwnerData();
  });
});