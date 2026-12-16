// Procedural sRGB, tangent-space normal and linear material maps. No browser
// canvas, fonts, image files, native modules or packages used by the painter.
import { readFileSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { deflateSync } from 'node:zlib'

const { out, panels, size, pad, enamel } = JSON.parse(readFileSync(0, 'utf8'))
const { abs, sin, cos, floor, min, max, sqrt, exp, round, hypot } = Math
const sat = x => min(1, max(0, x))
const byte = x => round(min(255, max(0, x)))
const square = x => x * x
const frac = x => x - floor(x)
const mix = (a, b, t) => a + t * (b - a)
const band = (x, y, w) => abs(x - y) < w
const curve = t => t * t * (3 - 2 * t)
const rgb = n => [n >>> 16, (n >>> 8) & 255, n & 255]

const crc32 = Uint32Array.from({ length: 256 }, (_, k) => {
  for (let i = 0; i < 8; i++) k = ((k & 1) ? 0xedb88320 : 0) ^ (k >>> 1)
  return k
})
const word = n => {
  const b = Buffer.alloc(4)
  b.writeUInt32BE(n >>> 0)
  return b
}
function chunk(type, data) {
  const bytes = Buffer.concat([Buffer.from(type), data])
  let crc = ~0
  for (const b of bytes) crc = (crc >>> 8) ^ crc32[(crc ^ b) & 255]
  return Buffer.concat([word(data.length), bytes, word(~crc)])
}
function png(name, data, n) {
  const rows = Buffer.alloc((n * 3 + 1) * n)
  for (let y = 0; y < n; y++) data.copy(rows, (n * 3 + 1) * y + 1, n * 3 * y, n * 3 * (y + 1))
  const header = Buffer.concat([word(n), word(n), Buffer.from([8, 2, 0, 0, 0])])
  writeFileSync(join(out, name + '.png'), Buffer.concat([
    Buffer.from('89504e470d0a1a0a', 'hex'), chunk('IHDR', header),
    chunk('IDAT', deflateSync(rows, { level: 4 })), chunk('IEND', Buffer.alloc(0))
  ]))
}

// A seeded table and interpolated cells give identical spatial noise whatever
// order the panels are painted. Values range from -1 to +1.
let state = 719
const grid = Float32Array.from({ length: 65536 }, () => {
  state ^= state << 13
  state ^= state >>> 17
  state ^= state << 5
  return state / 2147483648
})
const hash = (x, y) => grid[(x + 2711 * y) & 65535]
function noise(x, y) {
  const i = floor(x), j = floor(y)
  const u = curve(x - i), v = curve(y - j)
  return mix(mix(hash(i, j), hash(i + 1, j), u), mix(hash(i, j + 1), hash(i + 1, j + 1), u), v)
}

// The two functional markings use cut rubber stencils. Each glyph
// is a 10 by 14 drawing and a 2.2 unit space separates neighbours.
function printed(word, u, v) {
  if (u < 0 || u >= 1 || v < 0 || v >= 1) return false
  const t = u * (12.2 * word.length - 2.2)
  const k = floor(t / 12.2)
  const x = t - 12.2 * k, y = 14 * v
  if (x >= 10) return false
  const box = (a, b, w, h, r) =>
    square(max(0, abs(x - a) - w + r)) + square(max(0, abs(y - b) - h + r)) <= r * r
  switch (word[k]) {
    case '0':
      return box(5, 7, 5, 7, 3.2) && !box(5, 7, 1.85, 4.2, 1.2)
    case '7':
      return y < 2.9 || x > 7 - (y - 2.9) * .49 && x < 10.36 - (y - 2.9) * .49
    case 'R':
      return x < 3.05 || box(5, 4.36, 5, 4.36, 2.64) && !box(4.95, 4.34, 2.05, 1.65, .71)
        || y > 7.6 && band(x, 5.94 + (y - 7.6) * .428, 1.71)
    case 'E':
      return x < 3.05 || y < 2.76 || y > 11.24 || x < 8.67 && band(y, 7, 1.33)
    case 'S': {
      const px = v < .5 ? x : 10 - x
      const py = v < .5 ? y : 14 - y
      if (py < 4.2) return box(5, 7, 5, 7, 3) && (py < 2.8 || px < 3 || px > 7)
      return py < 5.5 ? px < 3.05 : px > 1.11 && px < 8.89 || py < 6.04 && px < 3.02
    }
    case 'C':
      return box(5, 7, 5, 7, 3.1) && (x < 3.1 || y < 2.9 || y > 11.1 || x > 7 && abs(y - 7) > 2.34)
    case 'U':
      return (y < 3 || box(5, 7, 5, 7, 3.34)) && (x < 3.1 || x > 6.9 || y > 11)
    default:
      return false
  }
}

const paint = (hex, rough, metallic = 0, mask = 0) => [...rgb(hex), rough, metallic, mask]
const plume = paint(0xf5551d, 139, 0, 255), flank = paint(0xbc361b, 162, 0, 175)
const navy = paint(0x263e50, 134), patch = paint(0x172935, 173), boot = paint(0x1b2328, 97)
const heel = paint(0x11161a, 160), cord = paint(0x33404a, 172), tape = paint(0xd0d5c9, 91, 62)
const lime = paint(0xdfe54d, 117), lining = paint(0x681b19, 183)

function cloth(panel, u, h, x, y, micro, fleck, damp, stain, weave) {
  let pigment = patch, light = 0, relief = 0, rough = 0
  const centre = u - .5
  const a = centre * 2 * Math.PI
  const back = min(u, 1 - u)
  const pitch = h * .12 + .9 * sin(3 * a + h * .037) + .34 * cos(5 * a - h * .024)
  const fabric = panel === 'leg' && h > 226 || panel === 'sleeve' || panel === 'chest'
  function stitches(distance, along) {
    const d = abs(distance)
    if (d < 8) {
      light -= 30 * exp(-square(d / 1.65))
      relief -= 1.65 * exp(-square(d / 1.35))
      relief += .68 * exp(-square((d - 2.45) / 1.6))
      if (band(d, 3.2, .55) && frac(along * .23) < .68) {
        light += 24
        relief += .5
      }
    }
  }
  function reflective(distance, half, across) {
    const d = abs(distance) - half
    if (d < 0) {
      pigment = tape
      relief = 1.8
      if (frac((across + .36 * distance) / 12) < .11) {
        pigment = cord
        relief = .5
      }
    } else if (d < 4) {
      pigment = lime
      relief = .9
    }
    if (d > 2 && d < 9) stitches(d - 5, across)
  }
  if (fabric) {
    const fold = sin(pitch + 1.8 * cos(a + h * .013) + stain * .24)
    const strength = .24 + .76 * square(sin(1.7 * a + h * .029))
    const crease = exp(-square((fold - .82) * 4)) * strength
    light += 11 * fold * strength - 30 * crease
    relief = strength * (4 * fold - 3.3 * crease + .7 * sin(8 * a + h * .41 + sin(pitch)))
    rough += crease * 22
  }
  if (panel === 'leg') {
    const z = centre * 513
    pigment = navy
    if (h > 226) {
      const strip = (u - .75) * 533
      if (abs(strip) < 27 && h > 402) pigment = patch
      stitches(abs(strip) - 26, h)
      stitches((u - .25) * 533, h)
      const knee = max(abs(z) - 94 + max(0, abs(h - 492) - 74) * .52,
                       abs(h - 492) - 105 + square(z * .045))
      if (knee < 0) {
        pigment = patch
        relief += 2
        if (abs(z) < 77 && abs(h - 492) < 65) {
          const ridge = abs(frac((h + .0016 * z * z) / 19) - .5)
          relief += 2.9 * curve(sat((.5 - ridge) * 3))
          light += 4 - 15 * ridge
        }
        light += 22 * sat(damp + .32 * fleck) * sat(1 - abs(z / 118))
      }
      stitches(knee, h + z)
      if (h > 615) {
        const d = max(abs(strip) - 62, abs(h - 713) - 87)
        if (d < 0) {
          pigment = d < -9 ? navy : patch
          relief += 3
          if (h > 748) {
            pigment = patch
            relief += 2
          }
          if (h > 768 && abs(strip) < 47) {
            pigment = plume
            relief += 1
          }
          if (abs(strip) < 15 && band(h, 744, 20)) pigment = heel
          stitches(h - 748, strip)
        }
        stitches(d, h + strip)
      }
      reflective(h - 325 - 4 * cos(2 * a), 16, z)
      if (h < 244) pigment = patch
      stitches(h - 242, z)
      if (band(h, 274, 4)) pigment = flank
      if (h > 793 && h < 836) {
        const d = abs(h - 813 - 11 * cos(a) - 12 * sin(a))
        if (d < 14) {
          pigment = heel
          relief = 3 + .7 * sin(z * 2.8)
          if (band(d, 10, .7)) light += 24
        }
      }
    } else {
      pigment = boot
      const d = abs(z)
      if (h < 37 || h > 215 || band(h, 207, 7)) pigment = heel
      if (band(h, 30, 2)) pigment = cord
      if (h < 23 && abs(frac(z / 23) - .5) > .32) {
        light -= 12
        relief -= 4
      }
      if (h < 67 && (d < 57 || d > 196)) {
        pigment = heel
        relief += 1
      }
      if (h > 88 && h < 196) {
        const shaft = d < 50
        if (shaft) {
          pigment = cord
          const t = sin((h - 87 + .26 * z) * Math.PI / 17)
          const b = sin((h - 87 - .26 * z) * Math.PI / 17)
          if (min(abs(t), abs(b)) < .43) {
            pigment = boot
            relief = 3.7
          }
        }
        if (d > 54 && d < 75) pigment = heel
        const lace = hypot(d - 55, frac((h - 89) / 17) * 17 - 8.5)
        if (lace < 5.7) {
          pigment = lace < 2.8 ? heel : cord
          relief = lace < 2.8 ? -2 : 1.9
          rough -= 39
        }
        if (d > 117 && d < 175) pigment = patch
        stitches(d - 54, h)
        stitches(d - 116, h)
      }
      if (band(d, 127, 29) && band(h, 54, 6)) pigment = lime
      if (band(d, 127, 24) && band(h, 208, 4)) pigment = tape
      light += 19 * sat(damp + stain) * sat((100 - h) / 82)
      rough += 33 * sat(damp + stain)
    }
  } else if (panel === 'sleeve') {
    pigment = plume
    const z = centre * 478, side = (u - .75) * 492
    const backPatch = max((back - .196) * 486, abs(h - 1100) - 85 + 472 * square(back))
    if (backPatch < 0) {
      pigment = patch
      relief += 1
    }
    stitches(backPatch, z + h)
    if (u > .18 && u < .32 && h > 987) pigment = flank
    stitches((u - .32) * 492, h)
    stitches(abs(side) - 65, h)
    if (h < 948) pigment = patch
    stitches(h - 947, z)
    reflective(h - 989, 12.5, z)
    reflective(h - 1217, 11, z)
    const patchD = max(abs(side) - 45, abs(h - 1295) - 40)
    if (patchD < 0) {
      pigment = patch
      relief += 3.2
      if (patchD < -5 && patchD > -7) {
        pigment = cord
        relief += 1
      }
      if (band(h, 1316, 5) && abs(side) < 30) pigment = tape
      if (band(h, 1294, 9) && abs(side) < 30) {
        if (frac((side + h * .47) / 13) < .62) pigment = lime
      }
      if (band(h, 1274, 2) && abs(side) < 30) pigment = plume
    }
    stitches(patchD, h + z)
  } else if (panel === 'glove' || panel === 'finger' || panel === 'tip') {
    const d = abs((u - .75) * 268)
    pigment = heel
    if (panel === 'glove') {
      if (h > 899) pigment = boot
      if (h > 906 && h < 916) {
        pigment = patch
        if (h > 909 && h < 913) pigment = flank
      }
      stitches(h - 897, u * 250)
      if (d < 51 && h < 887) {
        pigment = cord
        if (h < 855 && abs(frac(u * 11) - .5) < .4) {
          pigment = boot
          relief += 3.6
        }
        if (h > 876 && d < 33) pigment = tape
      }
      stitches(d - 50, h)
    }
    if (panel === 'finger') {
      if (h > 23) pigment = boot
      if (d < 54 && h > 19) {
        pigment = cord
        const pinch = min(abs(h - 52), abs(h - 78))
        relief += 2.1 * sat(pinch / 5)
        light -= 19 * (1 - sat(pinch / 5))
      }
      stitches((u - .5) * 89, .65 * h)
    }
  } else if (panel === 'sole') {
    pigment = heel
    const t = frac(.012 * h * 13 + abs(u - .5) * 2)
    if (t < .38 || band(abs(centre), .3, .04)) {
      relief = -7
      light -= 12
    }
    if (band(h, 44, 9) && abs(centre) < .16) pigment = cord
  } else if (panel === 'hood') {
    pigment = h < 1521 ? plume : patch
    if (h > 1514 && h < 1531) pigment = lining
    if (h > 1530) {
      pigment = cord
      relief += 1.2 * sin(h * .29 + sin(a * 4) * 3 + 1.35 * stain)
      relief += .18 * weave
      if (abs(centre) < .17) {
        const d = (abs(centre) - .145) * 622 + .38 * (h - 1597)
        if (d < 0) {
          pigment = patch
          relief *= .4
          if (h > 1566 && abs(centre) < .078 && h < 1597) {
            const mesh = square(frac(centre * 167 + (floor(h / 4) % 2) * .5) - .5) + square(frac(h / 4) - .5)
            if (mesh < .062) {
              relief -= 1.15
              light -= 20
            }
          }
        }
        stitches(d, h)
      }
    }
    stitches(622 * centre, h)
    stitches(h - 1514, 622 * u)
  } else {
    pigment = h < 978 ? navy : plume
    if (h > 993 && h < 1043) {
      pigment = heel
      relief = 2 + sin(h * 2.3)
      if (band(h, 999, 1) || band(h, 1037, 1)) light += 25
    }
    const zip = 1132 * centre - (h - 1115) * .31
    if (h > 1318) {
      const d = abs(centre) * 1132 - (h - 1318) * .55
      if (d < 0) {
        pigment = flank
        relief *= .3
        light *= .6
      }
      stitches(d, h)
    }
    if (h > 1043 && abs(zip) < 15) {
      pigment = heel
      if (abs(zip) < 5 && frac(h * .22) < .5) {
        pigment = cord
        relief += 2
      }
    }
    stitches(abs(zip) - 17, h)
    stitches((u - .75) * 1140, h)
    stitches((u - .25) * 1140, h)
  }
  const mud = sat((360 - h) / 250) * (panel === 'leg' ? 1 : 0)
  light += 5.2 * micro + 3.8 * fleck - 11 * damp - 6 * stain + 3.6 * weave
  const spray = sat(stain * 1.9 + fleck - 1.15)
  if (fabric) {
    // A bonded twill with moisture pooling along stress lines.
    const film = sat(stain * .52 + fleck * .39 + damp - .35)
    rough -= 32 * film
    light -= 13 * film
    relief += .11 * sin((x + 2 * y) * 1.3)
  }
  rough += 10 * micro + 16 * stain - 33 * damp + 10 * weave
  relief += .18 * micro + .16 * weave + .12 * fleck
  return [pigment, light, relief, rough, mud * spray]
}

function bake(name, n, tiles, shade) {
  const colour = Buffer.alloc(n * n * 3)
  const finish = Buffer.alloc(n * n * 3)
  const normal = Buffer.alloc(n * n * 3)
  const height = new Float32Array(n * n)
  for (const [panel, [left, top, right, bottom, lo, hi]] of Object.entries(tiles)) {
    for (let y = top; y < bottom; y++) {
      const v = sat((y - top + .5 - pad) / (bottom - top - 2 * pad))
      const h = mix(hi, lo, v)
      for (let x = left; x < right; x++) {
        const u = sat((x - left + .5 - pad) / (right - left - 2 * pad))
        const i = y * n + x
        const micro = hash(x, y)
        const fleck = noise(x * .33, y * .34)
        const stain = noise(x * .061, y * .063)
        const damp = .66 * noise(x * .021, y * .019) + .34 * noise(x * .009, y * .006)
        const weave = sin((x + y) * 1.6) * sin((x - y) * 1.4)
        const [p, light, rise, rough, mud] = shade(panel, u, h, x, y, micro, fleck, damp, stain, weave)
        const j = 3 * i
        for (let c = 0; c < 3; c++) {
          const lum = p[c] + light * (.28 + Math.min(.95, p[c] / 118))
          colour[j + c] = byte(mix(lum, 127 - c * 11, mud * .65))
        }
        finish[j] = p[5]
        finish[j + 1] = byte(p[3] + rough)
        finish[j + 2] = p[4]
        height[i] = rise
      }
    }
  }
  for (let i = 0; i < height.length; i++) {
    const dx = (height[i - 1] || 0) - (height[i + 1] || 0)
    const dy = (height[i + n] || 0) - (height[i - n] || 0)
    const t = 127.5 / sqrt(dx * dx + dy * dy + 8.41)
    normal[3 * i] = byte(127.5 + t * dx)
    normal[3 * i + 1] = byte(127.5 + t * dy)
    normal[3 * i + 2] = byte(127.5 + t * 2.9)
  }
  png(name, colour, n)
  png(name + '-relief', normal, n)
  png(name + '-finish', finish, n)
}

if (panels) bake('cloth', size, panels, cloth)

const swatches = {
  shell: paint(0xffbf21, 86, 27), arc: paint(0xffc42b, 91, 24),
  visor: paint(0x102633, 44, 115), silver: paint(0xe5e7db, 78, 71),
  seal: paint(0x12161a, 157), matte: paint(0x27323a, 105, 38),
  basalt: paint(0x13181d, 94, 51), foam: paint(0x1d303b, 188),
  web: paint(0x222b31, 172), edge: paint(0x101419, 178),
  steel: paint(0xb1b5b4, 66, 207), zinc: paint(0xc5c7c0, 98, 178),
  red: paint(0xca3122, 107, 18), ember: paint(0xfd5d19, 112),
  lime: paint(0xd7e830, 104), lamp: paint(0x78969b, 45, 93),
  led: paint(0xfff2c4, 34, 64, 170), braid: paint(0xe4b640, 165),
  nylon: paint(0xd7351d, 151), slot: paint(0x0b1214, 197),
  tread: paint(0x20262b, 125), serial: paint(0xffcb2b, 117, 18),
  caution: paint(0xe9cc38, 118), piping: paint(0x932a1c, 187),
  black: paint(0x090b0e, 179), stick: paint(0xbeccbd, 129),
  keeper: paint(0x3e4444, 164), tracer: paint(0xeece35, 131),
  ocean: paint(0x1c313d, 159), coating: paint(0x354250, 115, 93),
  label: paint(0xb2b399, 153), zip: paint(0x1a2327, 147),
  hatch: paint(0x303940, 148), reflect: paint(0xbdcfcb, 69, 97),
  bladder: paint(0xe33523, 150), pack: paint(0xcd3022, 166),
  flap: paint(0x313d44, 178), comms: paint(0x1e2529, 108),
  rescue: paint(0xd6d9cd, 105, 46)
}
function equipment(panel, u, h, x, y, micro, fleck, damp, stain, weave) {
  const v = 1 - h
  const rim = min(u, 1 - u, v, h)
  let p = swatches[panel], light = 0, relief = 0, rough = 0
  let grain = .4
  const stitch = (r, along, scale) => {
    if (r >= 0 && r < 8) {
      light -= 20 * exp(-square((r - 3) / 1.1))
      relief -= 1.1 * exp(-square((r - 3) / 1.5))
      if (abs(r - 5) <= .74 && frac(along * scale) < .64) {
        light += 24
        relief += .9
      }
    }
  }
  if (panel === 'visor') {
    // Thin-film colour variation. Only the environment and screen-space
    // lighting supply reflected scenery, so a moving camera still works.
    grain = .025
    const lobe = exp(-square((u - .38 + .07 * v) / .37))
    const film = .84 * lobe * exp(-square((v - .302 - .12 * u) / .31))
    p = [9 + 12 * film, 26 + 51 * film, 36 + 58 * film, p[3], 141, 0]
    light += 4 * lobe - 6 * v - 15 * sat((.19 - rim) / .19)
    rough += 28 * sat((.10 - rim) / .10) * (.8 + .6 * stain)
  } else if (panel === 'shell' || panel === 'arc' || panel === 'serial') {
    const chip = .75 * fleck + .46 * stain + .31 * damp
    const age = panel === 'shell' ? sat((v - .58) * 2.8) : sat(1 - rim * 18)
    if (panel === 'serial' && printed('07', (u - .105) / .79, (v - .19) / .62)) p = swatches.basalt
    if (panel === 'shell') {
      light += 7 * h - 35 * exp(-h * 42)
      if (band(abs(u - .5), .043, .020) && band(v, .70, .062)) {
        p = swatches.silver
        relief += .8
      }
      if (band(abs(u - .5), .14, .036) && band(v, .64, .019)) {
        p = swatches.basalt
        relief -= 1.4
      }
    }
    const cut = noise(x * .046 + y * .21, y * .39 - x * .027)
    if (min(.83, .89 - age * .28) < chip || cut > .75 && damp > .22) {
      relief -= 1.2
      rough += 49
      light -= 48
      if (chip > .98) p = swatches.matte
    }
    light -= 23 * age * (1 + stain)
    rough += 13 * age + 17 * stain
  } else if (panel === 'matte' || panel === 'basalt' || panel === 'seal') {
    // Nicks expose lighter stock on moulded edges.
    const burnish = sat((.09 - rim) / .09) * sat(.5 + stain * .41 + fleck * .81)
    light += 37 * burnish
    rough -= 29 * burnish
    relief -= .52 * burnish
    grain = .82
  } else if (panel === 'steel' || panel === 'zinc') {
    rough += 16 * sin(x * 1.6) + 32 * stain
    light += 9 * sin(x * 2.5) + 13 * fleck
  } else if (panel === 'web' || panel === 'edge' || panel === 'keeper') {
    grain = 1.
    const rib = .63 * sin(y * .94) + .38 * sin(x * 1.52)
    relief += .66 * rib
    light += 14 * rib
    stitch(min(u, 1 - u) * 104, v, 21)
    if (panel === 'keeper' && abs(abs(u - .5) - .37) < .035) p = tape
  } else if (panel === 'bladder' || panel === 'pack' || panel === 'flap' || panel === 'nylon') {
    grain = 1
    const crease = sin(x * .042 + .017 * y + sin(y * .061) * .44)
    const stretch = sin(y * .051 + 1.65 * sin(x * .021 + .4 * cos(y * .023)))
    relief += 2.3 * stretch + 1.8 * crease
    light += 5.3 * stretch + 5.2 * crease + 6 * weave
    if (panel !== 'nylon') {
      const d = min(u, 1 - u)
      if (d < .045 || min(v, h) < .024) p = swatches.edge
      stitch((d - .058) * 362, v, 73)
      stitch((min(v, h) - .034) * 485, u, 61)
      light -= 23 * exp(-square((d - .046) * 37))
      if (panel === 'bladder') {
        const d = abs(u - .5)
        if (d > .263 && v < .52) p = swatches.piping
        stitch((d - .263) * 385, v, 60)
      }
      if (panel === 'pack' && v > .70) {
        p = swatches.ocean
        stitch((v - .7) * 550, u, 82)
      }
      if (panel === 'flap' && band(v, .22, .038)) {
        p = swatches.edge
        if (band(v, .22, .023) && frac(u * 39) < .6) p = swatches.keeper
        relief += 1.3
      }
    }
  } else if (panel === 'braid' || panel === 'tracer') {
    const strand = sin(6.283 * (u * 16 + v * 20))
    if (frac(u * 8 + v * 10) < .16) p = panel === 'tracer' ? heel : tape
    light += 18 * strand
    relief += .75 * strand
    grain = .95
  } else if (panel === 'rescue') {
    if (rim < .042 || printed('RESCUE', (u - .068) / .864, (v - .145) / .71)) p = swatches.basalt
    grain = .7
    stitch(min(v, h) * 103, u, 61)
  } else if (panel === 'comms') {
    if (v > .16 && v < .62 && band(u, .5, .352)) {
      const rib = frac((v + .14 * u) * 23)
      if (rib < .56) {
        p = swatches.black
        relief -= 3
      }
    }
    if (band(v, .79, .073) && band(u, .5, .29)) {
      p = swatches.arc
      if (printed('07', (u - .39) / .22, (v - .752) / .077)) p = swatches.black
    }
  } else if (panel === 'tread' || panel === 'slot' || panel === 'zip') {
    const rib = frac((v + (panel === 'slot' ? .24 * u : 0)) * 14)
    if (panel === 'slot' && square((u - .5) * 2) + square((v - .5) * 2) < .88) {
      p = swatches.black
      relief = -4
    } else {
      relief += 2.4 * (rib < .54)
      light -= 9 * (rib > .54)
    }
  } else if (panel === 'label' || panel === 'stick') {
    if (band(v, .26, .12)) p = swatches.red
    if (v >= .52 && v < .87 && band(u, .5, .39) && frac(v * 16) < .48) p = swatches.basalt
    if (rim < .067) p = swatches.basalt
  } else if (panel === 'silver' || panel === 'reflect') {
    light += 15 * weave
    if (panel === 'reflect' && frac((u + .12 * v) * 7) < .067) p = swatches.keeper
  } else if (panel === 'caution' && frac(5 * u - 3 * v) < .42) {
    p = swatches.edge
  } else if (panel === 'lamp') {
    const radius = hypot(u - .5, v - .5)
    relief += .63 * sin(54 * radius)
    light += 14 * sin(52 * radius) - 16 * cos(61 * u) * sin(63 * v)
  }
  light += grain * (8 * micro + 5 * fleck - 7 * stain + 13 * damp)
  rough += grain * (17 * micro + 28 * damp + 12 * stain)
  relief += grain * (.19 * micro + .20 * weave + .11 * fleck)
  // Rare water beads interrupt the smooth clear coat on the helmet.
  if (panel === 'visor' || panel === 'shell') {
    const cell = panel === 'visor' ? 16 : 12
    const a = floor(x / cell), b = floor(y / cell)
    const amount = hash(a, b)
    if (amount > .23) {
      const dx = frac(x / cell) - .50 + .28 * hash(a + 5, b)
      const dy = frac(y / cell) - .50 + .28 * hash(a, b + 5)
      const r = hypot(dx, dy * .83) / (.21 * amount)
      if (r < 1) {
        relief += .92 * sqrt(1 - r * r)
        light += 7 * sin(dy * 17)
        rough -= 14
      }
    }
  }
  return [p, light, relief, rough, 0]
}

if (enamel) bake('oilskin', size, enamel, equipment)
