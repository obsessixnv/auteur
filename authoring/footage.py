"""Read selected source pictures from an earlier local reel without decoding the movie."""
import csv
import hashlib
from pathlib import Path
import re
import wave

from .project import digest, read, require
from .soundcheck import BLOCK, RATE


def checked_row(rows,n,number,key,picture):
    row=next(rows,None)
    require(row and len(row)==6 and row[:4]==[str(n),str(number),key,str(picture)] and
            re.fullmatch("[a-f0-9]{64}",row[5]) and
            re.fullmatch("[a-f0-9]{16}",row[4]),"Invalid reel frame map")
    return row


class Footage:
    def __init__(self, path, game, report):
        self.root=Path(path).resolve()
        try:
            self._read(game,report)
        except (KeyError,TypeError) as e:
            raise ValueError(f"Invalid reel report: {e}") from e
        except (wave.Error,EOFError) as e:
            raise ValueError("Invalid reel audio") from e
        except csv.Error as e:
            raise ValueError("Invalid reel frame map") from e

    def _read(self, game, report):
        receipt=self.file("report.json")
        self.receipt=digest(receipt)
        old=read(receipt)
        require(isinstance(old,dict) and isinstance(old.get("shots"),list) and
                1<=len(old["shots"])<=64,"Invalid reel shot list")
        require(old.get("kept_frames") is True,"Choose a reel created with --keep-frames")
        for field in ("source","engine","width","height","fps"):
            require(old[field]==report[field],f"Reel {field} changed")
        require(type(old["pictures"]) is int and 1<=old["pictures"]<=36000,"Invalid reel length")
        self.proofs={key:old["files"][key]["sha256"] for key in ("timeline.wav","frames.tsv")}
        self.verify()
        with wave.open(str(self.file("timeline.wav")),"rb") as track:
            require(track.getparams()[:4]==(2,2,RATE,old["pictures"]*BLOCK),"Invalid reel audio")
            self.audio=track.readframes(track.getnframes())
        require(len(self.audio)==old["pictures"]*BLOCK*4,"Truncated reel audio")
        self.table={}
        with self.file("frames.tsv").open(encoding="utf-8",newline="") as stream:
            rows=csv.reader(stream,delimiter="\t",strict=True)
            require(next(rows,None)==["frame","shot","case","picture","state","png_sha256"],
                    "Invalid reel frame map header")
            n=0
            for number,shot in enumerate(old["shots"],1):
                key=shot["case"]
                require(key in game.cases and digest(game.local(game.cases[key]["inputs"]))==shot["inputs"],
                        "Reel recording changed")
                require(all(type(shot[k]) is int for k in ("offset","start","end","pictures")) and
                        shot["offset"]==n and 0<=shot["start"]<=shot["end"]<=game.cases[key]["ticks"] and
                        shot["pictures"]==shot["end"]-shot["start"]+1 and n+shot["pictures"]<=old["pictures"],
                        "Invalid reel shot range")
                for picture in range(shot["start"],shot["end"]+1):
                    row=checked_row(rows,n,number,key,picture)
                    # Reuse selects by case and picture. Repeated shots must agree on
                    # the state, picture bytes and corresponding stereo sample block.
                    prev,state,png=self.table.setdefault((key,picture),(n,row[4],row[5]))
                    if prev!=n:
                        require((state,png)==(row[4],row[5]) and
                                self.samples(prev,prev+1)==self.samples(n,n+1),
                                f"Conflicting footage for {key} picture {picture}")
                    n+=1
                require(hashlib.sha256(self.samples(shot["offset"],n)).hexdigest()==shot["pcm_sha256"],
                        "Reel shot audio changed")
            require(n==old["pictures"] and next(rows,None) is None,"Reel length disagrees with frame map")
        for shot in report["shots"]:
            for tick in range(shot["start"],shot["end"]+1):
                require((shot["case"],tick) in self.table,
                        f"Reel does not contain {shot['case']} picture {tick}")

    def file(self, name):
        path=self.root/name
        require(path.resolve()==path and path.is_file(),f"Missing or linked reel file {name}")
        return path

    def samples(self, start, end):
        return self.audio[start*BLOCK*4:end*BLOCK*4]

    def verify(self):
        require(digest(self.file("report.json"))==self.receipt,"Reel report changed")
        for key,proof in self.proofs.items():
            require(digest(self.file(key))==proof,f"Reel {key} changed")

    def get(self, case, tick):
        frame,state,proof=self.table[case,tick]
        data=self.file(f"frames/{frame:06}.png").read_bytes()
        require(hashlib.sha256(data).hexdigest()==proof,f"Reel PNG changed at frame {frame}")
        return state,self.samples(frame,frame+1),data
