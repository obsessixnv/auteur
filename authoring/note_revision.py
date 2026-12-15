"""Follow a verified layout comment across an edit on the same recorded inputs."""
from .evidence import shared_case
from .layout import attach_issuers, layout, read_note
from .player import HEIGHT, WIDTH
from .project import Project, inventory, require, version
from .trace import fingerprint


FIELDS = ("kind","player","bounds","caption","hovered","active","clipped","overlaps")


def frame(report, pixel):
    result = {key:report[key] for key in ("stamp","hash","level","local")}
    if pixel is not None:
        x,y = pixel[0]*640//WIDTH,pixel[1]*360//HEIGHT
        hits = []
        for box in report["intervals"]:
            left,top,w,h = box["bounds"]
            if left<=x<left+w and top<=y<top+h:
                hits.append(box["control"])
        result["at_pixel"] = hits
    return result


def compare_note(game, data, against):
    """The saved source must verify the exported note before inspecting any revision."""
    require(data["baseline"] in (None,against),"Use the saved version named in the layout note")
    require(data["control"] is not None,"Choose a note on a specific control")
    old,files = version(game.root,against)
    case,picture = data["case"],data["picture"]
    require(isinstance(case,str) and case in old.cases,"Layout case missing in saved version")
    require(case in game.cases,"Restore the original case and input in the current project")
    # Bind an unlabelled export to the requested snapshot. The normal verifier
    # still checks every digest, the state, the selected control and its pin.
    verified = read_note(game,dict(data,baseline=against))
    key = verified["notes"][0]["control"]["control"]
    current = inventory(game.root)
    game = Project(game.root,engine=game.engine)
    shared_case(old,files,game,case,against)

    # Reconstruct the whole picture so a move or rename cannot be mistaken
    # for the original control just because something occupies the old pixel.
    before = layout(game,case,at=picture,baseline=against,limit=100)
    after = layout(game,case,at=picture,limit=100)
    require(not before["truncated"] and not after["truncated"],"Compare at most 100 simultaneous controls")
    require(before["stamp"]==data["stamp"] and before["hash"]==data["hash"] and
            after["stamp"]==dict(data["stamp"],source=fingerprint(current)),
            "Source, recording or engine changed during note comparison")
    left = {box["control"]:box for box in before["intervals"]}
    right = {box["control"]:box for box in after["intervals"]}
    old_box = left[key]
    new_box = right.get(key)
    same_level = before["level"]==after["level"]
    changes = []
    if not same_level:
        status = "different_level"
    elif new_box is None:
        status = "missing"
    else:
        changes = [field for field in FIELDS if old_box[field]!=new_box[field]]
        if "kind" in changes or "player" in changes:
            status = "different_control"
        else:
            status = "changed" if changes else "unchanged"
    if new_box is not None:
        attach_issuers(game,dict(after,intervals=[new_box]))
        # Historical look times belong to the old take, not the revised picture.
        new_box.pop("observations",None)

    neighbors = []
    if same_level:
        for name in sorted(left.keys() | right.keys()):
            if name==key:
                continue
            a,b = left.get(name),right.get(name)
            if (a and a["caption"])!=(b and b["caption"]):
                neighbors.append(dict(control=name,before=a and a["caption"],after=b and b["caption"]))
    verified["revision"] = dict(
        status=status,changed_fields=changes,local_changed=before["local"]!=after["local"],
        before=frame(before,data["pixel"]),after=frame(after,data["pixel"]),
        current_control=new_box,other_captions=neighbors,
        scope="Same picture and inputs. Controls matched by ID. No new player observation or image check.")
    return verified
