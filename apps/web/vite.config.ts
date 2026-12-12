import { existsSync, readdirSync, readFileSync, realpathSync, writeFileSync } from 'node:fs'
import { dirname } from 'node:path'
import { fileURLToPath } from 'node:url'
import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import corecatUi from '@corecat/ui/vite'
import { defineConfig } from 'vite'

// The version is the repository's one, in its root package.json (the web's, the extension's and the plugin's)
const version: string = JSON.parse(readFileSync(new URL('../../package.json', import.meta.url), 'utf8')).version
const page = (name: string) => new URL(`./${name}.html`, import.meta.url).pathname
const here = (path: string) => fileURLToPath(new URL(path, import.meta.url))

// What others wrote that's in the dashboard and the extension: each package they're made of, with its licence (as bibcat's and
// pdfcat's builds do), and the fonts corecat keeps. Written to THIRD_PARTY_NOTICES.txt at the root and public/licenses.txt.
type Package = { name: string; version: string; license?: string; dependencies?: Record<string, string> }
const notices = new Map<string, string>()
function note(dir: string, name: string) {
  let at = dir
  while (!existsSync(`${at}/node_modules/${name}/package.json`)) {
    if (dirname(at) === at) return
    at = dirname(at)
  }
  const there = realpathSync(`${at}/node_modules/${name}`), about = JSON.parse(readFileSync(`${there}/package.json`, 'utf8')) as Package, key = `${about.name} ${about.version}`
  if (notices.has(key)) return
  const texts = readdirSync(there, { withFileTypes: true }).filter((f) => f.isFile()).map((f) => f.name).filter((f) => /^(licen[cs]e|copying|notice)/i.test(f) && !/\.(js|ts|json)$/i.test(f)).map((f) => readFileSync(`${there}/${f}`, 'utf8').trim())
  // (corecat is the CSW Studio apps' own, under tabcat's licence: only what it's made of)
  notices.set(key, name.startsWith('@corecat/') ? '' : `${key}${about.license ? ` (${about.license})` : ''}\n\n${texts.join('\n\n')}`)
  for (const next of Object.keys(about.dependencies ?? {})) note(there, next)
}
for (const app of ['.', '../extension']) {
  for (const name of Object.keys((JSON.parse(readFileSync(here(`${app}/package.json`), 'utf8')) as Package).dependencies ?? {})) note(here(app), name)
}
const fonts = realpathSync(['.', '..', '../..'].map((up) => here(`${up}/node_modules/@corecat/ui`)).find((at) => existsSync(at))!) + '/src/fonts'
notices.set('fonts', [['archivo', 'Archivo: Latin letters'], ['pretendard', 'Pretendard: Korean']].map(([dir, what]) => `${what} (OFL-1.1)\n\n${readFileSync(`${fonts}/${dir}/OFL.txt`, 'utf8').trim()}`).join('\n\n'))
const told = `THIRD-PARTY NOTICES\n\ntabcat (the dashboard and the extension) is made with the software and data below, each under its own licence.\ntabcat's own licence is another: the GNU Affero General Public License, version 3 (the file LICENSE).\nThis file is written by the build (apps/web/vite.config.ts).\n\n${[...notices].sort(([a], [b]) => a.localeCompare(b)).flatMap(([, text]) => text || []).join(`\n\n${'-'.repeat(80)}\n\n`)}\n`
for (const to of [here('../../THIRD_PARTY_NOTICES.txt'), here('public/licenses.txt')]) if (!existsSync(to) || readFileSync(to, 'utf8') !== told) writeFileSync(to, told)

export default defineConfig({
  define: { __VERSION__: JSON.stringify(version) },
  // (relative: the site works wherever it's put. 404.html is the exception, shown at any address: its <base href="/"> sends its
  // files to the site's root)
  base: './',
  // (corecatUi first: React loaded once, the app's)
  plugins: [corecatUi(), react(), tailwindcss()],
  server: { port: 5175, strictPort: true },
  // The pages: the dashboard, the privacy policy, the page GitHub Pages shows for an address that isn't there, and the one the extension
  // opens once it's installed
  build: { rolldownOptions: { input: { index: page('index'), privacy: page('privacy'), '404': page('404'), welcome: page('welcome') } } },
})
