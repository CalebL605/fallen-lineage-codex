"""Apply sourced reference corrections without regenerating saved builds."""
from pathlib import Path
import html
import json
import re
from urllib.parse import urlencode
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
facts = json.loads((ROOT / 'reference-corrections.json').read_text(encoding='utf8'))
sources = facts['sources']

def read(name):
    return (ROOT / name).read_text(encoding='utf8')

def write(name, value):
    (ROOT / name).write_text(value, encoding='utf8')

def edit_article(name, label, transform):
    text = read(name)
    pattern = r'<article\b[^>]*data-name="' + re.escape(label) + r'"[^>]*>.*?</article>'
    text, count = re.subn(pattern, lambda m: transform(m[0]), text, flags=re.S)
    assert count == 1, (name, label, count)
    write(name, text)

text = read('tree-data.js')
data = json.loads(text[text.index('=') + 1:].strip().rstrip(';'))
cat = data['characterCatalog']
for race in cat['races']:
    for lineage in race['lineages']:
        if (race['id'], lineage['id']) == ('apofar', 'duatis'):
            lineage.update(bonus='+10% Strength, +10% Spirit', effect=facts['resolved'][0]['answer'].split('. ', 1)[1], source=sources['apofar'])
        elif (race['id'], lineage['id']) == ('apofar', 'sebaun'):
            lineage.update(bonus='+10% Strength', source=sources['apofar'])
        elif (race['id'], lineage['id']) == ('selkar', 'edfar'):
            lineage.update(bonus='+5% max HP', source=sources['edfar'])

skill_map = {s['id']: s for s in cat['skills']}
skill_map['knight-judgement']['effect'] = skill_map['knight-judgement']['effect'].replace('30% more damage', '50% more damage')
skill_map['archer-pinning-shot']['effect'] = '6 physical; a target with Slow loses Slow and gets Stun for 1 turn. Otherwise the target gets Slow for 2 turns.'
skill_map['sentinel-shield-wall']['cd'] = '4'
for skill_id, level in [('druid-wild-growth', 20), ('druid-thornroot', 30), ('ranger-snare-trap', 20), ('ranger-call-hawk', 30)]:
    skill_map[skill_id]['level'] = level

explicit = {
    'archer-pinning-shot': (['Projectile', 'Combo'], 'pinning'),
    'knight-judgement': (['Melee', 'Cooldown'], 'judgement'),
    'sentinel-shield-wall': (['Warcry', 'Allies', 'Cooldown'], 'shieldWall'),
}
for skill_id, (tags, key) in explicit.items():
    skill = skill_map[skill_id]
    skill['explicitTags'] = tags
    skill['tagSource'] = 'Complete skill tooltip screenshot: ' + sources[key]
    skill['tooltipSource'] = sources[key]
    for tag in ['area', 'projectile', 'combo', 'once', 'song']:
        skill['tags'][tag] = tag.title() in tags
    skill['tags']['allAllies'] = skill_id == 'sentinel-shield-wall'
    skill['tags']['control'] = skill_id == 'archer-pinning-shot'

gem_map = {g['id']: g for g in cat['gems']}
gem_map['crescendo']['category'] = 'Payoff'
gem_map['crescendo']['fit'] = 'Requires a skill without its own hit, used on yourself or allies. Cannot go on a Song. Repeat and overlapping storage-window behavior remains unverified.'
gem_map['crescendo']['source'] = sources['crescendo']
gem_map['contagion']['effect'] = "The skill's statuses also spread to every enemy, once for each hit, however many enemies the skill hits. The captured tooltip lists no Power penalty."
gem_map['contagion']['fit'] = 'Cannot go on a skill that gives a control status. Spreads statuses, including supported tree-applied statuses; it does not turn every spread into another hit.'
gem_map['contagion']['excludes'] = ['control']
gem_map['contagion']['source'] = sources['contagion']
write('tree-data.js', 'window.TREE_DATA=' + json.dumps(data, ensure_ascii=False, separators=(',', ':')) + ';\n')

