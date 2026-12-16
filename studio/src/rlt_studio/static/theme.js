// Runs before the page is drawn, so that a chosen theme does not flash. Without a choice, the system's applies.
(function () {
  try {
    const t = localStorage.getItem("rlt-studio-theme");
    if (t === "light" || t === "dark") document.documentElement.dataset.theme = t;
  } catch (_) { /* storage may be blocked */ }
})();
