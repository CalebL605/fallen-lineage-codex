"""Apply additional captured tooltips and preserve the scope of unresolved requests."""
from pathlib import Path
import json, html, re
from urllib.parse import urlencode
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
def read(f): return (ROOT/f).read_text(encoding='utf8')
def write(f,s): (ROOT/f).write_text(s,encoding='utf8')
E=lambda s:html.escape(str(s),quote=True)
def article(f,name,transform):
    s,n=re.subn(r'<article\b[^>]*data-name="'+re.escape(name)+r'"[^>]*>.*?</article>',lambda m:transform(m[0]),read(f),flags=re.S)
    assert n==1,(f,name,n)
    write(f,s)
def note(f,name,text,url,label='Tooltip source'):
    marker='data-capture-note="'+E(name)+'"'
    def add(s):
        s=re.sub(r'<p '+re.escape(marker)+r'>.*?</p>','',s,flags=re.S)
        return s.replace('</article>','<p '+marker+'>'+E(text)+' <a href="'+E(url)+'">'+E(label)+'</a>.</p></article>')
    article(f,name,add)

raw=read('tree-data.js');data=json.loads(raw[raw.index('=')+1:].strip().rstrip(';'))
cat=data['characterCatalog'];skills={s['id']:s for s in cat['skills']}
mist='https://trello.com/c/dXTA2hFz/278-mistblade-orderly'
infernal='https://trello.com/c/ouenPMAv/285-infernalist-chaotic'
gear_source='https://discord.com/channels/1532411927891017839/1565152535348510923/1578255117591773347'
upgrade_source='https://discord.com/channels/1532411927891017839/1578794714717618277/1578794714717618277'
captured={
 'mistblade-chain-dart':(['Projectile','Cooldown'],mist),
 'mistblade-substitution':(['Self','Cooldown'],mist),
 'mistblade-thousand-cuts':(['Area'],mist),
 'infernalist-hellbrand':(['Cooldown'],infernal),
 'infernalist-soul-pyre':(['Area','Cooldown'],infernal),
 'infernalist-hellgate':(['Area'],infernal),
}
for sid,(tags,url) in captured.items():
    s=skills[sid];s['explicitTags']=tags;s['tooltipSource']=url
    s['tagSource']='Complete skill screenshot attached to community class card: '+url
    for tag in ['area','projectile','combo','once','song']:s['tags'][tag]=tag.title() in tags
    s['tags']['allAllies']=False
    if sid.startswith('infernalist-') or sid.endswith('substitution') or sid.endswith('thousand-cuts'):s['tags']['control']=False
    # Chain Dart has three gems equipped in the screenshot. Preserve the draft
    # base cooldown rather than mistaking a modified UI value for a base value.
    if sid=='mistblade-chain-dart':s['tooltipNote']='Captured with three gems: displayed cooldown 2; unmodified cooldown remains unverified.'
for sid in ['mistblade-thousand-cuts','infernalist-hellgate']:skills[sid]['energy']='Full'
mist_video='https://discord.com/channels/1532411927891017839/1576334973684682752/1576359352867098747'
for node in data['classTrees']['ultra-mistblade']['nodes']:
    if node.get('slot') in ['c2','c4']:
        node['sourceStatus']='tooltip-capture'
        node['descriptionSource']='Readable in rage’s original November 28 Mistblade tree recording: '+mist_video
data['classTrees']['ultra-mistblade']['sourceNote']='Quick Hands and Shadow Clone checked against the original tooltip recording. Other branch positions retain the older unverified draft.'

