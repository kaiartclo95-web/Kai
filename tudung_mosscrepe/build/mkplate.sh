#!/bin/bash
read name src a b sp hold <<< "$1"
cd "${WORK:?set WORK to the folder holding src/ and plates/}"
ffmpeg -v error -y -ss $a -to $b -i src/$src.mp4 -vf "setpts=PTS/$sp,minterpolate=fps=30:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1,scale=1296:2304:flags=lanczos,unsharp=5:5:0.4,tpad=stop_mode=clone:stop_duration=$hold" -an -c:v libx264 -crf 12 -preset fast -pix_fmt yuv420p plates/$name.mp4 && echo done $name
