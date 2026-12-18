"""Confere se cada legenda entra junto com a voz. Rode antes de entregar, sempre.
uso: python auditar.py <pasta_trabalho> [--aplicar]

A transcrição às vezes marca a primeira palavra da frase segundos antes da voz real
(ex.: "Você" em 481,7 s e "tá" só em 484,4 s). montar.py não percebe, porque só ajusta o início
em uma janela curta. Este script cruza três fontes para cada legenda de roteiro_pt.txt
cujo início é um índice de palavra:
  - a onda de áudio (primeira subida de 12 dB depois do início marcado);
  - a 2ª leitura (trechos.txt), se a mesma palavra aparece lá perto;
  - o espaço entre a 1ª e a 2ª palavra (palavra isolada = horário suspeito).
Mostra os suspeitos com o início sugerido. Com --aplicar, troca o índice inicial por t<seg>
em todos os roteiro_*.txt da pasta (os índices são os mesmos em todas as línguas).
Depois rode montar.py de novo e confira nos prints.
"""
import array, glob, json, os, re, sys

P = sys.argv[1]
APLICAR = "--aplicar" in sys.argv
w = json.load(open(os.path.join(P, "transcricao.json"), encoding="utf-8"))["words"]
en = array.array("f"); en.frombytes(open(os.path.join(P, "energia.bin"), "rb").read())

seg = []                                                   # (tempo, palavra) da 2ª leitura
for f in glob.glob(os.path.join(P, "trechos*.txt")):
    for ln in open(f, encoding="utf-8"):
        m = re.match(r"\s*(\d+\.\d+) (\d\.\d\d) (\S+)$", ln)
        if m:
            seg.append((float(m[1]), m[3].lower().strip(".,?!")))


def voz(t):
    """Primeira subida de 12 dB sobre o fundo, de t-0,3 até t+4 s."""
    a = max(int((t - 1.5) * 100), 0)
    fundo = sorted(en[a:a + 120])
    if not fundo:
        return None
    piso = fundo[len(fundo) // 10]
    for i in range(int((t - 0.3) * 100), min(int((t + 4) * 100), len(en))):
        if en[i] > piso + 12:
            return i / 100
    return None


troca = {}
for ln in open(os.path.join(P, "roteiro_pt.txt"), encoding="utf-8"):
    if ln.startswith("#") or ln.startswith("cc ") or not ln.strip():
        continue
    tempos, texto = [x.strip() for x in ln.split("|")[:2]]
    ini = tempos.split("-")[0]
    if ini.startswith("t"):
        continue
    i = int(ini)
    s = w[i]["start"] / 1000
    salto = (w[i + 1]["start"] - w[i]["start"]) / 1000 if i + 1 < len(w) else 0
    palavra = w[i]["text"].lower().strip(".,?!")
    perto = [t for t, x in seg if x == palavra and abs(t - s) < 6]
    leitura2 = min(perto, key=lambda t: abs(t - s)) if perto else None
    v = voz(s)
    motivos = []
    if v is not None and v - s > 0.4:
        motivos.append(f"voz só em {v:.2f}")
    if leitura2 is not None and leitura2 - s > 0.5:
        motivos.append(f"2ª leitura {leitura2:.2f}")
    if salto > 1.0 and len(palavra) < 8:
        motivos.append(f"palavra isolada ({salto:.1f} s até a próxima)")
    if motivos and v is not None and v - s > 0.25:
        novo = round(v - 0.05, 2)
        troca[ini] = f"t{novo}"
        print(f"{tempos:12s} {s:8.2f} -> {novo:8.2f}  {'; '.join(motivos):45s} | {texto[:45]}")
    elif len(motivos) > 1:
        print(f"{tempos:12s} {s:8.2f}  CONFERIR À MÃO: {'; '.join(motivos)} | {texto[:45]}")
    fim = tempos.split("-")[-1]
    if not fim.startswith("t") and fim.isdigit():          # fim esticado: palavra curta "durando" segundos
        u = w[int(fim)]
        d = (u["end"] - u["start"]) / 1000
        if d > 1.2 and len(u["text"]) < 10:
            print(f"{tempos:12s} {s:8.2f}  FIM SUSPEITO: \"{u['text']}\" dura {d:.1f} s; confira com energia_perfil.py | {texto[:45]}")

print(f"{len(troca)} inícios a corrigir")
if APLICAR and troca:
    for f in glob.glob(os.path.join(P, "roteiro_*.txt")):
        linhas = open(f, encoding="utf-8").read().split("\n")
        for n, x in enumerate(linhas):
            ini = x.split("-")[0].strip()
            if ini in troca and not x.startswith("#"):
                linhas[n] = troca[ini] + x[len(ini):]
        open(f, "w", encoding="utf-8").write("\n".join(linhas))
    print("aplicado em", ", ".join(os.path.basename(f) for f in glob.glob(os.path.join(P, "roteiro_*.txt"))))
