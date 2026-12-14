#!/bin/sh
# A short cut of the default duo run. Run with the full film as $1.
set -eu
ffmpeg -v error -i "$1" -filter_complex "
[0:v]trim=start_frame=355:end_frame=505,setpts=PTS-STARTPTS[v0];
[0:v]trim=start_frame=980:end_frame=1160,setpts=PTS-STARTPTS[v1];
[0:v]trim=start_frame=1670:end_frame=1850,setpts=PTS-STARTPTS[v2];
[0:v]trim=start_frame=2090:end_frame=2270,setpts=PTS-STARTPTS[v3];
[0:v]trim=start_frame=2790:end_frame=3030,setpts=PTS-STARTPTS[v4];
[0:v]trim=start_frame=3200:end_frame=3710,setpts=PTS-STARTPTS[v5];
[0:a]atrim=start=5.916667:duration=2.5,asetpts=PTS-STARTPTS,afade=t=out:st=2.45:d=0.05[a0];
[0:a]atrim=start=16.333333:duration=3,asetpts=PTS-STARTPTS,afade=t=in:d=0.04,afade=t=out:st=2.95:d=0.05[a1];
[0:a]atrim=start=27.833333:duration=3,asetpts=PTS-STARTPTS,afade=t=in:d=0.04,afade=t=out:st=2.95:d=0.05[a2];
[0:a]atrim=start=34.833333:duration=3,asetpts=PTS-STARTPTS,afade=t=in:d=0.04,afade=t=out:st=2.95:d=0.05[a3];
[0:a]atrim=start=46.5:duration=4,asetpts=PTS-STARTPTS,afade=t=in:d=0.04,afade=t=out:st=3.95:d=0.05[a4];
[0:a]atrim=start=53.333333:duration=8.5,asetpts=PTS-STARTPTS,afade=t=in:d=0.04,afade=t=out:st=8:d=0.5[a5];
[v0][a0][v1][a1][v2][a2][v3][a3][v4][a4][v5][a5]concat=n=6:v=1:a=1[cut][sound];
[cut]tpad=stop_mode=clone:stop_duration=3,drawbox=x=0:y=0:w=iw:h=ih:color=0x092c39@0.91:t=fill:enable='gte(t,24)',
drawtext=font='Liberation Sans\:style=Bold':text='TWO BELLS HOME':fontsize=70:fontcolor=0xffefc6:x=(w-tw)/2:y=204:enable='gte(t,24)',
drawtext=font='Liberation Sans':text='Made with Auteur + Codex':fontsize=29:fontcolor=0x80e4db:x=(w-tw)/2:y=308:enable='gte(t,24)',fade=out:st=26.6:d=0.4[v];
[sound]apad=pad_dur=3[a]" -map '[v]' -map '[a]' -r 60 -c:v libx264 -threads 5 -preset veryfast -crf 16 -pix_fmt yuv420p -c:a aac -b:a 192k -movflags +faststart "$2"
