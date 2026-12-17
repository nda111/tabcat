"""A shared workspace from someone who means harm: its notes, names, symbols and addresses carry markup, scripts, javascript: and data:
addresses, odd attributes, and math commands that make links or styles. None of it runs, none becomes an element or an attribute of the
page that it shouldn't, and opening the links runs nothing."""
import json, tempfile
from server import *

HIT = "localStorage.__hit=1"  # (wherever it ran: a window it opened has the same storage)
NOTES = [
    f'<script>{HIT}</script><img src=x onerror="{HIT}"><svg onload="{HIT}"><iframe srcdoc="<script>{HIT}</script>"></iframe>',
    f'[a](javascript:{HIT}) [b](JaVaScRiPt:{HIT}) [c](data:text/html,<script>{HIT}</script>) [d](vbscript:x) [e]( javascript:{HIT})',
    f'[f](https://example.com/"onmouseover="{HIT}) [g](https://example.com/\'onclick=\'{HIT}) https://example.com/"onfocus="{HIT}"autofocus="',
    f'`<img src=x onerror={HIT}>` **<b onclick={HIT}>x</b>** ~~<i>~~ _<u>_ \u00000\u0000 \u000099\u0000 [`"onclick="{HIT}`](https://example.com/`"x`)',
    f'```\n<img src=x onerror="{HIT}">\n```\n# <img src=x onerror="{HIT}">\n> <img src=x onerror="{HIT}">\n- [x] <img src=x onerror="{HIT}">\n- [ ](javascript:{HIT})\n1. <a href="javascript:{HIT}">x</a>',
    f'$\\href{{javascript:{HIT}}}{{x}}$ $\\style{{background:url(javascript:{HIT})}}{{y}}$ $\\class{{a" onclick="{HIT}}}{{z}}$ $\\cssId{{app}}{{w}}$ $\\require{{html}}\\href{{javascript:{HIT}}}{{v}}$',
    f'$$\\text{{<img src=x onerror="{HIT}">}}$$\n$\\unicode[x" onload="{HIT}]{{65}}$ $\\data{{a=b}}{{q}}$ $\\color{{red" onclick="{HIT}}}{{r}}$\n\\begin{{align}}<img src=x onerror="{HIT}">&=1\\end{{align}}',
]
bad = f'<img src=x onerror="{HIT}">'
LINKS = [L('j1', f'javascript:{HIT}', 'js'), L('j2', f' JAVASCRIPT:{HIT}', 'js2'), L('j3', f'data:text/html,<script>{HIT}</script>', 'data'), L('j4', f'java\nscript:{HIT}', 'nl'), L('j5', None, bad)]
LINKS[4]['icon'] = f'x" onerror="{HIT}'; LINKS[0]['icon'] = f'javascript:{HIT}'
groups = [{**G(f'n{i}', [L(f'x{i}')], i % 3), 'note': n} for i, n in enumerate(NOTES)] + [{**G('links', LINKS, 1), 'name': bad, 'color': f'red" onclick="{HIT}', 'symbol': 'data:image/svg+xml,' + f'<svg xmlns="http://www.w3.org/2000/svg" onload="{HIT}"><script>{HIT}</script></svg>'}]
EVIL = {**W('Evil', [{**C('Ec', groups), 'name': bad}]), 'name': bad, 'description': bad, 'symbol': f'"><img src=x onerror={HIT}>'}

