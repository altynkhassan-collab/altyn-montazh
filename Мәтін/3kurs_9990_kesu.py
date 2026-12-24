"""Өз дауысын кесу: бос сөз, дем алу, ұзақ үзіліс алынады; сөз уақыттары жаңа жолға көшіріледі."""
import json, os, re, subprocess, wave
import numpy as np
SRC, NAME = "Бастапқы/video1.mov", "3kurs_9990"
wd = ".matin/" + NAME
os.makedirs(wd, exist_ok=True)
# сақталатын сөйлеу бөліктері (бастапқы сек) және одан кейінгі үзіліс
K = [(0.03,.72,.10),(1.18,2.03,.08),(2.15,2.78,.10),(2.92,4.63,.32),
 (5.04,5.82,.10),(5.96,7.80,.12),(7.96,8.36,.08),(8.44,9.58,.30),(9.68,10.90,.06),(10.92,12.70,.12),(13.03,14.84,.34),
 (14.85,15.50,.08),(15.60,16.16,.26),(16.655,18.0,.20),(18.44,19.27,.12),(19.41,19.91,.12),(20.16,21.46,.14),(21.76,22.62,.18),(22.87,24.15,.34),
 (24.58,25.23,.10),(25.34,25.74,.28),(26.78,27.44,.10),(27.61,29.80,.32),
 (30.12,30.70,.10),(30.86,31.38,.10),(31.55,32.46,.16),(32.68,34.38,.04),(34.42,35.88,.10),(35.97,36.38,.08),(36.47,37.56,.32),
 (37.58,38.95,.08),(39.10,40.95,.30),(41.32,42.02,.10),(42.24,43.26,.14),(43.52,44.55,.08),(44.62,45.28,.34),
 (45.72,46.70,.12),(46.80,48.70,.10),(48.72,49.25,.10),(49.56,50.36,.12),(50.60,52.05,.10),(52.23,52.82,.34),
 (53.0,53.46,.10),(53.78,54.38,.10),(54.48,56.20,.26),(56.71,57.95,.14),(58.52,60.32,0)]
SR, LEAD, F = 48000, .12, 480
raw = subprocess.run(["ffmpeg","-v","error","-i",SRC,"-vn","-ac","1","-ar",str(SR),"-af","highpass=f=80,afftdn=nr=8:nf=-45","-f","f32le","-"],stdout=subprocess.PIPE,check=True).stdout
x = np.frombuffer(raw, np.float32)
out, segs, t = [np.zeros(int(LEAD*SR),np.float32)], [], LEAD
for a,b,g in K:
    s = x[int(a*SR):int(b*SR)].copy(); r = np.linspace(0,1,F); s[:F]*=r; s[-F:]*=r[::-1]
    out += [s, np.zeros(int(g*SR),np.float32)]; segs.append((a,b,t)); t += len(s)/SR + int(g*SR)/SR
end = t; HOLD = 1.6
out.append(np.zeros(int((HOLD+.6)*SR),np.float32)); y=np.concatenate(out)
tmp = wd+"/raw.wav"
w=wave.open(tmp,"wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(y,-1,1)*32767).astype(np.int16).tobytes()); w.close()
subprocess.run(["ffmpeg","-v","error","-y","-i",tmp,"-af","loudnorm=I=-15:TP=-1.5:LRA=11","-ar",str(SR),"-ac","1",wd+"/voice.wav"],check=True)
def mp(q):
    for a,b,n in segs:
        if q <= b: return n + max(0,q-a)
    return end
# сахна бойынша сөз басталуы (бастапқы сек)
T = [[0.03,.28,1.2,1.7,2.17,2.35,2.93,3.13,3.44,3.87,4.27],
 [5.04,5.42,5.7,6.0,6.6,7.12,7.4,7.98,8.46,8.92,9.15],
 [9.7,9.87,9.96,10.42,10.93,11.46,11.98,12.34,13.04,13.62,13.92,14.2,14.42],
 [14.88,15.24,15.62,16.66,16.92,17.22,17.56,18.47,18.8,19.42,20.18,20.6,21.78,22.06,22.52,22.88,23.38,23.46,23.66,23.9],
 [24.6,24.92,25.36,26.8,27.62,27.98,28.24,28.7,29.02,29.28,29.4],
 [30.15,30.4,30.87,31.57,31.85,32.1,32.7,32.92,33.16,33.36,33.86,34.1,34.45,34.7,34.85,35.2,36.0,36.49,36.68,36.88,37.16],
 [37.6,37.8,37.98,38.46,38.7,39.12,39.4,39.56,40.0,40.46,41.35,42.25,42.58,42.96,43.55,43.86,44.35,44.65,44.9],
 [45.75,46.24,46.83,48.2,48.75,48.9,49.58,49.95,50.62,51.48,52.25],
 [53.0,53.8,53.98,54.48,54.8,55.66,55.94,56.72,57.18,57.56,58.55,58.82,59.2,59.72]]
plan = json.load(open("Мәтін/%s.json" % NAME, encoding="utf-8"))
scenes = []
for i,(sc,ts) in enumerate(zip(plan["scenes"],T)):
    W,a = [],False
    for w in sc["text"].split():
        if w in "—–-" and W: W[-1]["w"] += " —"; continue
        st = w.startswith("*"); a = a or st
        W.append({"w": w.replace("*","").replace("~"," "), "a": a})
        if w.endswith("*") or re.search(r"\*[.,!?]*$", w[1:]): a = False
    assert len(W)==len(ts),(i,len(W),len(ts),[q["w"] for q in W])
    for k,(w,q) in enumerate(zip(W,ts)): w["s"]=round(mp(q),3)
    scenes.append({"i":i,"s":W[0]["s"],"words":W})
assert len(plan["scenes"])==len(T)
for i,s in enumerate(scenes):
    nx = scenes[i+1]["s"] if i+1<len(scenes) else end
    s["speech_e"]=round(nx-(.3 if i+1<len(scenes) else 0),3); s["e"]=round(nx-.1 if i+1<len(scenes) else end+HOLD,3)
    for k,w in enumerate(s["words"]): w["e"]=round(s["words"][k+1]["s"] if k+1<len(s["words"]) else s["speech_e"],3)
json.dump({"dur":round(end+HOLD+.4,3),"scenes":scenes},open(wd+"/timeline.json","w",encoding="utf-8"),ensure_ascii=False,indent=1)
print("бастапқы 60.4 -> сөйлеу %.1f, барлығы %.1f"%(end,end+HOLD+.4))
