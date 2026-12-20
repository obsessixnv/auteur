// Opt in with node games/moonwell/check_markers.cjs /path/to/chrome
// Needs a built engine, Python, FFmpeg with libvpx-vp9 and a local Chromium.
// Set PYTHON or AUTEUR_ENGINE for non-default paths. Uses a disposable profile.
"use strict";
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const {spawn,execFileSync} = require("node:child_process");
const {pathToFileURL} = require("node:url");
const {setTimeout: delay} = require("node:timers/promises");

const chrome = process.argv[2] || process.env.CHROME;
assert(chrome,"Pass the path to your installed Chromium executable");
const root = path.resolve(__dirname,"../..");
process.env.PYTHONUTF8="1";
if(process.platform==="win32") process.env.AUTEUR_ENGINE ||= path.join(root,"target/release/eng.exe");
const config = path.join(root,"authoring/gestures/moonwell.json");
const read = file=>JSON.parse(fs.readFileSync(file,"utf8"));
const source = read(config);
const dir = fs.mkdtempSync(path.join(require("node:os").tmpdir(),"auteur markers "));
const file = name=>path.join(dir,name);
const python = (...args)=>execFileSync(process.env.PYTHON || (process.platform==="win32"?"python":"python3"),
    ["-B",...args],{cwd:root,encoding:"utf8",timeout:180000});
const verify = input=>JSON.parse(python("auteur","gestures",file("game"),input,"--case","orchid"));

// Private Chromium pipe, following docs/milestones/night-5/round-2/browser.cjs.
// Commands are serial. Reject page errors instead of waiting for a missing download.
async function* replies(pipe) {
    let buffer="";
    for await(const chunk of pipe.setEncoding("utf8")){
        buffer+=chunk;
        for(let n; (n=buffer.indexOf("\0"))>=0;){
            const reply=JSON.parse(buffer.slice(0,n));
            buffer=buffer.slice(n+1);
            if(reply.method==="Runtime.exceptionThrown")throw Error(JSON.stringify(reply.params));
            if(reply.error)throw Error(reply.error.message);
            if(reply.id)yield reply;
        }
    }
}

