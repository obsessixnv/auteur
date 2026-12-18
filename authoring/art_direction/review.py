"""An offline, self-contained data layer over the unmodified native PNGs."""
from base64 import b64encode
import json
from pathlib import Path
from struct import Struct

from .metrics import inclusion, locate


CELL = Struct("<IIfffB")


def layer(samples, source, row):
    """Keep only the visible owner table in the exported inspection."""
    allowed=inclusion(samples.header,row["exclude"])
    ids=sorted(set(samples.slots)|{0})
    slots={original:i for i,original in enumerate(ids)}
    objects=[{**samples.owners[slot],**locate(samples.owners,source,slot)} for slot in ids]
    data=bytearray(CELL.size*len(samples.slots))
    for i,slot in enumerate(samples.slots):
        CELL.pack_into(data,i*CELL.size,slots[slot],samples.projected[i],samples.depths[i],
                       samples.colour_scale[i],samples.normal_scale[i],allowed[i])
    return dict(objects=objects,cells=b64encode(data).decode("ascii"))


def publish(folder, report, layers):
    template=Path(__file__).with_name("review.html").read_text(encoding="utf-8")
    # JavaScript enumerates numeric subject keys ahead of the others. Pass
    # the explicit order used to build the native subject masks.
    payload=json.dumps(dict(report=report,layers=layers,names=list(report["brief"]["subjects"])),
                       ensure_ascii=True,allow_nan=False,
                       separators=(",",":")).replace("<","\\u003c")
    (folder/"index.html").write_text(template.replace("/*DATA*/",payload),encoding="utf-8")
