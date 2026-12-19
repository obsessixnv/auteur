/** The court hand. Bowls and shoulders are individually cut at a cap height
 * of 100 units. A triangular terminal repeats the point of the shears.
 * There is no font lookup, font rasterizer or platform-dependent fallback.
 */
import { oval, path, ribbon } from './ink.mjs'

const type=new Map()
let mark
function glyph(key,advance) {
    mark={advance,forms:[]}
    type.set(key,mark)
}
function ink(outline) {mark.forms.push(path(outline))}
function polygon(...points) {mark.forms.push([points])}
function ellipse(x,y,w,h=w,angle=0) {mark.forms.push([oval(x,y,w,h,angle)])}
function pen(d,width) {for(const p of path(d)) mark.forms.push(ribbon(p,width))}
function box(x,y,w,h) {polygon([x,y],[x+w,y],[x+w,y+h],[x,y+h])}
function swash(x,y,direction=1,w=12) {
    const s=direction, k=w/2
    polygon([x-k-10,y],[x+k+10,y],[x+k+10,y+3*s],[x+k+3,y+5*s],
            [x+k,y+9*s],[x-k,y+9*s],[x-k-3,y+5*s],[x-k-10,y+3*s])
}
function stem(x,y=0,end=100,w=12,top=true,base=true) {
    box(x-w/2,y,w,end-y)
    if(top) swash(x,y,1,w)
    if(base) swash(x,end,-1,w)
}
function foot(x,y=100,end=32,w=11) {
    stem(x,end,y,w,false)
    polygon([x-w*.5-7,end+2],[x+w*.5,end-3],[x+w*.5,end+11],
            [x-w*.5,end+9],[x-w*.5-2,end+6],[x-w*.5-7,end+5])
}
function bowl(cx,cy,w,h,wall=12,thin=6) {
    mark.forms.push([oval(cx,cy,w,h),oval(cx,cy,w-wall,h-thin,-.11)])
}
function drop(x,y,s=1) {
    polygon([x-7*s,y],[x,y-8*s],[x+7*s,y],[x,y+8*s])
}
function head(x,y,w,depth=16) {
    box(x,y,w,6)
    polygon([x,y],[x+13,y+1],[x+7,y+6],[x+3,y+depth],[x,y+depth])
    polygon([x+w,y],[x+w-13,y+1],[x+w-7,y+6],[x+w-3,y+depth],[x+w,y+depth])
}
function branch(x,y,w) {
    box(x,y,w,6)
    polygon([x+w-8,y+1],[x+w-1,y-6],[x+w+2,y-6],
            [x+w+2,y+12],[x+w-1,y+12],[x+w-8,y+5])
}

glyph(' ',32)
glyph('A',91)
polygon([6,98],[44,-2],[49,-2],[87,98],[73,98],[43,19],[14,98])
box(25,60,44,6)
swash(10,100,-1,5); swash(80,100,-1,11)
glyph('B',78)
stem(16)
ink('M17 0 L40 0 C73 0 80 32 51 46 C87 51 82 100 41 100 L17 100 L17 94 L37 94 C69 94 68 51 37 51 L17 51 L17 45 L35 45 C63 45 63 6 36 6 L17 6 Z')
glyph('C',86)
ink('M80 5 L82 26 L78 26 C74 7 59 4 47 4 C6 4 6 96 48 96 C64 96 75 87 81 72 L85 73 L80 95 C69 100 59 102 46 102 C-11 102 -13 -2 48 -2 Q64 -2 80 5 Z')
glyph('D',93)
stem(16)
ink('M15 0 L39 0 C107 0 104 100 38 100 L15 100 L15 94 L33 94 C89 94 88 6 35 6 L15 6 Z')
glyph('E',75)
stem(16)
ink('M16 0 L68 0 L70 19 L66 19 Q63 6 55 6 L16 6 Z')
branch(17,45,38)
ink('M16 94 L51 94 Q63 94 70 78 L74 79 L69 100 L16 100 Z')
glyph('F',70)
stem(16)
ink('M15 0 L67 0 L69 20 L65 20 Q62 6 54 6 L15 6 Z')
branch(17,46,38)
glyph('G',94)
ink('M85 5 L86 26 L82 26 C77 9 65 4 49 4 C5 4 7 96 51 96 Q64 96 74 90 L74 61 L86 61 L86 93 Q66 102 49 102 C-12 102 -11 -2 50 -2 Q68 -2 85 5 Z')
swash(80,57,1,11)
glyph('H',93)
stem(16); stem(77); box(18,45,56,7)
glyph('I',34)
stem(17)
glyph('J',51)
ink('M25 0 L37 0 L37 70 Q37 94 24 100 Q8 106 1 98 L3 82 L6 82 Q9 96 16 96 Q25 96 25 78 Z')
swash(31,0)
glyph('K',86)
stem(16)
polygon([18,56],[68,1],[78,1],[24,60])
polygon([31,43],[39,35],[77,94],[85,98],[85,100],[64,100])
swash(68,0,1,8)
glyph('L',75)
stem(16,0,100,12,true,false)
ink('M0 97 L9 94 L15 92 L15 94 L51 94 Q63 94 70 77 L74 78 L69 100 L0 100 Z')
glyph('M',113)
polygon([7,0],[25,0],[60,79],[92,0],[106,0],[109,97],[97,97],[92,18],
        [58,101],[54,101],[19,19],[14,97],[7,97],[12,7],[7,4])
