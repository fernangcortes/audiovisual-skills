"""Transcreve audio.flac com timestamps por palavra e falantes.
uso: python transcrever.py <pasta_trabalho> <idioma> [termo1,termo2,...]
saída: transcricao.json, palavras.txt (índice:palavra@segundos), falas.txt (falante e trechos), duvidas.txt
"""
import json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comum import transcrever_arquivo

pasta, idioma = sys.argv[1], sys.argv[2]
termos = [t.strip() for t in sys.argv[3].split(",")] if len(sys.argv) > 3 else []
extra = {"speaker_labels": True}
if termos:
    extra.update(word_boost=termos, boost_param="high")
t = transcrever_arquivo(os.path.join(pasta, "audio.flac"), idioma, extra)
json.dump(t, open(os.path.join(pasta, "transcricao.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

w = t["words"]
open(os.path.join(pasta, "palavras.txt"), "w", encoding="utf-8").write(
    " ".join(f"{i}:{x['text']}@{x['start'] / 1000:.2f}" for i, x in enumerate(w)))
open(os.path.join(pasta, "falas.txt"), "w", encoding="utf-8").write("\n".join(
    f"{u['start'] / 1000:7.2f}-{u['end'] / 1000:7.2f} {u['speaker']}: {u['text']}" for u in t.get("utterances") or []))
duv = []
for i, x in enumerate(w):
    if x["confidence"] < 0.6:
        ctx = " ".join(y["text"] for y in w[max(0, i - 4):i + 5])
        duv.append(f"{x['start'] / 1000:7.2f} {x['confidence']:.2f} [{x['text']}] ... {ctx}")
open(os.path.join(pasta, "duvidas.txt"), "w", encoding="utf-8").write("\n".join(duv))
print(f"{len(w)} palavras, confiança média {t.get('confidence')}, {len(duv)} palavras duvidosas")
