"""Switching account, then Esc on the server's page (back to the dashboard): the account dialog was gone at once as the page went, so
nothing of it is there to move as the browser shows the page again as it was left (the back/forward cache, which Playwright turns off
by default: on here, and the extension left out, whose messaging keeps a page out of it). Before, the dialog came back grown and shrank
before the person's eyes."""
import json, tempfile
from server import *
import harness as H  # (on the path once common is in)

BOSS = [W('BossHome', [C('General', [G('Inbox', [L('b1')], 0)])])]
srv = Server().start()
boss = srv.user('boss'); seed(boss, BOSS)
serve(site='web'); serve_hub()
LOOK = """() => ({ dialogs: document.querySelectorAll('[role=dialog], [data-slot=dialog-overlay]').length,
  moving: document.getAnimations().map((a) => a.effect?.target?.closest?.('[role=dialog]') ? 'dialog' : '').filter(Boolean).length })"""
try:
    with sync_playwright() as p:
        ctx = p.chromium.launch_persistent_context(tempfile.mkdtemp(), headless=False, env=H._ENV, executable_path=str(H.CHROMES[-1]) if H.CHROMES else None,
            ignore_default_args=['--disable-back-forward-cache'], args=['--headless=new'])
        use_hub(ctx)
        d = dashboard(ctx, None, [])
        check(until(lambda: d.locator('#btn-account').count() == 1, 15), 'the hub there')
        connect(d, None, 'boss')
        check(until(lambda: sync_status(d) == 'synced', 20), 'connected as boss')
        d.evaluate("addEventListener('pageshow', (e) => { window.__restored = e.persisted })")
        d.click('#btn-account'); d.wait_for_selector('#account-switch', state='visible'); d.wait_for_timeout(400)
        d.click('#account-switch')
        d.wait_for_url(lambda u: u.startswith(SRV), timeout=15000)
        d.wait_for_selector('#choose:not([hidden]), #pick', timeout=15000); d.wait_for_timeout(600)
        d.keyboard.press('Escape')
        check(until(lambda: d.evaluate('location.href').startswith(URL), 10), 'Esc on the server\'s page: back to the dashboard')
        seen = [d.evaluate(LOOK) for _ in range(8) if not d.wait_for_timeout(40)]
        check(d.evaluate('window.__restored') is True, 'shown again as it was left (the back/forward cache)')
        check(all(s['dialogs'] == 0 and s['moving'] == 0 for s in seen), f'no account dialog there, nothing of it moving ({seen})')
        check(sync_status(d) == 'synced' or until(lambda: sync_status(d) == 'synced', 10), 'still boss, synced')
        ctx.close()
finally:
    srv.stop()
done()
