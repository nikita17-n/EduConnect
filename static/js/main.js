(function () {
  "use strict";

  const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  function renderIcons() {
    if (window.lucide && typeof window.lucide.createIcons === "function") {
      window.lucide.createIcons({ attrs: { "aria-hidden": "true" } });
    }
  }

  // Header state ------------------------------------------------------------
  const header = document.getElementById("siteHeader");
  const updateHeader = () => {
    if (!header) return;
    header.classList.toggle("is-scrolled", window.scrollY > 10);
  };
  updateHeader();
  window.addEventListener("scroll", updateHeader, { passive: true });

  // Mobile navigation -----------------------------------------------------
  const nav = document.getElementById("mobileNav");
  const toggle = document.querySelector("[data-nav-toggle]");
  const backdrop = document.querySelector(".mobile-backdrop");
  const closeButtons = document.querySelectorAll("[data-nav-close]");
  let lastFocused = null;

  function openNav() {
    if (!nav || !toggle) return;
    lastFocused = document.activeElement;
    nav.classList.add("is-open");
    nav.setAttribute("aria-hidden", "false");
    toggle.setAttribute("aria-expanded", "true");
    toggle.setAttribute("aria-label", "Close navigation menu");
    document.body.classList.add("nav-open");
    if (backdrop) {
      backdrop.hidden = false;
      requestAnimationFrame(() => backdrop.classList.add("is-open"));
    }
    const firstLink = nav.querySelector("a, button");
    if (firstLink) {
      window.setTimeout(() => firstLink.focus(), 120);
    }
  }

  function closeNav() {
    if (!nav || !toggle) return;
    nav.classList.remove("is-open");
    nav.setAttribute("aria-hidden", "true");
    toggle.setAttribute("aria-expanded", "false");
    toggle.setAttribute("aria-label", "Open navigation menu");
    document.body.classList.remove("nav-open");
    if (backdrop) {
      backdrop.classList.remove("is-open");
      window.setTimeout(() => {
        if (!nav.classList.contains("is-open")) backdrop.hidden = true;
      }, 260);
    }
    if (lastFocused && typeof lastFocused.focus === "function") {
      lastFocused.focus();
    }
  }

  if (toggle) {
    toggle.addEventListener("click", () => {
      if (nav.classList.contains("is-open")) closeNav();
      else openNav();
    });
  }
  closeButtons.forEach((button) => button.addEventListener("click", closeNav));
  if (nav) {
    nav.querySelectorAll("a").forEach((link) => {
      link.addEventListener("click", closeNav);
    });
  }
  window.addEventListener("resize", () => {
    if (window.innerWidth > 1100) closeNav();
  });
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && nav && nav.classList.contains("is-open")) {
      closeNav();
      return;
    }
    if (event.key === "Tab" && nav && nav.classList.contains("is-open")) {
      const focusable = nav.querySelectorAll(
        'a[href], button:not([disabled]), input, select, textarea, [tabindex]:not([tabindex="-1"])'
      );
      if (!focusable.length) return;
      const first = focusable[0];
      const last = focusable[focusable.length - 1];
      if (event.shiftKey && document.activeElement === first) {
        event.preventDefault();
        last.focus();
      } else if (!event.shiftKey && document.activeElement === last) {
        event.preventDefault();
        first.focus();
      }
    }
  });

  // Reveal on scroll -------------------------------------------------------
  const revealItems = Array.from(document.querySelectorAll(".reveal"));
  if (reduceMotion || !("IntersectionObserver" in window)) {
    revealItems.forEach((item) => item.classList.add("is-visible"));
  } else {
    const revealObserver = new IntersectionObserver(
      (entries, observer) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            entry.target.classList.add("is-visible");
            observer.unobserve(entry.target);
          }
        });
      },
      { threshold: 0.08, rootMargin: "0px 0px -36px 0px" }
    );
    revealItems.forEach((item, index) => {
      item.style.transitionDelay = `${Math.min(index % 4, 3) * 45}ms`;
      revealObserver.observe(item);
    });
  }

  // Animated counters ------------------------------------------------------
  const counters = Array.from(document.querySelectorAll("[data-counter]"));
  const numberFormatter = new Intl.NumberFormat("en-IN");

  function animateCounter(element) {
    const target = Number(element.dataset.target || "0");
    if (!Number.isFinite(target)) return;
    if (reduceMotion) {
      element.textContent = numberFormatter.format(target);
      return;
    }
    const duration = target > 1000 ? 1550 : 1000;
    const start = performance.now();
    function tick(now) {
      const progress = Math.min((now - start) / duration, 1);
      const eased = 1 - Math.pow(1 - progress, 3);
      element.textContent = numberFormatter.format(Math.round(target * eased));
      if (progress < 1) requestAnimationFrame(tick);
    }
    requestAnimationFrame(tick);
  }

  if ("IntersectionObserver" in window && !reduceMotion) {
    const counterObserver = new IntersectionObserver(
      (entries, observer) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            animateCounter(entry.target);
            observer.unobserve(entry.target);
          }
        });
      },
      { threshold: 0.55 }
    );
    counters.forEach((counter) => counterObserver.observe(counter));
  } else {
    counters.forEach(animateCounter);
  }

  // Toast notifications ----------------------------------------------------
  document.querySelectorAll("[data-toast]").forEach((toast) => {
    let hideTimer;
    const dismiss = () => {
      toast.classList.add("is-hiding");
      window.setTimeout(() => toast.remove(), 260);
    };
    const schedule = () => {
      window.clearTimeout(hideTimer);
      hideTimer = window.setTimeout(dismiss, 6500);
    };
    schedule();
    toast.addEventListener("mouseenter", () => window.clearTimeout(hideTimer));
    toast.addEventListener("mouseleave", schedule);
    const close = toast.querySelector("[data-toast-close]");
    if (close) close.addEventListener("click", dismiss);
  });

  // Course filters ---------------------------------------------------------
  document.querySelectorAll("[data-filter-form]").forEach((form) => {
    form.querySelectorAll("select").forEach((select) => {
      select.addEventListener("change", () => {
        if (form.requestSubmit) form.requestSubmit();
        else form.submit();
      });
    });
  });

  // Password visibility ----------------------------------------------------
  document.querySelectorAll("[data-password-toggle]").forEach((button) => {
    button.addEventListener("click", () => {
      const wrap = button.closest(".password-wrap");
      const input = wrap ? wrap.querySelector("input") : null;
      if (!input) return;
      const showing = input.type === "text";
      input.type = showing ? "password" : "text";
      button.setAttribute("aria-label", showing ? "Show password" : "Hide password");
      button.innerHTML = showing
        ? '<i data-lucide="eye" aria-hidden="true"></i>'
        : '<i data-lucide="eye-off" aria-hidden="true"></i>';
      renderIcons();
    });
  });

  // Client-side validation and loading states ------------------------------
  document.querySelectorAll("form[data-validate]").forEach((form) => {
    form.querySelectorAll("input, select, textarea").forEach((field) => {
      field.addEventListener("input", () => {
        const wrapper = field.closest(".form-field");
        if (wrapper) wrapper.classList.remove("has-error");
        field.removeAttribute("aria-invalid");
      });
      field.addEventListener("change", () => {
        const wrapper = field.closest(".form-field");
        if (wrapper) wrapper.classList.remove("has-error");
        field.removeAttribute("aria-invalid");
      });
    });

    form.addEventListener("submit", (event) => {
      form.querySelectorAll(".form-field").forEach((wrapper) => {
        wrapper.classList.remove("has-error");
      });

      if (!form.checkValidity()) {
        event.preventDefault();
        form.classList.add("was-validated");
        const invalid = form.querySelector(":invalid");
        if (invalid) {
          const wrapper = invalid.closest(".form-field");
          if (wrapper) wrapper.classList.add("has-error");
          invalid.setAttribute("aria-invalid", "true");
          if (typeof invalid.reportValidity === "function") invalid.reportValidity();
          invalid.focus({ preventScroll: false });
        }
        return;
      }

      const submit = form.querySelector('button[type="submit"]');
      if (submit) {
        const label = submit.dataset.loadingLabel;
        submit.classList.add("is-loading");
        submit.setAttribute("aria-busy", "true");
        submit.disabled = true;
        if (label) submit.textContent = label;
      }
    });
  });

  // Testimonial carousel ---------------------------------------------------
  document.querySelectorAll("[data-carousel]").forEach((carousel) => {
    const track = carousel.querySelector("[data-carousel-track]");
    const prev = carousel.querySelector("[data-carousel-prev]");
    const next = carousel.querySelector("[data-carousel-next]");
    if (!track) return;

    function step(direction) {
      const card = track.querySelector(".testimonial-card");
      if (!card) return;
      const gap = parseFloat(getComputedStyle(track).columnGap || "22") || 22;
      const amount = card.getBoundingClientRect().width + gap;
      track.scrollBy({ left: amount * direction, behavior: reduceMotion ? "auto" : "smooth" });
    }

    if (prev) prev.addEventListener("click", () => step(-1));
    if (next) next.addEventListener("click", () => step(1));

    function updateControls() {
      if (!prev || !next) return;
      const maxScroll = track.scrollWidth - track.clientWidth - 2;
      prev.disabled = track.scrollLeft <= 2;
      next.disabled = track.scrollLeft >= maxScroll;
      prev.style.opacity = prev.disabled ? "0.38" : "1";
      next.style.opacity = next.disabled ? "0.38" : "1";
    }
    updateControls();
    track.addEventListener("scroll", updateControls, { passive: true });
    window.addEventListener("resize", updateControls);
  });

  // Initialize deferred icons (after every DOM change above).
  renderIcons();
})();
