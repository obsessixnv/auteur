"""One local reel comment, explicitly selected by the person launching project MCP."""
import json

from .project import Project, digest, name, read, require
from .review import reel_note


OPTIONS = {
    "history":dict(type="string",description="Follow a named game value through the original recording, including omitted shots."),
    "request":dict(type="string",description="Show requests by operation or operation:target, such as set:lamps or motor:63."),
    "image":dict(type="boolean",description="Include the original PNG if retained. Requires a reel made with --keep-frames."),
    "audio":dict(type="boolean",description="Include up to two seconds of stereo audio from the original shot."),
}

TOOL = dict(name="director_note",
            description="Read the selected reel comment, verify its source and replay the recorded picture. "
                        "Start with no arguments for text. A saved version selected at launch adds a comparison "
                        "with the edited project. Use where_to_look for trailer frames and omitted source pictures. "
                        "Use history for a value change. Any image or audio comes from the original shot.",
            inputSchema=dict(type="object",properties=OPTIONS,required=[],additionalProperties=False))


class DirectorNote:
    def __init__(self, note, reel, against=None):
        require(note is not None and reel is not None,"Use --note FILE and --reel DIR together with optional --against VERSION")
        require(note.is_file() and note.stat().st_size<=65536,"Choose a local reel note up to 64 KiB")
        # A later download to the same filename cannot replace the question mid-session.
        self.data=read(note)
        self.replays={}
        self.reel=reel.resolve()
        self.against=name(against) if against is not None else None
        require(isinstance(self.data,dict) and self.data.get("kind")=="reel","Expected a reel note")
        receipt=self.reel/"report.json"
        require(receipt.resolve()==receipt and receipt.is_file() and self.data.get("receipt")==digest(receipt),
                "Note belongs to a different reel")

    def call(self,path,args):
        require(isinstance(args,dict) and args.keys()<=OPTIONS.keys(),
                "The host selects the reel and comment. Choose history, request, image or audio.")
        for key,value in args.items():
            if OPTIONS[key]["type"]=="boolean":
                require(type(value) is bool,f"Use a boolean for {key}")
            else:
                require(isinstance(value,str) and 0<len(value)<=128 and not any(c.isspace() for c in value),
                        f"Use a single name or command for {key}")
        try:
            result=reel_note(Project(path),self.data,self.reel,against=self.against,context=True,
                             history=args.get("history"),request=args.get("request"),cache=self.replays)
        except Exception:
            self.replays.clear()
            raise
        blocks=[]
        if args.get("image") or args.get("audio"):
            from .note_media import evidence
            blocks=evidence(self.reel,result,image=args.get("image",False),audio=args.get("audio",False))
        return [dict(type="text",text=json.dumps(result)),*blocks]
