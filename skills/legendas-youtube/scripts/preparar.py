"""Prepara a pasta de trabalho a partir do vídeo: áudio mono 16 kHz, cortes de cena, folhas de frames e envelope de energia.
uso: python preparar.py <video> <pasta_trabalho> [--limiar 0.3] [--intervalo 4]
saída: audio.flac, cortes.txt, frames/folha_NN.jpg, energia.bin, info.json
"""
import array, json, math, os, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comum import ffmpeg

args = sys.argv[1:]
video, pasta = os.path.abspath(args[0]), os.path.abspath(args[1])
limiar = float(args[args.index("--limiar") + 1]) if "--limiar" in args else 0.3
intervalo = int(args[args.index("--intervalo") + 1]) if "--intervalo" in args else 4
os.makedirs(os.path.join(pasta, "frames"), exist_ok=True)
FF, FP = ffmpeg(), ffmpeg("ffprobe")

info = json.loads(subprocess.run([FP, "-v", "error", "-print_format", "json", "-show_format", "-show_streams", video],
                                 capture_output=True, check=True).stdout)
vs = next(s for s in info["streams"] if s["codec_type"] == "video")
n, d = vs["r_frame_rate"].split("/")
meta = {"video": video, "duracao": float(info["format"]["duration"]), "fps": round(int(n) / int(d), 3),
        "largura": vs["width"], "altura": vs["height"]}
json.dump(meta, open(os.path.join(pasta, "info.json"), "w"), indent=1)
print("vídeo:", meta)

print("áudio...")
subprocess.run([FF, "-v", "error", "-y", "-i", video, "-vn", "-ac", "1", "-ar", "16000", "-c:a", "flac",
                os.path.join(pasta, "audio.flac")], check=True)

print("cortes de cena...")
r = subprocess.run([FF, "-hide_banner", "-i", video, "-an", "-vf", f"scale=480:-1,select='gt(scene,{limiar})',showinfo",
                    "-f", "null", "-"], capture_output=True, text=True, errors="ignore")
cortes = [l.split("pts_time:")[1].split()[0] for l in r.stderr.splitlines() if "pts_time:" in l]
open(os.path.join(pasta, "cortes.txt"), "w").write("\n".join(cortes) + "\n")
print(len(cortes), "cortes")

print("folhas de frames (a cada", intervalo, "s)...")
subprocess.run([FF, "-v", "error", "-y", "-i", video, "-an", "-vf",
                f"fps=1/{intervalo},scale=384:-1,drawtext=text='%{{pts\\:hms}}':x=4:y=4:fontsize=18:fontcolor=yellow:box=1:boxcolor=black,tile=5x6",
                os.path.join(pasta, "frames", "folha_%02d.jpg")], check=True)

print("envelope de energia da voz...")
raw = subprocess.run([FF, "-v", "error", "-i", os.path.join(pasta, "audio.flac"), "-af", "highpass=f=250,lowpass=f=3500",
                      "-f", "s16le", "-ac", "1", "-ar", "16000", "-"], capture_output=True, check=True).stdout
a = array.array("h"); a.frombytes(raw)
out = array.array("f")
for i in range(0, len(a) - 160, 160):  # janelas de 10 ms
    s = sum(v * v for v in a[i:i + 160])
    out.append(10 * math.log10(s / 160 + 1e-9) - 90.3)
out.tofile(open(os.path.join(pasta, "energia.bin"), "wb"))
print("pronto:", pasta)
