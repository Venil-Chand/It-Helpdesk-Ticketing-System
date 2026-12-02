/*
 * Page behaviour: the menu on small screens, the theme switch, the hero's
 * response clock, the screenshot tabs, the copy buttons and the current
 * section in the menu. Everything works without this file; it only adds.
 * No network requests are made.
 */
(function () {
  "use strict";

  var THEME_KEY = "helpdesk-site-theme";
  var root = document.documentElement;
  var darkQuery = window.matchMedia("(prefers-color-scheme: dark)");

  /* ---------- Theme ---------- */

  function isDark() {
    var chosen = root.getAttribute("data-theme");
    if (chosen === "dark") return true;
    if (chosen === "light") return false;
    return darkQuery.matches;
  }

  function setupTheme() {
    var toggle = document.querySelector("[data-theme-toggle]");
    if (!toggle) return;
    function sync() {
      toggle.setAttribute("aria-pressed", isDark() ? "true" : "false");
    }
    toggle.addEventListener("click", function () {
      var next = isDark() ? "light" : "dark";
      root.setAttribute("data-theme", next);
      try {
        window.localStorage.setItem(THEME_KEY, next);
      } catch (error) {
        // Not remembered, but the switch still works for this page
      }
      sync();
    });
    if (darkQuery.addEventListener) {
      darkQuery.addEventListener("change", sync);
    }
    sync();
  }

  /* ---------- Menu on small screens ---------- */

  function setupMenu() {
    var toggle = document.querySelector(".nav-toggle");
    var list = document.getElementById("nav-list");
    if (!toggle || !list) return;

    function close(returnFocus) {
      if (toggle.getAttribute("aria-expanded") !== "true") return;
      toggle.setAttribute("aria-expanded", "false");
      if (returnFocus) toggle.focus();
    }

    toggle.addEventListener("click", function () {
      var open = toggle.getAttribute("aria-expanded") === "true";
      toggle.setAttribute("aria-expanded", open ? "false" : "true");
    });

    list.addEventListener("click", function (event) {
      if (event.target.closest("a")) close(false);
    });

    document.addEventListener("keydown", function (event) {
      if (event.key === "Escape" && toggle.getAttribute("aria-expanded") === "true") {
        close(true);
      }
    });

    document.addEventListener("click", function (event) {
      if (!event.target.closest(".site-nav")) close(false);
    });
  }

  /* ---------- Current section in the menu ---------- */

  function setupCurrentSection() {
    if (!("IntersectionObserver" in window)) return;
    var links = Array.prototype.slice.call(
      document.querySelectorAll('.nav-list a[href^="#"]')
    );
    var byId = {};
    links.forEach(function (link) {
      byId[link.getAttribute("href").slice(1)] = link;
    });
    // The hero has no menu link: reaching it clears the marker
    var sections = ["top"].concat(Object.keys(byId))
      .map(function (id) { return document.getElementById(id); })
      .filter(Boolean);

    var observer = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (!entry.isIntersecting) return;
        links.forEach(function (link) { link.removeAttribute("aria-current"); });
        var link = byId[entry.target.id];
        if (link) link.setAttribute("aria-current", "true");
      });
    }, { rootMargin: "-45% 0px -50% 0px" });

    sections.forEach(function (section) { observer.observe(section); });
  }

  /* ---------- Hero: the response clock ---------- */

  function pad(value) {
    return value < 10 ? "0" + value : String(value);
  }

  function setupHeroClock() {
    var timer = document.querySelector("[data-hero-timer]");
    var badge = document.querySelector("[data-hero-sla]");
    var label = document.querySelector("[data-hero-label]");
    var pause = document.querySelector("[data-hero-pause]");
    if (!timer || !badge || !label || !pause) return;

    // The fictional critical ticket was raised 40 minutes ago: one hour
    // target, so 20 minutes are left when the page opens.
    var remaining = 20 * 60;
    var intervalId = null;

    function draw() {
      var seconds = Math.abs(remaining);
      timer.textContent = pad(Math.floor(seconds / 60)) + ":" + pad(seconds % 60);
      if (remaining > 0) {
        label.textContent = "Response due in";
        // The application's "Due Soon" window is the last 30 minutes
        badge.className = "badge sla-due-soon";
        badge.textContent = "Due soon";
      } else {
        label.textContent = "Overdue by";
        badge.className = "badge sla-overdue";
        badge.textContent = "Overdue";
      }
    }

    function tick() {
      remaining -= 1;
      draw();
    }

    function start() {
      if (intervalId === null) intervalId = window.setInterval(tick, 1000);
      pause.setAttribute("aria-pressed", "false");
    }

    function stop() {
      if (intervalId !== null) window.clearInterval(intervalId);
      intervalId = null;
      pause.setAttribute("aria-pressed", "true");
    }

    pause.addEventListener("click", function () {
      if (intervalId === null) start(); else stop();
    });

    draw();
    start();
  }

  /* ---------- Tabs (WAI-ARIA tabs pattern, automatic activation) ---------- */

  function makeTabs(tabs, onSelect) {
    function select(index, focus) {
      tabs.forEach(function (tab, i) {
        var selected = i === index;
        tab.setAttribute("aria-selected", selected ? "true" : "false");
        tab.tabIndex = selected ? 0 : -1;
      });
      if (focus) tabs[index].focus();
      onSelect(index);
    }

    tabs.forEach(function (tab, index) {
      tab.addEventListener("click", function () { select(index, false); });
      tab.addEventListener("keydown", function (event) {
        var next = null;
        if (event.key === "ArrowRight" || event.key === "ArrowDown") next = (index + 1) % tabs.length;
        if (event.key === "ArrowLeft" || event.key === "ArrowUp") next = (index - 1 + tabs.length) % tabs.length;
        if (event.key === "Home") next = 0;
        if (event.key === "End") next = tabs.length - 1;
        if (next !== null) {
          event.preventDefault();
          select(next, true);
        }
      });
    });
    return select;
  }

  window.HelpdeskSite = { makeTabs: makeTabs };

  /* ---------- Screenshots ---------- */

  function setupGallery() {
    var gallery = document.querySelector("[data-gallery]");
    if (!gallery) return;
    var shots = Array.prototype.slice.call(gallery.querySelectorAll(".shot"));
    if (shots.length < 2) return;

    var tablist = document.createElement("div");
    tablist.className = "gallery-tabs";
    tablist.setAttribute("role", "tablist");
    tablist.setAttribute("aria-label", "Screenshots");

    var panels = document.createElement("div");
    panels.className = "gallery-panels";

    // Each figure goes into its own tab panel (a figure cannot be one)
    var wrappers = [];
    var tabs = shots.map(function (shot) {
      var tab = document.createElement("button");
      tab.type = "button";
      tab.className = "gallery-tab";
      tab.id = "tab-" + shot.id;
      tab.setAttribute("role", "tab");
      tab.setAttribute("aria-controls", "panel-" + shot.id);
      tab.textContent = shot.getAttribute("data-label");
      tablist.appendChild(tab);

      var wrapper = document.createElement("div");
      wrapper.id = "panel-" + shot.id;
      wrapper.className = "gallery-panel";
      wrapper.setAttribute("role", "tabpanel");
      wrapper.setAttribute("aria-labelledby", tab.id);
      wrapper.tabIndex = 0;
      wrapper.appendChild(shot);
      panels.appendChild(wrapper);
      wrappers.push(wrapper);
      return tab;
    });

    gallery.appendChild(tablist);
    gallery.appendChild(panels);
    gallery.classList.add("is-tabbed");

    var select = makeTabs(tabs, function (index) {
      wrappers.forEach(function (wrapper, i) { wrapper.hidden = i !== index; });
      // Lazy images inside hidden panels load when first shown
      var image = shots[index].querySelector("img");
      if (image) image.loading = "eager";
    });
    select(0, false);
  }

  /* ---------- Copy buttons ---------- */

  function setupCopy() {
    var status = document.createElement("p");
    status.className = "visually-hidden";
    status.setAttribute("aria-live", "polite");
    document.body.appendChild(status);

    Array.prototype.forEach.call(document.querySelectorAll("[data-copy]"), function (button) {
      var code = button.parentElement.querySelector("code");
      if (!code) return;
      var label = button.textContent;
      var pre = button.parentElement.querySelector("pre");
      if (pre) pre.tabIndex = 0;

      function done(message) {
        button.textContent = message;
        status.textContent = message === "Copied" ? "Commands copied to the clipboard" : message;
        window.setTimeout(function () {
          button.textContent = label;
          status.textContent = "";
        }, 2000);
      }

      button.addEventListener("click", function () {
        var text = code.textContent;
        if (navigator.clipboard && navigator.clipboard.writeText) {
          navigator.clipboard.writeText(text).then(
            function () { done("Copied"); },
            function () { selectText(code); done("Select and copy"); }
          );
        } else {
          selectText(code);
          done("Select and copy");
        }
      });
    });
  }

  function selectText(node) {
    var range = document.createRange();
    range.selectNodeContents(node);
    var selection = window.getSelection();
    selection.removeAllRanges();
    selection.addRange(range);
  }

  setupTheme();
  setupMenu();
  setupCurrentSection();
  setupHeroClock();
  setupGallery();
  setupCopy();
})();
