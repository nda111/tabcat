// The connect window's look (theme, accent) before its first paint: from the address background.js opens it with;
// opened without one (by a server's page, through the window's address), as the toolbar popup last showed (kept
// in the extension's own storage, which a page reads at once), else tabcat's own purple. connect.js reads the
// settings again, but only after the page has shown. (A classic script in the head: extension pages allow no
// inline scripts.)
{
  const q = new URLSearchParams(location.search), root = document.documentElement;
  let look = q.has('accent') ? { theme: q.get('theme'), accent: q.get('accent'), hue: q.get('hue') } : null;
  if (!look) try { look = JSON.parse(localStorage.getItem('tabcat:popupLook')); } catch { /* none kept */ }
  look ||= { theme: 'auto', accent: 'purple', hue: 300 };
  if (look.theme === 'light' || look.theme === 'dark') root.dataset.theme = look.theme;
  if (look.accent === 'mono') root.dataset.accent = 'mono';
  else if (look.accent && look.accent !== 'orange' && /^\d+$/.test(String(look.hue ?? ''))) { root.dataset.accent = look.accent; root.style.setProperty('--hue', look.hue); }
}
