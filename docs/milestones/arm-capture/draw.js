// A brass drawing-room automaton. Each limb is attached to a physical pin.
const canvas = document.querySelector("canvas");
const g=canvas.getContext("2d",{alpha:false});
const tau=Math.PI*2;
const palette={shoulder:"#19f5f2",elbow:"#ff238d",wrist:"#a4ff1a"};
function circle(x,y,r,fill,line,width=1){
 g.beginPath();g.arc(x,y,r,0,tau);paint(fill,line,width)
}
function box(x,y,w,h,r,fill,line,width=1){
 g.beginPath();g.roundRect(x,y,w,h,r);paint(fill,line,width)
}
function paint(fill,line,width){
 if(fill){g.fillStyle=fill;g.fill()}
 if(line){g.lineWidth=width;g.strokeStyle=line;g.stroke()}
}
function poly(points,fill,line,width=1){
 g.beginPath();g.moveTo(...points[0]);points.slice(1).forEach(pt=>g.lineTo(...pt));g.closePath();paint(fill,line,width)
}
function grad(x,y,u,v,colors){
 const f=g.createLinearGradient(x,y,u,v);colors.forEach((s,i)=>f.addColorStop(i/(colors.length-1),s));return f
}
const dark='#10212a',ink='#0d2028',cream='#fde6ac',gold='#daad5c',shadow='#77543a';
const brass=(x,y,w,h)=>grad(x,y,x+w,y+h,['#865025','#f5c984','#fff0ad','#b47640','#64482f']);
const enamel=(x,y,w,h)=>grad(x,y,x+w,y+h,['#192e37','#477283','#365567','#112638']);
function pin(x,y,r){
 circle(x,y,r,brass(x-r,y-r,2*r,2*r),dark,2);box(x-r*.63,y-1,r*1.26,2,1,shadow)
}
function letter(text,x,y,size,color,align='left'){
 g.font='600 '+size+'px monospace';g.fillStyle=color;g.textAlign=align;g.fillText(text,x,y)
}
function backdrop(){
 box(0,0,720,960,0,grad(0,0,720,960,['#112735','#294455','#0b1c2b']))
 for(let x=28;x<720;x+=32)box(x,88,1,778,0,'#83adc218')
 for(let y=96;y<880;y+=32)box(28,y,656,1,0,'#83adc218')
 box(21,21,678,918,16,null,'#648390',1.5)
 box(29,29,662,902,12,null,'#64839077',1)
 ;[38,682].forEach(x=>[40,920].forEach(y=>pin(x,y,5)))
 letter('B E A C O N',58,69,24,cream)
 letter('ARM STUDY   /   01',658,66,16,'#a1bcc2','right')
 box(52,85,616,1,0,'#bdc9bc99')
 // Etched protractor and drafting arcs.
 for(let r of [190,360,421,428]){
  g.beginPath();g.arc(200,460,r,-Math.PI/2+.24,Math.PI/2)
  paint(null,'#aecbd347',r===421?2:1)
 }
 for(let a=0;a<=150;a+=2){
  const u=Math.sin(a*Math.PI/180),v=Math.cos(a*Math.PI/180)
  let r=a%30===0?398:a%10===0?408:414
  g.beginPath();g.moveTo(200+r*u,460+r*v);g.lineTo(200+421*u,460+421*v);paint(null,a%10?'#7795a2':'#dfbc81',a%10?1:2)
  if(a%30===0&&a)letter(a+'°',200+450*u,465+450*v,15,'#b3c9cc','center')
 }
 // Cast base, stationary spine and backplate.
 box(48,888,232,26,6,enamel(44,875,0,44),dark,3)
 box(53,887,220,4,0,gold)
 box(73,850,113,36,8,brass(73,0,110,0),ink,3)
 box(93,784,72,73,4,enamel(91,0,75,0),ink,4)
 for(let y=745;y<840;y+=13)box(87,y,85,9,4,brass(87,y,90,4),dark,2)
 box(57,640,151,154,26,enamel(60,0,164,0),dark,6)
 box(61,702,141,34,4,brass(55,0,154,0),ink,3)
 for(let x=75;x<180;x+=18)pin(x,718,4)
 box(90,353,155,350,55,enamel(90,0,160,0),ink,7)
 box(115,307,70,100,16,brass(120,0,70,0),dark,5)
 for(let y=339;y<390;y+=14)box(108,y,84,8,3,shadow,ink,2)
 box(68,382,194,249,60,brass(68,0,199,0),ink,6)
 box(73,390,180,216,54,enamel(73,0,174,70),ink,3)
 box(88,419,36,155,16,dark,'#7899a0',2)
 for(let y=435;y<=556;y+=15)box(95,y,22,6,3,gold,dark)
 for(let y=416;y<=572;y+=52)pin(139,y,5)
 for(let y=648;y<=689;y+=16)box(80,y,134,10,5,brass(87,0,127,0),ink,2)
 // Profile with a monocular lens looking to the right.
 box(93,186,159,153,50,brass(100,185,158,150),dark,6)
 box(130,178,42,18,4,brass(130,178,42,12),dark,3)
 box(188,214,78,79,22,dark,'#ffdea3',3)
 box(199,226,72,55,18,enamel(215,230,10,50),'#a97742',3)
 box(239,234,25,39,12,cream,dark,3)
 box(251,241,12,21,6,'#733923')
 box(220,302,30,7,3,dark)
 circle(118,265,54,enamel(80,212,85,100),dark,6)
 circle(118,265,40,brass(85,240,74,60),gold,2)
 circle(118,265,28,dark,'#f8e0b0',3);pin(118,265,13)
 for(let i=0;i<8;i++)pin(118+46*Math.cos(tau*i/8),265+46*Math.sin(tau*i/8),4)
 letter('SYNTHETIC    •    60 Hz',661,910,16,'#b8c8bc','right')
}
function limb(a,b,r){
 const length=Math.hypot(b[0]-a[0],b[1]-a[1])
 g.save();g.translate(...a);g.rotate(-Math.atan2(b[0]-a[0],b[1]-a[1]))
 box(-r,0,r*2,length,14,brass(-r,0,2*r,2),ink,6)
 box(-r+5,18,2*r-10,length-32,15,enamel(-r,0,2*r,0),ink,2)
 box(-r+11,31,6,length-62,3,'#9bbdc7')
 box(-r,41,2*r,10,3,brass(-r,0,r*2,0),dark,2)
 box(-r,length-51,2*r,9,3,brass(-r,0,r*2,0),dark,2)
 box(-6,59,12,length-117,6,'#122a39','#87a2a3',1)
 box(-2,63,4,length-125,2,gold)
 g.restore()
}
function hand(pt,degrees){
 g.save();g.translate(...pt);g.rotate(-degrees*Math.PI/180)
 box(-20,5,40,49,10,brass(-20,0,42,0),ink,4)
 for(let i=0;i<3;i++){let x=i*12-18;box(x,46,12,24+(i===1?4:0),6,brass(x,42,12,0),dark,2)}
 box(15,24,12,26,6,gold,dark,2);g.restore()
}
function jewel(pt,color,r){
 const [x,y]=pt
 circle(x,y,r,brass(x-r,y-r,r*2,r*2),ink,4)
 circle(x,y,r-5,dark,cream,1)
 circle(x,y,16,color)
}
function render(p){
 backdrop()
 const {shoulder,elbow,wrist}=p.joints;
 hand(wrist,p.upper+p.flex)
 limb(shoulder,elbow,30);limb(elbow,wrist,24)
 jewel(shoulder,palette.shoulder,39);jewel(elbow,palette.elbow,32);jewel(wrist,palette.wrist,26)

}

// Down is 0°, forward is 90°. The elbow rotates relative to the upper link.
function pose(tick){
 const keys=[[0,1,1],[7,1,1],[44,121,62],[80,76,11],[116,128,65],[155,1,1],[161,1,1]]
 const i=Math.max(1,keys.findIndex(([t])=>t>=tick))
 const [a,start,bend]=keys[i-1],[b,end,finish]=keys[i]
 const f=(1-Math.cos(Math.PI*(tick-a)/(b-a)))/2
 const upper=start+(end-start)*f,flex=bend+(finish-bend)*f
 const link=([x,y],deg,len)=>[x+len*Math.sin(deg*Math.PI/180),y+len*Math.cos(deg*Math.PI/180)]
 const shoulder=[200,460],elbow=link(shoulder,upper,190),wrist=link(elbow,upper+flex,170)
 return {tick,upper,flex,joints:{shoulder,elbow,wrist}}
}
