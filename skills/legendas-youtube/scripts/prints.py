"""Renderiza quadros do vídeo com a legenda aplicada (aproximação do player do YouTube), para conferir posição e para o relatório.
uso: python prints.py <video> <legenda.srv3|.srt> <prefixo_saida> [--centro] t1 t2 ...
.srv3 respeita a posição de cada legenda; .srt (ou --centro) usa a posição padrão, embaixo no centro.
Saída: <prefixo_saida>_<t>.jpg (1280 px de largura)
"""
import os, re, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comum import ffmpeg

args = sys.argv[1:]
centro = "--centro" in args
args = [a for a in args if a != "--centro"]
video, leg, prefixo, tempos = os.path.abspath(args[0]), args[1], args[2], args[3:]
txt = open(leg, encoding="utf-8").read()
t_ass = lambda s: f"{int(s // 3600)}:{int(s % 3600 // 60):02d}:{s % 60:05.2f}"

ev = []
if leg.endswith(".srv3") and not centro:
    wps = {m[0]: (int(m[1]), int(m[2]), int(m[3])) for m in re.findall(r'<wp id="(\d+)" ap="(\d)" ah="(\d+)" av="(\d+)"/>', txt)}
    for st, d, wp, corpo in re.findall(r'<p t="(\d+)" d="(\d+)" wp="(\d+)"[^>]*>(.*?)</p>', txt, re.S):
        ap, ah, av = wps[wp]
        corpo = corpo.replace("&quot;", '"').replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">")
        ev.append((int(st) / 1000, (int(st) + int(d)) / 1000, f"\\an{2 if ap == 7 else 8}\\pos({ah * 1920 // 100},{av * 1080 // 100})",
                   corpo.replace("\n", "\\N")))
elif leg.endswith(".srv3"):
    for st, d, corpo in re.findall(r'<p t="(\d+)" d="(\d+)"[^>]*>(.*?)</p>', txt, re.S):
        ev.append((int(st) / 1000, (int(st) + int(d)) / 1000, "\\an2\\pos(960,972)", corpo.replace("&quot;", '"').replace("\n", "\\N")))
else:
    for bloco in re.split(r"\n\s*\n", txt.strip()):
        ls = bloco.splitlines()
        a, b = [sum(float(x) * m for x, m in zip(re.split("[:,]", p)[:3], (3600, 60, 1))) + int(re.split("[:,]", p)[3]) / 1000
                for p in ls[1].split(" --> ")]
        ev.append((a, b, "\\an2\\pos(960,972)", "\\N".join(ls[2:])))

ass = """[Script Info]
PlayResX: 1920
PlayResY: 1080

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, OutlineColour, BackColour, Bold, Italic, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV
Style: S,Arial,48,&H00FFFFFF,&H6A000000,&H6A000000,0,0,3,6,0,2,10,10,10

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
""" + "\n".join(f"Dialogue: 0,{t_ass(a)},{t_ass(b)},S,,0,0,0,,{{{p}}}{c}" for a, b, p, c in ev) + "\n"
pasta = os.path.dirname(os.path.abspath(prefixo))
open(os.path.join(pasta, "_tmp.ass"), "w", encoding="utf-8").write(ass)
for t in tempos:
    subprocess.run([ffmpeg(), "-v", "error", "-y", "-ss", t, "-copyts", "-i", video, "-vf", "subtitles=_tmp.ass,scale=1280:-1",
                    "-frames:v", "1", "-q:v", "3", f"{os.path.basename(prefixo)}_{t}.jpg"], cwd=pasta, check=True)
print("ok", len(tempos))