srv = Server().start()
boss = srv.user('boss'); seed(boss, [W('Home', [C('General', [G('Inbox', [L('h1')])])])])
ann = srv.user('ann')
share = ann.post('/api/tabcat/sync/shares', json={'root': 'Evil', 'body': {'workspaces': [EVIL], 'trash': [], 'look': {}}}).json()['id']
ann.post(f'/api/tabcat/shares/{share}/invites', json={'username': 'boss', 'role': 'editor'}).raise_for_status()
mid = until(lambda: next((m['id'] for m in boss.get('/api/tabcat/mail').json()['mail'] if m['kind'] == 'invite' and m['answer'] is None), None), 10)
boss.post(f'/api/tabcat/mail/{mid}/answer', json={'accept': True}).raise_for_status()
serve(site='web'); serve_hub()
try:
    with sync_playwright() as p:
        ctx, _, _ = launch(p, dashboard=False, extension=False, mouse=True); use_hub(ctx)
        opened = []
        d = ctx.new_page(); d.set_viewport_size({'width': 1500, 'height': 1400}); d.errors = []; d.on('pageerror', lambda e: d.errors.append(str(e)))
        dialogs = []; d.on('dialog', lambda x: (dialogs.append(x.message), x.dismiss()))
        d.goto(URL); d.wait_for_selector('[data-ready]'); until(lambda: d.locator('#btn-account').count() == 1, 15)
        connect(d, None, 'boss'); until(lambda: sync_status(d) == 'synced', 20)
        hit = lambda: d.evaluate('+(localStorage.__hit ?? 0)')
        d.locator('#ws-list .ws-item').filter(has_text='<img').first.click()
        check(until(lambda: d.locator('#board .note').count() == len(NOTES), 10), f"the shared workspace open, its notes drawn ({d.locator('#board .note').count()})")
        until(lambda: d.locator('#board .math mjx-container').count() > 3, 15); d.wait_for_timeout(1500)
        LOOK = """() => { const out = []
          const tags = new Set(['P','BR','STRONG','EM','DEL','CODE','PRE','UL','OL','LI','INPUT','SPAN','A','HR','H3','H4','H5','H6','BLOCKQUOTE','DIV'])
          for (const n of document.querySelectorAll('#board .note')) for (const e of n.querySelectorAll('*')) {
            if (!e.closest('mjx-container') && !tags.has(e.tagName)) out.push('element ' + e.tagName)
            if (['script', 'iframe', 'foreignobject', 'object', 'embed', 'use'].includes(e.localName.toLowerCase()) && e.localName !== 'use') out.push('element ' + e.localName)
            for (const a of e.attributes) {
              if (/^on/i.test(a.name)) out.push(e.tagName + ' ' + a.name)
              if (/href|src|action/i.test(a.localName) && !/^(https?:|mailto:|#)/i.test(a.value.trim())) out.push(e.tagName + ' ' + a.name + '=' + a.value)
              if (a.name === 'style' && /url|javascript/i.test(a.value)) out.push(e.tagName + ' style=' + a.value)
            }
          }
          for (const e of document.querySelectorAll('*')) for (const a of e.attributes) if (/^on/i.test(a.name)) out.push('page: ' + e.tagName + ' ' + a.name)
          if (document.querySelectorAll('#app').length !== 1) out.push('a second #app')
          return out }"""
        got = d.evaluate(LOOK)
        check(got == [], f'nothing in the notes, or the page, but what notes are made of ({got[:8]})')
        links = d.evaluate("[...document.querySelectorAll('#board .note a')].map((a) => [a.protocol, a.rel, a.target])")
        check(links and all(x[0] in ('https:', 'http:', 'mailto:') and 'noopener' in x[1] for x in links), f'their links: the web only, and the page opened can\'t reach back ({links})')
        check(hit() == 0 and not dialogs, f'nothing ran as they were drawn ({hit()})')
        # moved over, focused, pressed
        for a in d.locator('#board .note a').all(): a.hover(); a.evaluate('(e) => e.focus()')
        for e in d.locator('#board .tc-group[data-id="links"] .link-row').all(): e.hover(); d.wait_for_timeout(500)
        check(hit() == 0 and d.evaluate(LOOK) == [], 'nor hovered over, their tooltips shown')
        # the links, opened: click, middle button, all at once
        seen = []; ctx.on('page', lambda x: seen.append(x))
        d.evaluate("() => { window.asked = []; const o = window.open; window.open = (...a) => { window.asked.push(String(a[0])); return o.apply(window, a) } }")
        d.locator('#board .item[data-id="x0"] .link-row').click(); check(until(lambda: len(seen) == 1, 5), '(a link of the web\'s opens)')
        for i in ('j1', 'j2', 'j3', 'j4'):
            for how in ({}, {'button': 'middle'}, {'modifiers': ['Control']}):
                d.locator(f'#board .item[data-id="{i}"] .link-row').click(**how); d.wait_for_timeout(150)
        d.wait_for_timeout(800)
        pages = [x.url for x in ctx.pages]
        check(hit() == 0 and d.url.startswith(URL) and not any(u.startswith(('data:', 'javascript:')) for u in pages), f'addresses that aren\'t the web\'s, opened: nothing runs, the dashboard stays ({hit()}, {pages[:6]})')
        check(d.evaluate('window.asked.length') == 1 and until(lambda: d.get_by_text('Not opened:').count() >= 1, 3), f"none of them asked of the browser, and said so ({d.evaluate('window.asked')})")
        d.locator('#board .tc-group[data-id="links"] [aria-label="Open all"]').click(); d.wait_for_timeout(800)
        check(hit() == 0 and d.evaluate('window.asked').__len__() == 2 and len(seen) == 2, f"Open all: the one page among them, no more ({d.evaluate('window.asked')})")
        check(not d.evaluate("[...document.querySelectorAll('#board a.link-row')].some((a) => /^(javascript|data|vbscript):/.test(a.protocol))"), 'nor in the rows\' own addresses')
        for i in ('j1', 'j4'): d.locator(f'#board .item[data-id="{i}"] .link-row').focus(); d.keyboard.press('Enter'); d.wait_for_timeout(200)
        check(hit() == 0, 'nor by the keyboard')
        print('  asked to open:', d.evaluate('window.asked'), '| pages', [x.url for x in seen])
        for x in seen: x.close()
        # the menu's Open all, the search, the Trash, the share dialog: names are text in each
        d.bring_to_front(); d.keyboard.press('Escape'); d.wait_for_timeout(300)
        d.locator('#board .tc-group[data-id="links"] .group-head').click(button='right'); d.wait_for_timeout(400); d.keyboard.press('Escape'); d.wait_for_timeout(300)
        d.keyboard.press('Control+f'); d.wait_for_timeout(400); d.keyboard.type('img'); d.wait_for_timeout(800)
        check(hit() == 0 and d.evaluate(LOOK) == [], 'nor in the menu and the search'); d.keyboard.press('Escape'); d.keyboard.press('Escape'); d.wait_for_timeout(400)
        d.click('#btn-mail'); d.wait_for_timeout(800); check(hit() == 0, 'nor in the Mailbox, where the workspace is named'); d.keyboard.press('Escape'); d.wait_for_timeout(400)
        # a note written anew, and drawn again
        d.locator('#board .tc-group[data-id="n0"] .note').click(position={'x': 5, 'y': 5}); d.wait_for_timeout(400); d.keyboard.press('End'); d.keyboard.type(' more'); d.keyboard.press('Control+Enter'); d.wait_for_timeout(900)
        check(hit() == 0 and d.evaluate(LOOK) == [], 'nor written and drawn again')
        d.screenshot(path=str(SHOTS / 'hostile-share.png'))
        check(not d.errors, f'no page errors ({d.errors})')
        ctx.close()

        # ---------- the person's own: written, dropped, imported, saved by the extension; the installed app, a phone ----------
        BM = f'javascript:{HIT}'
        ctx, sw, _ = launch(p, dashboard=False)
        d = dashboard(ctx, sw, [W('Home', [C('General', [G('Inbox', [])])])])
        sw.evaluate("(u) => chrome.storage.local.set({ 'tabcat:outbox': [{ id: 'o1', at: 1, kind: 'save', to: 'Inbox', tabs: [{ url: u, title: 'saved', icon: '' }] }] })", BM)
        until(lambda: BM in json.dumps(doc(d)), 5)
        d.evaluate("""(u) => { const dt = new DataTransfer(); dt.setData('text/uri-list', u); const to = document.querySelector('.tc-group[data-id="Inbox"] .group-body, .tc-group[data-id="Inbox"]'); const b = to.getBoundingClientRect()
          for (const t of ['dragenter', 'dragover', 'drop']) to.dispatchEvent(new DragEvent(t, { bubbles: true, cancelable: true, dataTransfer: dt, clientX: b.x + 20, clientY: b.y + 10 })) }""", BM + ';2')
        f = tempfile.mktemp(suffix='.json'); open(f, 'w').write(json.dumps({'app': 'tabcat', 'kind': 'data', 'version': 1, 'workspaces': [W('Imp', [C('Ic', [G('Ig', [L('i1', BM + ';3', 'imported')])])])]}))
        d.click('#side-settings'); d.wait_for_timeout(500); d.set_input_files('#import-file', f); d.wait_for_timeout(900); d.locator('[data-slot=dialog-content]').last.get_by_role('button', name='Import').last.click(); d.wait_for_timeout(1200)
        mine = doc(d)['workspaces']; have = [x for x in (BM, BM + ';2', BM + ';3') if json.dumps(x) in json.dumps(mine)]
        check(len(have) == 3, f'(kept as they were: saved by the extension, dropped, imported: {len(have)} of 3)')
        ctx.close()
        for how in ('a computer', 'the installed app', 'a phone'):
            ctx, _, _ = launch(p, dashboard=False, extension=False)
            if how == 'the installed app': ctx.add_init_script("(() => { const m = window.matchMedia.bind(window); window.matchMedia = (q) => m(q.includes('display-mode: standalone') ? 'all' : q) })()")
            d = ctx.new_page(); d.goto(URL); d.wait_for_selector('[data-ready]'); d.wait_for_timeout(600)
            d.evaluate("""(ws) => new Promise((ok) => { const r = indexedDB.open('tabcat'); r.onsuccess = () => { const t = r.result.transaction('kv', 'readwrite'), s = t.objectStore('kv'), q = s.get('doc')
              q.onsuccess = () => { s.put({ ...q.result, workspaces: ws }, 'doc'); s.delete('pristine') }; t.oncomplete = ok } })""", mine)
            d.reload(); d.wait_for_selector('[data-ready]'); d.wait_for_timeout(600)
            if how == 'the installed app': check(d.evaluate("matchMedia('(display-mode: standalone)').matches"), '(as the installed app: it believes so)')
            if how == 'a phone': d.set_viewport_size({'width': 390, 'height': 844}); d.wait_for_timeout(600)
            if how == 'a computer':  # (one written by hand, in the editor)
                d.locator('.tc-group[data-id="Inbox"] [aria-label="Add a link"]').click(); d.wait_for_timeout(500); d.fill('#editor input[name=url]', BM + ';4'); d.wait_for_timeout(200)
                d.locator('#editor').get_by_role('button', name='Save', exact=True).click()
                check(until(lambda: json.dumps(BM + ';4') in json.dumps(doc(d)), 5) and until(lambda: d.locator('#editor').count() == 0, 5), '(one written in the editor: kept)'); d.wait_for_timeout(500)
            n = 0
            for ws in ('Home', 'Imp'):
                if how == 'a phone': d.click('#topbar .panel-toggle'); d.wait_for_timeout(700)
                d.locator('#ws-list .ws-item').filter(has_text=ws).first.click(); d.wait_for_timeout(900)
                for e in d.locator('#board .link-row').all(): e.click(); n += 1; d.wait_for_timeout(250)
            words = d.locator('[data-sonner-toast]').first.inner_text() if d.locator('[data-sonner-toast]').count() else ''
            check(n == (4 if how == 'a computer' else 3) and d.evaluate('+(localStorage.__hit ?? 0)') == 0 and len(ctx.pages) <= 2, f'on {how}, the person\'s own {n} opened: none ran')
            check("this link’s address is a script" in words, f'and says why ({words!r})')
            if how == 'a phone': d.screenshot(path=str(SHOTS / 'not-opened-phone.png'))
            ctx.close()
finally:
    srv.stop()
done()
