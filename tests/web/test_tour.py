"""The tour (D8): offered once on the starter board (a toast, that blocks nothing; not on 1.x's data taken over); started from the offer
or Help (Help makes way); its steps in order, each lighting its part (a part not on the page left out), the card on screen; Back, Next,
Space, →, ←, Skip, Esc, Done. (1.x's test_tour.py)"""
from common import *

serve(site='web')
with sync_playwright() as p:
    ctx, sw, _ = launch(p, dashboard=False)
    # the first time, on the starter board: offered
    d = dashboard(ctx, None, None)
    offer = d.locator('[data-sonner-toast]:has-text("Take a quick tour")')
    check(until(lambda: offer.count() == 1, 5), 'the first time: a tour offered (a toast)')
    check(d.locator('[role=dialog]').count() == 0, 'not a dialog: nothing waits on it')
    offer.get_by_role('button', name='Take the tour').click()
    tour = d.locator('#tour')
    prog = d.locator('.tour-progress')
    check(until(lambda: tour.is_visible()) and prog.get_attribute('aria-valuenow') == '1', 'Take the tour: it starts at step 1')
    n = int(prog.get_attribute('aria-valuemax'))
    steps = []
    for i in range(n):
        until(lambda: prog.get_attribute('aria-valuenow') == str(i + 1))
        d.wait_for_timeout(450)  # (the spot and the card glide there)
        spot = d.locator('.tour-spot').bounding_box()
        card = d.locator('.tour-card').bounding_box()
        steps.append({'title': d.locator(f'.tour-body[data-step="{i}"] h4').inner_text().strip(), 'lit': spot['width'] > 0,
                      'card': card['x'] >= 0 and card['y'] >= 0 and card['x'] + card['width'] <= 1300 and card['y'] + card['height'] <= 800,
                      'over': spot['width'] > 0 and spot['x'] < card['x'] + card['width'] and card['x'] < spot['x'] + spot['width'] and spot['y'] < card['y'] + card['height'] and card['y'] < spot['y'] + spot['height'],
                      'key': d.locator(f'.tour-body[data-step="{i}"] .tour-key').inner_text(),
                      'icons': d.locator(f'.tour-body[data-step="{i}"] .tour-icon').count()})
        if i < n - 1: d.click('#tour-next')
    titles = [s['title'] for s in steps]
    want = ['Hello', 'Workspaces', 'Open tabs', 'Categories', 'Groups', 'Search', 'Install app', 'Settings and help', 'Tour', 'Always at hand', "Let’s get along. 😸"]
    present = [t for t in want if t in titles]
    check(titles == present and {'Hello', 'Workspaces', 'Categories', 'Groups', 'Settings and help', 'Tour', 'Always at hand'} <= set(titles),
          f'the steps, in order (a part not on the page left out) {titles}')
    lit = {s['title']: s['lit'] for s in steps}
    check(not lit['Hello'] and not lit['Always at hand'] and lit['Workspaces'] and lit['Groups'] and lit['Settings and help'], f'each step lights its part (the welcome, shortcut and last: none) {lit}')
    check(all(s['card'] for s in steps), 'the card stays on screen')
    check(not any(s['over'] for s in steps), 'beside the part it lights, not over it')
    check(all(s['key'] == 'Space' for s in steps), 'each text ends with the key that steps on')
    by = {s['title']: s for s in steps}
    check(by['Settings and help']['icons'] == 2 and by['Tour']['icons'] == 1, 'controls named with their own icons')
    check(d.inner_text('#tour-next') == 'Done' and d.locator('#tour-skip').count() == 0, 'the last step: Done, no Skip')
    d.click('#tour-prev')
    check(until(lambda: prog.get_attribute('aria-valuenow') == str(n - 1)) and d.locator('#tour-skip').count() == 1, 'Back: a step back, Skip there again')
    d.click('#tour-next'); d.click('#tour-next')
    check(until(lambda: tour.count() == 0), 'Done closes it')

    # not offered again; Help starts it; keys
    d.reload(); d.wait_for_selector('[data-ready]'); d.wait_for_timeout(1500)
    check(offer.count() == 0, 'not offered again')
    d.click('#btn-help')
    d.click('#help-tour')
    check(until(lambda: tour.is_visible()) and until(lambda: d.locator('#help').count() == 0), "Help's Take the tour starts it (Help makes way)")
    d.keyboard.press('ArrowRight')
    check(until(lambda: prog.get_attribute('aria-valuenow') == '2'), '→ steps on')
    d.keyboard.press('Space')
    check(until(lambda: prog.get_attribute('aria-valuenow') == '3'), 'Space steps on')
    d.keyboard.press('ArrowLeft')
    check(until(lambda: prog.get_attribute('aria-valuenow') == '2'), '← steps back')
    d.click('#tour-skip')
    check(until(lambda: tour.count() == 0), 'Skip ends it')
    d.click('#btn-help'); d.click('#help-tour'); until(lambda: tour.is_visible())
    d.keyboard.press('Escape')
    check(until(lambda: tour.count() == 0), 'Esc ends it')
    check(not d.errors, f'no page errors {d.errors}')
    ctx.close()

    # 1.x's data taken over (not the starter board): not offered
    ctx, sw, _ = launch(p, dashboard=False)
    d = dashboard(ctx, sw, [W('Home', [C('General', [G('Inbox', [L('h1')])])])])
    d.wait_for_timeout(1800)
    check(d.locator('[data-sonner-toast]:has-text("Take a quick tour")').count() == 0, "on 1.x's data: not offered")
    # a phone: the tour from Help, the steps there only
    d.set_viewport_size({'width': 390, 'height': 844})
    d.wait_for_timeout(400)
    d.click('[aria-label=Menu]')
    d.click('#btn-help'); d.click('#help-tour')
    check(until(lambda: d.locator('#tour').is_visible()), 'on a phone too')
    card = d.locator('.tour-card').bounding_box()
    check(card['x'] >= 0 and card['x'] + card['width'] <= 390, f'the card fits {card}')
    check(not d.errors, f'no page errors {d.errors}')
done()
