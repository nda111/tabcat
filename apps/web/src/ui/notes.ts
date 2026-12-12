// A group's note as markdown (1.x's markdown.js, as it was): the text escaped first, then only a small set of tags made. Task items
// carry the line they're on (data-line), to tick. Math ($…$, \(…\), $$…$$, \[…\], \begin{…}…\end{…}): typeset by math.ts.
const ESC: Record<string, string> = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }
export const escapeHtml = (s: string) => String(s).replace(/[&<>"']/g, (c) => ESC[c]!)
const SAFE_URL = /^(https?:|mailto:)/i
const mathInline = (tex: string) => `<span class="math">\\(${tex}\\)</span>`
const mathBlock = (tex: string) => `<span class="math display">\\[${tex}\\]</span>`
const mathEnv = (tex: string) => `<span class="math display">${tex}</span>`
const DISPLAY_ENV = /^(equation|align|alignat|gather|multline|flalign|eqnarray)\*?$/
const ENV = /\\begin\{([a-zA-Z]+\*?)\}[\s\S]*?\\end\{\1\}/g

function inline(text: string) {
  const stash: string[] = []
  const put = (html: string) => `\u0000${stash.push(html) - 1}\u0000`
  let s = escapeHtml(text).replace(/`([^`]+)`/g, (_, c: string) => put(`<code>${c}</code>`))
  s = s.replace(/\$\$([^$]+?)\$\$/g, (_, tex: string) => put(mathBlock(tex)))
  s = s.replace(/\\\[([\s\S]+?)\\\]/g, (_, tex: string) => put(mathBlock(tex)))
  s = s.replace(/\\\(([\s\S]+?)\\\)/g, (_, tex: string) => put(mathInline(tex)))
  s = s.replace(ENV, (tex: string, env: string) => put(DISPLAY_ENV.test(env) ? mathEnv(tex) : mathInline(tex)))
  s = s.replace(/(^|[^\\$])\$([^\s$](?:[^$]*?[^\s$\\])?)\$(?!\d)/g, (_, pre: string, tex: string) => pre + put(mathInline(tex)))
  s = s.replace(/\\\$/g, '$')
  s = s.replace(/\[([^\]]+)\]\(([^)\s]+)\)/g, (m, label: string, url: string) => (SAFE_URL.test(url) ? `<a href="${put(url)}" target="_blank" rel="noopener">${label}</a>` : m))
  s = s.replace(/(^|[\s(])(https?:\/\/[^\s<)]+)/g, (_, pre: string, url: string) => `${pre}<a href="${put(url)}" target="_blank" rel="noopener">${put(url)}</a>`)
  s = s.replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>')
  s = s.replace(/(^|[^*])\*([^*\s][^*]*)\*/g, '$1<em>$2</em>')
  s = s.replace(/(^|\W)_([^_\s][^_]*)_(?=\W|$)/g, '$1<em>$2</em>')
  s = s.replace(/~~([^~]+)~~/g, '<del>$1</del>')
  return s.replace(/\u0000(\d+)\u0000/g, (_, i: string) => stash[+i]!)
}

export function renderMarkdown(src: string) {
  const lines = String(src || '').split('\n')
  const out: string[] = []
  let list: 'ul' | 'ol' | null = null
  let para: string[] = []
  let code: string[] | null = null
  let math: { lines: string[]; end: string; wrap: (t: string) => string } | null = null
  const flushPara = () => { if (para.length) { out.push(`<p>${para.map(inline).join('<br>')}</p>`); para = [] } }
  const closeList = () => { if (list) { out.push(`</${list}>`); list = null } }
  const openList = (t: 'ul' | 'ol') => { if (list !== t) { closeList(); out.push(`<${t}>`); list = t } }
  lines.forEach((line, i) => {
    if (code !== null) {
      if (/^```/.test(line)) { out.push(`<pre><code>${escapeHtml(code.join('\n'))}</code></pre>`); code = null } else code.push(line)
      return
    }
    if (math !== null) {
      const end = line.indexOf(math.end)
      if (end < 0) { math.lines.push(line); return }
      math.lines.push(math.wrap === mathEnv ? line.slice(0, end + math.end.length) : line.slice(0, end))
      out.push(math.wrap(escapeHtml(math.lines.join('\n'))))
      math = null
      return
    }
    let m: RegExpMatchArray | null
    if (/^```/.test(line)) { flushPara(); closeList(); code = []; return }
    if ((m = line.match(/^\s*\$\$(.*)$/))) {
      const end = m[1]!.indexOf('$$')
      if (end < 0) { flushPara(); closeList(); math = { lines: [m[1]!], end: '$$', wrap: mathBlock }; return }
      if (!m[1]!.slice(end + 2).trim()) { flushPara(); closeList(); out.push(mathBlock(escapeHtml(m[1]!.slice(0, end)))); return }
    }
    if ((m = line.match(/^\s*\\\[(.*)$/)) && !m[1]!.includes('\\]')) { flushPara(); closeList(); math = { lines: [m[1]!], end: '\\]', wrap: mathBlock }; return }
    if ((m = line.match(/^\s*\\begin\{([a-zA-Z]+\*?)\}/)) && !line.includes(`\\end{${m[1]}}`)) { flushPara(); closeList(); math = { lines: [line.trim()], end: `\\end{${m[1]}}`, wrap: mathEnv }; return }
    if (!line.trim()) { flushPara(); closeList(); return }
    if ((m = line.match(/^(#{1,6})\s+(.*)$/))) { flushPara(); closeList(); const n = Math.min(m[1]!.length + 2, 6); out.push(`<h${n}>${inline(m[2]!)}</h${n}>`); return }
    if (/^\s*(-{3,}|\*{3,})\s*$/.test(line)) { flushPara(); closeList(); out.push('<hr>'); return }
    if ((m = line.match(/^\s*>\s?(.*)$/))) { flushPara(); closeList(); out.push(`<blockquote>${inline(m[1]!)}</blockquote>`); return }
    if ((m = line.match(/^\s*(?:[-*+]\s+)?\[([ xX])\](?:\s+(.*))?$/))) {
      flushPara(); openList('ul')
      const checked = m[1] !== ' '
      out.push(`<li class="task${checked ? ' done' : ''}"><input type="checkbox" data-line="${i}"${checked ? ' checked' : ''}> <span><span class="task-text">${inline(m[2] || '')}</span></span></li>`)
      return
    }
    if ((m = line.match(/^\s*[-*+]\s+(.*)$/))) { flushPara(); openList('ul'); out.push(`<li>${inline(m[1]!)}</li>`); return }
    if ((m = line.match(/^\s*\d+[.)]\s+(.*)$/))) { flushPara(); openList('ol'); out.push(`<li>${inline(m[1]!)}</li>`); return }
    closeList()
    para.push(line)
  })
  if (code !== null) out.push(`<pre><code>${escapeHtml((code as string[]).join('\n'))}</code></pre>`)
  if (math !== null) { const mm = math as { lines: string[]; wrap: (t: string) => string }; out.push(mm.wrap(escapeHtml(mm.lines.join('\n')))) }
  flushPara(); closeList()
  return out.join('')
}
/** The task on source line `i`, ticked or not */
export function toggleTask(src: string, i: number) {
  const lines = String(src || '').split('\n')
  lines[i] = (lines[i] ?? '').replace(/\[([ xX])\]/, (_, c: string) => (c === ' ' ? '[x]' : '[ ]'))
  return lines.join('\n')
}