async function exercise(browser) {
    const input=replies(browser.stdio[4]);
    let id=0;
    async function send(method,params={},sessionId){
        browser.stdio[3].write(JSON.stringify({id:++id,method,params,sessionId})+"\0");
        const {value}=await input.next();
        assert.equal(value?.id,id,"Chromium stopped during "+method);
        return value.result;
    }
    const {targetId}=await send("Target.createTarget",{url:"about:blank"});
    const {sessionId}=await send("Target.attachToTarget",{targetId,flatten:true});
    const tab=(method,params)=>send(method,params,sessionId);
    await send("Browser.setDownloadBehavior",{behavior:"allow",downloadPath:dir});
    await tab("Emulation.setDeviceMetricsOverride",{width:1280,height:1040,deviceScaleFactor:1,mobile:false});
    await tab("Runtime.enable");
    await tab("Page.navigate",{url:pathToFileURL(file("page/index.html")).href});
    async function js(expression){
        const {result,exceptionDetails}=await tab("Runtime.evaluate",{expression,returnByValue:true,userGesture:true});
        if(exceptionDetails)throw Error(result.description);
        return result.value;
    }
    async function until(test,label){
        const deadline=Date.now()+120000;
        while(!await test()){
            if(Date.now()>deadline)throw Error("Timed out waiting for "+label);
            await delay(30);
        }
    }
    const click=selector=>js('document.querySelector('+JSON.stringify(selector)+').click()');
    const ready=ms=>until(()=>js('!document.querySelector("#ms").disabled && document.querySelector("#ms").valueAsNumber==='+ms+
        ' && document.querySelector("video").readyState>=2 && !document.querySelector("video").seeking'),"picture "+ms);
    async function go(ms){
        await js('document.querySelector("#ms").value='+ms);
        await click("#go");
        await ready(ms);
    }
    async function place({ms,joints}){
        await go(ms);
        for(const [name,[u,v]] of Object.entries(joints)){
            await click('[data-joint="'+name+'"]');
            const r=await js('document.querySelector("#picture").getBoundingClientRect().toJSON()');
            for(const type of ["mousePressed","mouseReleased"])
                await tab("Input.dispatchMouseEvent",{type,x:r.x+u*r.width,y:r.y+v*r.height,button:"left",clickCount:1});
        }
    }
    async function load(name){
        const {result}=await tab("Runtime.evaluate",{expression:'document.querySelector("#videoFile")'});
        await tab("DOM.setFileInputFiles",{objectId:result.objectId,files:[file(name+".webm")]});
        await ready(0);
    }
    async function download(name){
        await click("#export");
        await until(()=>fs.existsSync(file("poses.json")),"poses.json");
        fs.renameSync(file("poses.json"),file(name+".json"));
        const data=read(file(name+".json"));
        assert.deepEqual(data.controls,source.controls);
        return data.frames;
    }
    await until(()=>js('document.querySelector("#videoFile")!==null'),"annotation page");
    await load("clean");
    for(const frame of source.frames)await place(frame);
    const manual=await download("manual");
    assert.equal(manual.length,39);
    assert.deepEqual(manual.map(f=>f.ms),source.frames.map(f=>f.ms));
    for(const [i,frame] of manual.entries()){
        for(const [name,[x,y]] of Object.entries(source.frames[i].joints)){
            const [u,v,c]=frame.joints[name];
            assert(Math.abs(u-x)<.005 && Math.abs(v-y)<.005 && c===1,name+" at "+frame.ms);
        }
    }
    console.log("Manual placement passed for",manual.length,"samples");
    await click("#track summary");
    for(const name of ["clean","conflict"]){
        await load(name);
        await click("#picker");
        for(const i of [0,3,6])await place(source.frames[i]);
        await click("#scan");
        await until(()=>js('!document.querySelector("#scanning").open'),"scan");
        assert.equal(await js('document.querySelector("#apply").hidden'),false,await js('document.querySelector("#analysis").textContent'));
        await click("#apply");
        const frames=await download(name);
        const point=ms=>frames.find(row=>row.ms===ms)?.joints.left_wrist;
        if(name==="clean"){
            assert(await js('document.querySelector("#flags").hidden'));
            // Decoders can repeat a still at a boundary. Compare the entire
            // input recording below. A repeated neutral state is harmless.
            console.log("Clean marker count",frames.reduce((sum,row)=>sum+Object.keys(row.joints).length,0));
        }else{
            for(const ms of [900,933,967,3500,3533,3567,3600]){
                assert(frames.find(row=>row.ms===ms)?.joints.left_shoulder,"missing shoulder at "+ms);
                assert.equal(point(ms),undefined,"unexpected wrist at "+ms);
            }
            await click("#flags summary");
            const flagged=()=>js('Array.from(document.querySelectorAll("#flagList button"),b=>+b.dataset.ms)');
            assert.deepEqual(await flagged(),[900,933,967,1000]);
            await click('#flagList [data-ms="1000"]');
            await ready(1000);
            assert(await js('document.querySelector("[data-joint=left_wrist]").getAttribute("aria-pressed")==="true"'));
            assert.deepEqual(await download("reviewed"),frames);
            await click("#remove");
            assert.deepEqual(await flagged(),[900,933,967]);
            assert(!(await download("removed")).some(row=>row.ms===1000));
            await click("#undo");
            await ready(1000);
            assert.deepEqual(await flagged(),[900,933,967,1000]);
            await go(800);
            await click('[data-joint="left_wrist"]');
            await click("#unsure");
            await ready(900);
            await place({ms:900,joints:{left_wrist:source.frames[1].joints.left_wrist}});
            assert.deepEqual(await flagged(),[933,967,1000]);
            const [x,y]=(await download("fixed")).find(row=>row.ms===900).joints.left_wrist;
            const [u,v]=source.frames[1].joints.left_wrist;
            assert(Math.abs(x-u)<.005 && Math.abs(y-v)<.005,"manual correction at 900 ms");
            console.log("Lone distractor at 1000 ms detected as a wrist:",!!point(1000));
        }
        console.log(name,"scan passed for",frames.length,"samples");
    }
    await send("Browser.close");
}

async function run(){
    python("games/moonwell/make.py",file("game"));
    python("auteur","annotate",file("game"),config,"--case","orchid","--out",file("page"));
    python("games/moonwell/markers.py",file("clean.webm"));
    python("games/moonwell/markers.py",file("conflict.webm"),"--conflict");
    const browser=spawn(chrome,["--headless","--disable-gpu","--disable-background-networking","--disable-component-update","--disable-sync",
        "--no-first-run","--user-data-dir="+file("profile"),"--remote-debugging-pipe","about:blank"],
        {stdio:["ignore","ignore","inherit","pipe","pipe"],windowsHide:true});
    const closed=new Promise(done=>browser.once("exit",done));
    const failed=new Promise((_,reject)=>{
        browser.once("error",reject);
        browser.stdio[3].on("error",reject);
    });
    const timer=setTimeout(()=>browser.kill(),300000);
    try{
        await Promise.race([exercise(browser),failed]);
    }finally{
        clearTimeout(timer);
        if(browser.pid){
            if(browser.exitCode===null)browser.kill();
            await closed;
        }
        browser.stdio[4].destroy();
    }
    const reference=verify(config);
    for(const name of ["manual","clean"]){
        const report=verify(file(name+".json"));
        assert.equal(report.proposed_sha256,reference.proposed_sha256);
        assert.equal(report.ticks,805);
        assert.equal(report.result.hash,reference.result.hash);
        assert.equal(report.result.score,302);
        assert.equal(report.result.result,"won");
        console.log(name,"replayed",report.ticks,"ticks with score",report.result.score);
    }
}
process.exitCode=1;
run().then(()=>{process.exitCode=0}).catch(error=>console.error(error))
    .finally(()=>fs.rmSync(dir,{recursive:true,force:true,maxRetries:5}));