new_gear=[
 dict(id='the-last-shell',name='The Last Shell',slot='Amulet',subtype='Amulet',rarity='Legendary',level=46,tier=5,base='',stats={'hp':36,'block':4},effects=['Max HP: 30 - 42','Block: 3% - 5%','Fight start: Shield 15','Block: Shield 5'],source='Complete Tier 5, grade D tooltip. Coast secret-boss drop reported by poster. '+gear_source),
 dict(id='mehit',name='Mehit',slot='Ring',subtype='Ring',rarity='Legendary',level=46,tier=5,base='',stats={'hp':20,'critRate':10},effects=['Max HP: 16 - 24','Increased crit chance: 8% - 12%','Damage vs Slowed: +12%','Slow length: +1 turn'],source='Complete Tier 5, grade C tooltip, beside defeated Mehira "The Siren". The separate +4.4% Lifesteal line is an individual affix, not a fixed property. '+gear_source),
]
for item in new_gear:
    cat['equipment']=[e for e in cat['equipment'] if e['id']!=item['id']]+[item]
    card='<article class="card searchable" data-kind="equipment" data-name="'+E(item['name'])+'" data-search="'+E((item['name']+' '+' '.join(item['effects'])+' Coast Mehira Siren').lower())+'"><h3 id="gear-'+item['id']+'">'+E(item['name'])+'</h3><p>'+E(item['rarity']+' · '+item['slot']+' · Tier 5')+'</p><p>Equip level 46 · Any class</p><ul>'+''.join('<li>'+E(x)+'</li>' for x in item['effects'])+'</ul><p>'+E(item['source'].split(' https:',1)[0])+' <a href="'+gear_source+'">Source capture</a>.</p></article>'
    text=read('equipment.html')
    text=re.sub(r'<article\b[^>]*data-name="'+re.escape(item['name'])+r'"[^>]*>.*?</article>','',text,flags=re.S)
    text=text.replace('<div class="equipment-reference">','<div class="equipment-reference">'+card,1);write('equipment.html',text)
write('tree-data.js','window.TREE_DATA='+json.dumps(data,ensure_ascii=False,separators=(',',':'))+';\n')

for cls,skill in [('Mistblade','Thousand Cuts'),('Infernalist','Hellgate')]:
    article('ultras.html',cls,lambda s: s.replace('<td>'+skill+'</td><td>6 / 0</td>','<td>'+skill+'</td><td>Full / 0</td>'))
note('ultras.html','Mistblade','Thousand Cuts explicitly costs Full Energy and has the Area tag. Substitution has Self and Cooldown tags; its screenshot has no Once tag. Chain Dart has Projectile and Cooldown tags; its displayed cooldown is 2 with three gems equipped, so that image does not establish the unmodified cooldown or whether Slow blocks Control-restricted gems.',mist)
note('ultras.html','Infernalist','Hellgate explicitly costs Full Energy, with Area as its only displayed tag. Hellbrand displays Cooldown; Soul Pyre displays Area and Cooldown. Damage numbers in these captures include the character’s scaling and are not base-damage constants.',infernal)

facts=json.loads(read('reference-corrections.json'))
for f,name,keys in [('races.html','Apofar',['apofar','duatisCapture','sebaunCapture']),('races.html','Selkar',['edfar']),('supers.html','Knight',['judgement']),('classes.html','Archer',['pinning']),('supers.html','Druid',['druid']),('supers.html','Ranger',['ranger']),('supers.html','Sentinel',['shieldWall','rallying']),('gems.html','Crescendo',['crescendo']),('gems.html','Contagion',['contagion']),('mechanics.html','Rallying',['rallying'])]:
    note(f,name,'Source: '+('Complete tooltip capture and lineage table' if name=='Apofar' else 'Community reference with attached tooltip evidence' if name not in ['Druid','Ranger'] else 'Community class card with labeled unlock levels'),facts['sources'][keys[0]],'View evidence')
article('classes.html','Archer',lambda s:s.replace('consumes Slow for Stun for 1 turn','consumes Slow and applies Stun for 1 turn'))
text=read('builds.html').replace('Deals 30% more damage against a target with Oathbroken.','Deals 50% more damage against a target with Oathbroken.')
write('builds.html',text)

