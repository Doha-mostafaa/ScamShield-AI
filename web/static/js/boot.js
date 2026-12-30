// Runs before the page is drawn, so that the language, the direction and the phone start screen never flicker.
(() => {
  let saved = null;
  let started = null;
  try { saved = localStorage.getItem("lang"); started = sessionStorage.getItem("started"); } catch { /* storage can be blocked */ }
  const root = document.documentElement;
  root.lang = saved === "ar" || (!saved && navigator.language.startsWith("ar")) ? "ar" : "en";
  root.dir = root.lang === "ar" ? "rtl" : "ltr";
  root.classList.toggle("first-visit", !started);
})();
