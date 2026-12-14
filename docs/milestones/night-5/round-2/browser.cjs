// Wait for real loads and decodes in a disposable local browser. Use
// private pipes inside the isolated process, without a debugging socket.
"use strict";
const {spawn} = require("node:child_process");
const browser = spawn("google-chrome-stable", [...process.argv.slice(2),
  "--remote-debugging-pipe","about:blank"],
  {stdio: ["ignore","ignore","inherit","pipe","pipe"]});
let id = 0, pending = new Map(), buffer = "";
browser.stdio[4].setEncoding("utf8");
browser.stdio[4].on("data", data=>{
  buffer += data;
  for(let n; (n=buffer.indexOf("\0"))>=0;) {
    const reply=JSON.parse(buffer.slice(0,n));
    buffer=buffer.slice(n+1);
    const done=pending.get(reply.id);
    if(!done) continue;
    pending.delete(reply.id);
    if(reply.error) done.reject(new Error(JSON.stringify(reply.error)));
    else done.resolve(reply.result);
  }
});
function send(method, params={}, sessionId) {
  return new Promise((resolve,reject)=>{
    pending.set(++id,{resolve,reject});
    browser.stdio[3].write(JSON.stringify({id,method,params,sessionId})+"\0");
  });
}
(async()=>{
  const {targetId} = await send("Target.createTarget",{url:"about:blank"});
  const {sessionId} = await send("Target.attachToTarget",{targetId,flatten:true});
  const tab = (name,params)=>send(name,params,sessionId);
  await tab("Page.enable");
  await tab("Page.navigate",{url:"file:///data/test.html"});
  const start = Date.now();
  let text="";
  while(Date.now()-start < 165000) {
    await new Promise(resolve=>setTimeout(resolve,200));
    const data=await tab("Runtime.evaluate",{expression:'document.querySelector("pre")?.textContent'});
    text=data.result?.value??"";
    if(text.endsWith("finished\n")) break;
  }
  process.stdout.write(text);
  await send("Browser.close");
})().catch(err=>{console.error(err);browser.kill();process.exitCode=1;});
