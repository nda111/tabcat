// In the pages of an app of the CSW Studio family at an address the user has linked (see lib/linked.js; registered by
// background.js): what the page asks tabcat's extension, handed on, and the answer handed back. The page says
// { source: 'csw-family', to: 'tabcat', id, message }; it's told { source: 'csw-family', from: 'tabcat', id, answer }.
// Nothing else of the page is read. (As pdfcat's extension does: its entrypoints/bridge.ts.)
(() => {
  if (window.__tabcatFamily) return; // (put in once: registered again, it may be run again in the same page)
  window.__tabcatFamily = true;
  const tell = (what) => window.postMessage({ source: 'csw-family', from: 'tabcat', ...what }, location.origin);
  window.addEventListener('message', (e) => {
    const asked = e.data;
    if (e.source !== window || e.origin !== location.origin || asked?.source !== 'csw-family' || asked.to !== 'tabcat' || !asked.message) return;
    chrome.runtime.sendMessage({ type: 'family', message: asked.message }).then(
      (answer) => tell({ id: asked.id, answer }),
      () => tell({ id: asked.id, answer: { ok: false, reason: 'failed' } }),
    );
  });
  tell({ type: 'here' }); // (it may be asked before this is there: the page waits for this, or reads hello.json)
})();
