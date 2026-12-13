/* Skillgy Learn: smooth scroll, scroll-driven reveals, nav and toasts. */
(function () {
  "use strict";

  var reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var root = document.documentElement;
  if (reduceMotion) root.classList.add("no-motion");

  /* ---------- Nav ---------- */
  var header = document.querySelector("[data-header]");
  var toggle = document.querySelector("[data-nav-toggle]");
  var links = document.querySelector("[data-nav-links]");
  if (toggle && links) {
    toggle.addEventListener("click", function () {
      var open = links.classList.toggle("is-open");
      toggle.setAttribute("aria-expanded", String(open));
    });
  }

  var lastY = 0;
  function onScroll(y) {
    if (!header) return;
    header.classList.toggle("is-scrolled", y > 20);
    var menuOpen = links && links.classList.contains("is-open");
    header.classList.toggle("is-hidden", !menuOpen && y > 400 && y > lastY);
    lastY = y;
  }

  /* ---------- Toasts ---------- */
  document.querySelectorAll("[data-toast]").forEach(function (t, i) {
    var close = function () { t.style.transition = "opacity .4s, transform .4s"; t.style.opacity = "0"; t.style.transform = "translateY(-8px)"; setTimeout(function () { t.remove(); }, 400); };
    t.querySelector("[data-toast-close]").addEventListener("click", close);
    setTimeout(close, 7000 + i * 800);
  });

  /* ---------- Without GSAP or with reduced motion: plain scrolling ---------- */
  if (reduceMotion || !window.gsap || !window.ScrollTrigger) {
    window.addEventListener("scroll", function () { onScroll(window.scrollY); }, { passive: true });
    return;
  }

  var gsap = window.gsap;
  var ScrollTrigger = window.ScrollTrigger;
  gsap.registerPlugin(ScrollTrigger);

  /* ---------- Lenis smooth scroll, driven by GSAP's ticker ---------- */
  if (window.Lenis) {
    var lenis = new window.Lenis({ duration: 1.15, easing: function (t) { return Math.min(1, 1.001 - Math.pow(2, -10 * t)); } });
    window.skillgyLenis = lenis;
    lenis.on("scroll", function (e) { ScrollTrigger.update(); onScroll(e.scroll); });
    gsap.ticker.add(function (time) { lenis.raf(time * 1000); });
    gsap.ticker.lagSmoothing(0);
    document.querySelectorAll('a[href^="#"]').forEach(function (a) {
      a.addEventListener("click", function (ev) {
        var id = a.getAttribute("href");
        if (id.length > 1 && document.querySelector(id)) { ev.preventDefault(); lenis.scrollTo(id, { offset: -80 }); }
      });
    });
  } else {
    window.addEventListener("scroll", function () { onScroll(window.scrollY); }, { passive: true });
  }

  /* ---------- Hero intro ---------- */
  var heroLines = document.querySelectorAll("[data-hero-line]");
  if (heroLines.length) {
    var tl = gsap.timeline({ defaults: { ease: "expo.out" } });
    tl.from(heroLines, { yPercent: 110, rotate: 4, duration: 1.4, stagger: 0.12 })
      .from("[data-hero-fade]", { y: 24, opacity: 0, duration: 1, stagger: 0.1 }, "-=1.0");

    // Hero text drifts up and fades as you scroll past it.
    gsap.to(".hero .wrap", {
      yPercent: -18, opacity: 0.15, ease: "none",
      scrollTrigger: { trigger: "[data-hero]", start: "top top", end: "bottom top", scrub: true },
    });
  }

  /* ---------- Marquee: constant drift plus a scroll-velocity boost ---------- */
  var track = document.querySelector("[data-marquee]");
  if (track) {
    var x = 0, boost = 0;
    var third = function () { return track.scrollWidth / 3; };
    ScrollTrigger.create({ trigger: track, start: "top bottom", end: "bottom top", onUpdate: function (self) { boost = self.getVelocity() / 300; } });
    gsap.ticker.add(function (_t, dt) {
      boost *= 0.92;
      x -= (0.04 + Math.abs(boost) * 0.02) * dt;
      var w = third();
      if (w && -x >= w) x += w;
      track.style.transform = "translate3d(" + x + "px,0,0)";
    });
  }

  /* ---------- Word-by-word statement reveal ---------- */
  document.querySelectorAll("[data-split]").forEach(function (el) {
    var walk = function (node) {
      Array.prototype.slice.call(node.childNodes).forEach(function (child) {
        if (child.nodeType === 3) {
          var frag = document.createDocumentFragment();
          child.textContent.split(/(\s+)/).forEach(function (part) {
            if (!part) return;
            if (/^\s+$/.test(part)) { frag.appendChild(document.createTextNode(part)); return; }
            var s = document.createElement("span"); s.className = "w"; s.textContent = part; frag.appendChild(s);
          });
          node.replaceChild(frag, child);
        } else if (child.nodeType === 1) { walk(child); }
      });
    };
    walk(el);
    gsap.fromTo(el.querySelectorAll(".w"), { opacity: 0.12 }, {
      opacity: 1, stagger: 0.05, ease: "none",
      scrollTrigger: { trigger: el, start: "top 80%", end: "bottom 45%", scrub: true },
    });
  });

  /* ---------- Generic reveals ---------- */
  ScrollTrigger.batch("[data-reveal]", {
    start: "top 88%",
    once: true,
    onEnter: function (batch) {
      gsap.fromTo(batch, { y: 60, opacity: 0 }, { y: 0, opacity: 1, duration: 1.1, ease: "expo.out", stagger: 0.1, overwrite: true });
    },
  });
  // Hide not-yet-revealed items only once JS is running, so content is never lost without JS.
  var below = gsap.utils.toArray("[data-reveal]").filter(function (el) { return el.getBoundingClientRect().top > window.innerHeight * 0.88; });
  if (below.length) gsap.set(below, { opacity: 0, y: 60 });

  /* ---------- Feature cards: subtle parallax ---------- */
  gsap.utils.toArray(".feature-card").forEach(function (card, i) {
    gsap.to(card, { yPercent: i % 2 ? -6 : 6, ease: "none", scrollTrigger: { trigger: card, start: "top bottom", end: "bottom top", scrub: true } });
  });

  window.addEventListener("load", function () { ScrollTrigger.refresh(); });
})();
