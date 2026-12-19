/** Wet pear wood and bracket fungi. Packed channels are depth or occlusion,
 * roughness and metallic. The height field also supplies the normal map.
 */
const { cos, sin, abs, sqrt, min, max, floor, imul, atan2, pow } = Math
const tau = 2*Math.PI
const sat = t => max(0,min(1,t))
const cubic = t => t*t*(3-2*t)
const gate = (x,a,b) => cubic(sat((x-a)/(b-a)))
const mix = (a,b,t) => a+(b-a)*t
const wrap = x => x-floor(x)
const ridge = t => abs(wrap(t+.5)-.5)
const blend = (a,b,t) => [mix(a[0],b[0],t),mix(a[1],b[1],t),mix(a[2],b[2],t)]

function grain(x,y,s) {
    let v = imul(589543913,x)^imul(y,926386051)^imul(137473971,s)
    v = imul(0x5dc3fe3f,v^(v>>>13))
    v = imul(0x6a2b91f1,v^(v>>>18))
    return (v^(v>>>12)) / 2147483648
}

function noise(u,v,w,h,s) {
    const x = w*wrap(u), y = h*wrap(v)
    const i = floor(x), j = floor(y), a = cubic(x-i), b = cubic(y-j)
    const k = (i+1)%w, l = (j+1)%h
    return mix(mix(grain(i,j,s),grain(k,j,s),a),mix(grain(i,l,s),grain(k,l,s),a),b)
}

function soak(u,v,dust) {
    const cold = noise(u,v,4,5,81)
    const bay = noise(u,v,7,9,92)
    const flux = noise(u,v,14,5,83)
    const comb = noise(u,v,46,16,134)
    const grit = noise(u,v,183,161,46)
    const x = u+.022*flux+.0061*comb+.0038*bay+.001*grit
    const y = v+.034*cold+.009*noise(u,v,31,9,65)+.0013*grit
    const slab = noise(x,y,21,5,668)
    const bruise = noise(x,y,29,18,569)
    const tear = noise(x,y,62,7,7)
    const reed = noise(x,y,149,20,167)
    const hair = noise(x,y,427,74,56)
    const scale = noise(x,y,74,191,86)
    const ledge = .257*bay+.219*cold+.497*slab+.383*tear+.121*grit+.095*reed
    const seam = gate(abs(.571*tear+.421*slab+.12*hair),.04,0)
    const paper = gate(ledge+.22*bruise,-.28,.313)
    const peel = gate(.587*reed+.312*scale+.248*tear,.44,.761)
    const pool = gate(-cold+.416*bruise-.332*ledge,.143,.921)
    const pith = gate(.634*bruise+.45*flux-.34*reed,.46,.894)
    const soak = gate(.392*tear+.351*bay+.173*reed+.367*grit,.389,.79)
    const fault = gate(ledge+.19*reed+.18*grit,.051,-.254)
    const crack = sat(.71*seam+.451*fault+.382*peel)
    const lines = gate(abs(sin((y*98+x*3+tear*.18)*tau)),.133,.008)*pith
    const shade = .8+.331*paper+.354*ledge+.187*reed+.128*hair+.061*grit
                -.537*crack-.172*pool-.323*lines+.179*scale+.313*pith+.082*dust
    const water = gate(.54*bay-.24*slab+tear*.43+.19*reed,-.623,.193)
    const h = .387+.19*ledge+.184*paper+.07*reed+.042*hair+.047*grit+.021*dust
            -.241*crack+.025*scale+.081*soak
    return [117*shade+19*soak+29*peel,104*shade+16*soak,93*shade+11*pool-7*peel,
            h,.658-.437*water-.04*pool+.119*crack+.049*dust,0]
}

