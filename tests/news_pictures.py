"""The pictures of tabcat's "What's new" (apps/web/public/news), made from a made-up board: invented sites (*.example), names and an
account, icons drawn here, a test server and hub on this computer. Nothing real in them, and nothing asked outside (checked: any request
off this computer fails the run). 800×500, light, webp.
Build first (npm run build), then: env -u DISPLAY .venv/bin/python tests/news_pictures.py [2.3.0] (2.1.0's, or 2.3.0's: askcat in the
search box, a made-up askcat on the test server answering as written here)"""
import base64, io, pathlib, random, re, sys
from PIL import Image
sys.path[:0] = [str(pathlib.Path(__file__).parent / 'web'), str(pathlib.Path(__file__).parent / 'extension')]
from server import *

OUT = pathlib.Path(__file__).parent.parent / 'apps/web/public/news'; OUT.mkdir(parents=True, exist_ok=True)
REAL = re.compile(r'(?i)airlab|gh-desk|tailc|@|\.com\b|\.kr\b|github')
random.seed(7)

# ---------- a made-up world ----------
COLOURS = ['#7c3aed', '#0e7490', '#b45309', '#be123c', '#15803d', '#1d4ed8', '#a21caf', '#4d7c0f']
def icon(site):
    c = COLOURS[sum(map(ord, site)) % len(COLOURS)]
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><rect width="32" height="32" rx="8" fill="{c}"/><text x="16" y="22" font-family="Arial" font-size="17" font-weight="700" fill="#fff" text-anchor="middle">{site[0].upper()}</text></svg>'
    return 'data:image/svg+xml;base64,' + base64.b64encode(svg.encode()).decode()
n = [0]
def link(site, title):
    n[0] += 1
    return {'id': f'nl{n[0]}', 'type': 'link', 'url': f'https://{site}.example/{re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-") or n[0]}', 'name': title, 'icon': icon(site), 'description': '', 'createdAt': 1765000000000 + n[0]}
def group(i, name, symbol, colour, column, links, note=''):
    return {'id': i, 'type': 'group', 'name': name, 'symbol': symbol, 'color': colour, 'note': note, 'collapsed': False, 'column': column, 'items': links}
READING = [
    group('g-morning', 'Morning reads', '☕', 'blue', 0, [link('tidewater', 'Harbor ferry gets a night timetable'), link('quillpost', 'Why paper maps came back'), link('fernlight', 'A year of growing moss indoors'), link('orbitjunction', 'The comet that skipped a winter'), link('tidewater', 'Lantern festival moves to the pier')]),
    group('g-later', 'Read later', '🔖', 'purple', 1, [link('cobaltnotes', 'Keyboard shortcuts worth learning'), link('quillpost', 'Letters from a lighthouse keeper'), link('pebblepath', '산책하기 좋은 골목 열 곳'), link('fernlight', 'Seed swaps near you')]),
    group('g-papers', 'Long reads', '📚', 'green', 2, [link('orbitjunction', 'Sky charts for beginners'), link('cobaltnotes', 'Notes on writing plain words'), link('quillpost', 'The last typewriter repair shop')], note='Weekend list: one a day.'),
    group('g-podcasts', 'Listen', '🎧', 'orange', 3, [link('harborline', 'Tide Talk, episode 41'), link('fernlight', 'Garden hour: winter herbs'), link('orbitjunction', 'Night sky, live')]),
    group('g-ideas', 'Ideas', '💡', 'yellow', 0, [link('cobaltnotes', 'Board games to make at home'), link('pebblepath', 'Picnic spots by the river')]),
    group('g-local', 'Around town', '🗺️', 'cyan', 1, [link('tidewater', 'Market days this month'), link('harborline', 'Bike lanes on the east bank'), link('pebblepath', '동네 책방 지도')]),
]
WORLD = [
    {'id': 'w-home', 'type': 'workspace', 'name': 'Home', 'symbol': '🏠', 'description': '', 'categories': [
        {'id': 'c-reading', 'type': 'category', 'name': 'Reading', 'groups': READING},
        {'id': 'c-trips', 'type': 'category', 'name': 'Trips', 'groups': [group('g-island', 'Island weekend', '🏝️', 'cyan', 0, [link('harborline', 'Ferry times'), link('pebblepath', 'Coastal walk, 12 km')])]},
        {'id': 'c-kitchen', 'type': 'category', 'name': 'Kitchen', 'groups': [group('g-bread', 'Bread', '🍞', 'orange', 0, [link('maplerye', 'Rye loaf, slow and easy')])]},
        {'id': 'c-projects', 'type': 'category', 'name': 'Projects', 'groups': [group('g-shelf', 'Bookshelf', '🪚', '', 0, [link('cobaltnotes', 'Cutting list')])]},
    ]},
    {'id': 'w-work', 'type': 'workspace', 'name': 'Studio', 'symbol': '🎨', 'description': '', 'categories': [
        {'id': 'c-studio', 'type': 'category', 'name': 'This week', 'groups': [group('g-brief', 'Brief', '📝', 'blue', 0, [link('cobaltnotes', 'Poster sizes')])]}]},
]
LEFT = [  # (made while the dashboard was closed, in an earlier version: never sent)
    ('g-later', link('maplerye', 'Pumpkin soup in twenty minutes')), ('g-later', link('orbitjunction', 'Meteor shower, best nights')),
    ('g-island', link('pebblepath', 'Lighthouse open hours')), ('g-island', link('harborline', 'Bike hire at the pier')),
    ('g-bread', link('maplerye', 'Starter, day one')),
]
TRASHED = [('Old recipes', '🍲', 0.1), ('여행 준비', '🧳', 6), ('Summer reading list', '📖', 17), ('Moving boxes', '📦', 27.3), ('Gym plan', '🏃', 29.9)]