swash(10,100,-1,5); swash(102,100,-1,10)
swash(96,0,1,8)
glyph('N',96)
stem(15,3,100,7,false); stem(81,0,99,7,true,false)
polygon([0,0],[23,0],[84,79],[84,102],[80,102],[14,16],[7,6],[0,3])
glyph('O',97)
bowl(48.5,50,45.5,52,13.2,6.1)
glyph('P',74)
stem(16)
ink('M16 0 L38 0 C81 0 84 54 40 56 L18 56 L18 50 L34 50 C65 50 65 6 35 6 L16 6 Z')
glyph('Q',98)
bowl(48.5,50,45.5,52,13.2,6.1)
ink('M43 94 C58 84 72 115 103 110 L102 114 C67 126 60 99 43 99 Z')
glyph('R',83)
stem(16)
ink('M16 0 L39 0 C78 0 82 43 46 51 Q55 53 62 68 Q74 94 84 97 L84 100 Q66 103 58 89 Q42 56 34 55 L17 55 L17 49 L33 49 C64 49 64 6 35 6 L16 6 Z')
glyph('S',66)
ink('M57 5 L59 25 L55 25 C51 9 43 4 33 4 C13 4 7 25 27 37 L46 49 C79 67 62 102 30 102 Q14 102 5 95 L2 73 L6 73 C11 93 23 98 35 96 C55 94 58 73 38 61 L19 49 C-10 30 5 -2 35 -2 Q48 -2 57 5 Z')
glyph('T',83)
head(2,0,79,20); stem(41.5,4,100,12,false)
glyph('U',93)
ink('M10 0 L22 0 L22 64 C22 106 75 105 75 64 L75 0 L82 0 L82 65 C82 115 10 114 10 66 Z')
swash(16,0); swash(78,0,1,8)
glyph('V',90)
polygon([3,3],[17,3],[47,81],[77,3],[85,3],[46,102],[41,102])
swash(10,0,1,10); swash(81,0,1,6)
glyph('W',126)
polygon([4,3],[17,3],[40,80],[61,22],[55,3],[68,3],[89,80],[114,3],[122,3],
        [89,102],[84,102],[64,34],[39,102],[34,102])
swash(10,0,1,10); swash(61,0,1,10); swash(118,0,1,6)
glyph('X',87)
polygon([6,3],[21,3],[81,97],[66,97])
polygon([5,97],[71,3],[80,3],[14,97])
swash(13,0,1,11); swash(75,0,1,6); swash(9,100,-1,6); swash(74,100,-1,11)
glyph('Y',85)
polygon([2,3],[16,3],[46,51],[75,3],[83,3],[47,61],[39,61])
stem(42,53,100,12,false)
swash(9,0,1,10); swash(79,0,1,6)
glyph('Z',79)
ink('M8 0 L75 0 L75 4 L17 94 L58 94 Q67 94 74 79 L78 79 L74 100 L1 100 L1 96 L60 6 L23 6 Q12 6 8 21 L4 21 Z')

