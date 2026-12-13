from collections import deque
MAP="""##..a..#
#...#..b
..A..B..
..#..#..
...C....
#...@..#
#c..####"""
dirs = dict(zip("urdl", [-1j,1,1j,-1]))
def board(m):
    floor={x+1j*y:c for y,row in enumerate(m.splitlines()) for x,c in enumerate(row) if c!="#"}
    obj = {c:pos for pos,c in floor.items() if c!='.'}
    return floor,obj['@'],tuple(obj[c] for c in 'ABC'),tuple(obj[c] for c in 'abc')
def bfs(m):
    floor,k,L,G=board(m)
    q=deque([(k,L,'')]); seen={(k,L)}
    while q:
        k,L,s=q.popleft()
        if L==G:return s
        for button,d in dirs.items():
            n=k+d
            if n not in floor: continue
            l=L
            if n in L:
                i=L.index(n)
                if n+d not in floor or n+d in L or n==G[i]:continue
                l=L[:i]+(n+d,)+L[i+1:]
                if n+d!=G[i] and any(n+d+t not in floor for t in (1,-1)) and any(n+d+t not in floor for t in (1j,-1j)):continue
                button=button.upper()
            if (n,l) in seen:continue
            seen.add((n,l));q.append((n,l,s+button))
def trace(m,s):
    floor,k,L,G=board(m)
    for i,b in enumerate(s):
        d=dirs[b.lower()];n=k+d
        assert n in floor
        if n in L:
            j=L.index(n)
            assert n+d in floor and n+d not in L and n!=G[j]
            L=L[:j]+(n+d,)+L[j+1:]
            print(i+1, b, "ABC"[j],n+d, "LOCK" if n+d==G[j] else '')
        k=n
if __name__=="__main__":
    s=bfs(MAP)
    print(MAP,s,sep='\n')
    if s:trace(MAP,s)