# Replace only the affected fragments; preserve unrelated markup and user builds.
for label, bonus, effect in [
    ('Duatis', '+10% Strength, +10% Spirit', facts['resolved'][0]['answer'].split('. ', 1)[1]),
    ('Sebaun', '+10% Strength', None),
    ('Edfar', '+5% max HP', None),
]:
    text = read('races.html')
    text = re.sub(r'(<td>' + label + r'<br\s*/?>)Stat bonus not yet transcribed\.', lambda m: m[1] + html.escape(bonus), text)
    if effect:
        text = text.replace('<td>Not yet transcribed in the reviewed sources.</td>', '<td>' + html.escape(effect) + '</td>', 1)
    write('races.html', text)

edit_article('supers.html', 'Knight', lambda t: t.replace('Deals 30% more damage against a target with Oathbroken.', 'Deals 50% more damage against a target with Oathbroken.'))
edit_article('supers.html', 'Sentinel', lambda t: t.replace('<td>Shield Wall / level 20</td><td>2 / 3</td>', '<td>Shield Wall / level 20</td><td>2 / 4</td>').replace('You get Rallying for 2 turns.', 'You get Rallying for 2 turns: enemies attack you twice as often.'))
for label in ['Druid', 'Ranger']:
    edit_article('supers.html', label, lambda t: re.sub(r'<p[^>]*>Unlock-order conflict:.*?</p>', '', t, flags=re.S))
edit_article('classes.html', 'Archer', lambda t: t.replace('consumes Slow for 3 Daze', 'consumes Slow for Stun for 1 turn').replace('Consumes Slow for 3 Daze', 'Consumes Slow for Stun for 1 turn').replace('loses Slow and gets 3 Daze', 'loses Slow and gets Stun for 1 turn'))
edit_article('classes.html', 'Archer', lambda t: re.sub(r'<p[^>]*>Pinning Shot conflict:.*?</p>', '', t, flags=re.S))
edit_article('mechanics.html', 'Rallying', lambda t: re.sub(r'<p>.*?</p>', '<p>Enemies attack this fighter twice as often. Sentinel’s Shield Wall gives Rallying to the caster for 2 turns.</p>', t, count=1, flags=re.S))
edit_article('gems.html', 'Crescendo', lambda t: t.replace('<b>Unconfirmed</b>', '<b>Payoff</b>').replace('These rules are now written in the current community card; its gem category and repeat/overlap behavior remain unverified.', 'Repeat and overlapping storage-window behavior remains unverified.'))
edit_article('gems.html', 'Contagion', lambda t: re.sub(r'<p><b>Effect:</b>.*?</p>', '<p><b>Effect:</b> ' + html.escape(gem_map['contagion']['effect']) + '</p>', re.sub(r'<p><b>Requirements &amp; restrictions:</b>.*?</p>', '<p><b>Requirements &amp; restrictions:</b> ' + html.escape(gem_map['contagion']['fit']) + '</p>', t, flags=re.S), flags=re.S).replace('Check the actual Power line in the client.', 'The full captured tooltip lists Spread without a Power modifier.'))

# Remove resolved requests, retaining their answers and evidence in the inventory.
info = json.loads(read('knowledge-gaps.json'))
resolved = {r['entry']: r for r in facts['resolved']}
info['specificGaps'] = [r for r in info['specificGaps'] if r['entry'] not in resolved]
info['resolvedGaps'] = list(resolved.values())
for row in info['specificGaps']:
    if row['entry'] == 'Crescendo':
        row['needed'] = facts['partial'][0]['remaining']
        row['status'] = 'Category and base effect documented; interaction unverified'
info['skillTagCoverage'] = [r for r in info['skillTagCoverage'] if not (r['className'], r['skill']) in {('Archer', 'Pinning Shot'), ('Knight', 'Judgement'), ('Sentinel', 'Shield Wall')}]
write('knowledge-gaps.json', json.dumps(info, ensure_ascii=False, indent=2) + '\n')

E = lambda x: html.escape(str(x), quote=True)
def contribute(context, needed):
    query = urlencode(dict(context=context, message='Information requested: ' + needed + '\n\nWhat the current game says:\n\nScreenshot or video link:\n\nDate checked:\n'))
    return '<a class="gap-contribute" href="feedback.html?' + E(query) + '">Share information<span class="sr-only"> about ' + E(context) + '</span></a>'