glyph('a',58)
ink('M7 45 C9 24 47 19 47 48 L47 85 Q47 97 56 92 L58 96 Q45 108 38 96 L36 92 C6 119 -17 74 18 64 L36 58 L36 46 C36 29 18 30 17 42 Q15 54 7 45 Z M36 64 L21 69 C1 77 19 105 36 86 Z')
glyph('b',67)
foot(14,99,-2)
bowl(34,65,28,37,11,6)
glyph('c',57)
ink('M53 39 C54 47 46 50 43 44 Q39 34 31 34 C7 34 10 93 34 93 Q46 93 53 84 L56 87 C42 113 3 104 3 66 C3 28 40 17 53 39 Z')
glyph('d',67)
bowl(32,65,28,37,11,6)
foot(52,100,-2)
glyph('e',61)
ink('M15 60 C14 98 39 100 54 83 L58 86 C42 114 3 103 3 65 C3 20 57 13 57 60 Z M15 54 L45 54 C45 25 19 27 15 54 Z')
glyph('f',41)
ink('M12 98 L12 28 C12 0 40 -16 47 -1 Q50 8 42 10 L34 3 Q23 2 23 27 L23 98 Z')
box(2,30,36,6); swash(18,100,-1,10)
glyph('g',66)
bowl(29,53,24,25,10,5.5)
ink('M15 68 Q-3 85 14 92 C-10 100 4 129 30 129 C65 129 78 87 41 83 L23 82 Q13 82 20 73 Z M17 94 L36 95 C64 96 52 122 30 122 C10 122 5 103 17 94 Z')
polygon([40,33],[62,29],[62,38],[43,37])
glyph('h',68)
foot(14,100,-2)
ink('M14 49 C27 21 59 20 59 52 L59 96 L48 96 L48 53 C48 31 28 33 18 52 Z')
swash(53,100,-1,10)
glyph('i',29)
foot(14,100,31); drop(14,8,.95)
glyph('j',30)
ink('M2 32 L20 28 L20 103 C20 128 1 137 -8 125 Q-11 115 -3 115 L4 122 Q9 119 9 103 L9 39 L2 35 Z')
drop(14,8,.95)
glyph('k',63)
foot(14,100,-2)
polygon([15,64],[49,31],[57,31],[17,72])
polygon([23,58],[31,51],[58,96],[63,98],[63,100],[47,100])
swash(49,31,1,5)
glyph('l',29)
foot(14,100,-2)
glyph('m',103)
foot(14,100,31)
for(const x of [0,36]) {
    pen('M'+(x+17)+' 49 C'+(x+28)+' 24 '+(x+51)+' 28 '+(x+51)+' 51',t=>6+5*t)
    stem(x+51,50,100,11,false)
}
glyph('n',69)
foot(14,100,31)
ink('M14 49 C27 21 59 20 59 52 L59 96 L48 96 L48 53 C48 31 28 33 18 52 Z')
swash(53,100,-1,10)
glyph('o',65)
bowl(32.5,65,29.5,37,11.4,6)
glyph('p',67)
foot(14,127,31)
bowl(34,65,28,37,11,6)
glyph('q',66)
bowl(31,65,28,37,11,6)
stem(53,31,127,11,false)
glyph('r',49)
foot(14,100,31)
ink('M15 53 Q23 20 43 29 C56 36 43 50 36 40 Q27 36 19 57 Z')
glyph('s',50)
ink('M42 33 L43 47 L39 47 C32 23 4 38 20 52 L36 63 C58 78 41 103 21 102 Q9 102 4 97 L2 80 L6 80 C14 109 49 92 31 77 L14 65 C-9 49 11 17 42 33 Z')
glyph('t',40)
ink('M1 34 Q13 26 19 10 L22 10 L22 30 L38 30 L38 36 L22 36 L22 81 Q22 100 38 89 L41 93 Q17 114 11 88 L11 36 L1 36 Z')
glyph('u',68)
ink('M9 35 L20 35 L20 77 C20 99 42 95 50 81 L56 84 C42 109 9 110 9 79 Z')
foot(53,100,31)
polygon([1,32],[20,29],[20,43],[10,43],[7,37],[1,35])
glyph('v',62)
polygon([3,33],[16,33],[33,85],[51,33],[58,33],[32,102],[27,102])
swash(10,31,1,8); swash(54,31,1,5)
glyph('w',94)
polygon([4,34],[15,34],[30,84],[43,43],[41,34],[51,34],[66,84],[83,34],[90,34],
        [66,102],[61,102],[47,55],[32,102],[26,102])
swash(10,31,1,9); swash(46,31,1,8); swash(86,31,1,5)
glyph('x',62)
polygon([4,32],[17,32],[59,99],[46,99])
polygon([4,99],[50,32],[57,32],[12,99])
swash(10,31,1,8); swash(53,31,1,4); swash(8,100,-1,5); swash(52,100,-1,8)
glyph('y',63)
polygon([3,33],[16,33],[34,87],[31,102],[28,102])
ink('M52 32 L59 32 L28 113 C19 135 3 133 1 124 Q1 117 8 116 Q19 126 26 100 Z')
swash(10,31,1,8); swash(55,31,1,5)
glyph('z',56)
ink('M4 31 L53 31 L53 34 L16 94 L39 94 Q47 94 51 82 L55 82 L52 100 L2 100 L2 97 L39 37 L18 37 Q10 37 7 48 L3 48 Z')

