import sys, torch, numpy as np, scipy.io.wavfile as wf
from transformers import VitsModel, AutoTokenizer

LINES = [
    "ทำไมท้องฟ้า ถึงเป็นสีฟ้า",
    "แสงแดดที่เราเห็นเป็นสีขาว แท้จริงแล้ว คือแสงทุกสีรวมกัน",
    "เมื่อแสงกระทบโมเลกุลอากาศ แสงสีฟ้าซึ่งมีคลื่นสั้น จะกระเจิงไปทั่วท้องฟ้า มากกว่าแสงสีแดงราวห้าเท่า",
    "แล้วทำไมไม่เป็นสีม่วง เพราะแสงแดดมีสีม่วงน้อยกว่า และตาของเราไวต่อสีฟ้ามากกว่า",
    "ส่วนตอนเย็น แสงต้องเดินทางผ่านอากาศไกลขึ้น สีฟ้ากระเจิงหายไปหมด จึงเหลือแต่สีส้มและสีแดง",
    "ปรากฏการณ์นี้ เรียกว่า การกระเจิงแบบเรย์ลี",
]

tok = AutoTokenizer.from_pretrained("facebook/mms-tts-tha")
m = VitsModel.from_pretrained("facebook/mms-tts-tha").eval()
m.config.speaking_rate = float(sys.argv[1]) if len(sys.argv) > 1 else 1.0
torch.manual_seed(1)
for i, ln in enumerate(LINES):
    ids = tok(ln, return_tensors="pt")
    with torch.no_grad():
        w = m(**ids).waveform[0].numpy()
    w = w / max(1e-6, np.abs(w).max()) * 0.9
    wf.write(f"vo{i}.wav", m.config.sampling_rate, (w * 32767).astype(np.int16))
    print(i, round(len(w) / m.config.sampling_rate, 2))
