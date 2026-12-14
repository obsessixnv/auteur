"use strict";
const fs = require("node:fs");
const vm = require("node:vm");
const assert = require("node:assert/strict");
const zlib = require("node:zlib");
const template = fs.readFileSync("review/page.html", "utf8");
function u32(n) { const b = Buffer.alloc(4); b.writeUInt32BE(n); return b; }
function chunk(name, body) {
  const b = Buffer.concat([Buffer.from(name), body]);
  return Buffer.concat([u32(body.length), b, u32(zlib.crc32(b))]);
}
function png(n) {
  const signature = Buffer.from([137,80,78,71,13,10,26,10]);
  const header = Buffer.concat([u32(1),u32(1),Buffer.from([8,2,0,0,0])]);
  const pixel = zlib.deflateSync(Buffer.from([0,n >> 16,n >> 8,n]));
  return "data:image/png;base64," + Buffer.concat([signature,chunk("IHDR",header),chunk("IDAT",pixel),chunk("IEND",Buffer.alloc(0))]).toString("base64");
}
const payloads = [
  "</script><script>globalThis.wasExecuted=true;</script>",
  "/*__QUEUE__*/[] + /*__REVIEW_DATA__*/null + /*__NOTES__*/[]",
  "=\"<img src=x onerror=alert()> & <a href='https://invalid'>",
  "🧀".repeat(160), "S".repeat(5000), "X\nY\rC\t\"\\N", "Žluťoučký kůň 日本語",
  "};\nfetch('https://invalid')\n//", "שלום עולם", "x\u2028y\u2029z", "`${1 + 1}`"
];
function make(seed, count, blankQueue) {
  const every = 1 + seed % 8;
  const ticks = seed === 7 ? 1 : 17 + (seed * 79 % 165);
  const frames = Math.floor(ticks / every) + 1;
  const sides = ["Before","After"].map((name,side) => ({
    name, file: "scene"+side+".world", pictures: Array.from({length: frames},(_,i)=>png(i+1000*side)),
    verdicts: count===1 ? [] : [{judge: "distance <i>unsafe</i>", subject:1, pass:!!side,
      text:'v: worst <img>, tolerance </script> 0.1 m,'}].concat(side?[]:[{judge:"other",subject:2,pass:true,text:"no evidence"}])
  }));
  const interesting = [0,ticks,ticks+1,every-1,Math.floor(every/2),1,2*every,
                       ticks+222,ticks-1,0,Math.floor(ticks/2),ticks];
  const notes = Array.from({length: count},(_,i)=>{
    const id = (seed*100+i).toString(16).padStart(16,"0");
    const tick = interesting[i] ?? (i * 13 + seed * 37) % (ticks+14);
    return {id,tick,world:"path/"+payloads[i%payloads.length]+"/demo.world",
      hash:(0x1234567890abcdefn - BigInt(i+seed)).toString(16),
      picture:png(100000+i+seed*100),text:payloads[(i+seed)%payloads.length],view:123+i,
      mode:i%3===0?"judge":"pbr",rehearsal:i%2===0,
      snapshot:"review/notes/"+id+"/state.snapshot",inputs:"review/notes/"+id+"/inputs.log"};
  });
  const data = {id:"0123456789abcdef", ticks, every, judgeFrom:0, ticksPerSecond:60, width:640, height:360, view:"view 1",
    changes:count===1?[]:payloads, sides,notes};
  const queue = blankQueue ? [] : [{id:"1123456789abcdef",choice:null,proposal:{
    world:payloads[0], tick:12, ticks:32, before:{judges:[],sounds:[]}, options:[0,1].map(i=>({
      name:payloads[i],changes:payloads,result:{judges:[],sounds:[]}
    }))
  }}];
  const serialize = d => JSON.stringify(d).replaceAll("<","\\u003c");
  const [start,rest] = template.split("/*__REVIEW_DATA__*/null");
  const [middle,end] = rest.split("/*__QUEUE__*/[]");
  return [start+serialize(data)+middle+serialize(queue)+end,data,queue];
}
const totals = {runs:0, notes:0, exact:0, nearest:0, outside:0, empty:0, local:0, offline:0};
function exercise(html,data,queue,local) {
  assert.equal(html.split("</script>").length, 2); const script = html.slice(html.indexOf("<script>")+8, html.indexOf("</script>"));
  const elements = {};
  const handlers = [];
  let focus = null, scrolled = null, nextFrame;
  class Element {
    constructor(tag) { this.tag=tag; this.children=[]; this.events={}; this.className=""; this.hidden=false; this.text=""; }
    set innerHTML(_) { throw Error("unsafe innerHTML"); }
    set src(value) { assert.match(value,/^data:image\/png;base64,iVBORw0KGgo[A-Za-z0-9+/=]+$/); this.image=value; }
    get src() { return this.image; }
    set textContent(t) { this.text=String(t); this.children=[]; }
    get textContent() { return this.text+this.children.map(c=>c.textContent).join(""); }
    appendChild(child) { this.children.push(child); return child; }
    setAttribute(k,v) {this[k]=v;}
    addEventListener(event,fn) { this.events[event]=fn; }
    focus() { focus=this; }
    click() {
      assert(![elements.approve,elements.reject,elements.queueLink].includes(this));
      assert(!this.disabled && !this.hidden);
      this.events.click({target:this});
    }
    scrollIntoView() { scrolled=this; }
    showModal() { assert(!this.open); this.open=true; }
    close() { assert(this.open); this.open=false; }
    tree() { return [this,...this.children.flatMap(c=>c.tree())]; }
    all(tag) { return this.tree().filter(a=>a.tag===tag); }
  }
  for(const a of html.split("<script>")[0].matchAll(/<([a-z0-9]+)\s[^>]*?\bid="([^"]*)"([^>]*)>/g)) {
    const [,tag,id,rest] = a;
    assert(!elements[id]);
    const e = elements[id] = new Element(tag);
    e.hidden = /\bhidden\b/.test(rest);
  }
  elements.speed.value = "1";
  const env = {
    document:{getElementById:id=>{assert(elements[id], "missing id "+id);return elements[id];},
      createElement:tag=>new Element(tag),querySelector:text=>{assert.equal(text,".decide .hint");return new Element("span");}},
    location:local?{hostname:"127.0.0.1",pathname:"/"+data.id+"/local/"}:{hostname:"",pathname:"/review.html"},
    requestAnimationFrame:fn=>{nextFrame=fn;}, matchMedia:()=>({matches:!local}),
    Image:class Image extends Element{constructor(){super("img");}},
    fetch:()=>{throw Error("unexpected request");}
  };
  vm.runInNewContext(script,env,{timeout:3000});
  assert.equal(env.wasExecuted,undefined);
  assert(nextFrame);
  nextFrame(0);
  totals.runs++; totals[local?"local":"offline"]++;
  const $ = elements;
  assert.equal($.rid.textContent,data.id);
  assert.equal($.films.all("img").length,2);
  assert.deepEqual($.films.all("img").map(img=>img.src),data.sides.map(s=>s.pictures[0]));
  assert.equal($.queue.hidden,!queue.length);
  assert.equal($.queueLink.hidden,!queue.length);
  assert.equal($.notes.hidden,!data.notes.length);
  assert.equal($.notesLink.hidden,!data.notes.length);
  assert.equal($.captures.children.length,data.notes.length);
  if (!data.notes.length) totals.empty++;
  else {
    $.notesLink.click();
    assert.equal(focus,$.notesTitle);
    assert.equal(scrolled,$.notes);
    assert($.notesLink.textContent.includes(data.notes.length+""));
  }
  if(queue.length) assert($.proposals.textContent.includes(queue[0].proposal.world));
  if (data.changes.length) assert.deepEqual($.changes.children.map(e=>e.textContent),data.changes);
  else assert.match($.changes.textContent,/No value differs/);
  for (const [i,n] of data.notes.entries()) {
    totals.notes++;
    const card = $.captures.children[i];
    const [photo,jump] = card.all("button");
    const [img] = card.all("img");
    assert.equal(card.all("h3")[0].textContent,"Tick "+n.tick);
    assert.equal(card.all("p")[0].textContent,n.text);
    assert.equal(card.all("img").length,1);
    assert.equal(img.src,n.picture);
    assert.equal(card.all("span").some(s=>s.textContent==="Scripted rehearsal"),n.rehearsal);
    for(const s of [n.hash,n.world,n.mode,"View "+n.view]) assert(card.textContent.includes(s),s);
    assert.deepEqual(card.all("code").map(c=>c.textContent),[n.snapshot,n.inputs,n.id]);
    assert(!card.all("a").length && !card.all("script").length);
    const previous=$.tick.textContent;
    photo.click();
    assert($.noteZoom.open);
    assert.equal($.zoomPicture.src,n.picture);
    assert.equal($.zoomPicture.className,"");
    assert($.zoomTitle.textContent.includes("tick "+n.tick));
    $.enlarge.click();
    assert.equal($.zoomPicture.className,"large");
    if (i%2) {$.enlarge.click(); assert.equal($.zoomPicture.className,"");}
    $.closeZoom.click();
    assert(!$.noteZoom.open);
    assert.equal($.tick.textContent,previous);
    if(n.tick>data.ticks) {
      totals.outside++;
      assert(!jump);
      assert.match(card.textContent,/Outside this review/);
    } else {
      jump.click();
      const f = data.sides[0].pictures.map((_,i)=>i).reduce((a,b)=>
        Math.abs(n.tick - b*data.every)<=Math.abs(n.tick - a*data.every)?b:a);
      const t = f * data.every;
      assert.equal(jump.textContent, t===n.tick?"Show film tick "+t:"Nearest film picture · tick "+t);
      totals[t===n.tick?"exact":"nearest"]++;
      assert.equal($.scrub.value,f);
      assert.equal($.play.textContent,"Play");
      assert.equal(scrolled,$.films);
      assert.equal(focus,$.scrub);
      nextFrame(500);
      assert($.tick.textContent.startsWith("tick "+t+" of "));
      assert.deepEqual($.films.all("img").map(img=>img.src),data.sides.map(s=>s.pictures[f]));
    }
  }
  $.scrub.events.input({target:{value:"0"}});
  $.back.click(); assert.equal($.scrub.value,0);
  $.forward.click(); assert.equal($.scrub.value,Math.min(1,data.sides[0].pictures.length-1));
  assert.equal($.verdict.hidden,true);
  assert(!$.approve.disabled && !$.reject.disabled);
}
for (let seed=0; seed<24; seed++) {
  for (const n of [0,1,24]) {
    const fixture = make(seed,n,seed%2===1);
    exercise(...fixture,seed%3===0);
  }
}
for(const p of process.argv.slice(2)) {
  const html=fs.readFileSync(p,"utf8");
  const data=JSON.parse(html.split("const DATA = ")[1].split(";\n")[0]);
  const queue=JSON.parse(html.split("const queue = ")[1].split(";\n")[0]);
  for (const local of [false,true]) exercise(html,data,queue,local);
}
assert(totals.notes>=600 && totals.nearest>0 && totals.exact>0 && totals.outside>0);
console.log("Passed 24 seeds, 0 / 1 / 24 notes, with and without queue. No requests or decisions.",totals);
