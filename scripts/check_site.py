"""Check static links, announcement coverage and preservation of saved builds."""
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit, unquote
import hashlib
import json
import subprocess

ROOT = Path(__file__).resolve().parents[1]


class Page(HTMLParser):
    def __init__(self, text):
        super().__init__()
        self.ids = set()
        self.links = []
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if 'id' in a:
            self.ids.add(a['id'])
        for key in ['href', 'src']:
            if a.get(key):
                self.links.append(a[key])


pages = {p.name: Page(p.read_text(encoding='utf8')) for p in ROOT.glob('*.html')}
failures = []
checked = 0
for name, page in pages.items():
    for link in page.links:
        u = urlsplit(link)
        if u.scheme or u.netloc:
            continue
        checked += 1
        target = unquote(u.path) or name
        destination = ROOT / target
        if not destination.exists():
            failures.append(f'{name}: missing {link}')
        elif u.fragment and target in pages and not u.fragment.startswith('build=') and unquote(u.fragment) not in pages[target].ids:
            failures.append(f'{name}: missing anchor {link}')

for p in ROOT.glob('*.json'):
    json.loads(p.read_text(encoding='utf8'))
for p in ROOT.glob('*.js'):
    subprocess.run(['node', '--check', str(p)], check=True, capture_output=True)

data = json.loads((ROOT / 'announcements.json').read_text(encoding='utf8'))
assert len(data['posts']) == 4
assert [p['code'] for p in data['posts'] if p['kind'] == 'code'] == ['WINTER', 'ONEMORE']
assert data['review']['channels'][1]['postsInWindow'] == 0
assert len(pages['updates.html'].ids & {'winterfeast', 'development-status', 'next-fallen-lineage', 'winter-codes'}) == 4
for name in ['mechanics.html', 'gems.html', 'pets.html', 'equipment.html', 'progression.html']:
    assert 'winterfeast-reference' in pages[name].ids

for p in ROOT.glob('build-*.json'):
    original = subprocess.check_output(['git', 'show', 'HEAD:' + p.name], cwd=ROOT)
    assert json.loads(original) == json.loads(p.read_text(encoding='utf8')), f'Saved build changed: {p.name}'

assert not failures, '\n'.join(failures)
print(json.dumps({'htmlPages': len(pages), 'internalLinksChecked': checked, 'brokenLinks': len(failures), 'announcementsReviewed': 4, 'savedBuildsPreserved': len(list(ROOT.glob('build-*.json'))), 'javascriptSyntax': 'passed'}))
