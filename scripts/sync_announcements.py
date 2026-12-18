"""Publish the reviewed announcement facts into this static snapshot.

Run with Python 3 from any directory. Uses only the standard library, preserves
the reference and saved builds, and replaces its own blocks on subsequent runs.
"""
from pathlib import Path
import html
import json
import re

ROOT = Path(__file__).resolve().parents[1]
REVISION = '20261217a'
data = json.loads((ROOT / 'announcements.json').read_text(encoding='utf8'))
posts = {p['kind']: p for p in data['posts'] if p['kind'] != 'code'}
winter = posts['released-update']
status = posts['development-status']
codes = [p for p in data['posts'] if p['kind'] == 'code']


def esc(text):
    return html.escape(text, quote=True)


def bullets(items):
    return '<ul>' + ''.join('<li>' + esc(item) + '</li>' for item in items) + '</ul>'


def block(key, markup):
    return '<!-- announcement-' + key + ':start -->' + markup + '<!-- announcement-' + key + ':end -->'


def insert(file, key, markup, anchor):
    path = ROOT / file
    text = path.read_text(encoding='utf8')
    pattern = r'<!-- announcement-' + key + r':start -->.*?<!-- announcement-' + key + r':end -->'
    replacement = block(key, markup)
    if anchor == 'after-heading':
        text = re.sub(pattern, '', text, flags=re.S)
        heading = re.search(r'<div class="page-heading">.*?</h1><p>.*?</p></div>', text, re.S)
        assert heading, file
        text = text[:heading.end()] + replacement + text[heading.end():]
    elif re.search(pattern, text, re.S):
        text = re.sub(pattern, lambda _: replacement, text, flags=re.S)
    else:
        assert anchor in text, (file, anchor)
        text = text.replace(anchor, replacement + anchor, 1)
    path.write_text(text, encoding='utf8')


def note(title, text):
    return '<aside class="announcement-note"><h2>' + esc(title) + '</h2><p>' + esc(text) + '</p><a href="updates.html#' + ('development-status' if title.startswith('Development') else 'winterfeast') + '">Read the announcement details</a></aside>'


development = '<section class="reference-section update-entry" aria-labelledby="development-status"><div class="update-meta"><time datetime="2026-12-15">2026-12-15</time><span>Official development announcement</span></div><h2 id="development-status">Development ending after a planned final bug patch</h2><h3>The existing game</h3>' + bullets(status['currentGame']) + '<h3 id="next-fallen-lineage">Plans for the new Fallen Lineage</h3><p class="announcement-scope">The following changes concern a new game. They do not replace the current Codex mechanics or your saved builds.</p>' + bullets(status['futureGame']) + '</section>'
winter_markup = '<section class="reference-section update-entry" aria-labelledby="winterfeast"><div class="update-meta"><time datetime="2026-12-09">2026-12-09</time><span>Official game update</span></div><h2 id="winterfeast">Winterfeast update</h2><h3>Content, capacity and quality of life</h3>' + bullets(winter['content']) + '<h3>Announced bug fixes</h3>' + bullets(winter['fixes']) + '<h3 id="winter-codes">December 9 codes</h3><table><thead><tr><th>Code</th><th>Announced</th><th>Verification</th></tr></thead><tbody>' + ''.join('<tr><td><code>' + esc(p['code']) + '</code></td><td>December 9, 2026</td><td>Officially announced; rewards, expiry and current redemption unverified.</td></tr>' for p in codes) + '</tbody></table><h3>Details the posts do not supply</h3>' + bullets(winter['limits']) + '</section>'
coverage = '<aside class="announcement-note" aria-label="Announcement review coverage"><h2>Announcements checked through December 17</h2><p>Reviewed every announcement since the December 6 game-content update: four posts in Fallen Lineage announcements and no new posts in the server-wide channel. The December 10 GitHub migration did not add later game changes. Help threads were outside this review.</p><p>The latest detailed content patch found is December 9; the December 15 post announces a future final bug patch.</p><a href="announcements.json" download>Download the reviewed announcement facts</a></aside>'
p = ROOT / 'updates.html'
s = p.read_text(encoding='utf8')
s = re.sub(r'<aside class="verification-notice".*?</aside>', '', s, flags=re.S)
if 'href="#development-status"' not in s:
    s = s.replace('<nav class="page-jumps" aria-label="Game update dates">', '<nav class="page-jumps" aria-label="Game update dates"><a href="#development-status">December 15</a><a href="#winterfeast">December 9</a>')
