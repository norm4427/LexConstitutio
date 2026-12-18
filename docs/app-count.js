/* Visit counts with GoatCounter (https://www.goatcounter.com): no cookies, nothing stored in the browser.
   SITE CODE: put the GoatCounter code in GOATCOUNTER_CODE below, for example 'lexconstitutio' when the
   dashboard is https://lexconstitutio.goatcounter.com. While it is empty, nothing loads and nothing is counted.
   Not counted: Do Not Track or Global Privacy Control visitors, any host but lexconstitutio.com (localhost,
   previews, copies) and split-pane frames. A page is counted by its route only, never the part after "?",
   so search terms and filters are not sent. */
(function () {
  'use strict';
  var GOATCOUNTER_CODE = '';
  var HOSTS = ['lexconstitutio.com', 'www.lexconstitutio.com'];

  if (!/^[a-z0-9-]+$/.test(GOATCOUNTER_CODE)) return;
  if (window !== window.top) return;
  var note = document.getElementById('footer-count');
  if (note) note.hidden = false;
  if (HOSTS.indexOf(location.hostname) < 0) return;
  var nav = navigator, dnt = nav.doNotTrack || window.doNotTrack || nav.msDoNotTrack;
  if (dnt === '1' || dnt === 'yes' || nav.globalPrivacyControl === true) return;

  // "#/case/410-us-113?tab=x" is counted as "/#/case/410-us-113"; the home page as "/"
  function route() {
    var h = location.hash.replace(/[?&].*$/, '');
    return location.pathname + (h === '' || h === '#' || h === '#/' ? '' : h);
  }

  var last = null, timer = 0;
  function count() {
    clearTimeout(timer);
    // wait a moment so the new view has set its title, and so quick hops count only where the reader stops
    timer = setTimeout(function () {
      var p = route(), gc = window.goatcounter;
      if (p === last || !gc || typeof gc.count !== 'function') return;
      last = p;
      gc.count({ path: p, title: document.title });
    }, 700);
  }

  window.goatcounter = { no_onload: true };
  var s = document.createElement('script');
  s.async = true;
  s.src = 'https://gc.zgo.at/count.js';
  s.setAttribute('data-goatcounter', 'https://' + GOATCOUNTER_CODE + '.goatcounter.com/count');
  s.onload = count;
  document.head.appendChild(s);
  window.addEventListener('hashchange', count);
})();
