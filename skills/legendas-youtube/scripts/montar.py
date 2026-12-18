"""Monta SRT, SRV3 (e SRT CC no idioma original) a partir de roteiro_<lang>.txt.
uso: python montar.py <pasta_trabalho> <lang>

Lê na pasta: transcricao.json, cortes.txt, energia.bin, config.json, roteiro_<lang>.txt
Escreve: saida/<base>_<codigo>.srt, .srv3 (e _CC.srt para o idioma de "cc"), blocos_<lang>.json
Imprime avisos: linha longa, velocidade de leitura alta, duração fora da faixa, legenda saindo antes da fala.

Formato do roteiro (uma legenda por linha):
  inicio-fim | texto linha 1 / texto linha 2 | nota de revisão (opcional)
  inicio/fim = índice de palavra em palavras.txt, ou t<segundos> (ex.: t831.36)
  "cc " no começo = só na versão CC (sons); fim pode ser chave de "sons" no config
  [Nome] no começo do texto = identificação de falante, só na versão CC
"""
import array, json, os, re, sys
from xml.sax.saxutils import escape

P, LANG = sys.argv[1], sys.argv[2]
cfg = json.load(open(os.path.join(P, "config.json"), encoding="utf-8"))
FPS = cfg.get("fps", 24)
F = 1 / FPS
GAP = 2 * F                      # intervalo mínimo entre legendas
MAXLINE = cfg.get("max_linha", 42)
DURMIN, DURMAX = 5 / 6, 7.0
MAXCPS = cfg.get("cps", {}).get(LANG, 17)

words = json.load(open(os.path.join(P, "transcricao.json"), encoding="utf-8"))["words"]
cuts = [float(x) for x in open(os.path.join(P, "cortes.txt")) if x.strip()]
en = array.array("f"); en.frombytes(open(os.path.join(P, "energia.bin"), "rb").read())
SONS = {k: tuple(v) for k, v in cfg.get("sons", {}).items()}
LIBRAS = [tuple(x) for x in cfg.get("libras", [])]          # [inicio, fim, "esq"|"dir"|null]
LADO_PADRAO = cfg.get("libras_padrao", "dir")
GCS = [tuple(x) for x in cfg.get("gcs", [])]                  # lower thirds: legenda vai para o topo
avisos = []


def tempo(tok, fim):
    if tok.startswith("t"):
        return float(tok[1:])
    w = words[int(tok)]
    return (w["end"] if fim else w["start"]) / 1000


