/**
 * Tileable, metric surface study of a pear's dead outer bark.
 * In sheltered patches one sees the last flakes of pale cork. A second,
 * finer set of faults runs under them in the course of the fibres.
 */
import { writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { crc32, deflateSync } from 'node:zlib';

const [dest, definition, ...wanted] = process.argv.slice(2);
const draft = definition === 'draft';

function png(file, n, data, channels) {
  const word = v => {
    const b = Buffer.alloc(4);
    b.writeUInt32BE(v);
    return b;
  };
  function chunk(name, body) {
    const text = Buffer.from(name);
    return Buffer.concat([word(body.length), text, body, word(crc32(body, crc32(text)))]);
  }
  const header = Buffer.concat([word(n), word(n), Buffer.from([8, channels === 1 ? 0 : 2, 0, 0, 0])]);
  const stride = n * channels;
  const rows = Buffer.alloc(n * (1 + stride));
  for (let y = 0; y < n; y++) {
    rows[y * (stride + 1)] = 1;
    for (let x = 0; x < stride; x++) {
      const i = y * stride + x;
      rows[y * (stride + 1) + x + 1] = data[i] - (x < channels ? 0 : data[i - channels]);
    }
  }
  writeFileSync(join(dest, file), Buffer.concat([
    Buffer.from([137,80,78,71,13,10,26,10]),
    chunk('IHDR', header),
    chunk('IDAT', deflateSync(rows, {level: 2})),
    chunk('IEND', Buffer.alloc(0)),
  ]));
}

const { abs, floor, max, min, sqrt, imul } = Math;
const mix = (a, b, t) => a + (b - a) * t;
const fade = t => t * t * (3 - 2 * t);
const sat = x => min(1, max(x, 0));
const gate = (x, a, b) => fade(sat((x - a) / (b - a)));
function hash(x, y, seed) {
  let h = imul(x, 0x75ac913d) ^ imul(y, 0x197e59cb) ^ imul(seed, 0x725be421);
  h = imul(h ^ h >>> 16, 0x13baab21);
  h = imul(h ^ h >>> 11, 0xf14903eb);
  return ((h ^ h >>> 16) >>> 0) * (1 / 4294967296);
}
function noise(u, v, w, h, seed) {
  const px = u * w, py = v * h;
  const x = floor(px), y = floor(py), a = fade(px - x), b = fade(py - y);
  const x0 = (x + w) % w, y0 = (y + h) % h, x1 = x0 + 1 === w ? 0 : x0 + 1, y1 = y0 + 1 === h ? 0 : y0 + 1;
  return mix(mix(hash(x0, y0, seed), hash(x1, y0, seed), a),
             mix(hash(x0, y1, seed), hash(x1, y1, seed), a), b) * 2 - 1;
}

// Return proximity to a fault and the age of the adjacent plate. Inputs
// are distorted beforehand, so cracks have substructure at several scales.
function plates(u, v, w, h, seed) {
  const px = u * w, py = v * h, x = floor(px), y = floor(py);
  let nearest = 100, next = 100, age = 0;
  for (let j = y - 1; j <= y + 1; j++) for (let i = x - 1; i <= x + 1; i++) {
    const ix = (i + w) % w, iy = (j + h) % h;
    const dx = i + .05 + .9 * hash(ix, iy, seed) - px, dy = j + .05 + .9 * hash(ix, iy, seed + 1) - py;
    const d = dx * dx + dy * dy;
    if (d < nearest) {
      next = nearest;
      nearest = d;
      age = hash(ix, iy, seed + 2);
    } else if (d < next) {
      next = d;
    }
  }
  return [sqrt(next) - sqrt(nearest), age];
}

function bark(u, v, grit) {
  const stain = noise(u, v, 4, 5, 23), wash = noise(u, v, 10, 8, 24), vein = noise(u, v, 17, 7, 25);
  const rough = noise(u, v, 41, 31, 31), pock = noise(u, v, 134, 93, 32);
  const dust = noise(u, v, 341, 357, 33), sand = noise(u, v, 707, 631, 30);
  const x = u + .027 * noise(u, v, 3, 5, 11) + .009 * vein + .0036 * rough + .0013 * pock + .0005 * dust;
  const y = v + .026 * noise(u, v, 8, 5, 12) + .007 * noise(u, v, 26, 19, 13) + .0021 * pock + .0008 * dust;
  const bundle = noise(x, y, 44, 9, 37), slip = noise(x, y, 63, 24, 21);
  const thin = noise(x, y, 148, 31, 27), hair = noise(x, y, 466, 40, 28);
  const grain = .44 * hair + .22 * noise(x, y, 889, 171, 29) + .18 * grit + .16 * sand;
  const [cut, age] = plates(x + .0021 * thin, y, 36, 10, 43);
  const [chip, layer] = plates(x, y, 91, 34, 48);

  // The finest grain passes through a scale. Wider breaks start and
  // stop as their course passes under sound plates of bark.
  const exposed = gate(.54 * wash + .27 * vein + .17 * rough + .14 * thin + .10 * dust, -.28, .53);
  const split = (1 - gate(cut, 0, .087 + .048 * slip)) * (.76 - .28 * bundle - .22 * exposed);
  const crack = (1 - gate(chip, .01, .126)) * gate(.6 * slip - .36 * pock + .24 * rough, -.44, .42);
  const rim = (1 - gate(cut, .04, .26)) * gate(cut, .015, .096);
  const fibre = gate(-thin * .54 - bundle * .47 - grain * .3, .25, .71);
  const pin = gate(-grain - sand * .46 - dust * .21, .5, .82);
  const lenticel = gate(noise(x + .001 * slip, v + .001 * rough, 137, 909, 90)
                        + .31 * pock - .18 * grit, .81, 1.07);
  const cork = .53 * bundle + .31 * slip + .22 * thin + .19 * rough + .14 * pock + .14 * age;
  const coat = gate(.43 * age + .38 * layer + .21 * pock + .20 * dust + .14 * grain + .30 * stain, .36, .51);
  const raw = gate(-exposed + .25 * bundle - .24 * age - .13 * slip - .20 * dust, -.26, .21);
  const lichen = gate(.81 * noise(x, y, 18, 19, 93) + .28 * rough + .23 * dust + .18 * sand, .64, .88);
  const wound = sat(.86 * split + .32 * crack + .50 * fibre + .27 * pin + .58 * lenticel);
  const b = 182 + 18 * wash + 39 * cork + 29 * coat + 31 * exposed + 17 * (age - .5)
            + 25 * grain + 13 * dust + 19 * rim - 32 * raw - 15 * lichen;
  const clay = 3 + 14 * raw + 4 * wash - 3 * coat;
  const r = mix(b + clay - 16 * lichen, 50, wound);
  const g = mix(b + 1, 39, wound);
  const bl = mix(b + 3 - 21 * raw - 4 * lichen + 3 * stain, 35, wound);
  const h = .60 + .19 * cork + .046 * coat - .050 * exposed + .042 * rim + .045 * (age - .5)
            + .024 * grain + .009 * sand - .29 * split - .073 * crack - .065 * fibre - .025 * pin - .047 * lenticel;
  const chalk = .615 + .07 * pock + .052 * coat + .12 * wound + .09 * grain - .105 * exposed;
  return [r, g, bl, sat(h), chalk, 0];
}

// A much older rind on the Mother Tree. Wide bundles of fibres separate
// into long twisted shells as the sapwood pulls away underneath. Leave
// strips of bark brightly polished where snow has planed off the scales.
function elder(u, v, grit) {
  const [pr, pg, pb, surface, matte] = bark(u, v, grit);
  const season = noise(u, v, 5, 3, 315);
  const shake = noise(u, v, 17, 9, 316);
  const tooth = noise(u, v, 58, 32, 317);
  const grit2 = noise(u, v, 156, 118, 318);
  const x = u + .029*season + .009*shake + .0038*tooth + .0013*grit2;
  const y = v + .011*shake + .027*noise(u, v, 7, 5, 319);
  const beam = noise(x, y, 13, 3, 320);
  const reed = noise(x, y, 66, 6, 321);
  const fibre = noise(x, y, 153, 14, 322);
  const [d, age] = plates(x+.003*reed, y, 16, 3, 323);
  const [f, chip] = plates(x+.0015*fibre, y, 29, 5, 326);
  const torn = .4*reed + .31*beam + .11*grit2 + .08*grit + .25*(age-.48);
  const split = (1-gate(d, .007, .12+.077*torn))*gate(-torn-.27*tooth, -.28, .162);
  const edge = (1-gate(d, .103, .196))*gate(d, .038, .106);
  const sliver = (1-gate(f, .011, .165))*gate(.57*beam+.29*reed+.17*fibre, -.1, .53);
  const flake = gate(season+.45*reed+.34*tooth+.12*grit2+.19*grit, .31, .75);
  const flute = .49*noise(x, y, 11, 2, 330) + .22*reed + .17*tooth + .17*fibre + .12*grit;
  const deep = sat(.84*split+.39*sliver+.56*gate(-torn,.33,.7)+.77*gate(flute,.26,.81));
  const ridges = gate(beam*.34+reed*.35+fibre*.16+chip*.35, -.36,.57);
  const light = 24*edge + 37*beam + 31*ridges + 12*fibre + 21*(age-.5) + 18*flake - 46*flute - 18;
  const wood = 53 + 24*reed + 28*grit2 + 11*grit;
  const height = .77*surface+.071 + .057*edge - .25*split - .102*sliver
                 + .053*ridges + .064*beam + .021*fibre - .114*flute;
  return [mix(pr+light+2, wood+7, deep), mix(pg+light, wood-1, deep),
          mix(pb+light-3, wood-5, deep), sat(height), matte+.15*deep-.18*flake, 0];
}

// Where a dead limb has dried inside its rind, the wood opens along the
// grain. Two slips can meet at a ragged tip or run past one another.
// Only one bank of a split curls back to catch the light.
function shakes(u, v, w, h, tag) {
  const x = u*w, y = v*h, col = floor(x), row = floor(y);
  let cut = 0, lip = 0, shade = 0;
  for (let j = row-1; j <= row+1; j++) for (let i = col-1; i <= col+1; i++) {
    const k = (i+w)%w, l = (j+h)%h;
    const centre = i+.12+.76*hash(k,l,tag);
    if (abs(x-centre)>.61) continue;
    const t = (y-j-.13-.74*hash(k,l,tag+1)) / (.197+.613*hash(k,l,tag+2));
    if (abs(t)>=1) continue;
    const profile = 1-t*t;
    const age = hash(k,l,tag+3), lean = hash(k,l,tag+4)-.5;
    const bend = .428*lean*t + .416*(age-.46)*profile*(t+.13);
    const width = (.027+.114*age*age)*profile*(.83+t*lean);
    const d = (x-centre-bend) * (lean<0?-1:1);
    const a = abs(d) / max(.002,width);
    const force = profile*(.684+.439*age);
    cut = max(cut,(1-gate(a,.025,1.04))*force);
    lip = max(lip,gate(d,0,width*.91)*(1-gate(d,width,2.52*width))*force);
    shade = max(shade,(1-gate(a,0,3.8))*force);
  }
  return [sat(cut),sat(lip),sat(shade)];
}

// The fibres crossing an old bud turn in on themselves. An elliptical
// twist bends the fibres around it before they straighten out again.
function eye(u,v,x,y,w,h,angle) {
  const a = u-x-Math.round(u-x), b = v-y-Math.round(v-y);
  const r = 1-(a*a/(w*w)+b*b/(h*h));
  if (r<=0) return [u,v];
  const c = Math.cos(angle*r*r), s = Math.sin(angle*r*r);
  return [u+a*(c-1)-b*s*w/h,v+b*(c-1)+a*s*h/w];
}

// The old branches have shed most of their outer bark.
// Bundles of silver fibres bow round denser patches of winter growth. A few
// islands of amber wood remain where the outer plates have just peeled.
function grain(u, v, grit) {
  const swell = noise(u,v,4,2,461), fork = noise(u,v,7,5,462);
  const kink = noise(u,v,17,11,463), dry = noise(u,v,53,27,464);
  const tooth = noise(u,v,143,89,465), fine = noise(u,v,381,215,466);
  const [a,b] = eye(u,v,.113,.561,.087,.148,1.31);
  const [c,d0] = eye(a,b,.631,.946,.082,.181,-1.62);
  const [s,t] = eye(c,d0,.738,.353,.071,.168,.96);
  const sweep = .036*noise(u,v,2,3,452)+.013*Math.sin(6*Math.PI*t+1.6*swell);
  const x = s+sweep+.044*swell+.015*fork+.0059*kink+.0024*dry+.0011*tooth+.00061*fine;
  const y = t+.036*noise(u,v,7,5,467)+.015*kink+.0066*dry+.0027*tooth;
  const roll = noise(x,y,13,3,471), rail = noise(x,y,29,4,472);
  const strand = noise(x,y,54,9,473), sliver = noise(x,y,186,17,474);
  const hair = noise(x,y,353,32,475), silk = noise(x,y,682,87,476);
  const [cut, lip, under] = shakes(x+.0034*strand, y, 13, 3, 481);
  const [split, edge, shadow] = shakes(x+.0015*sliver, y, 37, 6, 487);
  const ripple = .54*strand+.28*sliver+.18*dry+.14*tooth;
  const fibre = .37*hair+.21*silk+.29*sliver+.18*noise(x,y,263,7,496);
  const stain = noise(x,y,11,7,497), salt = noise(x,y,252,174,498);
  const cork = gate(.67*stain+.32*kink+.47*rail+.23*tooth+.16*salt,.285,.764);
  const [d, age] = plates(x+.0023*sliver,y,47,14,504);
  const [tear] = plates(x+.0019*hair,y+.011*dry+.004*salt,25,7,511);
  const spent = .5+.5*noise(x,y,18,4,515);
  const depth = gate(tooth*.21+age*.47+stain*.14+dry*.23+salt*.17,.14,.53);
  const chip = (1-gate(d,.003,.119))*(.29+.71*cork)*gate(dry-.214*rail,-.43,.152);
  const cuticle = (1-gate(tear,.012,.097+.018*tooth))*gate(spent-depth*.34+dry*.26,.17,.48);
  // Fine, broken edges of the surviving cork cast a short shadow even
  // where the larger grain is smooth. Let them follow the older fibres.
  const [flake, bark] = plates(x+.0013*hair,y+.0023*fine,97,37,523);
  const nick = (1-gate(flake,.009,.138))*(.21+.53*depth+.26*cork);
  const tow = noise(x+.0006*salt,y+.0013*fine,613,81,535);
  const thread = .53*tow+.38*fine+.18*tooth+.15*grit;
  const scar = .34*noise(x,y,735,284,536)+.67*noise(x,y,421,44,537);
  const pore = .64*noise(x,y,157,717,538)+.36*noise(u,v,296,381,539);
  const ridge = .52*roll+.29*rail+.21*ripple+.10*kink;
  const gulf = gate(-ridge-.14*strand-.21*fibre-.09*dry+.172*fork,.246,.812);
  const pin = gate(-fibre-.36*ripple-.18*tooth,.313,.803);
  const wear = gate(.44*roll+.27*fork+.33*kink+.27*rail+.13*tooth,-.31,.327);
  const seam = .83*noise(x,y,5,7,519)+.47*dry+.22*salt+.21*strand;
  const seal = gate(seam+.27*cork+.18*spent,-.36,.74);
  const opening = (.84*cut+.232*under+.552*split+.182*shadow)*(1-.446*seal);
  const wash = sat(opening+.349*gulf+.34*pin+.561*chip+.509*cuticle+.321*nick);
  const frost = 26*lip+17*edge+18*ridge+19*ripple+49*fibre+10*tooth+11*grit+10*salt;
  const grey = 173+32*wear+13*age+13*depth+22*spent+frost-24*cork
               +32*thread+14*(bark-.5)+16*scar+23*pore;
  const dark = 50+18*rail+14*tooth+8*grit+21*split+17*thread+18*scar+21*pore;
  const heat = 1+10*(1-wear)+3*kink+13*cork;
  const relief = .522+.132*ridge+.085*ripple+.084*fibre+.036*wear+.048*cork
                 +.066*lip+.048*edge-.316*opening-.078*gulf-.101*pin
                 -.119*chip+.017*grit-.177*cuticle+.074*spent+.035*depth
                 +.038*thread+.024*(bark-.5)-.089*nick+.018*scar+.042*pore;
  const rough = .708+.072*dry+.13*cork+.148*wash-.17*wear+.018*thread+.024*pore;
  return [mix(grey+heat,dark+8,wash),mix(grey,dark+4,wash),
          mix(grey-heat-2,dark+1,wash),sat(relief),rough,0];
}

function gilt(u, v, grit) {
  const blot = noise(u, v, 5, 6, 73), stroke = noise(u, v, 37, 8, 74);
  const ding = noise(u, v, 47, 42, 75), fine = noise(u, v, 167, 193, 76);
  const line = noise(u, v, 245, 16, 77);
  const green = gate(.6 * blot + .21 * stroke + .28 * ding - .22 * grit + .25 * fine, .12, .48);
  const flash = gate(.27 * stroke + .31 * line + .28 * grit - .25 * blot, 0, .59);
  const level = 155 + 24 * stroke + 27 * ding + 16 * grit - 19 * blot + 82 * flash;
  return [mix(level, 44, green), mix(level * .7, 49, green), mix(level * .35, 44, green),
          .53 + .11 * ding + .04 * line + .048 * grit - .18 * green,
          .46 + .25 * green - .2 * flash, .94 - .60 * green];
}

// Clouded resin held in a pear-shaped cage. Motes and the darkened
// shoulder follow the height of the bulb, whatever its size on the tree.
function honey(u, v, grit) {
  const cloud = noise(u,v,8,6,340), spindle = noise(u,v,37,8,341);
  const wash = noise(u,v,51,43,342), speck = noise(u,v,119,103,343);
  const x = u+.018*cloud+.007*spindle+.003*wash;
  const y = v+.068*cloud+.019*spindle+.016*wash+.005*speck;
  const fibre = noise(x,y,46,3,344);
  const lens = noise(x,y,9,10,345);
  const [cut] = plates(x,y,14,7,346);
  const vein = (1-gate(cut,.005,.069))*gate(lens+cloud, -.46,.21);
  const bubbles = gate(wash+.41*speck+.22*grit, .92, 1.31);
  const sun = sat((1-gate(abs(v-.649),.003,.57)) * .71 + .21*lens
                + .19*cloud + .14*fibre + .08*speck + .12*spindle + .14*wash + .23*bubbles);
  const [cuticle,spot] = plates(x+.013*lens, y, 83, 37, 608);
  const pips = gate(cuticle,.439,.562)*gate(spot,.406,.584);
  const blemish = gate(.67*lens+.42*cloud+.24*spindle+.21*wash,.37,.73);
  const core = gate(v+.058*wash+.042*spindle,.066,.401)*gate(v,.956,.713);
  const russet = gate(.58*cloud+.43*fibre+.37*spindle+.25*speck,.203,.641);
  const pulp = noise(x,y,5,2,612), haze = noise(x,y,15,3,614);
  const shoulder = gate(v+.061*pulp+.044*wash,.847,.458)*gate(v,.09,.416);
  const bloom = sat(.96*shoulder+.491*pulp+.36*spindle+.219*cloud+.131*speck);
  const grain = .102*haze+.112*fibre+.047*grit+.088*wash;
  const body = sat(.461+.178*core+.363*bloom-.357*vein-.287*blemish-.31*pips+grain);
  return [(171+124*sun+32*bloom)*body,(92+109*sun+47*bloom-31*russet)*body,
          (28+116*sun*sun+27*bloom-27*russet)*body,
          .53+.071*cloud+.042*spindle+.027*speck-.036*vein-.122*pips,
          .27+.12*cloud+.12*wash+.238*russet,.164+.094*spindle];
}

function wax(u, v, grit) {
  const blot = noise(u, v, 4, 3, 38), soot = noise(u, v, 13, 9, 39);
  const run = noise(u + .01 * soot, v, 37, 6, 40);
  const b = 102 + 27 * blot + 18 * soot + 24 * run + 7 * grit;
  return [b, 10 + 3 * run, 13 + 6 * blot, .57 + .08 * run + .014 * grit, .27 + .06 * blot, 0];
}

function leaf(u, v, grit) {
  const dx = abs(u - .5), curl = noise(u, v, 7, 6, 54);
  const vein = v + dx * (.38 + .29 * v) - .16 * dx * dx + .025 * curl;
  const fault = 1 - gate(abs(vein * 8 - Math.round(vein * 8)), .008, .059);
  const rib = 1 - gate(dx, .003, .026 * (1 - v) + .008);
  const spot = gate(noise(u, v, 21, 33, 55) + .25 * grit, .51, .77);
  const gold = max(rib, fault * .45);
  const level = 139 + 51 * curl + 23 * v - 61 * spot + 12 * grit + 38 * gold;
  return [level, 14 + 12 * v + 32 * gold, 20 + 9 * curl + 7 * gold,
          .43 + .19 * gold - .08 * spot + .02 * grit, .51 + .16 * spot, 0];
}

// The last red blades still on the tree. Rust migrates out from the ribs
// and the curled, nearly transparent margin catches the winter light.
function crimson(u,v,grit) {
  const ripple = noise(u,v,7,9,83), burn = noise(u,v,12,17,84);
  const fleck = noise(u,v,41,57,85), dust = noise(u,v,93,109,86);
  const x = abs(u-.5);
  const crease = v+.76*x-.83*x*x+.031*ripple+.002*fleck+.034*(u>.5?1:0);
  const course = crease*7;
  const vein = 1-gate(abs(course-Math.round(course)), .007,.064-x*.056);
  const gold = 1-gate(x, .003,.028-v*.02);
  const rib = sat(vein*.69*(1-gold)+gold);
  const blister = gate(-.48*ripple+.45*burn+.44*fleck+.11*grit, .38,.67);
  const edge = gate(x+.053*fleck+.045*burn+.016*grit,.397,.513);
  const cold = gate(dust+.21*grit+.29*fleck,.76,1.14)*edge;
  const level = 160 + 29*ripple + 26*burn + 11*fleck + 9*grit + 33*gold + 28*edge;
  return [mix(level,63,blister), 17+48*rib+15*burn+13*blister+75*edge+56*cold,
          23+12*fleck+5*grit+13*rib+5*edge+66*cold,
          .42+.13*rib-.08*blister+.03*fleck+.03*edge,.476+.25*blister+.143*edge+.086*dust,0];
}

function autumn(u,v,grit) {
  const [red, , , relief, rough] = leaf(u,v,grit);
  const mottle = noise(u, v, 14, 11, 72);
  const stain = noise(u, v, 5, 6, 73);
  const fold = noise(u, v, 21, 33, 75);
  const rime = gate(abs(u-.5) + .11*grit + .05*mottle + .06*stain + .07*fold, .393, .56);
  const b = 24 + .43*red + 17*mottle + 31*stain + 8*grit;
  return [mix(b,184,rime),mix(.69*b,182,rime),mix(.51*b,186,rime),
          relief + .085*fold + .12*rime, rough*.79+.32*rime,0];
}

function mould(u,v,grit) {
  const sponge = noise(u,v,11,13,51);
  const pebble = noise(u,v,53,56,52);
  const damp = noise(u,v,4,7,53);
  const dust = noise(u,v,171,161,54);
  const ice = gate(.63*sponge + .29*pebble + .38*dust + .21*grit,.42,.87);
  const b = 42 + 14*damp + 13*pebble + 11*grit + 14*dust + 13*sponge;
  return [mix(b+9,181,ice),mix(b+1,174,ice),mix(b-2,183,ice),
          .42 + .17*sponge + .13*pebble + .09*dust + .08*grit + .11*ice,
          .52 + .16*damp + .21*ice + .18*dust,0];
}

// A cushion of damp grey beard lichen. Near the outer edge the silver
// rosettes lift themselves over last year's deeper green leaves.
function lichen(u,v,grit) {
  const lobe = noise(u,v,8,7,181), curl = noise(u,v,23,19,182);
  const shell = noise(u,v,56,47,183), dry = noise(u,v,117,129,184);
  const dust = noise(u,v,207,197,185);
  const x = u+.012*lobe+.009*curl+.0031*shell+.0014*dry;
  const y = v+.023*noise(u,v,5,5,186)+.006*curl+.004*dry+.0016*dust;
  const [cut, age] = plates(x,y,64,43,188);
  const seam = 1-gate(cut, .024,.159);
  const [cap] = plates(x,y,23,21,191);
  const ridge = (1-gate(cap,.124,.21))*gate(cap,.04,.143);
  const straw = noise(x,y,93,13,195);
  const tuft = .44*lobe+.35*curl+.26*shell+.17*dry+.2*straw+.17*dust+.35*age;
  const ice = gate(tuft+.27*grit,.51,.86);
  const ripe = gate(.67*curl-.43*lobe+.32*dry+.14*grit,.18,.51);
  const b = 82+47*tuft+22*grit-29*seam+18*ridge;
  return [mix(b+2+19*ripe,184,ice),mix(b+4+5*ripe,191,ice),mix(b-17,180,ice),
          .42+.3*tuft+.09*grit-.139*seam+.04*ridge, .72+.19*shell+.09*grit,0];
}

function hoar(u,v,grit) {
  const x = u+.033*noise(u,v,9,13,202)+.009*noise(u,v,31,37,203);
  const y = v+.027*noise(u,v,15,12,204)+.005*noise(u,v,54,49,205);
  const clump = noise(x,y,8,8,206), mash = noise(x,y,21,32,207);
  const pebble = noise(u,v,68,63,208), grain = noise(u,v,136,127,209);
  const crushed = noise(x,y,42,19,210);
  const [cut, age] = plates(x,y,12,16,211);
  const edge = 1-gate(cut,.014,.134);
  const glass = gate(.38*clump+.29*mash+.33*pebble+.25*grain+.21*grit
                  +.31*crushed+.26*age-.25*edge, .136,.422);
  const b = 36+16*clump+12*crushed+31*age+14*pebble+9*grit-26*edge;
  const light = 169+21*pebble+19*grain+23*grit;
  return [mix(b+8,light-3,glass),mix(b-1,light+1,glass),mix(b-7,light+8,glass),
          .41+.18*glass+.11*crushed+.11*pebble+.07*grain+.06*grit-.08*edge,
          .51+.23*glass+.11*mash+.17*grit,0];
}

function straw(u,v,grit) {
  const dry = noise(u,v,33,5,44);
  const midrib = noise(u,v,129,8,45);
  const hair = noise(u,v,193,68,46);
  const ice = gate(.53*dry + .37*hair + .31*grit + .12*midrib,.38,.76);
  const b = 117 + 27*dry + 19*midrib + 13*grit;
  return [mix(b+7,205,ice),mix(.84*b,198,ice),mix(.61*b,188,ice),
          .43 + .12*midrib + .04*hair + .06*grit, .69 + .17*grit,0];
}

// Snow piled against the rails turns to pitted black ice where the boots
// have cut it. Dirt and ochre needles stay trapped under the glaze.
function thaw(u,v,grit) {
  const cinder = noise(u,v,4,4,378);
  const grain = noise(u,v,89,63,379);
  const grit2 = noise(u,v,183,221,380);
  const harsh = noise(u,v,337,311,381);
  const x = u+.014*noise(u,v,8,7,382)+.003*grain+.0015*grit2;
  const y = v+.034*cinder+.009*noise(u,v,9,13,383)+.003*grain+.001*harsh;
  const rime = noise(x,y,24,17,384);
  const ripple = noise(x+.061*y,y,16,139,385);
  const [cut,flint] = plates(x,y,15,12,386);
  const [edge,chip] = plates(x,y,62,47,387);
  const [seam,vein] = plates(x+.137*y,y,8,52,389);
  const wear = .28*grain+.24*grit2+.23*harsh+.21*grit;
  const shot = gate(wear+.231*rime,.327,.724);
  const brine = gate(cut,.153,0)*gate(.411*ripple+.538*grain,-.426,.33);
  const pit = gate(edge,.084,.013);
  const chaff = gate(seam,.083,.012)*gate(vein+.263*wear,.687,.863);
  const salt = gate(y-.131*rime+.166*wear+.122*brine,.691,.248);
  const facet = flint*.24+chip*.26-.27*brine+.33*rime+.61*wear;
  const shade = .8+.24*gate(v,.09,.43);
  const crust = (167+59*facet-27*pit-81*shot+7*grit)*shade;
  const water = 46+27*facet+16*cinder+18*shot+11*pit+26*brine;
  const cover = mix(water,crust,salt);
  const h = .452+.13*facet-.088*pit-.12*shot+.13*salt+.21*wear*salt-.073*brine;
  const clay = gate(noise(x,y,9,23,392)+wear,.43,.81);
  return [cover+21*chaff+16*clay,cover+4-19*chaff+4*clay,
          cover+13-37*chaff-18*clay,sat(h),
          sat(.156+.546*salt+.151*wear+.211*shot+.092*chaff),0];
}

// Limestone cut along the bedding planes. Frost first settles on the lips
// and in the hollows along a common field of faults.
function limestone(u,v,grit,snow) {
  const pressure = noise(u,v,4,3,121);
  const iron = noise(u,v,16,7,122);
  const crush = noise(u,v,49,53,123);
  const grit2 = noise(u,v,177,163,124);
  const sand = noise(u,v,409,473,125);
  const x = u + .027*pressure + .006*iron + .002*crush + .0013*grit2;
  const y = v + .043*noise(u,v,3,4,144) + .008*noise(u,v,10,9,145)
              + .0034*crush + .0014*grit2 + .00048*sand;
  const matrix = noise(x,y,7,27,128);
  const bedding = noise(x,y,18,74,129);
  const flake = noise(x,y,69,235,130);
  const [cut, age] = plates(x+.024*pressure, y, 5, 14, 131);
  const [seam, crust] = plates(x, y, 19, 9, 137);
  const [vein] = plates(x, y, 8, 24, 150);
  const weather = .51*pressure + .22*iron + .31*matrix + .15*grit2;
  const fissure = 1-gate(cut,.02,.146+.05*weather);
  const split = (1-gate(seam,.008,.075))*gate(iron-.24*crush,-.61,.3);
  const calcite = (1-gate(vein,.003,.041))*gate(.68*matrix-.56*bedding,-.33,.46);
  const strata = (.25*matrix + .23*bedding + .12*flake + .13*crush + .07*sand
                      + .1*grit2 + .13*grit + .23*(age-.5) + .12*(crust-.5));
  const horizon = .53*noise(x,y,7,8,157) - .31*matrix + .15*iron + .22*crush
                 + .22*grit2 + .12*sand - .43*fissure + .13*grit;
  const snowpack = gate(horizon+snow, .41,.71);
  const cold = 189 + 19*pressure + 24*crush + 11*grit2 + 11*grit;
  const level = 66 + 67*strata + 29*weather + 38*calcite - 24*fissure - 22*split;
  const r = mix(level + 4*iron,cold-3,snowpack);
  const g = mix(level+2,cold+4,snowpack);
  const b = mix(level+5-7*iron,cold+13,snowpack);
  const rock = .57 + .48*strata + .13*matrix - .21*fissure - .11*split + .017*calcite;
  const height = mix(rock,.69+.061*matrix+.035*strata+.019*crush+.015*grit2,snowpack);
  return [r,g,b,sat(height),.63+.12*bedding+.12*grit+.13*snowpack-.11*fissure,0];
}

// One tile spans a bundle of pendent fir shoots. The needles hold frost
// at the pale ends and almost no light deep inside the spray.
function fir(u,v,grit) {
  const curl = noise(u,v,6,3,155);
  const age = noise(u,v,11,7,156);
  const x = u+.052*curl+.014*age+.007*noise(u,v,23,11,159);
  const y = v+.071*noise(u,v,5,6,171)+.013*curl;
  const tip = noise(x,y,31,9,175);
  const needles = noise(x,y,118,21,166);
  const flake = noise(x,y,61,45,437);
  const shade = .261*curl+.23*age+.32*tip+.24*needles+.16*flake+.107*grit;
  const wax = gate(curl+.57*age+.21*tip-.42*needles, .69, 1.46);
  const b = 21+26*shade+28*wax;
  return [.79*b+3*age,1.24*b+5*wax,1.09*b+11*wax,
          sat(.51+.62*shade),.904-.063*age-.021*grit,0];
}

function paint(name, n, surface, slope, relief = false) {
  const m = n * n;
  const colour = new Uint8ClampedArray(m * 3);
  const normal = new Uint8ClampedArray(m * 3);
  const finish = new Uint8ClampedArray(m * 3);
  const cavity = new Uint8ClampedArray(m);
  const height = new Float32Array(m);
  for (let j = 0, i = 0; j < n; j++) for (let k = 0; k < n; k++, i++) {
    const [r, g, b, h, rough, metal] = surface((k + .5) / n, (j + .5) / n, hash(k, j, 194) * 2 - 1);
    colour[i*3] = r;
    colour[i*3+1] = g;
    colour[i*3+2] = b;
    height[i] = h;
    finish[i*3+1] = 255 * rough;
    finish[i*3+2] = 255 * metal;
  }
  const mask = n - 1;
  const sample = (x, y) => height[(y & mask) * n + (x & mask)];
  for (let j = 0, i = 0; j < n; j++) for (let k = 0; k < n; k++, i++) {
    const x = .5 * n * slope * (sample(k - 1, j) - sample(k + 1, j));
    const y = .5 * n * slope * (sample(k, j + 1) - sample(k, j - 1));
    const f = 127.5 / sqrt(1 + x * x + y * y);
    normal[i*3] = 127.5 + x * f;
    normal[i*3+1] = 127.5 + y * f;
    normal[i*3+2] = 127.5 + f;
    // Bent horizons in four directions. The mean transmits ambient
    // illumination to the bottom of a fissure but catches no direct sun.
    let occ = 0;
    for (let a = 0; a < 4; a++) {
      const dx = a < 2 ? a * 2 - 1 : 0, dy = a < 2 ? 0 : a * 2 - 5;
      const h = height[i];
      const rise = n * slope * max(0, sample(k + dx, j + dy) - h,
                                      (sample(k + 3*dx, j + 3*dy) - h) / 3,
                                      (sample(k + 8*dx, j + 8*dy) - h) / 8);
      occ += rise / sqrt(1 + rise * rise);
    }
    cavity[i] = 255 * (1 - occ * .215);
    finish[i*3] = relief ? 255 * (1 - height[i]) : cavity[i];
  }
  png(name + '-albedo.png', n, colour, 3);
  png(name + '-normal.png', n, normal, 3);
  png(name + '-finish.png', n, finish, 3);
  if (relief) png(name + '-cavity.png', n, cavity, 1);
}

if (wanted.includes('bark')) paint('bark', draft ? 512 : 2048, bark, .008, true);
if (wanted.includes('elder')) paint('elder', draft ? 512 : 1024, elder, .013, true);
if (wanted.includes('grain')) paint('grain', draft ? 512 : 1024, grain, .0096, true);
if (wanted.includes('gilt')) paint('gilt', draft ? 128 : 512, gilt, .004);
if (wanted.includes('honey')) paint('honey', draft ? 128 : 512, honey, .003);
if (wanted.includes('lac')) paint('lac', draft ? 64 : 256, wax, .004);
if (wanted.includes('leaf')) paint('leaf', draft ? 128 : 512, leaf, .003);
if (wanted.includes('crimson')) paint('crimson', draft ? 128 : 512, crimson, .0027);
if (wanted.includes('autumn')) paint('autumn', draft ? 128 : 512, autumn, .003);
if (wanted.includes('mould')) paint('mould', draft ? 128 : 512, mould, .007);
if (wanted.includes('lichen')) paint('lichen', draft ? 128 : 512, lichen, .008);
if (wanted.includes('hoar')) paint('hoar', draft ? 128 : 512, hoar, .0054);
if (wanted.includes('thaw')) paint('thaw', draft ? 256 : 512, thaw, .0084);
if (wanted.includes('straw')) paint('straw', draft ? 64 : 256, straw, .002);
if (wanted.includes('fir')) paint('fir', draft ? 128 : 256, fir, .003);
if (wanted.includes('scree')) paint('scree',draft ? 512 : 1024,
                                    (u,v,g) => limestone(u,v,g,-.36), .009);
if (wanted.includes('rime')) paint('rime',draft ? 256 : 512,
                                   (u,v,g) => limestone(u,v,g,.4), .009);
if (wanted.includes('drift')) paint('drift',draft ? 256 : 512,
                                    (u,v,g) => limestone(u,v,g,1.11), .006);
if (wanted.includes('scarp')) paint('scarp',512,
                                    (u,v,g) => limestone(u,v,g,2.77*(v-.482)+.419), .009);
if (wanted.includes('glacier')) paint('glacier',256,(u,v,grain) => {
    const [r,g,b,h,rough] = limestone(u,v,grain,2.77*(v-.482)+.419);
    return [mix(r,127,.301),mix(g,142,.314),mix(b,169,.337),h,rough,0];
},.006);
