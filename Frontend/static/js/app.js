// Small behaviours of the interface: theme, mobile menu, toasts, confirm dialog.
(function () {
  "use strict";
  var root = document.documentElement;

  // ---- Theme ----
  function setTheme(theme) {
    root.setAttribute("data-theme", theme);
    try { localStorage.setItem("denpointment-theme", theme); } catch (error) { /* ignore */ }
    document.querySelectorAll("[data-theme-toggle]").forEach(function (button) {
      button.setAttribute("aria-pressed", String(theme === "dark"));
    });
  }
  document.querySelectorAll("[data-theme-toggle]").forEach(function (button) {
    button.setAttribute("aria-pressed", String(root.getAttribute("data-theme") === "dark"));
    button.addEventListener("click", function () {
      setTheme(root.getAttribute("data-theme") === "dark" ? "light" : "dark");
    });
  });

  // ---- Mobile menu ----
  var body = document.body;
  var scrim = null;
  function closeMenu() {
    body.classList.remove("menu-open");
    if (scrim) { scrim.remove(); scrim = null; }
  }
  function openMenu() {
    body.classList.add("menu-open");
    scrim = document.createElement("div");
    scrim.className = "scrim";
    scrim.addEventListener("click", closeMenu);
    body.appendChild(scrim);
  }
  document.querySelectorAll("[data-menu-toggle]").forEach(function (button) {
    button.addEventListener("click", function () { body.classList.contains("menu-open") ? closeMenu() : openMenu(); });
  });
  document.addEventListener("keydown", function (event) { if (event.key === "Escape") closeMenu(); });

  // ---- Toasts disappear by themselves ----
  function dismiss(toast) {
    toast.classList.add("leaving");
    setTimeout(function () { toast.remove(); }, 380);
  }
  document.querySelectorAll(".toast").forEach(function (toast, index) {
    var close = toast.querySelector("button");
    if (close) close.addEventListener("click", function () { dismiss(toast); });
    if (!toast.classList.contains("danger")) setTimeout(function () { dismiss(toast); }, 5200 + index * 500);
  });

  // ---- Confirm before destructive actions: <form data-confirm="Delete this address?"> ----
  var dialog = document.getElementById("confirm-dialog");
  var pending = null;
  if (dialog && typeof dialog.showModal === "function") {
    document.querySelectorAll("form[data-confirm]").forEach(function (form) {
      form.addEventListener("submit", function (event) {
        if (form.dataset.confirmed === "1") return;
        event.preventDefault();
        pending = form;
        dialog.querySelector("[data-confirm-text]").textContent = form.dataset.confirm;
        dialog.showModal();
      });
    });
    dialog.querySelector("[data-confirm-yes]").addEventListener("click", function () {
      dialog.close();
      if (pending) { pending.dataset.confirmed = "1"; pending.submit(); }
    });
    dialog.querySelector("[data-confirm-no]").addEventListener("click", function () { dialog.close(); pending = null; });
  }
})();

// Tables: copy the column titles into the cells, so the narrow-screen layout can show them as labels.
document.querySelectorAll(".table").forEach(function (table) {
  var titles = Array.prototype.map.call(table.querySelectorAll("thead th"), function (th) { return th.textContent.trim(); });
  table.querySelectorAll("tbody tr").forEach(function (row) {
    Array.prototype.forEach.call(row.children, function (cell, index) { cell.setAttribute("data-label", titles[index] || ""); });
  });
});

// ---- Polish: count-up numbers, spotlight on cards, staggered rows and hours, soft page leave ----
(function () {
  "use strict";
  var calm = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  // Numbers marked with data-count climb from 0 to their value.
  document.querySelectorAll("[data-count]").forEach(function (node) {
    var target = parseInt(node.textContent.trim(), 10);
    if (calm || isNaN(target) || target < 1) return;
    var started = null, duration = 700 + Math.min(target, 60) * 8;
    node.textContent = "0";
    function frame(now) {
      if (started === null) started = now;
      var t = Math.min((now - started) / duration, 1);
      node.textContent = String(Math.round(target * (1 - Math.pow(1 - t, 3))));
      if (t < 1) requestAnimationFrame(frame);
    }
    requestAnimationFrame(frame);
  });

  // A soft light follows the pointer over hoverable cards.
  document.querySelectorAll(".card.hover").forEach(function (card) {
    card.addEventListener("pointermove", function (event) {
      var box = card.getBoundingClientRect();
      card.style.setProperty("--mx", (event.clientX - box.left) + "px");
      card.style.setProperty("--my", (event.clientY - box.top) + "px");
    });
  });

  // Table rows (first twelve) and the hour buttons appear one after another.
  document.querySelectorAll(".table tbody").forEach(function (body) {
    Array.prototype.slice.call(body.children, 0, 12).forEach(function (row, index) {
      row.style.setProperty("--r", index);
      row.classList.add("table-rise");
    });
  });
  document.querySelectorAll(".hours .choice").forEach(function (choice, index) { choice.style.setProperty("--r", index); });

  // The page fades out a little before a normal link opens.
  document.addEventListener("click", function (event) {
    var link = event.target.closest && event.target.closest("a[href]");
    if (calm || !link || event.defaultPrevented || event.metaKey || event.ctrlKey || event.shiftKey || event.button !== 0) return;
    if (link.target || link.hasAttribute("download") || link.origin !== location.origin || link.pathname === location.pathname && link.hash) return;
    document.body.classList.add("leaving");
  });
  window.addEventListener("pageshow", function () { document.body.classList.remove("leaving"); });
})();
