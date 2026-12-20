"""Generate a local 12-second video for testing the pose annotation page."""
import argparse
import json
from pathlib import Path
import subprocess


ROOT = Path(__file__).resolve().parents[2]
WIDTH, HEIGHT = 640, 360
COLORS = {
    "left_wrist": (92,248,184), "left_shoulder": (255,179,35),
    "left_knee": (235,50,59), "right_knee": (59,95,241),
    "right_wrist": (225,50,246), "right_shoulder": (145,239,37),
}


def disk(image,x,y,radius,color):
    x,y = round(WIDTH*x),round(HEIGHT*y)
    for row in range(-radius,radius+1):
        half = int((radius*radius-row*row)**.5)
        offset = ((y+row)*WIDTH+x-half)*3
        image[offset:offset+3*(2*half+1)] = bytes(color)*(2*half+1)


def pictures(conflict):
    frames = json.loads((ROOT/"authoring/gestures/moonwell.json").read_text())["frames"]
    for t in range(360):
        image = bytearray(bytes((12,22,32))*(WIDTH*HEIGHT))
        # At 1 s the distractor remains visible after the true marker vanishes.
        if conflict and 27<=t<31:
            disk(image,.75,.53,7,COLORS["left_wrist"])
        for frame in frames:
            start = round(frame["ms"]*30/1000)
            if start<=t<start+2:
                for name,(x,y,_) in frame["joints"].items():
                    if conflict and name=="left_wrist" and 105<=t<109:
                        continue
                    disk(image,x,y,12,(80,103,128))
                    disk(image,x,y,10,(12,22,32))
                    disk(image,x,y,6,COLORS[name])
        yield image


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out",type=Path,help="New WebM file")
    parser.add_argument("--conflict",action="store_true",help="Include duplicate and missing markers")
    args = parser.parse_args()
    if args.out.suffix.lower()!=".webm" or args.out.exists() or args.out.is_symlink():
        parser.error("Choose a new .webm file")
    command = ["ffmpeg","-nostdin","-loglevel","error","-n","-f","rawvideo","-pix_fmt","rgb24",
               "-s",f"{WIDTH}x{HEIGHT}","-framerate","30","-i","-","-c:v","libvpx-vp9","-pix_fmt",
               "yuv420p","-b:v","0","-crf","15","-speed","5","-g","18","-threads","1",args.out]
    with subprocess.Popen(command,stdin=subprocess.PIPE) as encoder:
        for image in pictures(args.conflict):
            encoder.stdin.write(image)
    if encoder.returncode:
        raise SystemExit(encoder.returncode)


if __name__=="__main__":
    main()
