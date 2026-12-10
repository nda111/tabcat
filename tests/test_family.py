# The CSW Studio family's apps (lib/family.js, lib/linked.js; the same protocol as pdfcat's extension): at *.ghyeok.com
# they ask the extension what it is and what it does; anywhere, only that it's there (hello.json). One on a server of
# one's own is linked once (link.html, or the Linked addresses page), then asked through bridge.js; another port of it
# isn't. The Linked addresses page: typed in, found through the servers linked (/.well-known/csw-studio.json), ignored,
# unlinked; the tabcat server connected to among them; more than five rows scroll, with a bar of their own.
import json, os
from harness import *
from harness import ROOT

version = json.load(open(os.path.join(ROOT, 'manifest.json')))['version']
check(json.load(open(os.path.join(ROOT, 'hello.json'))) == {'app': 'tabcat', 'version': version, 'protocol': 1, 'caps': ['hello']},
      "hello.json in the repository: the manifest's version (tools/release.py writes it in the packages anyway)")

serve()
with sync_playwright() as p:
    # (a server of one's own, mine.example, allowed already: the browser's question can't be answered in a test)
    ctx, sw = launch(p, manifest={'host_permissions': ['https://mine.example/*']})
    ext_id = sw.url.split('/')[2]
    ask = "([id, m]) => new Promise((done) => chrome.runtime.sendMessage(id, m, done))"
    page = lambda body='<h1>cat</h1>': (lambda r: r.fulfill(content_type='text/html', body=body))
    for host in ('https://pdfcat.ghyeok.com', 'https://other.example'):
        ctx.route(f'{host}/**', page())

    # at *.ghyeok.com: straight to it
    fam = ctx.new_page(); fam.goto('https://pdfcat.ghyeok.com/')
    said = fam.evaluate(ask, [ext_id, {'type': 'hello'}])
    check(said == {'app': 'tabcat', 'version': version, 'protocol': 1, 'caps': ['hello']}, f'*.ghyeok.com: hello, what it is and does ({said})')
    said = fam.evaluate(ask, [ext_id, {'type': 'meow'}])
    check(said == {'ok': False, 'reason': 'unknown'}, f'what it does not do: unknown ({said})')
    fam.goto(URL)
    check(fam.evaluate('() => typeof globalThis.chrome?.runtime?.sendMessage') == 'undefined', 'a page on this computer (localhost): no messages to it')
    # anywhere else: no messages, only hello.json
    fam.goto('https://other.example/')
    check(fam.evaluate('() => typeof globalThis.chrome?.runtime?.sendMessage') == 'undefined', 'another site: no messages to it')
    said = fam.evaluate("id => fetch(`chrome-extension://${id}/hello.json`).then((r) => r.json())", ext_id)
    check(said == {'app': 'tabcat', 'version': version, 'protocol': 1, 'caps': ['hello']}, f'hello.json, read from anywhere ({said})')
    fam.close()

    # an app of the family on a server of one's own: linked once, then asked through the bridge; another port isn't linked
    via = """m => new Promise((done) => { const id = Math.random(); addEventListener('message', (e) => { if (e.data?.source === 'csw-family' && e.data.from === 'tabcat' && e.data.id === id) done(e.data.answer) }); postMessage({ source: 'csw-family', to: 'tabcat', id, message: m }, location.origin); setTimeout(() => done(null), 3000) })"""
    ctx.route('https://mine.example*/**', page('<h1>my cat</h1>'))
    mine = ctx.new_page(); mine.goto('https://mine.example/')
    check(mine.evaluate(via, {'type': 'hello'}) is None, 'not linked yet: nothing answers')
    linker = ctx.new_page(); linker.goto(f'chrome-extension://{ext_id}/link.html?origin=https://mine.example')
    check(until(lambda: linker.inner_text('#origin') == 'https://mine.example'), 'the window to link it: which address')
    with linker.expect_event('close'): linker.click('#go')
    mine.add_init_script("window.heard = []; addEventListener('message', (e) => e.data?.source === 'csw-family' && heard.push(e.data.type ?? 'answer'))")
    mine.reload(); mine.wait_for_function('heard.includes("here")')
    said = mine.evaluate(via, {'type': 'hello'})
    check(said == {'app': 'tabcat', 'version': version, 'protocol': 1, 'caps': ['hello']}, f'linked: the bridge says it is there, and hello is answered through it ({said})')
    check(mine.evaluate(via, {'type': 'meow'}) == {'ok': False, 'reason': 'unknown'}, 'through it as straight: unknown')
    mine.goto('https://mine.example:8443/')
    said = mine.evaluate(via, {'type': 'hello'})
    check(said == {'ok': False, 'reason': 'origin'}, f'another port of it, not linked: not answered ({said})')

    # the Linked addresses page: undone there, the bridge gone
    lp = ctx.new_page(); lp.goto(f'chrome-extension://{ext_id}/linked.html')
    row = lp.locator('#linked li')
    check(until(lambda: row.count() == 1) and 'https://mine.example' in row.first.inner_text(), 'listed there')
    row.first.get_by_role('button').click()
    check(until(lambda: lp.locator('#linked .box').is_hidden()), 'unlinked: out of the list')
    mine.goto('https://mine.example/')
    check(mine.evaluate(via, {'type': 'hello'}) is None, 'and no bridge there any more')
    # linked by its address; what's no address is told
    box = lp.locator('#linked input'), lp.locator('#linked form .btn.primary')
    box[0].fill('ghyeok'); box[1].click()
    check(until(lambda: lp.is_visible('#linked .wrong')), 'not an address: said so')
    box[0].fill('https://mine.example/some/page'); box[1].click()
    check(until(lambda: row.count() == 1 and 'https://mine.example' in row.first.inner_text()) and lp.is_hidden('#linked .wrong') and box[0].input_value() == '', 'an address: its site linked, the box emptied')
    # found through it: the apps its computer says it has, first, to be linked or ignored; what's ignored isn't found again
    ctx.route('https://mine.example/.well-known/csw-studio.json', lambda r: r.fulfill(content_type='application/json', headers={'Access-Control-Allow-Origin': '*'},
              body=json.dumps({'apps': [{'app': 'bibcat', 'port': 10002}, {'app': 'pdfcat', 'address': 'https://other.example'}, {'app': 'pdfcat-web', 'address': 'https://pdfcat.ghyeok.com'}]})))
    lp.click('#find')
    check(until(lambda: row.count() == 3) and 'bibcat' in row.nth(0).inner_text() and 'https://mine.example:10002' in row.nth(0).inner_text()
          and 'pdfcat' in row.nth(1).inner_text() and 'https://mine.example' in row.nth(2).inner_text(),
          f'found: first, *.ghyeok.com not among them ({[row.nth(i).inner_text() for i in range(row.count())]})')
    row.nth(1).get_by_role('button', name='Ignore').click()
    check(until(lambda: row.count() == 2), 'ignored: out')
    lp.click('#find'); lp.wait_for_function("!document.querySelector('#find').disabled"); settle(lp)
    check(row.count() == 2, 'and not found again')
    row.first.get_by_role('button', name='Link').click()
    check(until(lambda: lp.locator('#linked li[data-found]').count() == 0 and row.count() == 2), 'found, linked: among the linked')
    # the tabcat server connected to: among them, not to unlink here (disconnect from the toolbar button's menu)
    sw.evaluate("chrome.storage.local.get('tabcat:settings').then((r) => chrome.storage.local.set({ 'tabcat:settings': { ...r['tabcat:settings'], server: 'https://desk.example' } }))")
    srv = lp.locator('#linked li[data-key="server https://desk.example"]')
    check(until(lambda: srv.count() == 1) and srv.locator('button').count() == 0 and srv.locator('.tag').is_visible(), 'the server connected to: listed, marked, no Unlink')
    # more than five: the list stops growing and scrolls, with a bar of its own
    for port in range(2, 7):
        box[0].fill(f'https://mine.example:{port}'); box[1].click(); lp.wait_for_timeout(150)
    listed = lp.locator('#linked ul')
    check(until(lambda: row.count() == 8) and until(lambda: listed.evaluate('e => e.clientHeight') == 5 * 44) and listed.evaluate('e => e.scrollHeight > e.clientHeight'),
          f'eight: five shown, the rest scrolled to ({listed.evaluate("e => e.clientHeight")})')
    listed.evaluate('e => e.scrollTop = 100')
    check(until(lambda: lp.get_attribute('#linked .thumb', 'data-shown') == 'true'), 'scrolled: its bar shows')
    check(until(lambda: lp.get_attribute('#linked .thumb', 'data-shown') is None, 3), 'and goes again')
    lp.close(); mine.close()
    # what isn't to be linked: *.ghyeok.com, which needs it not, and what's no web page
    for wrong in ('https://pdfcat.ghyeok.com', 'javascript:alert(1)'):
        linker = ctx.new_page(); linker.goto(f'chrome-extension://{ext_id}/link.html?origin={wrong}')
        check(until(lambda: linker.is_hidden('#go')), f'{wrong}: nothing to link')
        linker.close()
    ctx.close()
    # (localhost only where the manifest is changed to list it, working on the apps: answered then)
    ctx, sw = launch(p, manifest={'externally_connectable': {'matches': ['https://*.ghyeok.com/*', 'http://localhost/*']}})
    dev = ctx.new_page(); dev.goto(URL); said = dev.evaluate(ask, [sw.url.split('/')[2], {'type': 'hello'}])
    check(said and said['app'] == 'tabcat', f'listed for working on the apps: localhost answered ({said})')
    ctx.close()
done()