p.write_text(s, encoding='utf8')
insert('updates.html', 'review', coverage + development + winter_markup, '<nav class="page-jumps"')

home = '<section class="announcement-home" aria-label="Latest game announcements"><div><span class="eyebrow">GAME STATUS · DECEMBER 15</span><h2>A final bug patch, then development ends.</h2><p>The developer plans to discontinue this version after one final bug patch. A new Fallen Lineage is planned alongside Mysterium. No patch date or shutdown date was announced.</p><a href="updates.html#development-status">Read the development announcement</a></div><div><span class="eyebrow">WINTERFEAST · DECEMBER 9</span><h2>The winter event runs until January 10.</h2><p>Six new pets, one egg and twenty-one cosmetics were announced, alongside vanity slots and gameplay fixes. The announced codes are <code>WINTER</code> and <code>ONEMORE</code>; current redemption is unverified.</p><a href="updates.html#winterfeast">See the winter update</a></div></section>'
insert('index.html', 'latest', home, '<section class="overview-start">')

notes = {
    'mechanics.html': ('December 9 combat fixes', 'The Winterfeast patch fixed Hidden ending during a multi-hit basic Attack, Lethal Dose interacting with pet Poison, and Slow/Juggernaut interacting with Blur/Mockery. It also fixed Stance Shift ending the turn in PvP. The Hidden fix names Attack specifically; it does not establish that every hit of every skill gets a Hidden critical. Exact trigger ordering is not supplied.'),
    'gems.html': ('December 9 Defiance fix', 'The Winterfeast patch fixed Defiance interactions while stunned, asleep or silenced. The announcement supplies no new Power, Energy requirement or complete trigger-order rule; the listed gem values remain the documented reference.'),
    'progression.html': ('Winterfeast and Home changes', 'Winterfeast runs until January 10, 2027. Stables gain ten places per character slot. Campfires ask before continuing alone; disconnected party members appear as Away and failed teleports retry. The optional Hardcore mode announced December 15 belongs to the planned new game; it does not replace the current three-life system.'),
    'pets.html': ('Six Winterfeast pets announced', 'The December 9 update adds six pets and one egg for Winterfeast, ending January 10, 2027. Their names, effects, egg identity and drop rates are not given in the announcement. The fourteen profiles below are the documented roster, not a complete list of the new event pets. The patch also fixes Lethal Dose interactions with pet Poison.'),
    'equipment.html': ('Winterfeast equipment and vanity changes', 'The December 9 update adds twenty-one cosmetics, vanity slots for amulets and rings, and auto salvage through grade Z. It also fixes Nightshade interacting with Witherwreath. The announcement supplies no new item rolls or individual cosmetic list. The complete gear-system overhaul described December 15 is a plan for the new game.'),
}
for file, (title, content) in notes.items():
    insert(file, 'current', note(title, content), 'after-heading')

p = ROOT / 'pets.html'
s = p.read_text(encoding='utf8').replace('Compare all fourteen pets and their documented effects before adding one to your build.', 'Compare fourteen documented pet profiles and the announced Winterfeast additions.')
p.write_text(s, encoding='utf8')

sources = '<section class="reference-section" aria-labelledby="announcement-coverage"><h2 id="announcement-coverage">December 17 announcement review</h2><p>Scope: every announcement from December 6 through December 17, 2026, in the game and server-wide announcement channels. Four new game posts were read; the server-wide channel has no post after December 3. This review does not claim to resolve all older tooltip gaps or to cover help threads.</p><p>Facts are written into the Update Log and relevant reference pages. The new-game plans are kept separate from current-game mechanics. Code rewards and current redemption, event pet details, and the final patch release remain unconfirmed by these posts.</p><ul>' + ''.join('<li><a href="' + esc(p['source']) + '" target="_blank" rel="noopener noreferrer">' + esc(p['publishedAt'][:10] + ' · ' + p['title']) + '</a></li>' for p in data['posts']) + '</ul><a href="announcements.json" download>Download the structured announcement review</a></section>'
insert('sources.html', 'coverage', sources, '</main>')

