import sys, json, torch, numpy as np, scipy.io.wavfile as wf
from transformers import VitsModel, AutoTokenizer
sys.path.insert(0, sys.path[0])
from script import CLIPS

tok = AutoTokenizer.from_pretrained("facebook/mms-tts-tha")
m = VitsModel.from_pretrained("facebook/mms-tts-tha").eval()
m.config.speaking_rate = 0.9
durs = {}
for clip, c in CLIPS.items():
    durs[clip] = []
    for i, ln in enumerate(c["lines"]):
        torch.manual_seed(3)
        with torch.no_grad():
            w = m(**tok(ln["say"], return_tensors="pt")).waveform[0].numpy()
        w = w / max(1e-6, np.abs(w).max()) * 0.9
        wf.write(f"vo_{clip}_{i}.wav", m.config.sampling_rate, (w * 32767).astype(np.int16))
        durs[clip].append(len(w) / m.config.sampling_rate)
json.dump(durs, open("durs.json", "w"), indent=1)
print(durs)