# Store partial answers alongside precise remaining requests. Do not turn player
# reports or repeated fan transcriptions into independent tooltip verification.
findings={
 'Selkar / Dendar':('The newer Selkar lineage card still repeats the base Poison-spread description. No distinct additional effect was identified.','A complete Dendar tooltip or reproducible comparison with the base ability is still needed.'),
 'Maatis / Kerah':('Kerah’s highest-stat conversion and the Maatis redistribution are documented separately. No direct test of their priority against a Scaling gem was located.','Test one skill with and without a Scaling gem while a different stat is highest, keeping the rest of the build fixed.'),
 'Frostbite':('Players report that Frostbite preserves Freeze interactions without the turn skip. Those reports support a working interpretation, but none supplies the full status tooltip.','Exact numerical modifiers, duration, stacking and each Freeze-dependent reaction still need a complete tooltip or controlled test.'),
 'Crescendo':('The full gem capture identifies Payoff, 25% damage storage for 2 turns, an evenly split true-damage release and +1 cooldown. A player says procs stack, without a reproducible setup.','Refresh versus separate storage windows, and Echo/repeat ordering remain unverified.'),
 'Momentum':('The documented gem grants another action on a takedown once per round, adds 1 Energy cost and requires the skill’s own hit; Area skills are excluded.','Whether eligibility changes when a class node converts that skill to Area still needs a direct test.'),
 'Duplicate inventory copies':('A December 1 help reply says the patch disallows duplicate named gems across a loadout. The planner already enforces that interpretation for non-Scaling gems.','Separate inventory copies have not been directly demonstrated; Scaling gems retain their documented exception.'),
 'Bard healing / buffs / Shields':('Spirit scaling is documented, but no per-skill numerical formula or controlled series of stat values was found.','Exact Spirit coefficients for each healing, buff and Shield effect remain missing.'),
 'Full-Energy payment':('Complete skill captures explicitly show Full for Great Bear, Thousand Cuts and Hellgate. Player reports describe spending a raised full bar rather than a fixed 6.','The remaining Ultra skills still need individual captures and raised-cap tests; their older six-Energy entries remain draft values.'),
 'Shapeshifter / left capstone name':('The newer fan card says Beast Within; the dated player transcription says Bear Within. Both describe 2 Wildform on a takedown.','A readable capstone tooltip is needed to settle the name.'),
 'Mistblade / Ashborn / Infernalist':('New fan cards transcribe all twelve nodes for each class, matching the existing draft. That repetition alone is not independent verification. Mistblade Quick Hands and Shadow Clone were readable in its original recording; six Mistblade/Infernalist skill screenshots were also read.','Read and match every remaining node tooltip in the original recordings, especially the Ashborn and Infernalist branches.'),
 'Alchemist':('The newer fan card supplies twelve branch descriptions matching the existing draft, but no independently read complete node capture.','The forwarded full-tree media still needs its node tooltips read and matched to each position.'),
 'Neutral Super trial':('A dated help reply recommends at least 20 points on both sides while remaining Neutral. Other 50-on-both-sides replies concern an Ultra, not a Super, and cannot establish this requirement.','The current Portal eligibility tooltip and alignment-orb behavior still need direct verification.'),
 'Lost Lands stages 1–3':('Players consistently distinguish Seals from towers/outposts and Oaths from keeps. Reports describe 2 Seals for Palace Gate and 3 Oaths/3 Crown pieces before Crownforge and The Throne. One stage-2 screenshot shows an Oaths 1/2 gate, so requirements are incremental.','Canonical Oath names and the exact requirements on every intermediate gate remain untranscribed.'),
 'Coast / Moon Isle':('The Coast victory screenshot identifies Mehira “The Siren” and shows Mehit. Players identify Zefet as the Moon Isle secret boss. Only the Coast boss has been read directly in a capture.','Full map names, individual level bands, the complete boss roster and every reward pool still need captures.'),
 'Twenty gear items / four Mythic':('The Last Shell and The Last Light were already captured. Mehit is now added with its Tier 5 ranges and two fixed Slow-related effects.','The complete twenty-item/four-Mythic roster, remaining rolls and drop sources are still missing.'),
 'Six Mythic items in the earlier addition':('The announcement confirms the six-item addition; player drop lists do not reliably identify which six belong to that update.','A complete named roster with item tooltips and drop attribution is still needed.'),
 'Tier 5 / Tier 6 upgrades':('A captured Glacier Ring Tier 5→6 preview costs 1,400 Kesbet, 157,500 Gold and 1,152 Iron. It raises that copy’s HP from 23.2 to 26.1 and equip level from 46 to 56. This is one item example, not a universal cost.','Costs for other items/rarities, Tier 4→5, complete roll ranges and affix pools remain unverified.'),
 'Secret bosses / Mythic rolls':('Actual drops establish some possible rewards, but not their probability or exclusivity. Community percentage claims have no sample sizes or authoritative table.','Measured per-land spawn/drop rates, item-specific probabilities and exclusivity remain unknown.'),
 'Egg and map pools':('A December 10 player report places Forest Eggs in Forest, Peaks and Coast, and Grave Eggs in the other areas. Winterfeast officially adds Frost Eggs and six new pets.','The report needs capture confirmation; complete pet membership, individual new-pet effects and roll chances remain missing.'),
 'Hidden / multi-hit actions':('The December 9 announcement fixes Hidden consumption on basic Attack. It does not specify consumption between the hits of every skill.','A controlled multi-hit recording is still required for subsequent-hit crit and damage behavior.'),
 'Bleed / Rupture healing':('Players report that Rupture can lifesteal, while the tree’s Bleed-specific 25% healing requires ordinary Bleed. One report is explicitly hearsay, so this is not a verified rule.','Test the named healing passives separately and capture reaction/lifesteal ordering.'),
 'Triggered-status chains':('The official three-link trigger-chain limit is documented. No authoritative ordering table or controlled same-move experiment was found.','Order and stacking among tree, race, equipment and gem triggers still require direct tests.'),
 'Current performance':('Dated community Tower clears and build reports exist, but equipment, patch state and test conditions vary. They support examples, not optimal rankings for all 54 Ultras.','Comparable current Arena/endgame benchmarks, gear alternatives and six-point splits remain untested for most classes.'),
}
for race,names in [('Osiran',['Gaab','Bigga','Jedu','Oseron','Abdu']),('Neftis',['Deshan','Seperu','Diosa','Memphet','Nebhet'])]:
    for name in names:
        answer='The announcement enables fight-start lineage effects, but supplies no individual numbers. Search results mostly repeat the already documented revival/rescue effect.'
        if name=='Oseron':answer='Multiple December 4–5 player replies report 10% lifesteal from fight start and 20% after Return. The opening value lacks a complete lineage tooltip.'
        if name=='Memphet':answer='A December 6 build guide describes Memphet as guaranteeing a turn-1 crit. It does not supply the full opening tooltip or precise consumption rules.'
        findings[race+' / '+name]=(answer,'A complete opening-effect tooltip or controlled fight-start recording is still needed; do not substitute the revival/rescue value.')