function shelf(u,v,dust) {
    // The top bands ripple around the old growth line. The final quarter
    // of the chart turns over the rolled rim to expose the pale underside.
    const frost = noise(u,v,6,9,712)
    const speck = noise(u,v,89,101,103)
    const plume = noise(u,v,31,8,121)
    const zone = noise(u,v,11,15,614)
    const streak = noise(u,v,157,7,661)
    const r = v + .014*zone+.005*plume+.0023*speck
    const lamina = cos(39*r+.28*frost+.31*plume)
    const fine = pow(.5+.5*sin(r*214-.77*plume+.467*frost),3)
    const foot = gate(r,.055,.421)
    const lip = gate(v,.489,.643)
    const inside = gate(v,.68,.783)
    const gill = .5+.5*cos(tau*(u*77+.141*plume+.109*zone))
    const fold = pow(gill,4)*inside
    const pores = gate(speck+.26*dust,.31,.772)
    const dark = .48*lamina-.313*frost+.24*zone-.42*fine+.31*foot
    let col = blend([86,46,32],[202,163,112],sat(.571+.48*dark))
    col = blend(col,[244,222,178],lip)
    col = blend(col,[202,173,149],inside)
    const apex = sat(.34+foot*.73+lip*.23-.443*gate(v,.81,.99))
    const mod = .963*apex+.083*streak+.052*plume+.048*frost+.045*speck
              +.023*dust-.246*fold-.146*pores
    const h = .437+.078*plume+.036*speck+.107*streak+.019*dust
            +.128*fine-.369*fold-.093*pores
    return [col[0]*mod,col[1]*mod,col[2]*mod,h,.431+.084*frost-.171*pores+.13*inside,0]
}

function brine(u,v,dust) {
    // A pear preserved in wax. Two dark pips are visible through successive
    // cloudy layers. The torn red skin gathers light near the thinner rim.
    const body = noise(u,v,4,5,218)
    const warp = noise(u,v,22,9,141)
    const rind = noise(u,v,71,16,18)
    const grain = noise(u,v,198,144,177)
    const spot = noise(u,v,73,71,41)
    const stain = noise(u,v,12,17,13)
    const t = tau*(u-.5)
    const x = sin(t)+.068*body+.036*warp+.008*grain
    const y = v+.017*warp+.008*stain
    const broad = gate(y,.067,.482)*gate(y,.984,.779)
    const rim = gate(abs(x),.509,.986)
    const peel = gate(abs(spot+.235*dust),.627,.95)
    const split = gate(abs(sin(t*11+body*7+1.36*warp+.43*rind)),.078,0)
    const bloom = gate(.434*body+.573*stain+.197*grain,.32,.736)
    let seed = 0
    for(const s of [-1,1]) {
        const d = y-.643-.035*s
        const a = x-s*(.21+1.311*d)
        const g = max(.24,1+6*d)
        seed = max(seed,gate(a*a/(.016*g)+d*d/.0091,1.671,.526))
    }
    const glow = sat(.131+.263*body+.178*warp+.113*rind+.02*grain+.721*broad
                 -.394*seed-.314*peel+.274*bloom+.216*rim-.372*split)
    const pres = .713+.17*body+.107*stain+.127*warp+.103*rind+.058*grain+.021*dust
    const heat = gate(glow,.67,1)*(.35+.57*bloom+.29*rim-.271*seed)
    return [37*pres+glow*122+heat*48+10*peel,
            11*pres+glow*10+heat*31+21*peel,
            24*pres+glow*16+heat*6+18*peel,
            .411+.112*body+.061*stain+.037*grain+.019*dust-.174*peel-.056*split,
            .217+.064*stain+.043*grain+.17*peel+.063*rind,.041]
}

