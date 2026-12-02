"""Check the static page, internal links, and local media contracts (Python 3.10+)."""
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]


class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tags = []

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))


def require(condition, error):
    if not condition:
        raise SystemExit(f'FAIL: {error}')


def main():
    page = Page()
    page.feed((ROOT / 'index.html').read_text(encoding='utf-8'))
    page.close()
    tags = Counter(tag for tag, _ in page.tags)
    ids = Counter(a['id'] for _, a in page.tags if 'id' in a)
    require(all(n == 1 for n in ids.values()), 'Duplicate IDs.')
    require(tags['main'] == tags['h1'] == tags['picture'] == tags['video'] == 1, 'Expected the lesson structure.')
    require(tags['script'] == 0, 'The demo should not need client-side scripts.')
    require({'main', 'lecture', 'transcript', 'principles', 'practice'} <= ids.keys(), 'Missing lesson anchors.')
    viewport = [a['content'] for tag, a in page.tags if tag == 'meta' and a.get('name') == 'viewport']
    require(viewport == ['width=device-width, initial-scale=1'], 'Viewport should respect zoom.')
    video = next(a for tag, a in page.tags if tag == 'video')
    require('controls' in video and 'playsinline' in video and 'autoplay' not in video, 'Expected controllable inline video.')
    require(video.get('preload') == 'none' and video.get('aria-describedby') in ids, 'Expected a user-started, described clip.')
    variants = [a for tag, a in page.tags if tag == 'source' and a.get('media')]
    require(len(variants) == 1 and 'sizes' in variants[0], 'Expected an art-directed narrow image with slot hints.')

    links = []
    for _, a in page.tags:
        links.extend(a[k] for k in ('href', 'src', 'poster') if a.get(k))
        links.extend(s.strip().split()[0] for s in a.get('srcset', '').split(',') if s.strip())
    css = (ROOT / 'styles.css').read_text(encoding='utf-8')
    links.extend(s.strip(" \t\"'") for s in re.findall(r'url\(([^)]+)\)', css))
    for link in links:
        parsed = urlsplit(link)
        require(not parsed.scheme and not parsed.netloc and not parsed.path.startswith('/'),
                f'Asset or navigation path must be relative: {link}')
        if parsed.path:
            target = (ROOT / unquote(parsed.path)).resolve()
            require(target.is_relative_to(ROOT) and target.is_file(), f'Local file not found: {link}')
        if parsed.fragment:
            require(parsed.path in ('', 'index.html') and unquote(parsed.fragment) in ids, f'Missing target: {link}')
    print(f'PASS: one lesson page · {len(links)} relative references · valid fragment targets · local media · no scripts')


if __name__ == '__main__':
    main()
