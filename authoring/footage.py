"""Read selected source pictures from an earlier local reel without decoding the movie."""
import csv
import hashlib
from pathlib import Path
import re
import wave

from .project import digest, read, require
from .soundcheck import BLOCK, RATE


class Footage:
    def __init__(self, path, game, report):
        self.root=Path(path).resolve()
        receipt=self.file("report.json")
        self.receipt=digest(receipt)
        old=read(receipt)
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
            rows=csv.DictReader(stream,delimiter="\t")
            n=0
            for number,shot in enumerate(old["shots"],1):
                key=shot["case"]
                require(key in game.cases and digest(game.local(game.cases[key]["inputs"]))==shot["inputs"],
                        "Reel recording changed")
                require(shot["offset"]==n and 0<=shot["start"]<=shot["end"]<=game.cases[key]["ticks"],
                        "Invalid reel shot range")
                for picture in range(shot["start"],shot["end"]+1):
                    row=next(rows,None)
                    require(row and row["case"]==key and int(row["frame"])==n and
                            int(row["shot"])==number and int(row["picture"])==picture and
                            re.fullmatch("[a-f0-9]{64}",row["png_sha256"]) and
                            re.fullmatch("[a-f0-9]{16}",row["state"]),"Invalid reel frame map")
                    self.table.setdefault((key,picture),(n,row["state"],row["png_sha256"]))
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