# ---------- pictures ----------
EXTRA = pathlib.Path(__file__).parent.parent / '.test/news'  # (pictures for other repos' news: outside git)

def picture(d, el, name, pad=36, out=None):
    """The element and a margin round it, widened to 16:10, at 800×500"""
    text = d.locator(el).inner_text(); assert not REAL.search(text), (name, REAL.search(text))
    b = d.locator(el).bounding_box(); vw, vh = d.viewport_size['width'], d.viewport_size['height']
    w = max(b['width'] + 2 * pad, (b['height'] + 2 * pad) * 1.6); h = w / 1.6
    if w > vw: w, h = vw, vw / 1.6
    x = min(max(0, b['x'] + b['width'] / 2 - w / 2), vw - w); y = min(max(0, b['y'] + b['height'] / 2 - h / 2), vh - h)
    im = Image.open(io.BytesIO(d.screenshot(clip={'x': x, 'y': y, 'width': w, 'height': h}))).convert('RGB').resize((800, 500), Image.LANCZOS)
    q = 86
    while True:
        buf = io.BytesIO(); im.save(buf, 'WEBP', quality=q, method=6)
        if buf.tell() < 150_000 or q < 40: break
        q -= 8
    (out or OUT).mkdir(parents=True, exist_ok=True); ((out or OUT) / name).write_bytes(buf.getvalue()); print(name, buf.tell(), 'bytes', flush=True)

outside = []
DISMISSED = re.search(r"const DISMISSED = '([^']+)'", (pathlib.Path(__file__).parent.parent / 'apps/web/src/ui/NoExtension.tsx').read_text()).group(1)
def fence(ctx):
    def go(route):
        host = re.match(r'^[a-z-]+://([^/:]+)', route.request.url)
        if route.request.url.startswith(('data:', 'blob:', 'chrome-extension://invalid')) or (host and re.fullmatch(r'127\.0\.0\.1|localhost|[\w.-]+\.localhost', host.group(1))): return route.continue_()
        outside.append(route.request.url); route.abort()
    ctx.route('**/*', go)
    ctx.add_init_script(f"localStorage.setItem({DISMISSED!r}, '1')")  # (the card offering the extension, put away: not what's shown)