glyph('0',64)
bowl(32,50,29,51,11.6,6)
glyph('1',44)
polygon([4,19],[26,-1],[29,-1],[29,97],[18,97],[18,16],[6,23])
swash(23,100,-1,12)
glyph('2',65)
ink('M4 25 C12 -19 78 -4 55 43 C46 61 24 78 14 89 L49 89 Q55 89 59 78 L63 78 L59 100 L2 100 L2 95 C13 82 47 49 47 25 C47 1 18 0 9 27 Z')
glyph('3',63)
ink('M5 22 C17 -19 87 2 42 45 C76 55 57 103 22 103 C4 103 -1 93 5 88 Q10 84 17 93 C42 109 64 51 26 52 L18 53 L19 47 C56 32 41 -10 10 24 Z')
glyph('4',69)
polygon([48,0],[54,0],[54,101],[43,101],[43,21],[8,66],[66,66],[66,74],[0,74],[0,67])
swash(48,100,-1,10)
glyph('5',61)
ink('M16 0 L58 0 L52 11 L22 11 L17 32 C73 34 69 102 21 102 Q5 102 4 94 C4 87 12 86 18 94 C48 111 69 44 10 44 Z')
glyph('6',64)
ink('M56 -2 C-6 6 -14 103 33 102 C63 102 70 57 47 43 Q31 34 16 49 Q22 11 57 4 Z M15 57 C36 27 64 66 44 91 C24 108 12 82 15 57 Z')
glyph('7',60)
polygon([6,0],[59,0],[59,5],[25,101],[12,101],[49,11],[13,11],[5,25],[1,25])
glyph('8',64)
bowl(32,24,24,25,10,6); bowl(32,74,28,28,10,6)
glyph('9',64)
ink('M9 102 C72 94 80 -2 31 -2 C1 -2 -5 43 18 57 Q35 67 48 51 Q42 89 8 96 Z M49 43 C29 74 1 34 21 9 C40 -8 52 18 49 43 Z')

glyph('.',21); drop(10,94)
glyph(',',22); ink('M5 89 L14 86 C25 95 13 112 4 117 L1 114 Q12 104 9 99 Q2 97 5 89 Z')
glyph(':',20); drop(10,39); drop(10,93)
glyph(';',21); drop(10,39); ink('M5 89 L15 86 Q25 103 3 117 L1 114 Q13 101 9 99 Q2 97 5 89 Z')
glyph('!',23); polygon([4,0],[19,0],[14,71],[9,71]); drop(12,93)
glyph('?',52); ink('M4 18 C7 -6 51 -9 50 21 Q51 35 35 45 Q24 52 24 71 L19 71 C15 50 39 40 38 18 C37 0 17 0 14 19 Q10 28 4 18 Z'); drop(21,93)
glyph('’',21); ink('M5 1 Q15 -6 18 7 Q19 19 4 31 L1 27 Q14 14 7 12 Q2 10 5 1 Z')
glyph('‘',21); ink('M16 26 Q6 33 3 20 Q2 8 17 -4 L20 0 Q7 13 14 15 Q19 17 16 26 Z')
glyph('“',41); pen('M16 -1 Q5 6 7 20',8); pen('M36 -1 Q25 6 27 20',8); drop(8,19,.9); drop(28,19,.9)
glyph('”',41); pen('M5 22 Q16 15 14 1',8); pen('M25 22 Q36 15 34 1',8); drop(13,2,.9); drop(33,2,.9)
glyph('-',40); box(4,58,32,8)
glyph('–',65); box(2,58,61,6.8)
glyph('—',94); box(0,58,94,6.8)
glyph('…',72); for(const x of [9,36,63]) drop(x,94)
glyph('/',42); polygon([1,106],[35,-3],[42,-3],[8,106])
glyph('(',35); pen('M32 -5 C1 24 1 84 32 113',t=>4+7*Math.sin(t*Math.PI))
glyph(')',35); pen('M3 -5 C34 24 34 84 3 113',t=>4+7*Math.sin(t*Math.PI))
glyph('[',33); box(7,0,8,113); box(7,0,22,6); box(7,107,22,6)
glyph(']',33); box(18,0,8,113); box(4,0,22,6); box(4,107,22,6)
glyph('+',69); box(3,53,63,7); box(31,25,7,63)
glyph('=',69); box(3,41,63,7); box(3,65,63,7)
glyph('&',95)
ink('M83 47 L81 52 L75 53 Q68 76 41 96 C10 116 -19 73 28 45 C6 19 24 -3 43 -2 C67 -3 71 27 42 42 Q54 62 72 82 Q83 95 94 93 L95 98 Q75 108 60 90 Q43 71 31 50 C5 72 27 110 51 82 Q63 70 67 53 L59 51 L59 47 Z M38 38 Q60 26 51 10 C39 -7 20 16 38 38 Z')
glyph('%',88); bowl(20,25,17,25,7,5); bowl(68,75,17,25,7,5); polygon([10,100],[73,0],[80,0],[17,100])
glyph('<',65); pen('M58 25 L6 56 L58 87',8)
glyph('>',65); pen('M7 25 L59 56 L7 87',8)
glyph('·',24); drop(12,59)
glyph('|',19); box(6,-6,7,118)
glyph('←',92); pen('M37 24 L4 55 L37 86',8); box(5,51,84,8)
glyph('→',92); pen('M55 24 L88 55 L55 86',8); box(4,51,84,8)

