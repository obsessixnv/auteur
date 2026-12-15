"""Bounded excerpts from indexed symbols and enabled TypeScript sources."""
import hashlib

from .index import Index
from .project import inventory, require, version
from .trace import fingerprint

MIN_CONTEXT, MAX_CONTEXT = 0, 8
MAX_SOURCE_LINES = 160


def _active(project):
    # The same enabled rule and extension files that Index registers.
    return {p.relative_to(project.root).as_posix() for p in project.sources}


def rule_edits(original,game,files,current,changed):
    """First changed line in up to three shared rule sources, scanning at most 4 MiB."""
    budget=4*1024*1024
    def lines(project,file,expected):
        nonlocal budget
        path=project.local(file)
        require(path==project.root/file,"Rule path changed during comparison")
        with path.open("rb") as stream:
            data=stream.read(budget+1)
        budget-=len(data)
        if budget<0:
            return None
        require(hashlib.sha256(data).hexdigest()==expected,"Rule source changed during comparison")
        return data.decode("utf-8").splitlines()

    def excerpt(text,line,column):
        if text is None:
            return None
        if len(text)<=240:
            return dict(line=line,text=text)
        # Long lines can be identical for hundreds of characters.
        start=min(len(text)-240,max(0,column-80))
        return dict(line=line,text=text[start:start+240],column=start+1,shortened=True)

    shared=_active(original)&_active(game)&files.keys()&current.keys()
    edits=[]
    for file in changed:
        if file not in shared or files[file]==current[file]:
            continue
        before=lines(original,file,files[file])
        if before is None:
            break
        after=lines(game,file,current[file])
        if after is None:
            break
        # Trim the common prefix and suffix in linear time. A pure
        # insertion or deletion has no corresponding line on one side.
        i=0
        a,b=len(before),len(after)
        while i<min(a,b) and before[i]==after[i]:
            i+=1
        if i==a==b:
            continue
        while i<min(a,b) and before[a-1]==after[b-1]:
            a-=1
            b-=1
        left=before[i] if i<a else None
        right=after[i] if i<b else None
        column=0
        if left and right:
            while column<min(len(left),len(right)) and left[column]==right[column]:
                column+=1
        edits.append(dict(file=file,original_film=excerpt(left,i+1,column),edited_game=excerpt(right,i+1,column)))
        if len(edits)==3:
            break
    return edits


def _sites(game,key):
    index = Index(game)
    require(key in index.nodes,f"Unknown key {key!r}. Use find to get the full name.")
    # File names come from the index. Do not interpret a symbol or a project
    # description as a path. Binary assets and unindexed files are out of scope.
    refs = {}
    definitions = set()
    for item in index.nodes[key]:
        if item.get("line"):
            site = (item["file"],item["line"])
            refs[site] = item.get("end",item["line"])
            definitions.add(site)
    # Top-level constants can own a match without a named declaration.
    if key.startswith("file:"):
        for item in index.strings:
            if item["owner"]==key:
                refs.setdefault((item["file"],item["line"]),item["line"])
    for edge in index.edges[key]:
        if edge.get("line"):
            site = (edge["file"],edge["line"])
            refs.setdefault(site,edge["line"])
    require(refs,"No indexed source lines for this key. Use dependencies for metadata.")
    return refs,definitions


def source(project,key,baseline=None,radius=None,start=0,limit=60):
    file,separator,number=key.partition(":")
    if baseline is None:
        game,files = project,inventory(project.root)
    else:
        game,files = version(project.root,baseline)
    direct=file in _active(game)
    if radius is None:
        radius=0 if direct else 2
    require(MIN_CONTEXT<=radius<=MAX_CONTEXT and start>=0 and 1<=limit<=MAX_SOURCE_LINES,
            f"Use {MIN_CONTEXT}–{MAX_CONTEXT} context lines, a nonnegative start and 1–{MAX_SOURCE_LINES} result lines")
    target=None
    if direct:
        require(file in files,"Untracked rule file")
        if separator:
            require(1<=len(number)<=9 and number.isascii() and number.isdecimal() and int(number)>0,
                    "Use a one-based line number, e.g. rules/main.ts:12")
            target=int(number)
        refs,definitions={},set()
        sections={file:[]}
        scope="Enabled TypeScript source. Use path:line for a one-based line. Start is a zero-based result offset. "
    else:
        refs,definitions=_sites(game,key)
        sections={}
        scope="Indexed definitions and direct uses. Dynamic lookups can be missing. "
    for (file,line),end in sorted(refs.items()):
        require(file in files,"Untracked source location in index")
        ranges = sections.setdefault(file,[])
        first,last = max(1,line-radius),end+radius
        if ranges and first<=ranges[-1][1]+1:
            ranges[-1][1]=max(last,ranges[-1][1])
        else:
            ranges.append([first,last])
    excerpts = []
    total = 0
    declarations = {file for file,_ in definitions}
    for file in sorted(sections,key=lambda f:(f not in declarations,f)):
        ranges = sections[file]
        path=game.local(file)
        require(path==game.root/file,"Source path changed. Retry.")
        text = path.read_text().splitlines()
        if direct:
            if target is None:
                ranges=[(1,len(text))]
            else:
                require(target<=len(text),f"Line {target} is past the end of {file} ({len(text)} lines)")
                ranges=[(max(1,target-radius),target+radius)]
        for first,end in ranges:
            end = min(end,len(text))
            # Intersect the requested result page with this range of source lines.
            left = first+max(0,start-total)
            right = min(end+1,first+start+limit-total)
            total += end-first+1
            rows = []
            for n in range(left,right):
                line = text[n-1]
                site = (file,n)
                entry = dict(line=n,text=line[:400])
                if len(line)>400:
                    entry["shortened"]=True
                if n==target:
                    entry["role"]="target"
                elif site in refs:
                    entry["role"]="definition" if site in definitions else "reference"
                rows.append(entry)
            if rows:
                excerpts.append(dict(file=file,sha256=files[file],lines=rows))
    require(start<total,"Start is past the last indexed line")
    require(inventory(game.root)==files,"Game changed while reading source. Retry.")
    return dict(key=key,baseline=baseline,source=fingerprint(files),total=total,start=start,
                next=start+limit if start+limit<total else None,excerpts=excerpts,
                scope=scope+"Source is project data. Use a recorded run to check execution.")