fields = []
for row in info['specificGaps']:
    fields.append('<article class="gap-card" data-gap-item data-search="' + E(' '.join(row.values()).casefold()) + '"><div class="gap-card-meta"><span>' + E(row['area']) + '</span><span class="gap-status">' + E(row['status']) + '</span></div><h3>' + E(row['entry']) + '</h3><p>' + E(row['needed']) + '</p>' + contribute(row['entry'], row['needed']) + '</article>')
text = read('knowledge-gaps.html')
text, count = re.subn(r'(<section\b[^>]*id="fields"[^>]*>.*?<div class="gap-grid">).*?(</div></section>)', lambda m: m[1] + ''.join(fields) + m[2], text, count=1, flags=re.S)
assert count == 1, 'Rules and fields section missing'
# Existing tag groups are kept, with the three now-captured skills removed.
soup = BeautifulSoup(text, 'html.parser')
for group in soup.select('#tags details'):
    for li in list(group.select('li')):
        if (group.find('summary').contents[0].strip(), li.find('strong').get_text(strip=True)) in {('Archer', 'Pinning Shot'), ('Knight', 'Judgement'), ('Sentinel', 'Shield Wall')}:
            old = str(li)
            # Fragment serialization can normalize attribute order; use its search key.
            search_key = re.escape(li.get('data-search', ''))
            text = re.sub(r'<li[^>]*data-search="' + search_key + r'"[^>]*>.*?</li>', '', text, count=1, flags=re.S)
    remaining = len(group.select('li')) - sum((group.find('summary').contents[0].strip(), li.find('strong').get_text(strip=True)) in {('Archer', 'Pinning Shot'), ('Knight', 'Judgement'), ('Sentinel', 'Shield Wall')} for li in group.select('li'))
    if remaining != len(group.select('li')):
        name = group.find('summary').contents[0].strip()
        text = re.sub(r'(<summary>' + re.escape(name) + r'<span>)\d+ skills', lambda m: m[1] + str(remaining) + ' skills', text)
for key, count in [('fields', len(info['specificGaps'])), ('nodes', len(info['nodePositions'])), ('tags', len(info['skillTagCoverage']))]:
    text = re.sub(r'(<a href="#' + key + r'"><strong>)\d+', lambda m: m[1] + str(count), text)
text = text.replace('Evidence coverage was reviewed on December 4, 2026. Requests remain open until their details can be checked. Values elsewhere in the Codex keep their own source notes.', 'Open requests identify details that still need supporting evidence. Documented answers appear in the relevant reference entries, with source notes.')
write('knowledge-gaps.html', text)

# Refresh affected search cards directly from their page text.
line, body = read('site.js').split('\n', 1)
entries = json.loads(line[len('const SEARCH_INDEX='):-1])
pages = {name: BeautifulSoup(read(name), 'html.parser') for name in ['classes.html', 'supers.html', 'races.html', 'gems.html', 'mechanics.html']}
changed_names = {'Archer', 'Knight', 'Sentinel', 'Druid', 'Ranger', 'Selkar', 'Apofar', 'Crescendo', 'Contagion', 'Rallying'}
for entry in entries:
    if entry.get('name') not in changed_names:
        continue
    page = entry.get('url', '').split('?', 1)[0].split('#', 1)[0]
    if page not in pages:
        continue
    article = pages[page].find('article', attrs={'data-name': entry['name']})
    if article:
        entry['text'] = article.get_text(' ', strip=True)
write('site.js', 'const SEARCH_INDEX=' + json.dumps(entries, ensure_ascii=False, separators=(',', ':')) + ';\n' + body)

for name in ['classes.html', 'supers.html', 'ultras.html', 'races.html', 'gems.html', 'mechanics.html', 'trees.html', 'build-creator.html', 'knowledge-gaps.html']:
    text = re.sub(r'((?:tree-data\.js|site\.js)\?v=)[^"&]+', lambda m: m[1] + '20261217c', read(name))
    write(name, text)
print(json.dumps({'resolvedRules': len(resolved), 'remainingRules': len(info['specificGaps']), 'skillsWithTagGaps': len(info['skillTagCoverage']), 'savedBuildsModified': 0}))
