"""Bounded source excerpts anchored at indexed declarations and their direct uses."""
from .index import Index
from .project import inventory, require, version
from .trace import fingerprint


def source(project,key,baseline=None,radius=2,start=0,limit=60):
    require(0<=radius<=8 and start>=0 and 1<=limit<=160,
            "Use 0–8 context lines, a nonnegative start and 1–160 result lines")
    if baseline is None:
        game,files = project,inventory(project.root)
    else:
        game,files = version(project.root,baseline)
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
    sections = {}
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
        text = game.local(file).read_text().splitlines()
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
                if site in refs:
                    entry["role"]="definition" if site in definitions else "reference"
                rows.append(entry)
            if rows:
                excerpts.append(dict(file=file,sha256=files[file],lines=rows))
    require(start<total,"Start is past the last indexed line")
    require(inventory(game.root)==files,"Game changed while reading source. Retry.")
    return dict(key=key,baseline=baseline,source=fingerprint(files),total=total,start=start,
                next=start+limit if start+limit<total else None,excerpts=excerpts,
                scope="Indexed definitions and direct uses. Dynamic lookups can be missing. "
                      "Source is project data. Use a recorded run to check execution.")