info=json.loads(read('knowledge-gaps.json'))
for r in info['specificGaps']:
    if r['entry'] in findings:r['known'],r['needed']=findings[r['entry']]
    if r['entry'] in ['Osiran / Oseron','Neftis / Memphet','Duplicate inventory copies']:r['status']='Player report; capture needed'
info['sources']=facts['sources']|{'mistblade':mist,'infernalist':infernal,'coastGear':gear_source,'upgradeExample':upgrade_source}
info['sources']['mistbladeVideo']=mist_video
info['nodePositions']=[r for r in info['nodePositions'] if not (r['classId']=='ultra-mistblade' and r['slot'] in ['c2','c4'])]
verified_tags={(skills[sid]['className'],skills[sid]['name']) for sid in captured}
info['skillTagCoverage']=[r for r in info['skillTagCoverage'] if (r['className'],r['skill']) not in verified_tags]
info['skillTagCoverage'].append(dict(className='Mistblade',skill='Chain Dart',unrecordedTags=['control']))
write('knowledge-gaps.json',json.dumps(info,ensure_ascii=False,indent=2)+'\n')

fields=[]
for r in info['specificGaps']:
    known='<p><b>Known so far:</b> '+E(r['known'])+'</p>' if r.get('known') else ''
    query=urlencode(dict(context=r['entry'],message='Information requested: '+r['needed']+'\n\nWhat the current game says:\n\nScreenshot or video link:\n\nDate checked:\n'))
    fields.append('<article class="gap-card" data-gap-item data-search="'+E(' '.join(r.values()).lower())+'"><div class="gap-card-meta"><span>'+E(r['area'])+'</span><span class="gap-status">'+E(r['status'])+'</span></div><h3>'+E(r['entry'])+'</h3>'+known+'<p><b>Still needed:</b> '+E(r['needed'])+'</p><a class="gap-contribute" href="feedback.html?'+E(query)+'">Share information<span class="sr-only"> about '+E(r['entry'])+'</span></a></article>')
text,n=re.subn(r'(<section\b[^>]*id="fields"[^>]*>.*?<div class="gap-grid">).*?(</div></section>)',lambda m:m[1]+''.join(fields)+m[2],read('knowledge-gaps.html'),count=1,flags=re.S);assert n==1
soup=BeautifulSoup(text,'html.parser')
for group in soup.select('#nodes details'):
    name=group.find('summary').contents[0].strip()
    if name=='Mistblade':
        for li in list(group.select('li')):
            if li.find('strong').get_text(strip=True).startswith(('Middle 2','Middle 4')):li.decompose()
        group.find('summary').find('span').string=str(len(group.select('li')))+' positions'
