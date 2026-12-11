# shorts-maker

ระบบทำ YouTube Shorts (แนวตั้ง 1080×1920, 30fps) ด้วยโค้ดล้วน ไม่ต้องใช้โปรแกรมตัดต่อ
ภาพวาดด้วย cairo/Pillow → เข้ารหัสทีละฉากด้วย ffmpeg → ต่อไฟล์ → ใส่เสียง

## โปรเจกต์ในนี้

| โฟลเดอร์ | เรื่อง |
|---|---|
| `sky-blue/` | ตัวอย่างแรก: “ทำไมท้องฟ้าเป็นสีฟ้า?” (คลิปความรู้ ~50 วิ) |
| `season-of-life/` | ซีรีส์นวนิยาย “ฤดูกาลแห่งชีวิต” — คลิปเปิดเรื่อง + ตอนที่ 1 |

## season-of-life ทำงานยังไง

- `script.py` — บทของแต่ละคลิป: `say` = คำพากย์, `sub` = ซับบนจอ (`|` = ขึ้นบรรทัดใหม่), `scene` = ชื่อฉาก
- `scenes.py` — ฟังก์ชันวาดฉาก (ภาพใหญ่กว่าจอ เพื่อให้กล้องแพน/ซูมได้) คืนค่า `(ภาพ, กล้องเริ่ม, กล้องจบ)`
- `tts.py` — สร้างเสียงพากย์ชั่วคราวด้วย Meta MMS-TTS ภาษาไทย และบันทึกความยาวแต่ละท่อนลง `durs.json`
- `render.py` — จับเวลาฉากตามเสียง, ซับ, ครอสเฟด, เพลงประกอบ (สังเคราะห์เอง ไม่ติดลิขสิทธิ์)
- `build.sh` — รันทั้งหมด ได้ไฟล์ใน `final/` ทั้งแบบ `_music` (ซับ+เพลง) และ `_vo` (มีเสียงพากย์)

### เพิ่มตอนใหม่
1. เพิ่มคลิปใน `CLIPS` ของ `script.py`
2. ถ้าต้องการฉากใหม่ เขียนฟังก์ชันใน `scenes.py` แล้วใส่ใน `SCENES`
3. `./build.sh`

### ใช้เสียงพากย์จริง
แทนที่ `vo_<clip>_<n>.wav` ด้วยไฟล์ที่อัดเอง (ท่อนละไฟล์) แล้วแก้ `durs.json` ให้ตรงความยาว จากนั้นรันขั้น render/audio ใน `build.sh` ซ้ำ (ข้าม `tts.py`)

## ติดตั้ง

macOS:
```bash
brew install ffmpeg cairo
pip install -r requirements.txt
pip install torch
```

Linux (Debian/Ubuntu):
```bash
sudo apt install ffmpeg fonts-tlwg-loma-otf libcairo2
pip install -r requirements.txt
pip install torch --index-url https://download.pytorch.org/whl/cpu
```

Windows: ติดตั้ง ffmpeg (เช่น `winget install ffmpeg`) และ GTK/cairo runtime แล้ว `pip install -r requirements.txt torch` — รัน `build.sh` ผ่าน Git Bash หรือ WSL

ฟอนต์ไทยหาให้อัตโนมัติ (Loma / Thonburi / Leelawadee UI) หรือกำหนดเองด้วย `SHORTS_FONT` และ `SHORTS_FONT_BOLD`

## ทำต่อด้วย Claude Code
วาง PDF ต้นฉบับไว้ที่ `books/` (ไม่ขึ้น git) แล้วสั่งเช่น “ทำตอนที่ 2 ฝนแรกและอึ่งอ่าง” — ขั้นตอนเต็มอยู่ใน `CLAUDE.md`

> หมายเหตุ: เนื้อเรื่องมาจากนวนิยาย “ฤดูกาลแห่งชีวิต” โดย ใบไผ่เขียว — repo นี้เก็บเฉพาะโค้ดและบทสรุปสั้น ไม่เก็บต้นฉบับหนังสือ
