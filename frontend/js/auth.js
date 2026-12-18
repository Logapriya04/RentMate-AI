// Switch between Login, Register, and Forgot Password tabs
function switchTab(tab) {
  const loginForm = document.getElementById("form-login");
  const regForm = document.getElementById("form-register");
  const forgotForm = document.getElementById("form-forgot");
  const tabLogin = document.getElementById("tab-login");
  const tabReg = document.getElementById("tab-register");
  const tabsWrap = document.getElementById("auth-tabs");

  if (loginForm) loginForm.classList.toggle("hidden", tab !== "login");
  if (regForm) regForm.classList.toggle("hidden", tab !== "register");
  if (forgotForm) forgotForm.classList.toggle("hidden", tab !== "forgot");

  if (tabLogin) tabLogin.classList.toggle("active", tab === "login");
  if (tabReg) tabReg.classList.toggle("active", tab === "register");
  if (tabsWrap) tabsWrap.style.display = tab === "forgot" ? "none" : "flex";
}

// Select Owner / Tenant role during registration
function selectRole(role, el) {
  const roleInput = document.getElementById("reg-role");
  if (roleInput) roleInput.value = role;

  document.querySelectorAll(".role-box").forEach((box) => {
    box.classList.remove("active");
  });
  if (el) el.classList.add("active");
}

// Show inline status message inside a form
function showAuthMessage(formEl, message, isError = false) {
  if (!formEl) return;
  let msgEl = formEl.querySelector(".auth-feedback");
  if (!msgEl) {
    msgEl = document.createElement("p");
    msgEl.className = "auth-feedback";
    msgEl.style.marginTop = "12px";
    msgEl.style.fontSize = "0.86rem";
    msgEl.style.textAlign = "center";
    formEl.appendChild(msgEl);
  }
  msgEl.style.color = isError ? "#fca5a5" : "#86efac";
  msgEl.textContent = message;
}

document.addEventListener("DOMContentLoaded", () => {
  // 1. Login -> POST /api/auth/login
  const loginForm = document.getElementById("form-login");
  if (loginForm) {
    loginForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const btn = document.getElementById("btn-login");
      const email = document.getElementById("login-email").value.trim();
      const password = document.getElementById("login-password").value;

      try {
        if (btn) btn.textContent = "Signing in...";
        const data = await apiRequest("/api/auth/login", {
          method: "POST",
          body: JSON.stringify({ email, password }),
        });

        if (data.access_token) AuthStore.setToken(data.access_token);

        let user = data.user;
        if (!user) {
          user = await apiRequest("/api/auth/profile", { method: "GET" });
        }
        AuthStore.setUser(user);

        showAuthMessage(loginForm, "Login successful! Redirecting...");
        setTimeout(() => {
          window.location.href =
            user && user.role === "owner"
              ? "owner-dashboard.html"
              : "tenant-dashboard.html";
        }, 500);
      } catch (err) {
        showAuthMessage(loginForm, err.message, true);
      } finally {
        if (btn) btn.textContent = "Sign In →";
      }
    });
  }

  // 2. Register -> POST /api/auth/register
  const regForm = document.getElementById("form-register");
  if (regForm) {
    regForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const btn = document.getElementById("btn-register");
      const payload = {
        full_name: document.getElementById("reg-name").value.trim(),
        email: document.getElementById("reg-email").value.trim(),
        phone: document.getElementById("reg-phone").value.trim() || null,
        password: document.getElementById("reg-password").value,
        role: document.getElementById("reg-role").value,
      };

      try {
        if (btn) btn.textContent = "Creating Account...";
        await apiRequest("/api/auth/register", {
          method: "POST",
          body: JSON.stringify(payload),
        });

        showAuthMessage(regForm, "Account created! Please sign in now.");
        regForm.reset();
        setTimeout(() => switchTab("login"), 900);
      } catch (err) {
        showAuthMessage(regForm, err.message, true);
      } finally {
        if (btn) btn.textContent = "Create Account →";
      }
    });
  }

  // 3. Forgot Password -> POST /api/auth/forgot-password
  const forgotForm = document.getElementById("form-forgot");
  if (forgotForm) {
    forgotForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const email = document.getElementById("forgot-email").value.trim();

      try {
        const res = await apiRequest("/api/auth/forgot-password", {
          method: "POST",
          body: JSON.stringify({ email }),
        });
        showAuthMessage(
          forgotForm,
          res?.message || "Password reset instructions sent to your email."
        );
      } catch (err) {
        showAuthMessage(forgotForm, err.message, true);
      }
    });
  }
});