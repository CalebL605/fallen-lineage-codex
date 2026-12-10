/* Character, allocation and loadout rules shared by the UI and import validator. */
(function(root,factory){const api=factory();if(typeof module==='object'&&module.exports)module.exports=api;else root.TreeBuild=api;})(typeof globalThis==='object'?globalThis:this,function(){
'use strict';
const MAX_LEVEL=70,LIMITS={general:69,super:6,ultra:6},MODES=['general','super','ultra'];
const copy=x=>JSON.parse(JSON.stringify(x));
const STAT_KEYS=['strength','agility','magic','spirit'],GEAR_SLOTS={weapon:'Weapon',offhand:'Weapon',quiver:'Quiver',head:'Head',torso:'Torso',feet:'Feet',amulet:'Amulet',ring1:'Ring',ring2:'Ring'};
function statBudget(data,s){const level=s.planning?MAX_LEVEL:s.character.level,nodes=s.general.filter(id=>data.nodes.find(n=>n.id===id)?.tier==='STAT').length,base=2*(level-1),bonus=2*nodes,used=STAT_KEYS.reduce((sum,key)=>sum+(s.stats?.[key]||0),0);return {level,nodes,base,bonus,total:base+bonus,used,remaining:base+bonus-used};}
function visibleGearSlots(s){return Object.keys(GEAR_SLOTS).filter(slot=>slot==='quiver'?s.character.base==='archer':slot==='offhand'?s.character.base==='rogue'||s.super.classId==='super-berserker':true);}
function trimStats(data,s){if(!s.stats)return;let overflow=statBudget(data,s).used-statBudget(data,s).total;if(overflow<=0)return;const original=copy(s.stats);for(const key of [...STAT_KEYS].sort((a,b)=>s.stats[b]-s.stats[a])){const refund=Math.min(overflow,s.stats[key]);s.stats[key]-=refund;overflow-=refund;if(!overflow)break;}s.statAdjustment={original};}
const classes=(data,type)=>data.classDefinitions.filter(d=>d.type===type);
function empty(){return {version:2,name:'Untitled build',notes:'',character:{race:'',lineage:'',origin:'',base:'',level:MAX_LEVEL,superStage:3,ultraStage:0,gemcutter:3},general:[],super:{classId:'',nodes:[]},ultra:{classId:'',nodes:[]},loadout:[null,null,null,null],ultimate:null};}
function tree(data,state,mode){return mode==='general'?data:(data.classTrees[state[mode].classId]||{nodes:[],edges:[],name:'Choose a class'});}
function ids(state,mode){return mode==='general'?state.general:state[mode].nodes;}
function setIds(state,mode,list){if(mode==='general')state.general=list;else state[mode].nodes=list;}
function budgets(state){return state.planning?{general:69,super:state.super.classId?6:0,ultra:state.ultra.classId?6:0}:{general:state.character.level-1,super:2*state.character.superStage,ultra:2*state.character.ultraStage};}
function points(data,state,mode){const by=new Map(tree(data,state,mode).nodes.map(n=>[n.id,n]));return ids(state,mode).reduce((sum,id)=>sum+(by.get(id)?.tier==='GATE'?0:1),0);}
function ready(data,state){const c=state.character;if(state.planning)return !!c.base;const r=data.characterCatalog.races.find(r=>r.id===c.race);return !!(r?.lineages.some(l=>l.id===c.lineage)&&c.origin&&c.base&&(!c.superStage||state.super.classId)&&(!c.ultraStage||state.ultra.classId));}
function graph(t){const g=new Map(t.nodes.map(n=>[n.id,new Set()]));for(const e of t.edges){g.get(e.a)?.add(e.b);g.get(e.b)?.add(e.a);}return g;}
function connected(t,list,mode){
 const selected=new Set(list),g=graph(t),gates=t.nodes.filter(n=>n.tier==='GATE'),root=mode==='general'?gates.find(n=>selected.has(n.id)):gates[0];
 if(!list.length)return true;if(!root)return false;selected.add(root.id);const seen=new Set([root.id]),queue=[root.id];
 for(const id of queue)for(const next of g.get(id)||[])if(selected.has(next)&&!seen.has(next)){seen.add(next);queue.push(next);}
 return [...selected].every(id=>seen.has(id));
}
function availableSkills(data,s){const c=s.character;return data.characterCatalog.skills.filter(k=>k.type==='base'?k.classId===c.base&&(s.planning||k.level<=c.level):k.type==='super'?k.classId===s.super.classId&&(s.planning||c.superStage>0&&k.level<=c.level):k.classId===s.ultra.classId&&(s.planning||k.unlockStage<=c.ultraStage));}
function sockets(s,skill){return skill.isUltra?Math.max(0,s.character.gemcutter-3):Math.min(3,s.character.gemcutter);}
function gemProblem(data,s,skill,gem,existing=[]){
 if(skill.tags.stance)return 'Stances cannot take skill gems.';
 if(existing.length>=sockets(s,skill))return 'No free sockets at this Gemcutter tier.';
 if(existing.includes(gem.id))return 'This gem is already on this skill.';
 if(gem.ultraOnly&&!skill.isUltra)return 'This gem requires the Ultra skill.';
 if(skill.isUltra&&!gem.ultraOnly&&!gem.scaling)return 'Use Ultra or Scaling gems in Ultra sockets.';
 const other=existing.map(id=>data.characterCatalog.gems.find(g=>g.id===id));
 if(gem.category!=='Unconfirmed'&&other.some(g=>g.category===gem.category))return 'Only one gem from each category fits a skill.';
 if((gem.id==='echo'&&existing.includes('prelude'))||(gem.id==='prelude'&&existing.includes('echo')))return 'Prelude and Echo cannot be combined.';
 if(gem.scaling===skill.scaling)return 'This skill already scales with '+gem.scaling+'.';
 if(gem.id==='bloodprice'&&Number(skill.energy)===0)return 'Bloodprice requires an Energy cost.';
 for(const tag of gem.requires)if(skill.tags[tag]===false)return tag==='friendly'?'This gem requires a skill used on yourself or allies.':'This gem requires '+tag+'.';
 for(const tag of gem.excludes)if(skill.tags[tag]===true)return tag==='allAllies'?'This skill already targets all allies.':tag==='hit'?'This gem requires a skill without its own hit.':'This gem excludes '+tag+' skills.';
 const rows=[...s.loadout,s.ultimate].filter(Boolean).filter(row=>row.skillId!==skill.id),uses=rows.filter(row=>row.gems.includes(gem.id));
 if(!gem.scaling&&uses.length)return 'This gem is already assigned to another skill.';
 if(gem.scaling&&!skill.isUltra&&uses.filter(row=>!data.characterCatalog.skills.find(k=>k.id===row.skillId)?.isUltra).length>=2)return 'A scaling gem can cover two normal skills plus the Ultra skill.';
 return '';
}
function loadoutRow(data,s,row,ultimate){
 if(row===null)return null;
 if(!row||typeof row.skillId!=='string'||!Array.isArray(row.gems)||row.gems.length>3)throw Error('Invalid skill loadout.');
 const skill=availableSkills(data,s).find(k=>k.id===row.skillId&&k.isUltra===ultimate);if(!skill)throw Error('A skill is unavailable for this class path or progression.');
 const gems=[];for(const id of row.gems){const gem=data.characterCatalog.gems.find(g=>g.id===id);if(!gem)throw Error('Unknown skill gem.');const problem=gemProblem(data,s,skill,gem,gems);if(problem)throw Error(problem);gems.push(id);}return {skillId:skill.id,gems};
}
function validate(data,input){
 if(!input||input.version!==2||typeof input.name!=='string'||input.name.length>80)throw Error('Use a complete character build (FL2 code or version 2 JSON).');
 const s=empty();if(input.planning===true)s.planning=true;s.name=input.name.trim()||'Untitled build';const c=input.character,cat=data.characterCatalog;
 if(input.notes!==undefined&&(typeof input.notes!=='string'||input.notes.length>2000))throw Error('Build notes must be text of at most 2000 characters.');s.notes=input.notes||'';
 if(!c||!Number.isInteger(c.level)||c.level<1||c.level>MAX_LEVEL||!Number.isInteger(c.superStage)||c.superStage<0||c.superStage>3||!Number.isInteger(c.ultraStage)||c.ultraStage<0||c.ultraStage>3||!Number.isInteger(c.gemcutter)||c.gemcutter<0||c.gemcutter>5)throw Error('Use a level from 1 to 70 and valid trial, Lost Lands and Gemcutter stages.');
 for(const [key,items] of [['race',cat.races],['origin',cat.origins],['base',cat.bases]])if(typeof c[key]!=='string'||(c[key]&&!items.some(x=>x.id===c[key])))throw Error('Unknown '+key+'.');
 const race=cat.races.find(r=>r.id===c.race);if(typeof c.lineage!=='string'||(c.lineage&&!race?.lineages.some(l=>l.id===c.lineage)))throw Error('This lineage does not belong to this race.');
 const maxStage=c.level>=30?3:c.level>=25?2:c.level>=20?1:0;if(c.superStage>maxStage)throw Error('Super trials exceed the target level.');
 if(c.ultraStage&&c.superStage!==3)throw Error('Complete the Super trials before planning Lost Lands progression.');
 s.character={race:c.race,lineage:c.lineage,origin:c.origin,base:c.base,level:c.level,superStage:c.superStage,ultraStage:c.ultraStage,gemcutter:c.gemcutter};
 for(const mode of ['super','ultra']){
  const cls=input[mode];if(!cls||typeof cls.classId!=='string')throw Error('Invalid class path.');
  const def=classes(data,mode).find(x=>x.id===cls.classId);if(cls.classId&&!def)throw Error('Unknown class.');
  if(mode==='super'&&def&&(def.base.toLowerCase()!==c.base||!c.superStage))throw Error('Choose a Super belonging to your base class and unlocked trials.');
  if(mode==='ultra'&&def&&(cat.ultraParents[def.id]!==s.super.classId||!c.ultraStage))throw Error('Choose an Ultra belonging to your Super and unlocked Lost Lands stage.');
  s[mode].classId=cls.classId;
 }
 for(const mode of MODES){
  const list=ids(input,mode),t=tree(data,s,mode);if(!Array.isArray(list)||list.length>80||!list.every(id=>typeof id==='string'))throw Error('Invalid node list.');
  const by=new Map(t.nodes.map(n=>[n.id,n]));if(list.some(id=>!by.has(id)))throw Error('A selected node is not in this tree.');
  let unique=[...new Set(list)];if(mode!=='general')unique=unique.filter(id=>by.get(id).tier!=='GATE');
  if(mode==='general'&&unique.filter(id=>by.get(id).tier==='GATE').length>1)throw Error('Only one starting gate can be chosen.');
  if(!connected(t,unique,mode))throw Error('Every selected node must connect to its starting gate.');
  setIds(s,mode,unique);if(points(data,s,mode)>budgets(s)[mode])throw Error('This exceeds the '+budgets(s)[mode]+'-point '+mode+' budget.');
 }
 if(MODES.some(m=>ids(s,m).length)&&!ready(data,s))throw Error('Finish character setup before allocating tree points.');
 if((s.super.nodes.length||s.ultra.nodes.length)&&!s.general.some(id=>data.nodes.find(n=>n.id===id)?.tier==='GATE'))throw Error('Choose your General starting gate first.');
 if(!Array.isArray(input.loadout)||input.loadout.length!==4)throw Error('A build has four skill slots in total, including its Ultra.');
 s.loadout=copy(input.loadout);s.ultimate=copy(input.ultimate??null);
 if(s.loadout.filter(Boolean).length+Number(!!s.ultimate)>4)throw Error('Only four skills can be equipped in total, including the Ultra. Remove a normal skill first.');
 // Keep the Ultra in the fourth visible slot without losing a normal skill.
 if(s.ultimate&&s.loadout[3]){s.loadout=s.loadout.filter(Boolean);while(s.loadout.length<4)s.loadout.push(null);}
 for(let i=0;i<4;i++)s.loadout[i]=loadoutRow(data,s,s.loadout[i],false);
 s.ultimate=loadoutRow(data,s,s.ultimate,true);
 const selected=s.loadout.filter(Boolean).map(row=>row.skillId);if(new Set(selected).size!==selected.length)throw Error('A skill can only occupy one normal slot.');
 if((selected.length||s.ultimate)&&!ready(data,s))throw Error('Finish character setup before choosing a loadout.');
 if(input.stats!==undefined||s.planning){s.stats={};for(const key of STAT_KEYS){const value=input.stats?.[key]??0;if(!Number.isInteger(value)||value<0||value>1000)throw Error('Stat inputs must be non-negative whole numbers.');s.stats[key]=value;}s.statMode='pool';
  if(input.statMode!=='pool'){for(const id of s.general){const node=data.nodes.find(n=>n.id===id);if(node?.tier!=='STAT')continue;const key=input.statChoices?.[id]||cat.bases.find(b=>b.id===c.base)?.stat.toLowerCase()||'strength';if(!STAT_KEYS.includes(key))throw Error('Invalid STAT node choice.');s.stats[key]+=2;}trimStats(data,s);}
  if(input.statAdjustment?.original&&STAT_KEYS.every(k=>Number.isInteger(input.statAdjustment.original[k])&&input.statAdjustment.original[k]>=0&&input.statAdjustment.original[k]<=2000))s.statAdjustment={original:copy(input.statAdjustment.original)};
  const budget=statBudget(data,s);if(budget.used>budget.total)throw Error('Stat allocation exceeds the '+budget.total+'-point limit. Refund '+(budget.used-budget.total)+' points.');
 }
 if(input.equipment!==undefined||s.planning){s.equipment={};for(const slot of Object.keys(GEAR_SLOTS)){const id=input.equipment?.[slot]||'',item=cat.equipment?.find(i=>i.id===id);if(id&&(!item||!itemFits(data,s,item,slot)))throw Error('This equipment does not fit the selected class or slot.');s.equipment[slot]=id;}if(s.equipment.ring1&&s.equipment.ring1===s.equipment.ring2)throw Error('Choose two different rings.');}
 if(input.statChoices!==undefined||s.planning){s.statChoices={};for(const id of s.general){const n=data.nodes.find(n=>n.id===id);if(n?.tier!=='STAT')continue;const value=input.statChoices?.[id]||cat.bases.find(b=>b.id===c.base)?.stat.toLowerCase()||'strength';if(!STAT_KEYS.includes(value))throw Error('Choose a valid stat for each STAT node.');s.statChoices[id]=value;}}
 return s;
}
function itemFits(data,s,item,slot){if(!visibleGearSlots(s).includes(slot)||item.slot!==GEAR_SLOTS[slot]||item.base&&item.base!==s.character.base)return false;
 const subtype=item.subtype.toLowerCase();if(slot==='offhand'&&!(s.character.base==='rogue'?/dagger/.test(subtype):s.super.classId==='super-berserker'&&/one-handed sword/.test(subtype)))return false;
 if(slot==='quiver'&&!/quiver/.test(subtype))return false;if(slot==='weapon'&&s.character.base==='archer'&&!/bow/.test(subtype))return false;
 if(slot==='weapon'&&s.character.base==='rogue'&&!/dagger/.test(subtype))return false;
 const other=slot==='offhand'?data.characterCatalog.equipment.find(i=>i.id===s.equipment?.weapon):null;if(other&&/two-handed/i.test(other.subtype))return false;
 if(slot==='weapon'&&/two-handed/i.test(item.subtype)&&s.equipment?.offhand)return false;
 const required=item.effects.find(line=>/^Super: /i.test(line));if(required&&required.slice(7).trim()!==data.classDefinitions.find(c=>c.id===s.super.classId)?.name)return false;return true;}
function planner(data,previous){
 let s=previous?copy(previous):empty();s.planning=true;s.character.level=70;s.character.superStage=3;s.character.ultraStage=s.ultra.classId?3:0;s.character.gemcutter=5;
 if(!previous){s.character.race='sobekan';s.character.lineage='tebtun';s.character.origin='exile';s.character.base='warrior';s.super.classId='super-knight';s.ultra.classId='ultra-paladin';s.character.ultraStage=3;const skills=availableSkills(data,s);s.loadout=[...skills.filter(k=>!k.isUltra).slice(0,3).map(k=>({skillId:k.id,gems:[]})),null];s.ultimate={skillId:skills.find(k=>k.isUltra).id,gems:[]};}
 if(s.stats&&s.statMode==='pool')trimStats(data,s);return validate(data,s);
}
function canToggle(data,state,mode,nodeId){
 const t=tree(data,state,mode),n=t.nodes.find(n=>n.id===nodeId),list=ids(state,mode);if(!n)return 'Choose the class for this tree first.';
 if(!ready(data,state))return 'Finish character setup first.';
 if(mode!=='general'&&n.tier==='GATE')return 'This class gate is automatic.';
 const gate=state.general.find(id=>data.nodes.find(n=>n.id===id)?.tier==='GATE');
 if(mode==='general'&&n.tier==='GATE'){
  if(gate&&gate!==nodeId)return 'Only one gate can be chosen. Reset the tree to choose another.';
  if(gate===nodeId&&(list.length>1||state.super.nodes.length||state.ultra.nodes.length))return 'Reset the trees before removing your starting gate.';
 }else{
  if(!gate)return 'Choose one starting gate in the General tree first.';
  if(!list.includes(nodeId)){
   if(points(data,state,mode)>=budgets(state)[mode])return 'No points left in this tree at the selected progression.';
   const chosen=new Set(list);if(mode!=='general')for(const root of t.nodes.filter(n=>n.tier==='GATE'))chosen.add(root.id);
   if(![...(graph(t).get(nodeId)||[])].some(id=>chosen.has(id)))return 'Allocate a connected node leading to this one first.';
  }else if(!connected(t,list.filter(id=>id!==nodeId),mode))return 'Removing this node would disconnect your build. Remove the outer nodes first.';
  else if(mode==='general'&&n.tier==='STAT'&&state.statMode==='pool'&&statBudget(data,state).remaining<2)return 'Refund '+(2-statBudget(data,state).remaining)+' stat points before removing this STAT node.';
 }
 return '';
}
function toggle(data,state,mode,nodeId){const problem=canToggle(data,state,mode,nodeId);if(problem)throw Error(problem);const s=copy(state),list=ids(s,mode);setIds(s,mode,list.includes(nodeId)?list.filter(id=>id!==nodeId):[...list,nodeId]);return validate(data,s);}
function configure(data,state,patch){
 const s=copy(state),cat=data.characterCatalog;Object.assign(s.character,patch);delete s.character.superId;delete s.character.ultraId;
 const c=s.character,race=cat.races.find(r=>r.id===c.race);if(!race?.lineages.some(l=>l.id===c.lineage))c.lineage='';
 if(s.planning){
  c.level=70;c.superStage=3;c.gemcutter=5;
  if(patch.race!==undefined&&!c.lineage)c.lineage=race?.lineages[0]?.id||'';
  if(patch.ultraId){const parent=cat.ultraParents[patch.ultraId],def=classes(data,'super').find(d=>d.id===parent);s.super.classId=parent;c.base=def.base.toLowerCase();}
  else if(patch.superId){const def=classes(data,'super').find(d=>d.id===patch.superId);if(def)c.base=def.base.toLowerCase();}
  if(patch.base!==undefined&&patch.superId===undefined&&patch.ultraId===undefined){s.super.classId=classes(data,'super').find(d=>d.base.toLowerCase()===c.base)?.id||'';s.ultra.classId='';}
  if(patch.superId!==undefined&&patch.ultraId===undefined)s.ultra.classId='';
  c.ultraStage=(patch.ultraId!==undefined?patch.ultraId:s.ultra.classId)?3:0;
 }
 c.level=Math.max(1,Math.min(MAX_LEVEL,Math.round(c.level)||1));c.superStage=Math.min(c.superStage,c.level>=30?3:c.level>=25?2:c.level>=20?1:0);if(c.superStage<3)c.ultraStage=0;
 if(patch.superId!==undefined)s.super.classId=patch.superId;if(patch.ultraId!==undefined)s.ultra.classId=patch.ultraId;
 if(!classes(data,'super').some(d=>d.id===s.super.classId&&d.base.toLowerCase()===c.base)||!c.superStage)s.super.classId='';
 if(cat.ultraParents[s.ultra.classId]!==s.super.classId||!c.ultraStage)s.ultra.classId='';
 for(const mode of MODES){const t=tree(data,s,mode),allowed=new Set(t.nodes.map(n=>n.id));let list=ids(s,mode).filter(id=>allowed.has(id));while(list.length&&(!connected(t,list,mode)||list.filter(id=>t.nodes.find(n=>n.id===id).tier!=='GATE').length>budgets(s)[mode]))list.pop();setIds(s,mode,list);}
 if(!ready(data,s)){s.general=[];s.super.nodes=[];s.ultra.nodes=[];s.loadout=[null,null,null,null];s.ultimate=null;}
 const available=new Set(availableSkills(data,s).map(k=>k.id));s.loadout=s.loadout.map(row=>row&&available.has(row.skillId)?{skillId:row.skillId,gems:[]}:null);s.ultimate=s.ultimate&&available.has(s.ultimate.skillId)?{skillId:s.ultimate.skillId,gems:[]}:null;
 const oldRows=[...state.loadout,state.ultimate].filter(Boolean);for(const row of [...s.loadout,s.ultimate].filter(Boolean)){const skill=cat.skills.find(k=>k.id===row.skillId);for(const id of oldRows.find(old=>old.skillId===row.skillId)?.gems||[]){const gem=cat.gems.find(g=>g.id===id);if(gem&&!gemProblem(data,s,skill,gem,row.gems))row.gems.push(id);}}
 if(s.planning){for(const slot of Object.keys(GEAR_SLOTS)){const item=cat.equipment?.find(i=>i.id===s.equipment?.[slot]);if(item&&!itemFits(data,s,item,slot))s.equipment[slot]='';}}
 if(s.stats&&s.statMode==='pool')trimStats(data,s);return validate(data,s);
}
function setSkill(data,state,index,skillId){
 if(!Number.isInteger(index)||index<0||index>3)throw Error('Choose one of the four skill slots.');
 const s=copy(state),skill=skillId?availableSkills(data,s).find(k=>k.id===skillId):null;
 if(skillId&&!skill)throw Error('A skill is unavailable for this class path or progression.');
 if(skill?.isUltra&&index!==3)throw Error('Choose the Ultra in skill slot 4.');
 const previous=index===3&&s.ultimate?s.ultimate:s.loadout[index],row=skill?previous?.skillId===skillId?previous:{skillId,gems:[]}:null;
 if(index===3){s.ultimate=skill?.isUltra?row:null;s.loadout[3]=skill?.isUltra?null:row;}else s.loadout[index]=row;
 return validate(data,s);
}
function compact(data,state){const s=validate(data,state);return {v:2,n:s.name,d:s.notes,c:s.character,g:s.general,s:s.super,u:s.ultra,l:s.loadout,x:s.ultimate,...(s.planning?{p:true}:{}),...(s.stats?{a:s.stats,m:s.statMode}:{}),...(s.equipment?{e:s.equipment}:{}),...(s.statChoices?{q:s.statChoices}:{}),...(s.statAdjustment?{j:s.statAdjustment}:{})};}
function expand(data,p){if(!p||p.v!==2)throw Error('This code uses an older node-only format. Create a character build to use connected allocation.');return validate(data,{version:2,name:p.n,notes:p.d||'',character:p.c,general:p.g,super:p.s,ultra:p.u,loadout:p.l,ultimate:p.x,planning:p.p,stats:p.a,equipment:p.e,statChoices:p.q,statMode:p.m,statAdjustment:p.j});}
function encode(data,state){const bytes=new TextEncoder().encode(JSON.stringify(compact(data,state)));return 'FL2-'+btoa(String.fromCharCode(...bytes)).replace(/\+/g,'-').replace(/\//g,'_').replace(/=+$/,'');}
function decode(data,text){if(typeof text!=='string')throw Error('Paste a build code or link.');let token=text.trim();if(/^https?:/i.test(token)){let u;try{u=new URL(token);}catch{throw Error('Invalid build link.');}token=new URLSearchParams(u.hash.slice(1)).get('build')||'';}if(!token.startsWith('FL2-'))throw Error('Use an FL2 build code or a new build link.');token=token.slice(4);if(token.length>30000||!/^[A-Za-z0-9_-]+$/.test(token))throw Error('Invalid build code.');try{const raw=atob(token.replace(/-/g,'+').replace(/_/g,'/'));return expand(data,JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(Uint8Array.from(raw,c=>c.charCodeAt(0)))));}catch(e){if(e instanceof SyntaxError)throw Error('Invalid build code.');throw e;}}
return {LIMITS,STAT_KEYS,GEAR_SLOTS,statBudget,visibleGearSlots,planner,itemFits,empty,classes,tree,ids,points,budgets,ready,graph,connected,canToggle,validate,toggle,configure,setSkill,availableSkills,sockets,gemProblem,compact,expand,encode,decode};
});