FAULT = re.search(r'FAULT = """(.*?)"""', (pathlib.Path(__file__).parent / 'web/test_missed.py').read_text(), re.S).group(1)
# ---------- 2.3.0: askcat in tabcat (corecat's command window: the cat at the bottom right) ----------
LISTEN = [x['id'] for x in READING[3]['items']]
TIDY = 'Move the podcast episodes into Read later'
SAY = {'model': 'Local model',
       TIDY: {'text': 'The three episodes in *Listen* go to the end of *Read later*:', 'card': {'tool': 'move_tabs', 'args': {'ids': LISTEN, 'to': 'g-later'}, 'done': '\n\nDone: all three are in *Read later* now.'}}}

def pictures_230():
    srv = Server(ask=SAY).start()
    me = srv.user('mina'); seed(me, WORLD)
    serve(site='web'); serve_hub()
    try:
        with sync_playwright() as p:
            ctx, _, _ = launch(p, dashboard=False, extension=False); fence(ctx); use_hub(ctx)
            d = ctx.new_page(); d.set_viewport_size({'width': 1280, 'height': 800}); d.emulate_media(color_scheme='light'); d.errors = []; d.on('pageerror', lambda e: d.errors.append(str(e)))
            d.goto(URL); d.wait_for_selector('[data-ready]'); until(lambda: d.locator('#btn-account').count() == 1, 15)
            connect(d, None, 'mina'); assert until(lambda: sync_status(d) == 'synced', 20)
            until(lambda: d.locator('.tc-group[data-id="g-morning"]').count() == 1, 10)
            d.add_style_tag(content='[data-sonner-toaster] { display: none !important }')
            assert until(lambda: d.locator('[data-command-cat]').count() == 1, 15); d.mouse.move(700, 760); d.wait_for_timeout(1500)
            # 1: the window, about the category shown, with suggestions
            d.locator('[data-command-cat]').click(); d.locator('[data-command-box]').wait_for(); d.mouse.move(700, 760); d.wait_for_timeout(1000)
            picture(d, 'body', '2.3.0-ask.webp', pad=0)
            # 2: a change askcat asks for first, what it would move marked on the board
            d.locator('[data-command-field]').fill(TIDY); d.keyboard.press('Enter')
            assert until(lambda: d.locator('[data-ask-card]').count() == 1 and d.locator('.ask-marked').count() == 3, 15), d.locator('.ask-marked').count()
            d.mouse.move(700, 760); d.wait_for_timeout(1500)
            picture(d, 'body', '2.3.0-tools.webp', pad=0)
            # (for hubcat's What's new, not tabcat's: the change allowed and done, its Undo in the cat's bubble)
            d.locator('[data-ask-allow]').click()
            assert until(lambda: d.locator('[data-ask-undo]').count() >= 1, 15); d.mouse.move(700, 760); d.wait_for_timeout(1500)
            assert d.locator('.ask-marked').count() == 0
            picture(d, 'body', '1.8.0-undo.webp', pad=0, out=EXTRA)
            assert not d.errors, d.errors
            ctx.close()
        assert not outside, outside
        print('nothing asked outside this computer')
    finally:
        srv.stop()

if sys.argv[1:] == ['2.3.0']:
    pictures_230(); sys.exit()

