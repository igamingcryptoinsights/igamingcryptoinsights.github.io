(function () {
  var header = document.querySelector('.site-header');
  if (!header) return;

  // Mobile menu toggle
  var toggle = header.querySelector('.nav-toggle');
  if (toggle) {
    toggle.addEventListener('click', function () {
      var open = header.classList.toggle('nav-open');
      toggle.setAttribute('aria-expanded', open ? 'true' : 'false');
    });
  }

  // Mega menu: click/tap to open, Escape or outside click to close
  var megas = header.querySelectorAll('.has-mega');
  function closeAll(except) {
    megas.forEach(function (li) {
      if (li === except) return;
      if (li.classList.contains('open') || li.matches(':hover')) li.classList.add('closed');
      li.classList.remove('open');
      var b = li.querySelector('button');
      if (b) b.setAttribute('aria-expanded', 'false');
    });
  }
  megas.forEach(function (li) {
    li.addEventListener('mouseleave', function () { li.classList.remove('closed'); });
    var btn = li.querySelector('button');
    btn.addEventListener('click', function (e) {
      e.stopPropagation();
      var open = !li.classList.contains('open');
      closeAll(li);
      li.classList.toggle('open', open);
      li.classList.toggle('closed', !open);
      btn.setAttribute('aria-expanded', open ? 'true' : 'false');
    });
  });
  document.addEventListener('click', function (e) {
    if (!header.contains(e.target)) closeAll();
  });
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape') {
      closeAll();
      header.classList.remove('nav-open');
      if (toggle) toggle.setAttribute('aria-expanded', 'false');
    }
  });

  // Table of contents: highlight the section in view
  var tocLinks = document.querySelectorAll('.toc a[href^="#"]');
  if (tocLinks.length && 'IntersectionObserver' in window) {
    var map = {};
    tocLinks.forEach(function (a) { map[a.getAttribute('href').slice(1)] = a; });
    var obs = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        if (en.isIntersecting && map[en.target.id]) {
          tocLinks.forEach(function (a) { a.classList.remove('active'); });
          map[en.target.id].classList.add('active');
        }
      });
    }, { rootMargin: '-120px 0px -65% 0px' });
    Object.keys(map).forEach(function (id) {
      var el = document.getElementById(id);
      if (el) obs.observe(el);
    });
  }

  // Reading progress on article pages
  var bar = document.querySelector('.progress span');
  var article = document.querySelector('article.prose');
  if (bar && article) {
    var queued = false;
    var draw = function () {
      queued = false;
      var box = article.getBoundingClientRect();
      var total = box.height - window.innerHeight * 0.6;
      var done = total > 0 ? Math.min(1, Math.max(0, (120 - box.top) / total)) : 1;
      bar.style.transform = 'scaleX(' + done + ')';
    };
    window.addEventListener('scroll', function () {
      if (!queued) { queued = true; requestAnimationFrame(draw); }
    }, { passive: true });
    draw();
  }
})();