glyph('↑',73); pen('M6 38 L36 6 L67 38',8); box(32,7,8,90)
glyph('↓',73); pen('M6 67 L36 99 L67 67',8); box(32,8,8,90)
glyph('×',69); pen('M10 31 L59 81 M10 81 L59 31',8)
glyph('*',58)
for(const deg of [0,60,120]) {
    const a=deg*Math.PI/180, c=Math.cos(a), s=Math.sin(a)
    const p=(u,v)=>[29+u*c-v*s,31+u*s+v*c]
    polygon(p(-2,0),p(-4,27),p(4,27),p(2,0),p(4,-27),p(-4,-27))
}
glyph('_',66); box(0,104,66,6)
glyph('^',72); pen('M5 51 L36 5 L67 51',7)
glyph('~',68); pen('M4 62 C25 30 39 83 63 48',8)
glyph('\\',42); polygon([0,-3],[7,-3],[41,106],[34,106])
glyph('#',76)
pen('M19 101 L31 0 M44 101 L56 0',7)
box(9,30,62,7); box(5,63,62,7)
glyph('{',44); pen('M41 -3 Q20 -1 23 25 Q27 54 1 54 Q27 54 23 80 Q20 106 41 110',7)
glyph('}',44); pen('M3 -3 Q24 -1 21 25 Q17 54 43 54 Q17 54 21 80 Q24 106 3 110',7)
glyph('@',113)
pen('M85 95 C24 139 -31 45 39 10 C91 -14 130 58 86 77 Q67 82 72 57 L78 31',7)
mark.forms.push([oval(54,56,20,25,.4),oval(54,56,12,20,.4)])
glyph('$',66); mark.forms.push(...type.get('S').forms); box(30,-9,6,118)

type.set(String.fromCharCode(96),type.get('‘'))
type.set('−',type.get('–'))
type.set('‑',type.get('-'))
type.set('•',type.get('·'))
type.set("'",type.get('’'))
type.set('"',type.get('”'))

const pairs=new Map()
for(const [list,trim] of [
    ['AV VA WA AW LY YA AY TA AT To Te Tu Yo Ya Ve Va Vo',11],
    ['FO PA LT LA TY WY Wo We Ta Ty Tr YT YL YV Vu',7],
    ['OA LO OD RA RT TR OR OX Fe Fo Fa Ye Wi Wa Ju Po Th rv ro',4],
    ['fi fl ff ft tf rt tt rr it ti vo ow we ly yo ov va av',2.4],
]) for(const key of list.split(' ')) pairs.set(key,trim)

/** Shape a line once, then draw it at any scale or location. */
export function line(text,height,tracking=6,style='body') {
    const characters=Array.from(text.replaceAll('\u00a0',' '))
    const syllables=[]
    let cursor=0,last=''
    for(const letter of characters) {
        const c=style==='body'?letter:letter.toUpperCase()
        const g=type.get(c)
        if(!g) throw new Error('Uncut letter '+JSON.stringify(letter)+' in '+JSON.stringify(text))
        const size=height*(style==='small' && c!==letter ? .784 : 1)
        if(last) cursor+=(tracking-(pairs.get(last+c)??0))*size/100
        syllables.push({g,x:cursor,s:size/100})
        cursor+=g.advance*size/100
        last=c
    }
    return {
        width:cursor,
        draw(ctx,x,baseline,colour) {
            for(const {g,x:shift,s} of syllables) {
                for(const form of g.forms) {
                    const contours=form.map(p=>p.map(([dx,dy])=>
                        [x+shift+dx*s,baseline+(dy-100)*s]))
                    ctx.shape(contours,colour)
                }
            }
        },
    }
}
