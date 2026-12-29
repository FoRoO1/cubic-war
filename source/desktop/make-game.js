// Turns game/source.html (the web version) into the offline desktop page game/index.html.
const fs = require('fs');
const source = fs.readFileSync('game/source.html', 'utf8');
let s = source;
function swap(from, to) {
  if (!s.includes(from)) throw new Error('make-game: text not found: ' + from);
  s = s.replace(from, () => to);
}
const face = w => `@font-face{font-family:"Chakra Petch";font-weight:${w};src:url(chakra-petch-latin-${w}-normal.woff2) format("woff2")}`;
swap('<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Chakra+Petch:wght@500;700&display=swap">', `<style>${face(500)}${face(700)}</style>`);
swap('<script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script>', '<script src="three.min.js"></script>\n<script src="shim.js"></script>');
swap('<h2>Best players</h2>', '<h2>Your best runs</h2>');
swap('<h2>All players</h2>', '<h2 hidden>All players</h2>');
swap('<table><thead><tr><th>#</th><th>Player</th>', '<table hidden><thead><tr><th>#</th><th>Player</th>');
swap('<p class="sm" id="netnote"></p>', '<p class="sm" id="netnote" hidden></p>');
swap('function renderWorld(){', `function renderWorld(){
 const list=$('top');list.textContent='';
 (board.length?board.slice(0,5):[null]).forEach((r,i)=>{const li=document.createElement('li');
  if(!r)li.textContent='No runs yet.';else{const n=document.createElement('span'),b=document.createElement('b');n.textContent=(i+1)+'. '+r.m+', wave '+r.w;b.textContent=r.s;li.append(n,b);}
  list.append(li);});
 return;`);
swap('function renderBoard(){', "function renderBoard(){setTimeout(()=>renderWorld());");
swap('Co-op for up to 4. Friends need this page shared with them and must be signed in.', 'Co-op for up to 4. Friends join with your code. Steam must be running.');
swap('Parties are unavailable here. Open the shared page on claude.ai while signed in.', 'Start Steam, then relaunch the game to play in a party.');
swap('<div class="row"><button class="alt" data-go="scores">', '<div class="row" style="order:9"><button class="alt" onclick="desktop.quit()">Quit game</button></div>\n        <div class="row"><button class="alt" data-go="scores">');
swap("if(!document.fullscreenEnabled)$('full').hidden=true;", "$('full').onclick=()=>desktop.fullscreen();");
fs.writeFileSync('game/index.html', '<!doctype html><meta charset="utf-8"><style>body{margin:0}[hidden]{display:none!important}</style>\n' + s);
console.log('game/index.html written');

// Free web version: one self-contained page for any static host.
s = source;
swap('<h2>Best players</h2>', '<h2>Your best runs</h2>');
swap('<h2>All players</h2>', '<h2 hidden>All players</h2>');
swap('<table><thead><tr><th>#</th><th>Player</th>', '<table hidden><thead><tr><th>#</th><th>Player</th>');
swap('<p class="sm" id="netnote"></p>', '<p class="sm" id="netnote" hidden></p>');
swap('function renderWorld(){', `function renderWorld(){
 const list=$('top');list.textContent='';
 (board.length?board.slice(0,5):[null]).forEach((r,i)=>{const li=document.createElement('li');
  if(!r)li.textContent='No runs yet.';else{const n=document.createElement('span'),b=document.createElement('b');n.textContent=(i+1)+'. '+r.m+', wave '+r.w;b.textContent=r.s;li.append(n,b);}
  list.append(li);});
 return;`);
swap('function renderBoard(){', 'function renderBoard(){setTimeout(()=>renderWorld());');
swap('Co-op for up to 4. Friends need this page shared with them and must be signed in.', 'Co-op for up to 4. Send your friends this page and your code.');
swap('Parties are unavailable here. Open the shared page on claude.ai while signed in.', 'Parties could not load. Check your connection and reload.');
swap('<script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script>',
  '<script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script>\n<script src="https://cdn.jsdelivr.net/npm/peerjs@1.5.4/dist/peerjs.min.js"></script>\n<script>\n' + fs.readFileSync('shim-peer.js', 'utf8') + '</script>');
fs.mkdirSync('web', { recursive: true });
fs.writeFileSync('web/index.html', '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><style>body{margin:0}[hidden]{display:none!important}</style></head><body>\n' + s + '\n</body></html>');
console.log('web/index.html written');

// Models, maps and textures used by both builds.
fs.copyFileSync('game/kit.js', 'web/kit.js');
