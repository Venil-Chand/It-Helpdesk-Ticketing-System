/*
 * Runs before the page is drawn, so the chosen theme never flashes.
 * The only thing this website stores is the visitor's theme choice, in
 * this browser's localStorage. Private windows and blocked storage simply
 * fall back to the system setting.
 */
(function () {
  "use strict";
  var root = document.documentElement;
  root.classList.add("js");
  try {
    var saved = window.localStorage.getItem("helpdesk-site-theme");
    if (saved === "light" || saved === "dark") {
      root.setAttribute("data-theme", saved);
    }
  } catch (error) {
    // Storage unavailable: follow the system setting
  }
})();
