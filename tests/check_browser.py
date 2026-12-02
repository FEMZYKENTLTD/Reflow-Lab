"""Start a local static server and check the actual lesson in Playwright browsers."""
import argparse
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
from threading import Thread
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
LAYOUT = [(320, 1, 'compact'), (390, 2, 'compact'), (768, 1, 'wide'),
          (895, 1, 'wide'), (896, 1, 'wide'), (1024, 1, 'wide'), (1440, 1, 'wide')]


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *_args):
        pass


@contextmanager
def server():
    with ThreadingHTTPServer(('127.0.0.1', 0), partial(Handler, directory=ROOT)) as http:
        t = Thread(target=http.serve_forever, daemon=True)
        t.start()
        try:
            yield f'http://127.0.0.1:{http.server_port}/'
        finally:
            http.shutdown()
            t.join()


def check(browser, engine, base, screenshots, axe):
    output = {'version': browser.version, 'viewports': []}
    for width, density, crop in LAYOUT:
        context = browser.new_context(viewport={'width': width, 'height': 1000}, device_scale_factor=density,
                                      is_mobile=engine == 'chromium' and width <= 390, has_touch=width <= 390)
        page = context.new_page()
        page.set_default_timeout(6000)
        requests, errors = [], []
        page.on('request', lambda q: requests.append(q.url))
        page.on('response', lambda r: errors.append(f'{r.status} {r.url}') if r.status >= 400 else None)
        page.on('pageerror', lambda e: errors.append(str(e)))
        assert page.goto(base, wait_until='networkidle').ok
        page.evaluate('document.fonts.ready')
        image = page.locator('.hero-media img')
        expect(image).to_be_visible()
        assert image.evaluate('img => img.complete && img.naturalWidth > 0')
        src = Path(urlsplit(image.evaluate('img => img.currentSrc')).path).name
        assert src.startswith(f'lesson-{crop}-'), (width, src)
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), width
        stacked = width < 896
        tracks = page.locator('.lesson-grid').evaluate('e => getComputedStyle(e).gridTemplateColumns.split(" ").length')
        article = page.locator('.lesson-main').bounding_box()
        outline = page.locator('.outline').bounding_box()
        assert tracks == (1 if stacked else 2), (width, tracks)
        assert (outline['y'] >= article['y'] + article['height'] - 1 if stacked else
                outline['x'] > article['x'] + article['width']), width
        box = page.locator('video').bounding_box()
        assert abs(box['width'] / box['height'] - 16/9) < .02, (width, box)
        assert len(page.locator('.transcript-steps dd').all()) == 3
        page.locator('details').evaluate_all('ds => ds.forEach(d => d.open = true)')
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), f'Expanded code overflow at {width}'
        page.locator('details').evaluate_all('ds => ds.forEach(d => d.open = false)')
        assert not errors, errors
        assert all(q.startswith(base) for q in requests), requests
        assert not any(urlsplit(q).path.endswith(('.mp4', '.webm')) for q in requests), requests
        output['viewports'].append({'width_css_px': width, 'dpr': density, 'columns': tracks,
                                   'player_width_css_px': round(box['width'], 1), 'image': src,
                                   'image_bytes': (ROOT/'assets'/src).stat().st_size})
        if engine == 'chromium' and screenshots and width in (390, 1440):
            path = screenshots / ('phone.png' if width == 390 else 'desktop.png')
            page.screenshot(path=path, scale='css')
        if width == 1440:
            if axe:
                page.add_script_tag(path=axe)
                output['axe'] = page.evaluate('''async () => {
                  const r = await axe.run({runOnly: {type:'tag', values:['wcag2a','wcag2aa','wcag21a','wcag21aa']}});
                  const summarize = x => x.map(v=>({id:v.id,targets:v.nodes.map(n=>n.target)}));
                  return {passes:r.passes.length,violations:summarize(r.violations),manual:summarize(r.incomplete)};
                }''')
                assert not output['axe']['violations'], output['axe']
            page.keyboard.press('Tab')
            expect(page.locator('.skip')).to_be_focused()
            page.keyboard.press('Enter')
            expect(page.locator('#main')).to_be_focused()
            page.keyboard.press('Tab')
            expect(page.locator('.hero .primary')).to_be_focused()
            page.keyboard.press('Tab')
            expect(page.locator('.hero .quiet-link')).to_be_focused()
            page.keyboard.press('Enter')
            expect(page.locator('#transcript')).to_be_focused()
            assert page.evaluate('location.hash') == '#transcript'
            summary = page.locator('summary').first
            summary.focus()
            page.keyboard.press('Space')
            expect(page.locator('details').first).to_have_attribute('open', '')
            output['keyboard'] = 'Skip link, transcript jump, and native disclosure passed.'
        if width in (390, 1440):
            page.locator('#lecture').evaluate('e => window.scrollTo(0, scrollY + e.getBoundingClientRect().top - 20)')
            video = page.locator('video')
            expect(video).to_be_in_viewport()
            video.evaluate('async v => { await v.play(); }')
            page.wait_for_function('document.querySelector("video").currentTime > 0.45')
            assert video.evaluate('v => v.duration === 15 && v.videoWidth === 960 && v.videoHeight === 540 && !v.error')
            video.evaluate('v => v.pause()')
            assert not errors, errors
            output['media'] = 'No clip request on initial load; the 15-second 960×540 clip played and paused at 390 and 1440 CSS px.'
            if engine == 'chromium' and screenshots:
                page.mouse.move(0, 0)
                page.screenshot(path=screenshots / ('phone-lecture.png' if width == 390 else 'desktop-lecture.png'), scale='css')
        context.close()
    # A fresh offline file context proves the transcript and jump do not require scripting or HTTP.
    offline = browser.new_context(java_script_enabled=False, offline=True, viewport={'width':390,'height':900})
    page = offline.new_page()
    page.goto((ROOT/'index.html').as_uri())
    page.locator('.hero .quiet-link').click()
    expect(page.locator('#transcript')).to_be_in_viewport()
    assert page.url.endswith('#transcript')
    offline.close()
    output['offline'] = 'Navigated to the transcript from the local file with JavaScript and network access disabled.'
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--browser', action='append', choices=['chromium', 'firefox'])
    parser.add_argument('--screenshots', type=Path)
    parser.add_argument('--json', type=Path)
    parser.add_argument('--axe', type=Path, help='Optional local axe-core script')
    args = parser.parse_args()
    if args.screenshots:
        args.screenshots.mkdir(parents=True, exist_ok=True)
    output = {}
    with server() as base, sync_playwright() as runner:
        for engine in args.browser or ['chromium']:
            browser = getattr(runner, engine).launch()
            try:
                output[engine] = check(browser, engine, base, args.screenshots, args.axe)
            finally:
                browser.close()
    rendered = json.dumps(output, indent=2, ensure_ascii=False) + '\n'
    if args.json:
        args.json.write_text(rendered, encoding='utf-8')
    print(rendered, end='')


if __name__ == '__main__':
    main()