def onset(s):
    """Início real da voz perto de s: primeira janela 12 dB acima do fundo, só se havia silêncio antes."""
    fundo = sorted(en[max(int((s - 1.5) * 100), 0):max(int((s - 0.05) * 100), 1)])
    if not fundo:
        return None
    piso = fundo[len(fundo) // 10]
    ini = int((s - 0.25) * 100)
    if max(en[ini - 5:ini + 1]) > piso + 8:   # fala corrida: a palavra anterior ainda soa, não mexe
        return None
    for i in range(ini, int((s + 0.15) * 100)):
        if en[i] > piso + 12:
            return i / 100
    return None


q = lambda t: round(t * FPS) / FPS

blocos = []
for ln in open(os.path.join(P, f"roteiro_{LANG}.txt"), encoding="utf-8"):
    ln = ln.rstrip("\n")
    if not ln.strip() or ln.startswith("#"):
        continue
    partes = [p.strip() for p in ln.split("|")]
    tempos, texto, nota = partes[0], partes[1], (partes[2] if len(partes) > 2 else "")
    cc = tempos.startswith("cc ")
    tempos = tempos[3:] if cc else tempos
    if tempos in SONS:
        s, e_fala = SONS[tempos]
    else:
        a, b = tempos.split("-")
        s, e_fala = tempo(a, False), tempo(b, True)
    tag = ""
    m = re.match(r"^(\[[^\]]+\])\s*(.*)$", texto)
    if m and not cc:
        tag, texto = m.group(1), m.group(2)
    blocos.append(dict(s=s, e_fala=e_fala, cc=cc, tag=tag, linhas=[x.strip() for x in texto.split(" / ")], nota=nota))

fala = [b for b in blocos if not b["cc"]]
for b in fala:
    o = onset(b["s"])
    if o is not None and abs(o - b["s"]) > 0.12:
        avisos.append(f"{b['s']:8.2f} início ajustado pela onda para {o:.2f} | {b['linhas'][0]}")
        b["s"] = o
    b["s"] -= F                                   # entra 1 quadro antes da voz
    for c in cuts:                                # começa colado no corte, em vez de piscar perto dele
        if b["s"] - 0.30 <= c <= b["s"] + 0.32:
            b["s"] = c
            break

for i, b in enumerate(fala):
    prox = fala[i + 1]["s"] if i + 1 < len(fala) else 1e9
    chars = sum(len(x) for x in b["linhas"]) + len(b["linhas"]) - 1
    e = max(b["e_fala"] + 0.35, b["s"] + max(1.0, chars / 15))
    e = min(e, b["s"] + DURMAX, prox - GAP)
    if 0 < prox - e < 0.5:                        # buraco curto: emenda na próxima (evita piscar)
        e = prox - GAP
    for c in cuts:                                # termina no corte se ele está perto e a fala já acabou
        if e - 0.45 <= c <= e + 0.50 and c >= b["e_fala"] - 0.05 and c <= prox:
            e = c - GAP
            break
    b["e"] = min(e, b["s"] + DURMAX)
for b in blocos:
    if b["cc"]:
        b["e"] = b["e_fala"]
    b["s"], b["e"] = q(b["s"]), q(b["e"])

for i, b in enumerate(fala):
    dur = b["e"] - b["s"]
    chars = sum(len(x) for x in b["linhas"]) + len(b["linhas"]) - 1
    for x in b["linhas"]:
        if len(x) > MAXLINE:
            avisos.append(f"{b['s']:8.2f} LINHA {len(x)} > {MAXLINE}: {x}")
    if len(b["linhas"]) > 2:
        avisos.append(f"{b['s']:8.2f} MAIS DE 2 LINHAS")
    if chars / dur > MAXCPS + 0.5:
        avisos.append(f"{b['s']:8.2f} CPS {chars / dur:.1f} ({chars} car / {dur:.2f}s): {' / '.join(b['linhas'])}")
    if dur < DURMIN:
        avisos.append(f"{b['s']:8.2f} CURTA {dur:.2f}s")
    prox_s = fala[i + 1]["s"] if i + 1 < len(fala) else 1e9
    if b["e"] < b["e_fala"] - 0.05 and prox_s - b["e"] > GAP + 0.01:
        avisos.append(f"{b['s']:8.2f} SAI ANTES DA FALA TERMINAR ({b['e']:.2f} < {b['e_fala']:.2f}) — divida o bloco")
    if prox_s - b["e"] < GAP - 0.001:
        avisos.append(f"{b['s']:8.2f} SOBREPÕE A PRÓXIMA")
    for c in cuts:
        if b["s"] + 0.04 < c < b["s"] + 0.45 or b["e"] - 0.45 < c < b["e"] - 0.04:
            avisos.append(f"{b['s']:8.2f} PISCA PERTO DO CORTE {c:.2f}")


def ts(t):
    h, r = divmod(t, 3600); m, s = divmod(r, 60)
    return f"{int(h):02d}:{int(m):02d}:{int(s):02d},{int(round((s % 1) * 1000)):03d}"


def requebra(texto):
    """Até 2 linhas de no máximo MAXLINE, preferindo quebrar após pontuação e com linhas equilibradas."""
    if len(texto) <= MAXLINE:
        return [texto]
    pal, melhor = texto.split(" "), None
    for i in range(1, len(pal)):
        a, z = " ".join(pal[:i]), " ".join(pal[i:])
        if len(a) > MAXLINE or len(z) > MAXLINE:
            continue
        custo = abs(len(a) - len(z)) - (12 if a[-1] in ",.:;?!" else 0) + (20 if a.endswith("]") else 0)
        if melhor is None or custo < melhor[0]:
            melhor = (custo, [a, z])
    if melhor is None:
        avisos.append(f"CC não cabe em 2 linhas (encurte o texto ou tire a identificação): {texto}")
        return [texto]
    return melhor[1]


def srt(lista, cc):
    out = []
    for n, b in enumerate(lista, 1):
        linhas = b["linhas"]
        if cc and b["tag"]:                       # mantém a quebra do roteiro se a identificação couber na 1ª linha
            com_tag = [f"{b['tag']} {linhas[0]}"] + linhas[1:]
            linhas = com_tag if len(com_tag[0]) <= MAXLINE else requebra(" ".join(com_tag))
        out.append(f"{n}\n{ts(b['s'])} --> {ts(b['e'])}\n" + "\n".join(linhas) + "\n")
    return "\n".join(out)


def lado(t):
    for a, z, l in LIBRAS:
        if a <= t < z:
            return l
    return LADO_PADRAO


def srv3(lista):
    est = cfg.get("estilo", {})
    wps = {"dir": (7, 42, 90), "esq": (7, 58, 90), None: (7, 50, 90), "topo": (1, 50, 8)}
    ids = {k: i for i, k in enumerate(wps)}
    head = [f'<pen id="1" fc="{est.get("cor", "#FFFFFF")}" fo="254" bc="#000000" bo="{est.get("opacidade_tarja", 150)}" et="3" ec="#000000"/>']
    head += [f'<wp id="{ids[k]}" ap="{a}" ah="{h}" av="{v}"/>' for k, (a, h, v) in wps.items()]
    head += ['<ws id="1" ju="2"/>']
    body = []
    for b in lista:
        pos = "topo" if any(a - 0.2 < b["e"] and b["s"] < z + 0.2 for a, z in GCS) else lado((b["s"] + b["e"]) / 2)
        body.append(f'<p t="{int(round(b["s"] * 1000))}" d="{int(round((b["e"] - b["s"]) * 1000))}" '
                    f'wp="{ids[pos]}" ws="1" p="1">{escape(chr(10).join(b["linhas"]))}</p>')
    return ('<?xml version="1.0" encoding="utf-8"?>\n<timedtext format="3">\n<head>\n' + "\n".join(head) +
            "\n</head>\n<body>\n" + "\n".join(body) + "\n</body>\n</timedtext>\n")


saida = os.path.join(P, "saida")
os.makedirs(saida, exist_ok=True)
base, codigo = cfg.get("nome_base", "legenda"), cfg.get("codigos", {}).get(LANG, LANG)
open(os.path.join(saida, f"{base}_{codigo}.srt"), "w", encoding="utf-8").write(srt(fala, False))
open(os.path.join(saida, f"{base}_{codigo}.srv3"), "w", encoding="utf-8").write(srv3(fala))
if LANG == cfg.get("cc", LANG):
    open(os.path.join(saida, f"{base}_{codigo}_CC.srt"), "w", encoding="utf-8").write(
        srt(sorted(blocos, key=lambda b: b["s"]), True))
json.dump([dict(s=b["s"], e=b["e"], linhas=b["linhas"], nota=b["nota"]) for b in fala],
          open(os.path.join(P, f"blocos_{LANG}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
print(len(fala), "legendas;", len([a for a in avisos if "ajustado" not in a]), "avisos")
print("\n".join(avisos))
