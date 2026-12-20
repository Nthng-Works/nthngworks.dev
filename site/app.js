'use strict';
const $ = id => document.getElementById(id);
const storage = {get(key, fallback) {try {return JSON.parse(localStorage.getItem('nthng.' + key)) ?? fallback;} catch {return fallback;}}, set(key, value) {try {localStorage.setItem('nthng.' + key, JSON.stringify(value));} catch {}}};
let toastTimer;
function toast(message) {$('toast').textContent = message; $('toast').classList.add('show'); clearTimeout(toastTimer); toastTimer = setTimeout(() => $('toast').classList.remove('show'), 4200);}
function theme(value) {document.documentElement.dataset.theme = value; $('theme').setAttribute('aria-label', `Switch to ${value === 'dark' ? 'light' : 'dark'} theme`); document.querySelector('meta[name="theme-color"]').content = value === 'dark' ? '#0b1016' : '#eef2f4'; storage.set('theme', value);}
function toggleTheme() {theme(document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark');}
theme(storage.get('theme', 'dark') === 'light' ? 'light' : 'dark');
$('theme').addEventListener('click', toggleTheme);
$('year').textContent = new Date().getFullYear();
$('menu').addEventListener('click', () => {$('menu').setAttribute('aria-expanded', String($('navigation').classList.toggle('open')));});
$('navigation').addEventListener('click', event => {if (event.target.closest('a')) {$('navigation').classList.remove('open'); $('menu').setAttribute('aria-expanded', 'false');}});

const gems = {coffee: ['Caffeine acquired', 'One terminal. One extremely virtual coffee.', '☕'], pixel: ['The suspicious pixel', 'It was, in fact, worth clicking.', '■'], retro: ['A familiar sequence', 'Old-school cheat codes still work here.', '⌘'], brand: ['Persistent curiosity', 'Five clicks. A completely unnecessary secret.', '✦']};
const stored = storage.get('discoveries', []);
const found = new Set(Array.isArray(stored) ? stored.filter(key => key in gems) : []);
function renderDiscoveries() {$('discoveryCount').textContent = `${found.size} / 4`; $('discoveryList').replaceChildren(); Object.entries(gems).forEach(([key, data]) => {const row = document.createElement('div'); row.className = 'discovery-item' + (found.has(key) ? ' found' : ''); const icon = document.createElement('span'); icon.className = 'gem-icon'; icon.textContent = found.has(key) ? data[2] : '?'; const text = document.createElement('div'), title = document.createElement('strong'), note = document.createElement('small'); title.textContent = found.has(key) ? data[0] : 'Something still hidden'; note.textContent = found.has(key) ? data[1] : ({coffee:'A terminal can do more than list files.',pixel:'One pixel is slightly out of place.',retro:'A classic game might have taught you the sequence.',brand:'Some things reward a little persistence.'}[key]); text.append(title, note); row.append(icon, text); $('discoveryList').append(row);});}
function unlock(key) {if (found.has(key)) return; found.add(key); storage.set('discoveries', [...found]); renderDiscoveries(); toast(`✦ discovery unlocked: ${gems[key][0]} (${found.size}/4)`);}
renderDiscoveries();
$('discoveries').addEventListener('click', () => {$('discoveryDialog').showModal();});
$('closeDiscovery').addEventListener('click', () => $('discoveryDialog').close());
$('oddPixel').addEventListener('click', () => {unlock('pixel'); $('discoveryDialog').showModal();});
let brandClicks = 0, lastBrandClick = 0;
$('brand').addEventListener('click', () => {if (Date.now() - lastBrandClick > 2500) brandClicks = 0; lastBrandClick = Date.now(); if (++brandClicks >= 5) {document.body.classList.toggle('notebook-mode'); unlock('brand'); brandClicks = 0;}});

const terminal = $('terminalOutput'), history = []; let historyIndex = 0;
function output(text, style = '') {const row = document.createElement('div'); row.className = 'terminal-response ' + style; row.textContent = text; terminal.append(row); while (terminal.children.length > 70) terminal.firstElementChild.remove(); terminal.scrollTop = terminal.scrollHeight;}
function jump(id) {document.getElementById(id)?.scrollIntoView({behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'instant' : 'smooth'});}
function run(raw) {const input = raw.trim(); if (!input) return; history.push(input); historyIndex = history.length; const prompt = document.createElement('div'); prompt.className = 'terminal-line'; const prefix = document.createElement('span'); prefix.className = 'prompt'; prefix.textContent = '~ $'; prompt.append(prefix, document.createTextNode(' ' + input)); terminal.append(prompt); const command = input.toLowerCase();
 if (command === 'clear') terminal.replaceChildren();
 else if (command === 'help') output('Available commands:\n  ls                 look around\n  projects           see what escaped localhost\n  commissions        work made for others\n  cat README.md      the short version\n  theme              toggle the lights\n  date               your local time\n  pwd                where you are\n  secrets            a small hint\n  clear              fresh start\n\nSome commands are not on the list. Stay curious.');
 else if (command === 'ls' || command === 'ls -a') output('projects/     commissions/     playground/     README.md\n.github/      questionable-ideas/\n\nTip: try projects, or cat README.md.');
 else if (command === 'projects') {output('Skript Studio     skript.nthngworks.dev\nThe pixel garden  ./#playground\n\nTaking you to the workbench…'); jump('projects');}
 else if (command === 'commissions') {output('Client work lives in ~/commissions. Taking you there…'); jump('commissions');}
 else if (command === 'playground') {output('No productivity allowed beyond this point.'); jump('playground');}
 else if (command === 'cat readme.md' || command === 'whoami') output('Nthng Works\nA small workshop for code, web tools, Minecraft things,\nand the occasional overly ambitious side project.\n\nGitHub: github.com/Nthng-Works\nContact: support@nthngworks.dev');
 else if (command === 'theme') {toggleTheme(); output('Lights ' + (document.documentElement.dataset.theme === 'dark' ? 'off. Much better.' : 'on. Bold choice.'));}
 else if (command === 'date') output(new Date().toLocaleString());
 else if (command === 'pwd') output('~/nthngworks/a-small-corner-of-the-internet');
 else if (command === 'secrets') output('A hint: long coding sessions require a warm beverage.\nAlso: some pixels look more suspicious than others.\n\nNothing here runs commands on the server. It’s a browser toy.');
 else if (command === 'coffee' || command === 'sudo make coffee' || command === 'brew coffee') {output('   ( (\n    ) )\n  .------.\n  |      |]\n  \\______/\n\nCoffee compiled successfully.\nWarning: may contain zero actual caffeine.', 'art'); unlock('coffee');}
 else if (command === 'sudo' || command.startsWith('sudo ')) output('Nice try. You have all the permissions to make a virtual coffee.\nTry: sudo make coffee');
 else if (command === 'hello' || command === 'hi') output('hello, world. and hello, you.');
 else if (command === '42') output('Correct. Still looking for the question, though.');
 else if (command === 'git status') output('On branch curiosity\nChanges not staged for commit:\n  modified: sleep-schedule.txt\n\nNo productivity detected.');
 else if (command === 'rm -rf /') output('Removed: unnecessary meetings, buzzwords, and 12 tracking pixels.\nYour actual files are fine. This is a browser toy.');
 else output(`Command not found: ${input}\nTry help. Or trust your instincts.`);
 terminal.scrollTop = terminal.scrollHeight;
}
$('terminalForm').addEventListener('submit', event => {event.preventDefault(); run($('terminalInput').value); $('terminalInput').value = '';});
document.querySelectorAll('[data-command]').forEach(button => button.addEventListener('click', () => {run(button.dataset.command); $('terminalInput').focus({preventScroll:true});}));
$('terminalInput').addEventListener('keydown', event => {if (event.key === 'ArrowUp' || event.key === 'ArrowDown') {event.preventDefault(); historyIndex = Math.max(0, Math.min(history.length, historyIndex + (event.key === 'ArrowUp' ? -1 : 1))); $('terminalInput').value = history[historyIndex] || '';}});

const canvas = $('pixelCanvas'), ctx = canvas.getContext('2d'), cols = 60, rows = 21, size = 16;
const pixels = new Map(); let brush = '#f59878', painting = false, keyboardCell = [30,10], keyboardActive = false, lastPainted = null;
function drawGarden() {ctx.fillStyle = '#0d141b'; ctx.fillRect(0,0,canvas.width,canvas.height); for(let y=0;y<rows;y++) for(let x=0;x<cols;x++) {ctx.fillStyle = pixels.get(`${x},${y}`) || '#1c2732'; ctx.fillRect(x*size+4,y*size+4,8,8);} if(keyboardActive) {ctx.strokeStyle = '#e9edf0';ctx.lineWidth=1;ctx.strokeRect(keyboardCell[0]*size+1,keyboardCell[1]*size+1,14,14);} $('pixelCount').textContent = `${pixels.size} ${pixels.size===1?'pixel':'pixels'} planted`;}
function seedGarden() {pixels.clear(); const palette = ['#f59878','#9be6c5','#b9a2f6','#ead699']; const phase = Math.random()*6; for(let x=8;x<53;x++) {const y=Math.round(10+Math.sin(x*.17+phase)*4);for(let n=0;n<3;n++)if(Math.random()>.15)pixels.set(`${x},${y+n}`,palette[(Math.floor(x/12)+n)%4]);} for(let n=0;n<30;n++) pixels.set(`${Math.floor(Math.random()*cols)},${Math.floor(Math.random()*rows)}`,'#465968'); drawGarden();}
function paint(event) {const bounds = canvas.getBoundingClientRect();const x=Math.max(0,Math.min(cols-1,Math.floor((event.clientX-bounds.left)/bounds.width*cols))),y=Math.max(0,Math.min(rows-1,Math.floor((event.clientY-bounds.top)/bounds.height*rows))); const point=[x,y]; if(lastPainted) {const steps=Math.max(Math.abs(x-lastPainted[0]),Math.abs(y-lastPainted[1]));for(let i=0;i<=steps;i++){const fraction=steps?i/steps:0;pixels.set(`${Math.round(lastPainted[0]+(x-lastPainted[0])*fraction)},${Math.round(lastPainted[1]+(y-lastPainted[1])*fraction)}`,brush);}} else pixels.set(`${x},${y}`,brush);lastPainted=point;keyboardCell=point;drawGarden();}
canvas.addEventListener('pointerdown', event => {painting=true;keyboardActive=false;lastPainted=null;canvas.setPointerCapture(event.pointerId);paint(event);});canvas.addEventListener('pointermove', event=>{if(painting)paint(event);});for(const type of ['pointerup','pointercancel','lostpointercapture'])canvas.addEventListener(type,()=>{painting=false;lastPainted=null;});
canvas.addEventListener('keydown', event=>{const movement={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,-1],ArrowDown:[0,1]}[event.key];if(movement){event.preventDefault();keyboardActive=true;keyboardCell=[Math.max(0,Math.min(cols-1,keyboardCell[0]+movement[0])),Math.max(0,Math.min(rows-1,keyboardCell[1]+movement[1]))];drawGarden();}else if(event.code==='Space'){event.preventDefault();keyboardActive=true;pixels.set(keyboardCell.join(','),brush);drawGarden();}});
canvas.addEventListener('blur',()=>{keyboardActive=false;drawGarden();});
document.querySelectorAll('[data-color]').forEach(button=>button.addEventListener('click',()=>{brush=button.dataset.color;document.querySelectorAll('[data-color]').forEach(item=>{item.classList.toggle('active',item===button);item.setAttribute('aria-pressed',String(item===button));});}));$('seed').addEventListener('click',seedGarden);$('clearCanvas').addEventListener('click',()=>{pixels.clear();drawGarden();toast('A fresh patch of nothing. Make it yours.');});seedGarden();
const flower=['0000000000000000','0000003333000000','0000333113300000','0000311111300000','0003311221330000','0003311221330000','0000311111300000','0000333113300000','0000003333000000','0000000440000000','0000044444400000','0000000440000000'];
flower.forEach(line=>[...line].forEach(value=>{const dot=document.createElement('span');if(value!=='0')dot.style.background=({'1':'#f59878','2':'#ead699','3':'#b9a2f6','4':'#9be6c5'}[value]);$('gardenPreview').append(dot);}));

const paletteCommands=[['Browse projects','explore',()=>jump('projects')],['Browse commissions','client work',()=>jump('commissions')],['Open Skript Studio','project',()=>location.assign('https://skript.nthngworks.dev/')],['Visit the pixel garden','play',()=>jump('playground')],['Read the README','about',()=>jump('about')],['Switch theme','appearance',toggleTheme],['Focus the terminal','interact',()=>{$('terminalInput').focus();$('terminalInput').scrollIntoView({block:'center'});} ],['View source on GitHub','source',()=>location.assign('https://github.com/Nthng-Works/nthngworks.dev')],['Toggle retro scanlines','appearance',()=>{document.body.classList.toggle('crt');toast('Retro mode toggled. No CRT monitor required.');}],['Show discoveries','secrets',()=>{$('discoveryDialog').showModal();}]];
function renderPalette(){const query=$('paletteInput').value.toLowerCase();$('paletteResults').replaceChildren();paletteCommands.filter(([label,category])=>(label+' '+category).toLowerCase().includes(query)).forEach(([label,category,action])=>{const button=document.createElement('button');button.className='palette-option';button.type='button';const text=document.createElement('span'),tag=document.createElement('small');text.textContent=label;tag.textContent=category;button.append(text,tag);button.addEventListener('click',()=>{$('palette').close();action();});$('paletteResults').append(button);});if(!$('paletteResults').children.length){const empty=document.createElement('div');empty.className='palette-empty';empty.textContent='Nothing here. Try “projects”, “theme”, or “retro”.';$('paletteResults').append(empty);}}
function openPalette(){if($('discoveryDialog').open)$('discoveryDialog').close();$('paletteInput').value='';renderPalette();if(!$('palette').open)$('palette').showModal();$('paletteInput').focus();}
$('openPalette').addEventListener('click',openPalette);$('closePalette').addEventListener('click',()=>$('palette').close());$('paletteInput').addEventListener('input',renderPalette);$('paletteInput').addEventListener('keydown',event=>{if(event.key==='Enter'){event.preventDefault();$('paletteResults').querySelector('button')?.click();}if(event.key==='ArrowDown'){event.preventDefault();$('paletteResults').querySelector('button')?.focus();}});$('paletteResults').addEventListener('keydown',event=>{if(event.key!=='ArrowDown'&&event.key!=='ArrowUp')return;event.preventDefault();const buttons=[...$('paletteResults').querySelectorAll('button')],index=buttons.indexOf(document.activeElement);buttons[(index+(event.key==='ArrowDown'?1:-1)+buttons.length)%buttons.length]?.focus();});
let sequence=[];const konami=['ArrowUp','ArrowUp','ArrowDown','ArrowDown','ArrowLeft','ArrowRight','ArrowLeft','ArrowRight','b','a'];document.addEventListener('keydown',event=>{if((event.ctrlKey||event.metaKey)&&event.key.toLowerCase()==='k'){event.preventDefault();openPalette();return;}if(event.target.matches('input,textarea,canvas')||event.target.isContentEditable)return;sequence.push(event.key);sequence=sequence.slice(-10);if(sequence.every((key,index)=>key===konami[index])&&sequence.length===10){document.body.classList.toggle('crt');unlock('retro');sequence=[];}});
for(const dialog of [$('palette'),$('discoveryDialog')])dialog.addEventListener('click',event=>{if(event.target===dialog){const bounds=dialog.getBoundingClientRect();if(event.clientX<bounds.left||event.clientX>bounds.right||event.clientY<bounds.top||event.clientY>bounds.bottom)dialog.close();}});
fetch('/version.json',{cache:'no-store'}).then(response=>response.ok?response.json():null).then(version=>{if(version?.commit&&/^[a-f0-9]{40}$/.test(version.commit)){$('buildLabel').textContent='· '+version.commit.slice(0,7);$('buildLabel').title='Deployed from GitHub commit '+version.commit;}}).catch(()=>{});


// Published commission entries are maintained in commissions.json.
function commissionLink(value) {
 if (!value) return null;
 try {const url=new URL(value);return url.protocol==='https:'&&!url.username&&!url.password?url.href:null;} catch {return null;}
}
function commissionCard(entry) {
 const article=document.createElement('article');article.className='project commission-card';
 let imageUrl=null;
 if(typeof entry.image==='string'&&entry.image.startsWith('/')&&!entry.image.startsWith('//')){const parsed=new URL(entry.image,location.origin);if(parsed.origin===location.origin)imageUrl=parsed.href;}
 if(imageUrl){const image=document.createElement('img');image.className='commission-image';image.src=imageUrl;image.alt=entry.imageAlt||entry.title+' project preview';image.loading='lazy';article.append(image);}else{const art=document.createElement('div');art.className='commission-art';art.setAttribute('aria-hidden','true');const bracket=document.createElement('span');bracket.textContent='client-work/';art.append(bracket,document.createTextNode('{ }'));article.append(art);}
 const content=document.createElement('div');content.className='project-content';
 const top=document.createElement('div');top.className='project-topline';const category=document.createElement('span');category.className='project-type';category.textContent=entry.category||'COMMISSION';const year=document.createElement('span');year.className='pill subtle';year.textContent=String(entry.year);top.append(category,year);
 const title=document.createElement('h3');title.textContent=entry.title;const client=document.createElement('div');client.className='commission-client';client.textContent='Built for '+entry.client;const description=document.createElement('p');description.textContent=entry.summary;
 const bottom=document.createElement('div');bottom.className='project-bottom';const tags=document.createElement('div');tags.className='tags';for(const label of entry.tags||[]){const tag=document.createElement('span');tag.textContent=label;tags.append(tag);}bottom.append(tags);
 const link=commissionLink(entry.url);if(link){const anchor=document.createElement('a');anchor.className='project-link';anchor.href=link;anchor.target='_blank';anchor.rel='noopener noreferrer';anchor.textContent='Visit project +';bottom.append(anchor);}
 content.append(top,title,client,description,bottom);article.append(content);return article;
}
fetch('/commissions.json',{cache:'no-store'}).then(response=>{if(!response.ok)throw Error('Gallery unavailable');return response.json();}).then(entries=>{
 if(!Array.isArray(entries)||entries.some(entry=>!entry||typeof entry.title!=='string'||typeof entry.client!=='string'||typeof entry.summary!=='string'||!entry.year))throw Error('Invalid gallery');
 if(!entries.length)return;
 $('commissionGrid').replaceChildren(...entries.map(commissionCard));$('commissionGrid').hidden=false;$('commissionEmpty').hidden=true;
}).catch(()=>{$('commissionEmpty').hidden=true;$('commissionError').hidden=false;$('commissionError').textContent='The commission gallery couldn’t load. Please try again shortly.';});
