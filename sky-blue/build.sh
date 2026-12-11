#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python3 tts.py 1.0
python3 make.py music
for i in 0 1 2 3 4 5; do python3 make.py scene $i & done; wait
printf "file 'scene%d.mp4'\n" 0 1 2 3 4 5 > list.txt
ffmpeg -y -loglevel error -f concat -safe 0 -i list.txt -c copy v.mp4
ffmpeg -y -loglevel error -i v.mp4 -i music.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 160k -shortest -movflags +faststart sky-blue.mp4