function cut(u,v,dust) {
    const sap = noise(u,v,5,6,26), hair = noise(u,v,43,61,97)
    const scar = noise(u,v,29,27,15), wash = noise(u,v,11,17,24)
    const grit = noise(u,v,149,169,688)
    const x = u-.418+sap*.013+scar*.003, y=v-.536+.013*wash+.003*hair
    const a=atan2(y,x), r=sqrt(x*x+y*y)
    const radius = r*(1+.041*sin(a*3+wash)+.026*sin(a*7+.35*sap))
    const ring = radius*51+2.473*sap+.861*wash+.134*scar+.067*hair+.022*grit
    const summer = pow(.5+.5*cos(tau*ring),4)
    const winter = gate(ridge(ring-.193),.084,.013)
    const check = gate(abs(sin(a*7+2.13*sap+.14*scar)),.103,.01)
    const spoke = gate(abs(sin(a*79+.713*wash+.29*hair)),.11,0)
    const crack = check*gate(radius,.123,.414)*gate(scar+.381*wash,-.53,.1)
    const saw = sin(tau*(117*u+54*v+.11*wash+.036*grit))
    const gum = gate(scar*.566+wash*.321+.248*grit,.399,.827)
    const bleed = gate(r,.343,.066)
    const cork = gate(sqrt((u-.5)**2+(v-.5)**2),.405,.466)
    const h = .693+.11*hair+.117*summer+.031*dust-.166*crack
            +.067*saw-.16*winter+.037*grit-.079*spoke+.06*gum
    let col=blend([122,56,36],[201,154,103],sat(.671+.26*wash+.33*sap-.68*bleed))
    col=blend(col,[61,42,38],cork)
    const value=1+.09*summer-.227*winter-.178*spoke-.55*crack-.23*gum
               +.063*saw+.071*hair+.063*grit+.043*dust
    return [col[0]*value+31*gum,col[1]*value,col[2]*value,h,.571-.332*gum+.135*grit,0]
}

function clasp(u,v,dust) {
    const verdigris = noise(u,v,8,8,616)
    const rust = noise(u,v,28,21,732), fleck = noise(u,v,89,94,724)
    const patina = gate(.68*verdigris+.46*rust+.24*fleck,.21,.645)
    const col = blend([178,114,64],[63,92,81],patina)
    const age = .842+.19*rust+.106*fleck+.08*dust
    return [col[0]*age,col[1]*age,col[2]*age,.417+.173*rust+.093*fleck+.046*dust,
            .374+.217*patina+.092*fleck,.911-.442*patina]
}

function paint(name,n) {
    const [formula,slope] = {soak:[soak,.008],shelf:[shelf,.006],
                             cut:[cut,.0037],clasp:[clasp,.0022],brine:[brine,.0037]}[name]
    const colour = new Uint8ClampedArray(n*n*3)
    const normal = new Uint8ClampedArray(n*n*3)
    const finish = new Uint8ClampedArray(n*n*3)
    const occlusion = new Uint8ClampedArray(n*n)
    const height = new Float32Array(n*n)
    for(let i=0;i<n*n;i++) {
        const x=i%n,y=floor(i/n)
        const [r,g,b,h,rough,metal] = formula((x+.5)/n,(y+.5)/n,grain(x,y,55))
        colour[3*i]=r
        colour[3*i+1]=g
        colour[3*i+2]=b
        finish[3*i+1]=255*rough
        finish[3*i+2]=255*metal
        height[i]=h
    }
    const sample=(x,y)=>height[((y+n)%n)*n+(x+n)%n]
    for(let i=0;i<n*n;i++) {
        const x=i%n,y=floor(i/n)
        const a=(sample(x-1,y)-sample(x+1,y))*.5*slope*n
        const b=(sample(x,y+1)-sample(x,y-1))*.5*slope*n
        const k=127.5/sqrt(1+a*a+b*b)
        normal[3*i]=127.5+k*a
        normal[3*i+1]=127.5+k*b
        normal[3*i+2]=127.5+k
        const ridge=max(sample(x+2,y),sample(x-2,y),sample(x,y+2),sample(x,y-2))
        occlusion[i]=255-174*sat((ridge-height[i])*n*slope*.44)
        finish[3*i]=name==='soak'?255*(1-height[i]):occlusion[i]
    }
    for(const map of [colour,normal,finish])process.stdout.write(map)
    if(name==='soak')process.stdout.write(occlusion)
}

for(const tile of process.argv.slice(2)) {
    const [name,size]=tile.split('=')
    paint(name,Number(size))
}
