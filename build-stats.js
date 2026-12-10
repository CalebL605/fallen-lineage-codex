/* Transparent estimates for a maximum-progression plan. No conditional combat simulation. */
(function(root,factory){const api=factory();if(typeof module==='object'&&module.exports)module.exports=api;else root.BuildStats=api;})(typeof globalThis==='object'?globalThis:this,function(){
'use strict';
const keys=['strength','agility','magic','spirit'];
function estimate(data,s){
 const cat=data.characterCatalog,c=s.character,race=cat.races.find(r=>r.id===c.race),lineage=race?.lineages.find(l=>l.id===c.lineage),origin=cat.origins.find(o=>o.id===c.origin),raw={...Object.fromEntries(keys.map(k=>[k,s.stats?.[k]||0]))},factors=Object.fromEntries([...keys,'hp'].map(k=>[k,1])),breakdown=Object.fromEntries(keys.map(k=>[k,[]])),gear={hp:0,armor:0,ward:0,critRate:0,critDmg:0,enChance:0,maxEn:0,statusPower:0,tenacity:0,block:0,dodge:0},warnings=[];
 let flatHp=0;
 for(const [label,text] of [['Race',race?.bonus],['Lineage',lineage?.bonus],['Origin',origin?.effect]].filter(([,text])=>text)){
  if(/snapshot|unspecified|not yet|unconfirmed/i.test(text)){warnings.push('Some race or lineage bonus units are unconfirmed and are omitted.');continue;}
  const sourcePercent=Object.fromEntries([...keys,'hp'].map(k=>[k,0]));
  for(const m of text.matchAll(/([+-]?\d+(?:\.\d+)?)\s*(%)?\s*(?:max(?:imum)?\s*)?(Strength|Agility|Magic|Spirit|HP|Energy)\b/gi)){
   const value=Number(m[1]),key=m[3].toLowerCase();if(keys.includes(key)){if(m[2])sourcePercent[key]+=value;else raw[key]+=value;}else if(key==='hp'){if(m[2])sourcePercent.hp+=value;else flatHp+=value;}else if(!m[2])gear.maxEn+=value;
  }
  for(const key of [...keys,'hp']){factors[key]*=1+sourcePercent[key]/100;if(keys.includes(key)&&sourcePercent[key])breakdown[key].push({source:label,percent:sourcePercent[key],factor:1+sourcePercent[key]/100});}
 }
 const statNodes=s.general.map(id=>data.nodes.find(n=>n.id===id)).filter(n=>n?.tier==='STAT');
 if(s.statMode!=='pool')for(const n of statNodes){const key=s.statChoices?.[n.id]||cat.bases.find(b=>b.id===c.base)?.stat.toLowerCase()||'strength';raw[key]+=2;}
 let critIncrease=0;
 for(const id of Object.values(s.equipment||{})){const item=cat.equipment.find(i=>i.id===id);if(item)for(const [key,value] of Object.entries(item.stats)){if(key==='critRate'&&item.effects.some(line=>/^Increased crit chance:/i.test(line)))critIncrease+=value;else if(key in gear)gear[key]+=value;}}
 const baseStats=Object.fromEntries(keys.map(k=>[k,raw[k]*factors[k]])),stats={...baseStats},statTransfers=Object.fromEntries(keys.map(k=>[k,0]));
 // Even Scales uses one snapshot after independent race/lineage/origin bonuses.
 // It adds a portion of the highest stat; it does not multiply the other stats.
 const highest=Math.max(...Object.values(baseStats)),highestKeys=keys.filter(k=>baseStats[k]===highest);
 if(c.race==='maatis')for(const key of keys)if(baseStats[key]<highest){statTransfers[key]=highest*.15;stats[key]+=statTransfers[key];}
 const skillPower=Object.fromEntries(keys.map(k=>[k,{bonus:stats[k],multiplier:1+stats[k]/100}]));
 const hp=Math.round((50+c.level*12+stats.strength*3+flatHp+gear.hp)*factors.hp),ward=stats.magic*.3+gear.ward;
 return {stats,baseStats,statTransfers,transferSource:highestKeys.join(' / '),raw,factors,breakdown,skillPower,gear,hp,armor:gear.armor,ward,physicalReduction:Math.min(75,100*gear.armor/(gear.armor+100)),elementalReduction:Math.min(75,100*ward/(ward+100)),critChance:Math.min(100,(5+stats.agility*.1)*(1+critIncrease/100)+gear.critRate),critDamage:150+gear.critDmg,energyChance:Math.min(100,5+stats.spirit*.25+gear.enChance),maxEnergy:5+Math.floor(stats.spirit/20)+gear.maxEn,startingShield:stats.magic,statusPower:stats.spirit+gear.statusPower,block:Math.min(75,Math.max(0,gear.block)),dodge:Math.min(50,Math.max(0,gear.dodge)),tenacity:Math.min(75,Math.max(0,gear.tenacity)),statNodes:statNodes.length,warnings:[...new Set(warnings)]};
}
function skillPowerFor(data,s,skill,row,calculated=estimate(data,s)){
 const conversion=(row?.gems||[]).map(id=>data.characterCatalog.gems.find(g=>g.id===id)).find(g=>g?.scaling),highest=s.character.race==='maatis'&&s.character.lineage==='kerah';
 if(highest&&conversion)return null;
 const key=highest?keys.reduce((a,b)=>calculated.stats[a]>=calculated.stats[b]?a:b):(conversion?.scaling||skill.scaling||'').toLowerCase();
 return calculated.skillPower[key]?{key,...calculated.skillPower[key]}:null;
}
return {estimate,skillPowerFor};
});
