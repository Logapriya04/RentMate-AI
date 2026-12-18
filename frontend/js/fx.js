/* =========================================================
   RentMate AI — Interactive FX Engine (Auto-applies everywhere)
   ========================================================= */
document.addEventListener("DOMContentLoaded", () => {
  // 1. Inject Flowing Animated Waves automatically at bottom
  if (!document.querySelector(".wave-wrap")) {
    const waveDiv = document.createElement("div");
    waveDiv.className = "wave-wrap";
    waveDiv.innerHTML = `
      <svg viewBox="0 0 1440 120" preserveAspectRatio="none">
        <path fill="rgba(168,85,247,0.32)" d="M0,64L80,74.7C160,85,320,107,480,96C640,85,800,43,960,42.7C1120,43,1280,85,1360,106.7L1440,128L1440,120L0,120Z"></path>
      </svg>
      <svg class="wave-2" viewBox="0 0 1440 120" preserveAspectRatio="none">
        <path fill="rgba(34,197,94,0.28)" d="M0,96L60,80C120,64,240,32,360,37.3C480,43,600,85,720,96C840,107,960,85,1080,64C1200,43,1320,21,1380,10.7L1440,0L1440,120L0,120Z"></path>
      </svg>
    `;
    document.body.appendChild(waveDiv);
  }

  // 2. Auto-tag cards/sections for Scroll Reveal
  const revealTargets = document.querySelectorAll(
    ".step-card, .gallery-card, .test-card, .stat-item, .dash-stat, .explore-card, .dash-panel, .auth-card, .auth-visual, .section-head, .cta-banner"
  );
  revealTargets.forEach((el, idx) => {
    el.classList.add("reveal");
    if (idx % 4 === 1) el.classList.add("reveal-delay-1");
    if (idx % 4 === 2) el.classList.add("reveal-delay-2");
    if (idx % 4 === 3) el.classList.add("reveal-delay-3");
  });

  const observer = new IntersectionObserver(
    (entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          entry.target.classList.add("visible");
        }
      });
    },
    { threshold: 0.12 }
  );
  document.querySelectorAll(".reveal").forEach((el) => observer.observe(el));

  // 3. Apply 3D Tilt + Mouse Spotlight to cards
  const tiltTargets = document.querySelectorAll(
    ".step-card, .gallery-card, .test-card, .dash-stat, .explore-card, .auth-card"
  );
  tiltTargets.forEach((card) => {
    card.classList.add("tilt-3d");
    card.addEventListener("mousemove", (e) => {
      const rect = card.getBoundingClientRect();
      const x = e.clientX - rect.left;
      const y = e.clientY - rect.top;
      const centerX = rect.width / 2;
      const centerY = rect.height / 2;
      const rotateX = ((y - centerY) / centerY) * -6;
      const rotateY = ((x - centerX) / centerX) * 6;

      card.style.setProperty("--mx", `${x}px`);
      card.style.setProperty("--my", `${y}px`);
      card.style.transform = `perspective(900px) rotateX(${rotateX}deg) rotateY(${rotateY}deg) translateY(-4px)`;
    });
    card.addEventListener("mouseleave", () => {
      card.style.transform = "";
    });
  });

  // 4. Support tap-to-flip on mobile for .flip-card
  document.querySelectorAll(".flip-card").forEach((card) => {
    card.addEventListener("click", () => card.classList.toggle("flipped"));
  });
});