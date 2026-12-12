import { readFileSync } from 'node:fs'
import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import corecatUi from '@corecat/ui/vite'
import { defineConfig } from 'wxt'
import { familyHooks, familyManifest, SITE_PERMISSIONS } from '@corecat/extension/wxt'

// The version is the repository's one, in its root package.json
const version: string = JSON.parse(readFileSync(new URL('../../package.json', import.meta.url), 'utf8')).version
// (unpacked, built for development or the tests, or to install by hand: always the same ID, hfokoomgbkgbhioifhmcdgnkblnaidhl, as 1.2.0
// and on; the store's build has the store's own. Only the public half is kept: nothing is signed with it)
const devKey = readFileSync(new URL('./dev-key.pub', import.meta.url), 'utf8').trim()

export default defineConfig({
  zip: { artifactTemplate: 'tabcat-{{version}}-{{browser}}.zip' },
  // (corecatUi first: React loaded once, the extension's)
  vite: () => ({ plugins: [corecatUi(), react(), tailwindcss()] }),
  manifest: ({ mode }) => ({
    name: 'tabcat',
    version: version.replace(/-.*/, ''),
    description: '__MSG_extDescription__',
    default_locale: 'en',
    minimum_chrome_version: '123',
    icons: { 16: 'icon/16.png', 32: 'icon/32.png', 48: 'icon/48.png', 128: 'icon/128.png' },
    action: { default_title: 'tabcat', default_icon: { 16: 'icon/16.png', 32: 'icon/32.png' } },
    // (only what the browser has to do: the tabs (reading and moving them, and their tab groups), the menus, and a little kept: the
    // board's outline for the popup and what's saved until the dashboard takes it. No site's pages: the dashboard talks to the
    // extension itself, externally_connectable. A server's own site (another domain) the person allows one at a time, from allow.html:
    // `scripting` and that site as an optional host permission, for the connection script there (SITE_PERMISSIONS; nothing asked as
    // it's installed or updated))
    permissions: [...new Set(['tabs', 'tabGroups', 'contextMenus', 'storage', ...SITE_PERMISSIONS.permissions])],
    optional_host_permissions: SITE_PERMISSIONS.optional_host_permissions,
    // (a test build: the tests' own site (http://<name>.own.localhost) granted already, as corecat's tests do: a test can't click the
    // browser's own prompt)
    ...(mode === 'test' && { host_permissions: ['http://*.own.localhost/*'] }),
    commands: {
      _execute_action: { suggested_key: { default: 'Alt+Shift+C' }, description: '__MSG_cmdPopup__' },
      'open-dashboard': { suggested_key: { default: 'Ctrl+Shift+X', mac: 'Command+Shift+X' }, description: '__MSG_cmdDashboard__' },
      'save-tab': { suggested_key: { default: 'Alt+Shift+S' }, description: '__MSG_cmdSaveTab__' },
      'save-window': { suggested_key: { default: 'Alt+Shift+A' }, description: '__MSG_cmdSaveWindow__' },
    },
    ...familyManifest(mode, { webAccessible: ['allow.html'] }),
    // (built by hand for a dashboard somewhere else, WXT_DASHBOARD_URL (a server's own site at a tailnet address, say): that one is
    // allowed as any server's own site is, from its "Allow tabcat on this site" card)
    ...((mode === 'test' || mode === 'development' || mode === 'hand') && { key: devKey }),
  }),
  hooks: familyHooks('tabcat', version),
})
