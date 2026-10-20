/* Landing page motion and the letter picker. Everything here is optional: without script the radios
   and :has() still swap the letter, every section is visible, and nothing is hidden. */
(() => {
  const html = document.documentElement;
  html.classList.add("js");
  const reduced = matchMedia("(prefers-reduced-motion: reduce)");

  // The letter picker: the chosen letter and its reply. Pointing at a name previews it (desktop only);
  // choosing it keeps it. The hero carries data-letter so CSS can show the right pair.
  const hero = document.querySelector(".hero");
  const radios = [...document.querySelectorAll(".picker input")];
  if (hero && radios.length) {
    const fine = matchMedia("(hover: hover) and (pointer: fine)");
    const current = () => (radios.find((r) => r.checked) || radios[0]).value;
    const show = (name, live) => {
      hero.dataset.letter = name;
      if (!live || reduced.matches) return;
      hero.querySelectorAll('[data-for="' + name + '"]').forEach((el) => {
        el.classList.remove("is-live");
        void el.offsetWidth;
        el.classList.add("is-live");
      });
    };
    radios.forEach((r) => {
      r.addEventListener("change", () => show(r.value, true));
      const label = r.nextElementSibling;
      label.addEventListener("pointerenter", () => { if (fine.matches) show(r.value, false); });
    });
    hero.querySelector(".picker").addEventListener("pointerleave", () => show(current(), false));
    show(current(), false);
  }

  // The "who it's for" tabs carry data-tab for browsers without :has().
  const who = document.querySelector(".who");
  document.querySelectorAll(".tabs input").forEach((r) => {
    r.addEventListener("change", () => { if (r.checked) who.dataset.tab = r.value; });
    if (r.checked) who.dataset.tab = r.value;
  });

  if (reduced.matches) return;

  // Entrances, once, in reading order. Each section staggers its own parts via --d.
  const io = new IntersectionObserver((entries) => {
    for (const e of entries) {
      if (!e.isIntersecting) continue;
      e.target.classList.add("is-in");
      io.unobserve(e.target);
      if (e.target.dataset.count) count(e.target);
    }
  }, { rootMargin: "0px 0px -12% 0px", threshold: 0.1 });
  document.querySelectorAll("[data-reveal], .shutter").forEach((el) => io.observe(el));

  // Figures count up once, to the real number.
  function count(el) {
    const text = el.dataset.count;
    const n = parseFloat(text.replace(/[^0-9.]/g, ""));
    const prefix = text.match(/^[^0-9]*/)[0];
    const suffix = text.match(/[^0-9.]*$/)[0];
    const start = performance.now();
    const dur = 1100;
    const step = (t) => {
      const p = Math.min(1, (t - start) / dur);
      const eased = 1 - Math.pow(1 - p, 4);
      el.textContent = prefix + Math.round(n * eased).toLocaleString() + suffix;
      if (p < 1) requestAnimationFrame(step); else el.textContent = text;
    };
    requestAnimationFrame(step);
  }

  // The hero arrives on load: the letter settles, then the two bubbles.
  requestAnimationFrame(() => {
    hero && hero.querySelectorAll(".letter, .phone-frag").forEach((el) => el.classList.add("is-live"));
  });
})();
