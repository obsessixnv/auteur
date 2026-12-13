"""Verify the variation, source identity and limits in the recorded B1 logs."""
from pathlib import Path
import re
import sys

root=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).parent
trials=(root/"suite.txt").read_text()
pictures=(root/"gpu.txt").read_text()
if "SKIPPED" in trials or "FAILED" in trials or "failed seeds []" not in trials:
    raise ValueError("incomplete test suite")
names=re.findall(r"^test result: ok\. (\d+) passed; 0 failed; 0 ignored;",trials,re.M)
print("suite",sum(map(int,names)),"tests",len(names),"binaries")
shapes=re.findall(r"seed (\d+) hash ([a-f0-9]+) m ([\d.]+) triangles (\d+) reduced (\d+) budget (\d+) area_err ([\d.]+) volume_err ([\d.]+) ground (\d+) base_err_m ([\d.]+) states (\d+)",trials)
shots=re.findall(r"seed (\d+) hash ([a-f0-9]+) budget (\d+) pixels (\d+) overlap ([\d.]+) rgb_mae ([\d.]+) colour (\d+) normal (\d+) roughness (\d+) pass true",pictures)
if [int(s[0]) for s in shapes]!=list(range(50501,50521)) or len(shots)!=20:
    raise ValueError("missing trial")
if len(set(s[1] for s in shapes))!=20 or len(set(s[2] for s in shapes))!=20:
    raise ValueError("insufficient variation")
for a,b in zip(shapes,shots):
    if (a[0],a[1],a[5])!=b[:3]:
        raise ValueError(f"{a[0]} different assets used")
    if not (int(a[4])<=int(a[5])<int(a[3]) and max(float(a[6]),float(a[7]))<=.01
            and float(a[9])<.003 and int(a[10])==181):
        raise ValueError(f"{a[0]} unsafe reduction")
    n=int(b[3])
    if not (n>=16000 and float(b[4])>=.96 and float(b[5])<=7 and
            int(b[6])*2>=n and int(b[7])*200>=n and int(b[8])*100>=n):
        raise ValueError(f"{a[0]} poor picture")
print("same 20 assets passed for contacts and pictures, total states",sum(int(a[10]) for a in shapes))
for rows,i,key in [(shapes,2,"metres"),(shapes,4,"reduced triangles"),
                   (shapes,6,"area error"),(shapes,7,"volume error"),(shapes,9,"base error m"),
                   (shots,3,"mask pixels"),(shots,4,"mask IoU"),(shots,5,"mean RGB error (0 to 255)"),
                   (shots,6,"colour impact"),(shots,7,"normal impact"),(shots,8,"roughness impact")]:
    values=[float(s[i]) for s in rows]
    print(key,min(values),"to",max(values))
