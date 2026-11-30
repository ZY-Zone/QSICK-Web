/* 文档中心交互：主题、移动端目录、目录搜索、代码复制。
   没有动画、没有第三方依赖；所有逻辑都在这一份小文件里。 */
(function () {
  "use strict";

  var root = document.documentElement;
  var THEME_KEY = "qsick-theme"; // 与官网共用，切过主题再进文档不会跳回白色

  function applyTheme(theme) {
    root.dataset.theme = theme;
    var btn = document.getElementById("docsTheme");
    if (btn) {
      btn.setAttribute("aria-label", theme === "dark" ? "切换到浅色主题" : "切换到深色主题");
      btn.setAttribute("title", theme === "dark" ? "切换到浅色主题" : "切换到深色主题");
    }
  }

  var saved = "light";
  try { saved = localStorage.getItem(THEME_KEY) || "light"; } catch (e) {}
  applyTheme(saved === "dark" ? "dark" : "light");

  var themeBtn = document.getElementById("docsTheme");
  if (themeBtn) {
    themeBtn.addEventListener("click", function () {
      var next = root.dataset.theme === "dark" ? "light" : "dark";
      applyTheme(next);
      try { localStorage.setItem(THEME_KEY, next); } catch (e) {}
    });
  }

  /* ---------- 移动端目录 ---------- */
  var body = document.body;
  function setNav(open) {
    body.classList.toggle("docs-nav-open", open);
    var burger = document.getElementById("docsBurger");
    if (burger) burger.setAttribute("aria-expanded", open ? "true" : "false");
  }
  var burger = document.getElementById("docsBurger");
  var closeBtn = document.getElementById("docsClose");
  var overlay = document.getElementById("docsOverlay");
  if (burger) burger.addEventListener("click", function () { setNav(true); });
  if (closeBtn) closeBtn.addEventListener("click", function () { setNav(false); });
  if (overlay) overlay.addEventListener("click", function () { setNav(false); });
  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape") setNav(false);
  });

  /* ---------- 左侧分组：默认全折叠，用户展开状态保存 ---------- */
  var GROUP_KEY = "qsick-docs-groups";
  var groupState = {};
  try { groupState = JSON.parse(localStorage.getItem(GROUP_KEY) || "{}") || {}; } catch (e) { groupState = {}; }
  var groups = Array.prototype.slice.call(document.querySelectorAll(".docs-group"));
  function groupName(group) {
    var summary = group.querySelector("summary");
    return summary ? summary.textContent.trim() : "";
  }
  function saveGroupState() {
    try { localStorage.setItem(GROUP_KEY, JSON.stringify(groupState)); } catch (e) {}
  }
  function applyGroupState() {
    groups.forEach(function (group) {
      group.open = groupState[groupName(group)] === true;
    });
  }
  applyGroupState();
  groups.forEach(function (group) {
    var summary = group.querySelector("summary");
    if (!summary) return;
    // 点击后浏览器才切换 open；等一帧再记录，避免记录成旧值。
    summary.addEventListener("click", function () {
      requestAnimationFrame(function () {
        groupState[groupName(group)] = group.open;
        saveGroupState();
      });
    });
  });

  /* ---------- 目录搜索：按页面标题过滤 ---------- */
  var input = document.getElementById("docsSearch");
  if (input) {
    var links = Array.prototype.slice.call(document.querySelectorAll(".docs-nav a[data-title]"));
    var empty = document.getElementById("docsEmpty");

    function filter() {
      var q = input.value.trim().toLowerCase();
      var any = false;
      links.forEach(function (a) {
        var title = (a.getAttribute("data-title") || "").toLowerCase();
        var hit = !q || title.indexOf(q) >= 0 || a.textContent.toLowerCase().indexOf(q) >= 0;
        a.hidden = !hit;
        if (hit) any = true;
      });
      groups.forEach(function (g) {
        var has = Array.prototype.some.call(g.querySelectorAll("a[data-title]"), function (a) {
          return !a.hidden;
        });
        g.hidden = !has;
        // 搜索命中时临时展开；清空后恢复用户自己保存的展开状态。
        g.open = q ? has : groupState[groupName(g)] === true;
      });
      if (empty) empty.classList.toggle("show", !!q && !any);
    }

    input.addEventListener("input", filter);
    document.addEventListener("keydown", function (e) {
      if ((e.ctrlKey || e.metaKey) && (e.key === "k" || e.key === "K")) {
        e.preventDefault();
        input.focus();
        input.select();
      } else if (e.key === "Escape" && document.activeElement === input) {
        input.value = "";
        filter();
        input.blur();
      }
    });
  }

  /* ---------- 右侧页面导航：从正文 h2/h3 生成（约等于三级菜单） ---------- */
  var tocNav = document.getElementById("docsTocNav");
  var tocBody = document.querySelector(".docs-body");
  var tocBox = document.getElementById("docsToc");
  if (tocNav && tocBody) {
    var headings = Array.prototype.slice.call(tocBody.querySelectorAll("h2, h3"));
    var tocLinks = [];
    headings.forEach(function (h, i) {
      if (!h.id) h.id = "section-" + (i + 1);
      var a = document.createElement("a");
      a.href = "#" + h.id;
      a.textContent = h.textContent.trim();
      a.className = h.tagName === "H2" ? "lv2" : "lv3";
      tocNav.appendChild(a);
      tocLinks.push({ el: h, link: a });
    });
    if (!tocLinks.length) {
      if (tocBox) tocBox.style.display = "none";
    } else {
      var ticking = false;
      function syncToc() {
        ticking = false;
        var probe = 120;
        var current = tocLinks[0];
        tocLinks.forEach(function (item) {
          if (item.el.getBoundingClientRect().top <= probe) current = item;
        });
        tocLinks.forEach(function (item) {
          item.link.classList.toggle("active", item === current);
        });
      }
      window.addEventListener("scroll", function () {
        if (!ticking) { ticking = true; requestAnimationFrame(syncToc); }
      }, { passive: true });
      syncToc();
    }
  }

  /* ---------- 代码复制 ---------- */
  function legacyCopy(text) {
    var ta = document.createElement("textarea");
    ta.value = text;
    ta.style.position = "fixed";
    ta.style.opacity = "0";
    document.body.appendChild(ta);
    ta.select();
    try { document.execCommand("copy"); } catch (e) {}
    document.body.removeChild(ta);
  }

  Array.prototype.forEach.call(document.querySelectorAll(".copy-code"), function (btn) {
    btn.addEventListener("click", function () {
      var block = btn.closest(".code-block");
      var code = block ? block.querySelector("pre") : null;
      if (!code) return;
      var text = code.innerText;
      var done = function () {
        btn.textContent = "已复制";
        setTimeout(function () { btn.textContent = "复制"; }, 1200);
      };
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(text).then(done, function () { legacyCopy(text); done(); });
      } else {
        legacyCopy(text);
        done();
      }
    });
  });
})();
