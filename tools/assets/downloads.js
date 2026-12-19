/* LCSIAM Downloads page: a searchable, filterable list of documents.
 *
 * The documents themselves stay in the page's WordPress tables (one table per
 * category, each after its heading); this script reads those tables and shows
 * the same documents as a list people can search and filter, with one clear
 * button per action. tools/rebrand.py adds it to /downloads/ only.
 *
 * The page's <head> sets the class "lcsiam-dl-js" so the old tables do not
 * flash while this loads. If anything here fails, the class is removed and the
 * old tables show as before.
 */
(function () {
  'use strict';

  var root = document.documentElement;

  function reveal() {
    root.classList.remove('lcsiam-dl-js');
  }

  function ready(fn) {
    if (document.readyState !== 'loading') fn();
    else document.addEventListener('DOMContentLoaded', fn);
  }

  /* ---------- document types ---------- */

  var TYPES = {
    pdf:    { label: 'PDF',           badge: 'PDF',   action: 'Download' },
    doc:    { label: 'Google Docs',   badge: 'DOC',   action: 'Open' },
    sheet:  { label: 'Google Sheets', badge: 'SHEET', action: 'Open' },
    slides: { label: 'Google Slides', badge: 'SLIDE', action: 'Open' },
    form:   { label: 'Google Form',   badge: 'FORM',  action: 'Fill in form' },
    drive:  { label: 'Google Drive',  badge: 'FILE',  action: 'Open' },
    word:   { label: 'Word',          badge: 'DOC',   action: 'Download' },
    excel:  { label: 'Excel',         badge: 'XLS',   action: 'Download' },
    link:   { label: 'Link',          badge: 'LINK',  action: 'Open' }
  };
  var FILE_EXT = { pdf: '.pdf', word: '.docx', excel: '.xlsx' };

  function typeOf(href) {
    var h = href.toLowerCase();
    if (/\.pdf(?:$|[?#])/.test(h)) return 'pdf';
    if (h.indexOf('docs.google.com/document') > -1) return 'doc';
    if (h.indexOf('docs.google.com/spreadsheets') > -1) return 'sheet';
    if (h.indexOf('docs.google.com/presentation') > -1) return 'slides';
    if (h.indexOf('docs.google.com/forms') > -1 || h.indexOf('forms.gle/') > -1) return 'form';
    if (h.indexOf('drive.google.com') > -1) return 'drive';
    if (/\.docx?(?:$|[?#])/.test(h)) return 'word';
    if (/\.xlsx?(?:$|[?#])/.test(h)) return 'excel';
    return 'link';
  }

  var MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];

  /* WordPress files live in wp-content/uploads/<year>/<month>/: that is the
     month the file was put on the site. */
  function uploadedOf(href) {
    var m = /\/uploads\/(\d{4})\/(\d{2})\//.exec(href);
    if (!m) return null;
    var month = parseInt(m[2], 10);
    if (month < 1 || month > 12) return null;
    return { sort: parseInt(m[1], 10) * 100 + month, text: MONTHS[month - 1] + ' ' + m[1] };
  }

  /* ---------- text helpers ---------- */

  function clean(s) {
    return String(s || '').replace(/\s+/g, ' ').trim();
  }

  function cleanSection(s) {
    return clean(s).replace(/^\d+[.)]\s*/, '').replace(/\s*&\s*/g, ' & ');
  }

  function slug(s) {
    return clean(s).toLowerCase().replace(/[^a-z0-9\u0e00-\u0e7f]+/g, '-').replace(/^-+|-+$/g, '') || 'documents';
  }

  /* lower case, no accents, punctuation as spaces: "TQF3_117-401" -> "tqf3 117 401" */
  function norm(s) {
    s = String(s || '').toLowerCase();
    if (s.normalize) s = s.normalize('NFD').replace(/[\u0300-\u036f]/g, '');
    return s.replace(/[^a-z0-9\u0e00-\u0e7f]+/g, ' ').trim();
  }

  /* English words and numbers match from the start of a word ("form" finds
     "Form" but not "Performance"); Thai, written without spaces, matches
     anywhere */
  function hasToken(hay, t) {
    if (/^[a-z0-9]/.test(t)) return (' ' + hay).indexOf(' ' + t) > -1;
    return hay.indexOf(t) > -1;
  }

  function escapeRe(s) {
    return s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  }

  function fileNameOf(href) {
    var path = href.split(/[?#]/)[0];
    var name = path.substring(path.lastIndexOf('/') + 1);
    try { name = decodeURIComponent(name); } catch (e) { /* keep as is */ }
    return name;
  }

  function safeFileName(s) {
    return clean(s).replace(/"/g, "'").replace(/[\\/:*?<>|]+/g, '-').replace(/\s*-\s*-+\s*/g, ' - ').slice(0, 120);
  }

  function el(tag, cls, text) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text != null) e.textContent = text;
    return e;
  }

  var SVG_NS = 'http://www.w3.org/2000/svg';
  var ICONS = {
    search: 'M10.5 3a7.5 7.5 0 0 1 5.92 12.1l4.24 4.24-1.42 1.42-4.24-4.24A7.5 7.5 0 1 1 10.5 3Zm0 2a5.5 5.5 0 1 0 0 11 5.5 5.5 0 0 0 0-11Z',
    download: 'M11 3h2v9.17l3.59-3.58L18 10l-6 6-6-6 1.41-1.41L11 12.17V3ZM5 18h14v2H5v-2Z',
    open: 'M14 3h7v7h-2V6.41l-8.29 8.3-1.42-1.42 8.3-8.29H14V3ZM5 5h6v2H6v11h11v-5h2v6a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V6a1 1 0 0 1 1-1Z',
    view: 'M12 5c5 0 8.73 3.11 10 7-1.27 3.89-5 7-10 7S3.27 15.89 2 12c1.27-3.89 5-7 10-7Zm0 2c-3.6 0-6.5 2.1-7.86 5 1.36 2.9 4.26 5 7.86 5s6.5-2.1 7.86-5C18.5 9.1 15.6 7 12 7Zm0 2a3 3 0 1 1 0 6 3 3 0 0 1 0-6Z',
    form: 'M6 2h9l5 5v14a1 1 0 0 1-1 1H6a1 1 0 0 1-1-1V3a1 1 0 0 1 1-1Zm8 1.5V8h4.5L14 3.5ZM8 12v2h8v-2H8Zm0 4v2h5v-2H8Z',
    close: 'M6.4 5 12 10.6 17.6 5 19 6.4 13.4 12l5.6 5.6-1.4 1.4-5.6-5.6L6.4 19 5 17.6l5.6-5.6L5 6.4 6.4 5Z'
  };

  function icon(name) {
    var svg = document.createElementNS(SVG_NS, 'svg');
    svg.setAttribute('viewBox', '0 0 24 24');
    svg.setAttribute('aria-hidden', 'true');
    svg.setAttribute('focusable', 'false');
    svg.setAttribute('class', 'lcsiam-dl__icon');
    var p = document.createElementNS(SVG_NS, 'path');
    p.setAttribute('d', ICONS[name]);
    svg.appendChild(p);
    return svg;
  }

  /* ---------- reading the WordPress tables ---------- */

  function headingBefore(table) {
    var widget = table.closest('.elementor-widget') || table;
    for (var node = widget.previousElementSibling; node; node = node.previousElementSibling) {
      var h = node.matches('h1,h2,h3,h4,h5,h6') ? node : node.querySelector('h1,h2,h3,h4,h5,h6');
      if (h && clean(h.textContent)) return cleanSection(h.textContent);
    }
    return 'Documents';
  }

  function readTables(tables) {
    var groups = [];
    var order = 0;
    tables.forEach(function (table) {
      var name = headingBefore(table);
      var cols = Array.prototype.map.call(table.querySelectorAll('thead th'), function (th) {
        return clean(th.textContent);
      });
      var group = { name: name, slug: slug(name), items: [] };
      Array.prototype.forEach.call(table.querySelectorAll('tbody tr'), function (tr) {
        var cells = tr.children;
        if (!cells.length) return;
        var title = clean(cells[0].textContent);
        if (!title) return;
        var links = [];
        for (var i = 1; i < cells.length; i++) {
          var a = cells[i].querySelector('a[href]');
          if (a) links.push({ col: cols[i] || '', a: a });
        }
        if (!links.length) return;
        group.items.push(makeItem(title, group, links, order++));
      });
      if (group.items.length) groups.push(group);
    });

    /* Announcements and the like: newest first, but only when every
       document in the category has an upload month to go by. */
    groups.forEach(function (g) {
      var dated = g.items.every(function (it) { return it.uploaded; });
      if (dated) {
        g.items.sort(function (x, y) {
          return (y.uploaded.sort - x.uploaded.sort) || (y.order - x.order);
        });
      }
    });
    return groups;
  }

  function makeItem(title, group, links, order) {
    var first = links[0].a;
    var type = typeOf(first.href);
    var unique = [];
    links.forEach(function (l) {
      if (!unique.some(function (u) { return u.a.href === l.a.href; })) unique.push(l);
    });

    var actions = [];
    var note = '';
    if (unique.length === 1) {
      /* one document, maybe listed under several columns (International and
         Thai pointing at the same file): one set of buttons */
      if (links.length > 1) note = links.map(function (l) { return l.col; }).filter(Boolean).join(' & ');
      actions = actionsFor(unique[0].a, type, title, '');
    } else {
      unique.forEach(function (l, i) {
        var t = typeOf(l.a.href);
        var label = l.col || (TYPES[t].action + ' ' + (i + 1));
        /* alternatives (International / Thai): equal buttons */
        actions.push(linkAction(l.a, t, label, title + (l.col ? ' (' + l.col + ')' : ''), true));
      });
    }

    /* what the document itself is called; the category name is searched
       only when no document's own name matches (see apply) */
    var haystack = [title, TYPES[type].label, note]
      .concat(links.map(function (l) { return l.col; }))
      .concat(unique.map(function (l) {
        var t = typeOf(l.a.href);
        return FILE_EXT[t] ? fileNameOf(l.a.href) : '';
      }))
      .join(' ');

    return {
      title: title,
      group: group,
      type: type,
      uploaded: uploadedOf(first.getAttribute('href') || first.href),
      note: note,
      actions: actions,
      order: order,
      haystack: norm(haystack),
      haystackWide: norm(haystack + ' ' + group.name)
    };
  }

  function sameSite(a) {
    return a.hostname === location.hostname;
  }

  function actionsFor(a, type, title, suffix) {
    var list = [linkAction(a, type, TYPES[type].action, title + suffix, true)];
    /* a PDF on this site: Download saves it, View opens it in a new tab */
    if (FILE_EXT[type] && sameSite(a)) {
      list.push({ label: 'View', href: a.href, iconName: 'view', primary: false, newTab: true });
    }
    return list;
  }

  function linkAction(a, type, label, fileTitle, primary) {
    var act = { label: label, href: a.href, primary: primary, newTab: true };
    if (FILE_EXT[type]) {
      act.iconName = 'download';
      if (sameSite(a)) {
        act.download = safeFileName(fileTitle) + FILE_EXT[type];
        act.newTab = false;
      }
    } else if (type === 'form') {
      act.iconName = 'form';
    } else {
      act.iconName = 'open';
    }
    return act;
  }

  /* ---------- building the list ---------- */

  function buildItem(item) {
    var li = el('li', 'lcsiam-dl__item');
    li.setAttribute('data-type', item.type);

    var badge = el('span', 'lcsiam-dl__badge lcsiam-dl__badge--' + item.type, TYPES[item.type].badge);
    badge.setAttribute('aria-hidden', 'true');
    li.appendChild(badge);

    var body = el('div', 'lcsiam-dl__body');
    var title = el('h3', 'lcsiam-dl__title', item.title);
    body.appendChild(title);
    var meta = el('p', 'lcsiam-dl__meta');
    meta.appendChild(el('span', '', TYPES[item.type].label));
    if (item.uploaded) meta.appendChild(el('span', '', item.uploaded.text));
    if (item.note) meta.appendChild(el('span', '', item.note));
    body.appendChild(meta);
    li.appendChild(body);

    var acts = el('div', 'lcsiam-dl__actions');
    item.actions.forEach(function (act) {
      var a = el('a', 'lcsiam-dl__btn' + (act.primary ? ' lcsiam-dl__btn--primary' : ''));
      a.href = act.href;
      if (act.download) a.setAttribute('download', act.download);
      if (act.newTab) {
        a.target = '_blank';
        a.rel = 'noopener';
      }
      a.appendChild(icon(act.iconName));
      a.appendChild(el('span', '', act.label));
      a.setAttribute('aria-label', act.label + ': ' + item.title + (act.newTab ? ' (opens in a new tab)' : ''));
      acts.appendChild(a);
    });
    li.appendChild(acts);

    item.li = li;
    item.titleEl = title;
    return li;
  }

  function highlight(node, text, tokens) {
    node.textContent = '';
    if (!tokens.length) {
      node.textContent = text;
      return;
    }
    var re = new RegExp('(' + tokens.map(escapeRe).join('|') + ')', 'gi');
    var last = 0;
    var m;
    while ((m = re.exec(text))) {
      if (!m[0]) { re.lastIndex++; continue; }
      /* a word must start there: "form" is not marked inside "Performance" */
      if (/^[a-z0-9]/i.test(m[0]) && /[a-z0-9]/i.test(text.charAt(m.index - 1))) continue;
      if (m.index > last) node.appendChild(document.createTextNode(text.slice(last, m.index)));
      node.appendChild(el('mark', '', m[0]));
      last = m.index + m[0].length;
    }
    if (last < text.length) node.appendChild(document.createTextNode(text.slice(last)));
  }

  function init() {
    var tables = Array.prototype.slice.call(document.querySelectorAll('table.xpro-table'));
    if (!tables.length) return false;
    var groups = readTables(tables);
    if (!groups.length) return false;

    var items = [];
    groups.forEach(function (g) { items = items.concat(g.items); });

    /* ----- the panel: search box and category chips ----- */
    var app = el('section', 'lcsiam-dl');
    app.setAttribute('aria-label', 'Find a document');

    var panel = el('div', 'lcsiam-dl__panel');
    var search = el('div', 'lcsiam-dl__search');
    search.appendChild(icon('search'));
    var label = el('label', 'lcsiam-dl__sr', 'Search documents');
    label.setAttribute('for', 'lcsiam-dl-q');
    search.appendChild(label);
    var input = el('input', 'lcsiam-dl__input');
    input.id = 'lcsiam-dl-q';
    input.type = 'search';
    input.placeholder = 'Search documents, e.g. TQF3, attendance, CEFR';
    input.setAttribute('autocomplete', 'off');
    input.setAttribute('spellcheck', 'false');
    input.setAttribute('enterkeyhint', 'search');
    search.appendChild(input);
    var clearBtn = el('button', 'lcsiam-dl__clear');
    clearBtn.type = 'button';
    clearBtn.setAttribute('aria-label', 'Clear search');
    clearBtn.appendChild(icon('close'));
    clearBtn.hidden = true;
    search.appendChild(clearBtn);
    var kbd = el('kbd', 'lcsiam-dl__kbd', '/');
    kbd.title = 'Press / to search';
    kbd.setAttribute('aria-hidden', 'true');
    search.appendChild(kbd);
    panel.appendChild(search);

    var chips = el('div', 'lcsiam-dl__chips');
    chips.setAttribute('role', 'group');
    chips.setAttribute('aria-label', 'Show documents from');
    var chipList = [{ slug: '', name: 'All documents' }].concat(groups.map(function (g) {
      return { slug: g.slug, name: g.name };
    }));
    chipList.forEach(function (c) {
      var b = el('button', 'lcsiam-dl__chip');
      b.type = 'button';
      b.setAttribute('data-cat', c.slug);
      b.appendChild(el('span', '', c.name));
      c.count = el('span', 'lcsiam-dl__count', '0');
      b.appendChild(c.count);
      c.button = b;
      chips.appendChild(b);
    });
    panel.appendChild(chips);
    app.appendChild(panel);

    var status = el('p', 'lcsiam-dl__status');
    status.setAttribute('role', 'status');
    status.setAttribute('aria-live', 'polite');
    app.appendChild(status);

    /* ----- the list, one block per category ----- */
    var groupsBox = el('div', 'lcsiam-dl__groups');
    groups.forEach(function (g) {
      var sec = el('section', 'lcsiam-dl__group');
      sec.setAttribute('data-cat', g.slug);
      var h = el('h2', 'lcsiam-dl__group-title');
      h.appendChild(el('span', '', g.name));
      g.count = el('span', 'lcsiam-dl__count', String(g.items.length));
      h.appendChild(g.count);
      sec.appendChild(h);
      var ul = el('ul', 'lcsiam-dl__list');
      g.items.forEach(function (it) { ul.appendChild(buildItem(it)); });
      sec.appendChild(ul);
      g.section = sec;
      groupsBox.appendChild(sec);
    });
    app.appendChild(groupsBox);

    var empty = el('div', 'lcsiam-dl__empty');
    empty.hidden = true;
    var emptyText = el('p', 'lcsiam-dl__empty-text');
    empty.appendChild(emptyText);
    var emptyHint = el('p', 'lcsiam-dl__empty-hint', 'Try a shorter word, or a course code such as 117-401.');
    empty.appendChild(emptyHint);
    var resetBtn = el('button', 'lcsiam-dl__reset', 'Show all documents');
    resetBtn.type = 'button';
    empty.appendChild(resetBtn);
    app.appendChild(empty);

    /* ----- put it on the page, under the "Downloads" banner ----- */
    var originals = [];
    tables.forEach(function (t) {
      var s = t.closest('.elementor-top-section, .e-con.e-parent') || t.closest('.elementor-widget') || t;
      if (originals.indexOf(s) < 0) originals.push(s);
    });
    var h1 = document.querySelector('.entry-content h1, main h1');
    var banner = h1 && h1.closest('.elementor-top-section, .e-con.e-parent');
    if (banner && originals.indexOf(banner) < 0) banner.insertAdjacentElement('afterend', app);
    else originals[0].insertAdjacentElement('beforebegin', app);
    originals.forEach(function (s) { s.classList.add('lcsiam-dl-original'); });

    /* ----- filtering ----- */
    var state = { q: '', cat: '' };
    var params = new URLSearchParams(location.search);
    state.q = params.get('q') || '';
    var startCat = params.get('cat') || '';
    if (chipList.some(function (c) { return c.slug === startCat; })) state.cat = startCat;
    input.value = state.q;

    function apply() {
      var tokens = norm(state.q).split(' ').filter(Boolean);
      var perGroup = {};
      var totalMatch = 0;
      function matches(it, field) {
        return tokens.every(function (t) { return hasToken(it[field], t); });
      }
      /* "tqf3" should find the three TQF3 files, not every file in the
         "TQF3 & TQF5" category; "announcements" still finds that category */
      var field = items.some(function (it) { return matches(it, 'haystack'); }) ? 'haystack' : 'haystackWide';
      items.forEach(function (it) {
        var hit = matches(it, field);
        it.hit = hit;
        if (hit) {
          perGroup[it.group.slug] = (perGroup[it.group.slug] || 0) + 1;
          totalMatch++;
        }
        it.li.hidden = !(hit && (!state.cat || state.cat === it.group.slug));
        highlight(it.titleEl, it.title, hit ? tokens : []);
      });

      chipList.forEach(function (c) {
        var n = c.slug ? (perGroup[c.slug] || 0) : totalMatch;
        c.count.textContent = String(n);
        c.button.setAttribute('aria-pressed', String(state.cat === c.slug));
      });

      var shown = 0;
      groups.forEach(function (g) {
        var n = (!state.cat || state.cat === g.slug) ? (perGroup[g.slug] || 0) : 0;
        g.count.textContent = String(n);
        g.section.hidden = n === 0;
        shown += n;
      });

      clearBtn.hidden = !state.q;
      empty.hidden = shown > 0;
      groupsBox.hidden = shown === 0;
      if (shown === 0) {
        emptyText.textContent = state.q
          ? 'No documents match “' + clean(state.q) + '”' + (state.cat ? ' in this category.' : '.')
          : 'No documents in this category.';
      }

      var catName = '';
      chipList.forEach(function (c) { if (c.slug && c.slug === state.cat) catName = c.name; });
      var noun = shown === 1 ? 'document' : 'documents';
      status.textContent = (state.q || state.cat)
        ? shown + ' ' + noun + ' found' + (catName ? ' in ' + catName : '') +
          (state.q ? ' for “' + clean(state.q) + '”' : '')
        : items.length + ' documents';

      /* keep the address shareable: /downloads/?q=tqf3&cat=tqf3-tqf5 */
      if (window.history && history.replaceState) {
        var p = new URLSearchParams(location.search);
        if (state.q) p.set('q', state.q); else p.delete('q');
        if (state.cat) p.set('cat', state.cat); else p.delete('cat');
        var qs = p.toString();
        history.replaceState(history.state, '', location.pathname + (qs ? '?' + qs : '') + location.hash);
      }
    }

    var timer = 0;
    input.addEventListener('input', function () {
      clearTimeout(timer);
      timer = setTimeout(function () {
        state.q = input.value;
        apply();
      }, 80);
    });
    input.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && input.value) {
        e.preventDefault();
        input.value = '';
        state.q = '';
        apply();
      }
    });
    clearBtn.addEventListener('click', function () {
      input.value = '';
      state.q = '';
      apply();
      input.focus();
    });
    chips.addEventListener('click', function (e) {
      var b = e.target.closest('.lcsiam-dl__chip');
      if (!b) return;
      state.cat = b.getAttribute('data-cat') || '';
      apply();
    });
    resetBtn.addEventListener('click', function () {
      input.value = '';
      state.q = '';
      state.cat = '';
      apply();
      input.focus();
    });

    /* "/" jumps to the search box, as on many sites */
    document.addEventListener('keydown', function (e) {
      if (e.key !== '/' || e.ctrlKey || e.metaKey || e.altKey) return;
      var t = e.target;
      var typing = t && (t.isContentEditable || /^(input|textarea|select)$/i.test(t.tagName));
      if (typing) return;
      e.preventDefault();
      input.focus();
      input.select();
    });

    apply();
    reveal();
    return true;
  }

  /* last, so everything above is defined before it runs */
  ready(function () {
    try {
      if (init()) window.lcsiamDownloadsReady = true;
      else reveal();
    } catch (err) {
      reveal();
      if (window.console && console.error) console.error('Downloads page:', err);
    }
  });
})();