for group in soup.select('#tags details'):
    name=group.find('summary').contents[0].strip()
    for li in list(group.select('li')):
        if (name,li.find('strong').get_text(strip=True)) in verified_tags:li.decompose()
    count=len(group.select('li'))
    if count==0:group.decompose()
    else:
        group.find('summary').find('span').string=str(count)+' skills'
tag_section=soup.select_one('#tags')
tag_section.append(BeautifulSoup('<details class="gap-class" data-gap-group><summary>Mistblade<span>1 skills</span></summary><ul class="gap-node-list"><li data-gap-item data-search="mistblade chain dart control slow"><div><strong>Chain Dart</strong><span class="gap-status">Control classification unverified</span><p>Projectile and Cooldown are captured. Confirm whether its Slow effect counts as Control for gem restrictions.</p></div><a class="gap-contribute" href="feedback.html?context=Mistblade+Chain+Dart">Share information</a></li></ul></details>','html.parser'))
text=str(soup)
text=re.sub(r'(<a href="#tags"><strong>)\d+',lambda m:m[1]+str(len(info['skillTagCoverage'])),text)
text=re.sub(r'(<a href="#nodes"><strong>)\d+',lambda m:m[1]+str(len(info['nodePositions'])),text)
write('knowledge-gaps.html',text)

extra='<section id="captured-upgrade-example"><h2>Tier 5 to Tier 6: captured example</h2><p>A Glacier Ring preview shows 1,400 Kesbet, 157,500 Gold and 1,152 Iron. That copy’s Max HP changes from 23.2 to 26.1; its equip requirement changes from level 46 to 56. Costs and results are for this specific preview, not every item or grade. <a href="'+upgrade_source+'">Upgrade screenshot and discussion</a>.</p><p>The Coast boss is named Mehira “The Siren” in a victory capture. Its Mehit drop is a level-46 Tier 5 Legendary ring: Max HP 16–24, increased crit chance 8–12%, +12% damage versus Slowed targets and +1 turn Slow length. A separate +4.4% Lifesteal affix belongs to that particular copy. <a href="'+gear_source+'">Victory and item screenshots</a>.</p></section>'
text=re.sub(r'<section id="captured-upgrade-example">.*?</section>','',read('progression.html'),flags=re.S).replace('</main>',extra+'</main>')
write('progression.html',text)

# Refresh search text and add the two new equipment records.
line,body=read('site.js').split('\n',1);entries=json.loads(line[len('const SEARCH_INDEX='):-1])
pages={f:BeautifulSoup(read(f),'html.parser') for f in ['classes.html','supers.html','ultras.html','races.html','gems.html','mechanics.html','equipment.html','builds.html']}
for entry in entries:
    page=entry.get('url','').split('?',1)[0].split('#',1)[0]
    if page in pages:
        a=pages[page].find('article',attrs={'data-name':entry.get('name')})
        if a:entry['text']=a.get_text(' ',strip=True)
template=next(e for e in entries if e.get('name')=='Glacier Ring')
for item in new_gear:
    entries=[e for e in entries if e.get('name')!=item['name']]
    e=dict(template);e.update(name=item['name'],title=item['name']+' · '+item['rarity']+' '+item['slot'],url='equipment.html#gear-'+item['id'],text=pages['equipment.html'].find('article',attrs={'data-name':item['name']}).get_text(' ',strip=True));entries.append(e)
write('site.js','const SEARCH_INDEX='+json.dumps(entries,ensure_ascii=False,separators=(',',':'))+';\n'+body)
for f in ROOT.glob('*.html'):
    text=re.sub(r'((?:tree-data\.js|site\.js)\?v=)[^"&]+',lambda m:m[1]+'20261218a',f.read_text(encoding='utf8'));f.write_text(text,encoding='utf8')
print(json.dumps({'resolvedRules':len(info['resolvedGaps']),'partialRequestsAnnotated':len(findings),'remainingRules':len(info['specificGaps']),'skillsWithTagGaps':len(info['skillTagCoverage']),'capturedEquipmentAdded':2}))
