#!/usr/bin/env bash
# สร้างคลิปทั้งหมดใน script.py → final/
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p out final
python3 tts.py                                   # เสียงพากย์ชั่วคราว + จับเวลา (durs.json)
python3 render.py jobs | xargs -P "$(nproc)" -L 1 python3 render.py scene
python3 render.py audio
for c in $(python3 -c "from script import CLIPS;print(' '.join(CLIPS))"); do
  ls out/${c}_[0-9]*.mp4 | sed "s|^out/|file '|;s|$|'|" > out/$c.txt
  ffmpeg -y -loglevel error -f concat -safe 0 -i out/$c.txt -c copy out/${c}_v.mp4
  for a in music vo; do
    ffmpeg -y -loglevel error -i out/${c}_v.mp4 -i out/${c}_$a.wav -map 0:v -map 1:a \
      -c:v copy -c:a aac -b:a 160k -shortest -movflags +faststart final/${c}_$a.mp4
  done
done
echo "เสร็จ: final/"
