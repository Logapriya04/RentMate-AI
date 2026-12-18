async function loadNotifications(listId = "notificationList") {
  const list = document.getElementById(listId);
  if (!list) return;
  try {
    const items = await apiRequest("/api/notifications", { method: "GET" });
    if (!Array.isArray(items) || !items.length) {
      list.innerHTML = `<p class="muted-text">No notifications yet.</p>`;
      return;
    }
    list.innerHTML = items
      .map(
        (n) => `
      <div class="list-item">
        <div>
          <strong>${n.title || "Notification"}</strong>
          <small>${n.message || n.body || ""}</small>
        </div>
        <div class="item-actions">
          <span class="status-pill ${n.is_read ? "paid" : ""}">${n.is_read ? "Read" : "New"}</span>
          ${
            n.is_read
              ? ""
              : `<button class="btn btn-outline btn-sm" onclick="markNotificationRead(${n.id}, '${listId}')">Mark Read</button>`
          }
        </div>
      </div>`
      )
      .join("");
  } catch (err) {
    list.innerHTML = `<p class="muted-text">Could not load notifications (${err.message}).</p>`;
  }
}

async function markNotificationRead(id, listId = "notificationList") {
  try {
    await apiRequest(`/api/notifications/${id}/read`, { method: "PUT" });
    loadNotifications(listId);
  } catch (err) {
    alert(err.message);
  }
}