srv = Server(dbcat=True).start()
me = srv.user('mina'); seed(me, WORLD)
serve(site='web'); serve_hub()
try:
    with sync_playwright() as p:
        ctx, _, _ = launch(p, dashboard=False, extension=False); fence(ctx); use_hub(ctx)
        d = ctx.new_page(); d.set_viewport_size({'width': 1120, 'height': 700}); d.emulate_media(color_scheme='light'); d.errors = []; d.on('pageerror', lambda e: d.errors.append(str(e)))
        d.goto(URL); d.wait_for_selector('[data-ready]'); until(lambda: d.locator('#btn-account').count() == 1, 15)
        connect(d, None, 'mina'); assert until(lambda: sync_status(d) == 'synced', 20)
        # 3: the board, signed in
        until(lambda: d.locator('.tc-group[data-id="g-morning"]').count() == 1, 10)
        d.set_viewport_size({'width': 1280, 'height': 800}); d.mouse.move(5, 795); d.wait_for_timeout(1500)  # (wide enough for all of them); d.wait_for_timeout(1500)
        picture(d, 'body', '2.1.0-board.webp', pad=0)
        d.set_viewport_size({'width': 1120, 'height': 700})
        # 2: an export saved in dbcat, the window on My files
        for _ in range(2):
            d.click('#side-settings'); d.wait_for_selector('#btn-export-drive'); d.click('#btn-export-drive'); d.wait_for_selector('#picker-ok'); d.click('#picker-ok')
            d.wait_for_selector('#drive-pick-name'); until(lambda: d.locator('#drive-pick-ok').is_enabled(), 8); d.click('#drive-pick-ok')
            if d.locator('#drive-pick-both').count() or until(lambda: d.locator('#drive-pick-both').is_visible(), 2): d.click('#drive-pick-both')
            until(lambda: d.locator('#drive-pick').count() == 0, 10)
            while d.locator('[role=dialog]').count(): d.keyboard.press('Escape'); d.wait_for_timeout(400)
        d.add_style_tag(content='[data-sonner-toaster] { display: none !important }')  # (the toasts of those two saves: not what's shown)
        d.click('#side-settings'); d.wait_for_selector('#btn-export-drive'); d.click('#btn-export-drive'); d.wait_for_selector('#picker-ok'); d.click('#picker-ok')
        d.wait_for_selector('#drive-pick-name'); d.wait_for_timeout(1200); d.mouse.move(5, 695)
        picture(d, '#drive-pick', '2.1.0-dbcat.webp')
        d.click('#drive-pick-cancel'); d.wait_for_timeout(400)
        while d.locator('[role=dialog]').count(): d.keyboard.press('Escape'); d.wait_for_timeout(400)
        d.close()
        # 1: what an earlier version left behind, found and listed
        f = ctx.new_page(); f.goto(URL + 'manifest.webmanifest'); f.evaluate(FAULT, [[list(x) for x in LEFT], [], None]); f.close()
        d = ctx.new_page(); d.set_viewport_size({'width': 1120, 'height': 700}); d.emulate_media(color_scheme='light'); d.goto(URL); d.wait_for_selector('[data-ready]')
        assert until(lambda: d.locator('#missed').is_visible(), 15); d.wait_for_timeout(900); d.mouse.move(5, 695)
        picture(d, '#missed', '2.1.0-sent.webp')
        ctx.close()
        # 4: the Trash, each saying how long it's kept still (a browser of its own, not connected)
        ctx, _, _ = launch(p, dashboard=False, extension=False); fence(ctx)
        d = ctx.new_page(); d.set_viewport_size({'width': 1120, 'height': 700}); d.emulate_media(color_scheme='light'); d.goto(URL); d.wait_for_selector('[data-ready]')
        d.evaluate("""([ws, gone]) => new Promise((ok) => { const r = indexedDB.open('tabcat'); r.onsuccess = () => { const s = r.result.transaction('kv', 'readwrite').objectStore('kv'); const q = s.get('doc')
          q.onsuccess = () => { const d = q.result; d.workspaces = ws
            d.trash = gone.map(([name, symbol, days], i) => ({ id: 't' + i, parentId: 'c-reading', index: 0, trail: [{ id: 'w-home', type: 'workspace', name: 'Home' }, { id: 'c-reading', type: 'category', name: 'Reading' }],
              node: { id: 'gone' + i, type: 'group', name, symbol, color: '', note: '', collapsed: false, column: 0, items: Array.from({ length: 2 + i * 2 }, (_, j) => ({ id: `gone${i}-${j}`, type: 'link', url: `https://pebblepath.example/${j}`, name: 'x', icon: '', description: '', createdAt: 1 })) },
              deletedAt: Date.now() - days * 864e5 - 6e4 }))
            s.put(d, 'doc'); s.delete('pristine'); s.transaction.oncomplete = () => ok() } } })""", [WORLD, TRASHED])
        d.reload(); d.wait_for_selector('[data-ready]'); d.click('#btn-trash'); d.wait_for_selector('#trash-list .trash-row'); d.wait_for_timeout(900); d.mouse.move(5, 695)
        picture(d, '#trash', '2.1.0-trash.webp')
        ctx.close()
    assert not outside, outside
    print('nothing asked outside this computer')
finally:
    srv.stop()
