"""Gera REVISAO.md com o que ainda falta revisar, a partir das notas do roteiro em português.
uso: python revisao.py <pasta_trabalho> <titulo> <saida.md>
Grupos: ESCUTAR (falta ouvir), CONFIRMAR (sons/falantes), resto (ajustes de texto para conferir).
Nota com "revisado" já foi vista pelo usuário e não entra no documento.
"""
import json, os, sys

P, titulo, out = sys.argv[1], sys.argv[2], sys.argv[3]
words = json.load(open(os.path.join(P, "transcricao.json"), encoding="utf-8"))["words"]
t0 = lambda k: float(k[1:]) if k.startswith("t") else words[int(k)]["start"] / 1000
tc = lambda t: f"{int(t // 60):02d}:{t % 60:05.2f}"
g = {"ESCUTAR": [], "CONFIRMAR": [], "aj": []}
for ln in open(os.path.join(P, "roteiro_pt.txt"), encoding="utf-8"):
    p = [x.strip() for x in ln.split("|")]
    if ln.startswith("#") or len(p) < 3 or not p[2] or "revisado" in p[2]:
        continue
    k = p[0][3:] if p[0].startswith("cc ") else p[0]
    item = f"| {tc(t0(k.split('-')[0]))} | {p[1].replace(' / ', ' ')} | {p[2]} |"
    g[next((x for x in ("ESCUTAR", "CONFIRMAR") if x in p[2]), "aj")].append(item)
H = "| Tempo | Legenda | Nota |\n|---|---|---|\n"
secoes = [(n, k) for n, k in (("Ouvir e confirmar o texto", "ESCUTAR"),
                              ("Confirmar sons e falantes na versão para surdos", "CONFIRMAR"),
                              ("Ajustes de texto para conferir", "aj")) if g[k]]
corpo = "\n".join(f"## {i}. {n} ({len(g[k])})\n\n{H}" + "\n".join(g[k]) + "\n" for i, (n, k) in enumerate(secoes, 1))
open(out, "w", encoding="utf-8").write(
    f"# {titulo} — revisão das legendas\n\n"
    + (f"Tempos no arquivo de vídeo. Toda correção vale para todos os idiomas.\n\n{corpo}" if secoes
       else "Nenhuma pendência: todas as legendas foram revisadas.\n"))
print({k: len(v) for k, v in g.items()})
