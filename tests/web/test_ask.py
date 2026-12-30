"""askcat in tabcat (ui/Ask.tsx; corecat 1.13's command window): with askcat on the server, askcat's cat sits at the bottom right holding
tabcat's cards, a while after the account's data synced; Ctrl+K (or the cat) opens its box about the category shown, the workspace or the
whole board, asked as tabcat with that scope; the search's results end with "Ask askcat about these", opening it about the links found.
With no askcat, no cat and no such row."""
from server import *

WS = [W('Home', [C('General', [G('Inbox', [L('h1', 'https://docs.python.org/', 'Python docs'), L('h2', 'https://news.example/', 'News')], 0),
                               G('Reading', [F('f1', [L('r1', 'https://python.org/', 'Python')])], 1)])])]
shot = lambda page, name: page.screenshot(path=str(SHOTS / name))
asked = lambda c: c.get('/api/toolcall/asked').json()['asked']

def run(ask):
    srv = Server(ask=ask).start()
    boss = srv.user('boss')
    try:
        with sync_playwright() as p:
            ctx, sw, _ = launch(p, dashboard=False); use_hub(ctx)
            d = dashboard(ctx, sw, WS)
            connect(d, sw, 'boss')
            until(lambda: sync_status(d) == 'synced', 20)
            cat = d.locator('[data-command-cat]')
            if not ask:
                d.wait_for_timeout(5000)
                d.keyboard.press('Control+f'); d.wait_for_selector('.search-dock.open'); d.keyboard.type('python'); d.wait_for_timeout(500)
                check(cat.count() == 0 and d.locator('.search-ask').count() == 0, 'no askcat on the server: no cat, nothing to ask in the search')
                return
            check(until(lambda: cat.count() == 1, 10), "askcat on the server: its cat, a while after the data synced")
            d.wait_for_timeout(1500); shot(d, 'ask-cat.png')  # (its coming in done)
            b, vw = d.locator('svg.corecat-cat').first.bounding_box(), d.viewport_size
            check(b['width'] > 40 and b['x'] + b['width'] > vw['width'] - 60 and b['y'] + b['height'] > vw['height'] - 60 and d.locator('[data-cat-item="paws"]').count() == 1,
                  f"at the bottom right, holding tabcat's cards ({b})")
            d.mouse.click(5, 300); d.keyboard.press('Control+k')
            box = d.locator('[data-command-box]')
            check(until(lambda: box.count() == 1, 5), 'Ctrl+K: its box')
            chips = d.locator('[data-command-scope]')
            check([chips.nth(i).inner_text().strip() for i in range(chips.count())] == ['General · Home', 'Home', 'Your whole board']
                  and chips.first.get_attribute('aria-checked') == 'true', "about the category shown first, then the workspace, the whole board")
            check(d.locator('[data-command-suggestion]').count() == 3, 'three suggestions for it')
            shot(d, 'ask-window.png')
            d.locator('[data-command-field]').fill('Sum up')
            d.keyboard.press('Enter')
            check(until(lambda: len(asked(boss)) == 1, 10), 'asked')
            a = asked(boss)[-1]
            check(a['app'] == 'tabcat' and a['prompt'] == 'Sum up' and [{k: v for k, v in x.items() if v != []} for x in a['context']] == [{'kind': 'scope', 'of': 'place', 'label': 'General · Home', 'ref': 'General'}],
                  f'as tabcat, about the category shown, by its id ({a})')
            check(until(lambda: box.count() == 1 and 'About 0 tabs' in box.inner_text(), 10), 'the answer, in its box again')
            d.keyboard.press('Escape')
            check(until(lambda: box.count() == 0, 5), 'Esc: shut')
            d.keyboard.press('Control+f'); d.wait_for_selector('.search-dock.open')
            d.keyboard.type('x'); d.keyboard.press('Control+k')
            check(until(lambda: box.count() == 1, 5), "Ctrl+K from a field (the search's) too: shortcutIn fields")
            d.keyboard.press('Escape')
            check(until(lambda: box.count() == 0, 5), 'shut again')
            d.keyboard.press('Escape')
            until(lambda: d.locator('.search-dock.open').count() == 0, 5)
            d.keyboard.press('Control+f'); d.wait_for_selector('.search-dock.open')
            d.keyboard.press('Control+a'); d.keyboard.type('python')
            row = d.locator('.search-ask')
            check(until(lambda: row.count() == 1, 5) and row.inner_text().strip() == 'Ask askcat about these', "the search's results: Ask askcat about these")
            check('rgb(74, 114, 216)' == row.evaluate('e => getComputedStyle(e).color'), "in askcat's colour, not tabcat's")
            row.click()
            check(until(lambda: box.count() == 1, 5) and d.locator('.search-dock.open').count() == 0, 'pressed: the search shut, the box open')
            check(until(lambda: chips.count() > 0 and chips.first.inner_text().strip() == '2 tabs found for “python”', 5), f"about the links found ({chips.first.inner_text() if chips.count() else ''})")
            # (the same chat goes on: the new scope goes with its next question, corecat 1.13.0-dev.2)
            d.locator('[data-command-field]').fill('Which are docs?')
            d.keyboard.press('Enter')
            check(until(lambda: len(asked(boss)) == 2, 10), 'asked again')
            c = (asked(boss)[-1]['context'] or [{}])[0]
            check(c['of'] == 'picked' and [x['id'] for x in c['items']] == ['h1', 'r1'], f'with the links found, by id ({c})')
            check(not d.errors, f'no page errors ({d.errors})')
    finally:
        srv.stop()

serve(site='web')
serve_hub()
run(True)
run(False)
done()