css = '\n/* Reviewed announcement summaries. */\n.announcement-note{padding:24px;margin:28px 0;border:1px solid var(--line);border-left:3px solid var(--gold);border-radius:10px;background:var(--panel)}.announcement-note h2{font:1.45rem Georgia,serif;margin:0 0 12px}.announcement-note p{line-height:1.75;max-width:90ch}.announcement-note a,.announcement-home a{color:var(--teal)}.announcement-home{display:grid;grid-template-columns:1fr 1fr;gap:24px;margin:32px 0}.announcement-home>div{padding:28px;border:1px solid var(--line);border-radius:12px;background:var(--panel)}.announcement-home h2{font:1.7rem/1.25 Georgia,serif;margin:14px 0}.announcement-home p{line-height:1.8}.announcement-scope{padding:16px;border-left:3px solid var(--gold);background:var(--panel)}@media(max-width:760px){.announcement-home{grid-template-columns:1fr;gap:16px}.announcement-home>div,.announcement-note{padding:20px}}\n'
p = ROOT / 'site.css'
s = p.read_text(encoding='utf8').split('/* Reviewed announcement summaries. */')[0].rstrip() + css
p.write_text(s, encoding='utf8')

p = ROOT / 'site.js'
line, body = p.read_text(encoding='utf8').split('\n', 1)
prefix = 'const SEARCH_INDEX='
assert line.startswith(prefix) and line.endswith(';')
entries = json.loads(line[len(prefix):-1])
entries = [e for e in entries if e.get('sourceGroup') != 'announcements-20261217']
new_entries = [
    ('Development status and the final bug patch', 'updates.html#development-status', 'December 15: one final bug patch planned, then development discontinued. No patch date or shutdown date confirmed. New Fallen Lineage and Mysterium plans.'),
    ('New Fallen Lineage plans', 'updates.html#next-fallen-lineage', 'Future game only: smaller skill tree, Race and Lineage changes, reworked gear and statuses, optional Hardcore, two developers, semi-open testing and updates every two weeks.'),
    ('Winterfeast event', 'updates.html#winterfeast', 'December 9 update: until January 10, 2027; six pets, one egg, twenty-one cosmetics, winter town and music.'),
    ('WINTER code', 'updates.html#winter-codes', 'WINTER was announced December 9. Rewards, expiry and current redemption unverified.'),
    ('ONEMORE code', 'updates.html#winter-codes', 'ONEMORE was announced December 9. Rewards, expiry and current redemption unverified.'),
    ('Stables capacity and Winterfeast quality of life', 'progression.html#winterfeast-reference', 'Stables gain ten places per character slot. Campfire confirmation, Away party members and teleport retries.'),
    ('December 9 combat fixes', 'mechanics.html#winterfeast-reference', 'Hidden during multi-hit Attack, Lethal Dose with pet Poison, Stance Shift PvP, Defiance under control, Slow and Juggernaut against Blur and Mockery.'),
]
# Give the cross-page summaries stable destinations without moving existing anchors.
for file in notes:
    p2 = ROOT / file
    txt = p2.read_text(encoding='utf8').replace('<aside class="announcement-note">', '<aside id="winterfeast-reference" class="announcement-note">', 1)
    p2.write_text(txt, encoding='utf8')
for name, url, text in new_entries:
    entries.append(dict(name=name, title=name, kind='guide', url=url, text=text, sourceGroup='announcements-20261217'))
p.write_text(prefix + json.dumps(entries, ensure_ascii=False, separators=(',', ':')) + ';\n' + body, encoding='utf8')

# Asset query versions are updated on the affected pages only; no mechanics or
# saved-build payloads on unrelated pages are regenerated.
affected = ['index.html', 'updates.html', 'sources.html', *notes]
for file in affected:
    p = ROOT / file
    text = p.read_text(encoding='utf8')
    text = re.sub(r'((?:site\.css|site\.js)\?v=)[^"&]+', lambda m: m[1] + REVISION, text)
    p.write_text(text, encoding='utf8')

print(json.dumps({'reviewedPosts': len(data['posts']), 'pagesUpdated': len(affected), 'searchEntriesAdded': len(new_entries), 'savedBuildsModified': 0}))
