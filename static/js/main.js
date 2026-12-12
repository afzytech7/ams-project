/* AMS landing page interactions: scroll effects, counters, filters, FAQ, form */
(function () {
  "use strict";
  const $ = (s, c) => (c || document).querySelector(s);
  const $$ = (s, c) => Array.from((c || document).querySelectorAll(s));

  /* ── Toast (shared with chatbot.js) ── */
  window.showToast = function (text) {
    const toast = $("#toast");
    toast.textContent = text;
    toast.classList.add("show");
    clearTimeout(window._toastTimer);
    window._toastTimer = setTimeout(() => toast.classList.remove("show"), 4200);
  };

  /* ── Nav: mobile menu + shrink on scroll ── */
  const nav = $("#mainNav"), toggle = $("#navToggle"), links = $("#navLinks");
  toggle.addEventListener("click", () => {
    const open = links.classList.toggle("open");
    toggle.classList.toggle("open", open);
    toggle.setAttribute("aria-expanded", open);
  });
  $$("a", links).forEach((a) => a.addEventListener("click", () => {
    links.classList.remove("open"); toggle.classList.remove("open");
    toggle.setAttribute("aria-expanded", "false");
  }));

  /* ── Scroll progress + hero parallax + back-to-top (single rAF tick) ── */
  const progress = $("#scrollProgress"), backTop = $("#backTop");
  const heroBg = $(".hero-bg");
  let ticking = false;
  function onScroll() {
    const y = window.scrollY;
    nav.classList.toggle("scrolled", y > 40);
    backTop.classList.toggle("show", y > 600);
    const max = document.documentElement.scrollHeight - innerHeight;
    progress.style.width = (max > 0 ? (y / max) * 100 : 0) + "%";
    if (heroBg && y < innerHeight) {
      heroBg.style.transform = "translateY(" + y * 0.28 + "px)";
    }
    ticking = false;
  }
  addEventListener("scroll", () => {
    if (!ticking) { ticking = true; requestAnimationFrame(onScroll); }
  }, { passive: true });
  onScroll();
  backTop.addEventListener("click", () => scrollTo({ top: 0, behavior: "smooth" }));

  /* ── Reveal on scroll ── */
  const revealObs = new IntersectionObserver((entries) => {
    entries.forEach((e) => {
      if (e.isIntersecting) { e.target.classList.add("in"); revealObs.unobserve(e.target); }
    });
  }, { threshold: 0.12, rootMargin: "0px 0px -6% 0px" });
  $$(".reveal,.reveal-left,.reveal-right").forEach((el) => revealObs.observe(el));

  /* ── Animated counters ── */
  function animateCount(el) {
    const target = +el.dataset.count, dur = 1600, start = performance.now();
    (function frame(now) {
      const p = Math.min((now - start) / dur, 1);
      const eased = 1 - Math.pow(1 - p, 3);
      el.textContent = Math.round(target * eased).toLocaleString("en-IN");
      if (p < 1) requestAnimationFrame(frame);
    })(start);
  }
  const countObs = new IntersectionObserver((entries) => {
    entries.forEach((e) => {
      if (e.isIntersecting) { animateCount(e.target); countObs.unobserve(e.target); }
    });
  }, { threshold: 0.5 });
  $$("[data-count]").forEach((el) => countObs.observe(el));

  /* ── Placement skill bars ── */
  const barObs = new IntersectionObserver((entries) => {
    entries.forEach((e) => {
      if (e.isIntersecting) {
        $$(".skill .bar i").forEach((i) => (i.style.width = i.dataset.w + "%"));
        barObs.disconnect();
      }
    });
  }, { threshold: 0.3 });
  const skillWrap = $(".skill-bars");
  if (skillWrap) barObs.observe(skillWrap);

  /* ── Department filter ── */
  const filterBtns = $$(".filter-btn"), cards = $$(".dept-card");
  filterBtns.forEach((btn) => btn.addEventListener("click", () => {
    filterBtns.forEach((b) => b.classList.remove("active"));
    btn.classList.add("active");
    const f = btn.dataset.filter;
    cards.forEach((card) => {
      const show = f === "all" || card.dataset.category === f;
      card.classList.toggle("hide", !show);
      if (show) { card.classList.remove("pop"); void card.offsetWidth; card.classList.add("pop"); }
    });
  }));

  /* ── "Apply for XX" buttons → pre-select department in the form ── */
  const deptSelect = $('select[name="department"]');
  $$(".apply-dept").forEach((btn) => btn.addEventListener("click", () => {
    if (deptSelect) deptSelect.value = btn.dataset.dept;
    $("#apply").scrollIntoView({ behavior: "smooth" });
    showToast("Department selected: " + btn.dataset.dept + " — complete the form to enquire.");
    setTimeout(() => { const name = $('input[name="name"]'); if (name) name.focus({ preventScroll: true }); }, 900);
  }));

  /* ── FAQ accordion ── */
  $$(".faq-item").forEach((item) => {
    const q = $(".faq-q", item), a = $(".faq-a", item);
    q.addEventListener("click", () => {
      const isOpen = item.classList.contains("open");
      $$(".faq-item.open").forEach((o) => {
        o.classList.remove("open");
        $(".faq-a", o).style.maxHeight = "0px";
        $(".faq-q", o).setAttribute("aria-expanded", "false");
      });
      if (!isOpen) {
        item.classList.add("open");
        a.style.maxHeight = a.scrollHeight + "px";
        q.setAttribute("aria-expanded", "true");
      }
    });
  });

  /* ── Testimonials slider (auto + dots, pause on hover) ── */
  const track = $("#testimonialTrack"), dotsWrap = $("#testimonialDots");
  if (track) {
    const slides = track.children.length;
    let idx = 0, timer;
    for (let i = 0; i < slides; i++) {
      const d = document.createElement("button");
      d.setAttribute("aria-label", "Go to testimonial " + (i + 1));
      d.addEventListener("click", () => { go(i); restart(); });
      dotsWrap.appendChild(d);
    }
    const dots = $$("button", dotsWrap);
    function go(i) {
      idx = (i + slides) % slides;
      track.style.transform = "translateX(-" + idx * 100 + "%)";
      dots.forEach((d, j) => d.classList.toggle("active", j === idx));
    }
    function restart() { clearInterval(timer); timer = setInterval(() => go(idx + 1), 4500); }
    const shell = $(".testimonial-shell");
    shell.addEventListener("mouseenter", () => clearInterval(timer));
    shell.addEventListener("mouseleave", restart);
    go(0); restart();
  }

  /* ── Admission enquiry form → POST /api/admission ── */
  const form = $("#admissionForm"), formMsg = $("#formMsg"), submitBtn = $("#submitBtn");
  if (form) {
    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      formMsg.className = "form-msg"; formMsg.textContent = "";
      const data = Object.fromEntries(new FormData(form).entries());
      submitBtn.disabled = true; submitBtn.textContent = "Submitting…";
      try {
        const res = await fetch("/api/admission", {
          method: "POST", headers: { "Content-Type": "application/json" },
          body: JSON.stringify(data),
        });
        const out = await res.json();
        if (!res.ok) throw new Error(out.error || "Something went wrong. Please try again.");
        formMsg.classList.add("ok"); formMsg.textContent = "✔ " + out.message;
        showToast("Enquiry submitted! Reference: " + out.reference);
        form.reset();
      } catch (err) {
        formMsg.classList.add("err"); formMsg.textContent = err.message;
      } finally {
        submitBtn.disabled = false; submitBtn.textContent = "Submit Enquiry →";
      }
    });
  }
})();
