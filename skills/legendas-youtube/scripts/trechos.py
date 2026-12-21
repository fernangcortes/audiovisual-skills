"""Segunda leitura de trechos duvidosos ou sem fala: recorta, limpa o áudio e transcreve isolado.
uso: python trechos.py <pasta_trabalho> <idioma> [--vocab vocabulario.json] 103-115 143-184 ...
Com --vocab, é a "re-escuta dirigida": o trecho curto é transcrito de novo já sabendo os nomes do filme.
saída: trechos.txt, acrescentado a cada rodada (tempo absoluto, confiança, palavra; "?" = confiança < 0.6)
"""
import os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comum import ffmpeg, ler_vocabulario, transcrever_arquivo

pasta, idioma = sys.argv[1], sys.argv[2]
args = sys.argv[3:]
termos, trocas = [], {}
if args[:1] == ["--vocab"]:
    termos, trocas = ler_vocabulario(args[1])
    args = args[2:]
faixas = [tuple(float(x) for x in a.split("-")) for a in args]
FF = ffmpeg()


def um(f):
    a, b = f
    out = os.path.join(pasta, f"trecho_{int(a)}.flac")
    subprocess.run([FF, "-v", "error", "-y", "-ss", str(a), "-to", str(b), "-i", os.path.join(pasta, "audio.flac"),
                    "-af", "highpass=f=90,lowpass=f=7500,afftdn=nf=-25,loudnorm", "-ar", "16000", out], check=True)
    t = transcrever_arquivo(out, idioma, None, termos, trocas)
    ws = t.get("words") or []
    return f"== {a:g}-{b:g}s\n" + " ".join(
        f"{w['text']}{'?' if w['confidence'] < 0.6 else ''}" + (f"[{a + w['start'] / 1000:.2f}]" if i % 8 == 0 else "")
        for i, w in enumerate(ws)) + "\n" + "\n".join(f"{a + w['start'] / 1000:7.2f} {w['confidence']:.2f} {w['text']}" for w in ws)


with ThreadPoolExecutor(6) as ex:
    res = list(ex.map(um, faixas))
open(os.path.join(pasta, "trechos.txt"), "a", encoding="utf-8").write("\n\n".join(res) + "\n\n")   # acumula: auditar.py usa todas
print("\n\n".join(r.split("\n")[0] + "\n" + r.split("\n")[1] for r in res))
