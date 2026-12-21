"""Acha nomes próprios escritos errado na transcrição, comparando com o vocabulário do filme.
uso: python revisar_nomes.py <pasta_trabalho> <vocabulario.json>
lê:   transcricao.json (de transcrever.py) e o vocabulário (formato em assets/exemplo_vocabulario.json)
saída: nomes.txt (para ler) e nomes.json (para o agente), sem alterar a transcrição

Níveis, medidos num acervo real de 106 mil palavras com rótulo humano par a par
(ver references/vocabulario.md):
- CERTEZA: troca escrita no vocabulário ("soa_como"), ou mesmo som / artigo colado ("Alina" = a + Lina),
  com as guardas abaixo. Na medição, 0 trocas erradas. Pode ir direto para o roteiro, com nota.
- PROVAVEL: grafia parecida (nota >= 0,85) com as guardas. Confira antes (trechos.py com vocabulário).
- DUVIDOSO: grafia parecida (0,80 a 0,85). Só com escuta.
Guardas: a palavra veio com maiúscula, nunca aparece em minúscula no resto da transcrição
(senão é palavra comum: "mais" não vira "Matias") e não está em "nunca_trocar".
A chave fonética é pensada para o português; em outros idiomas valem só a grafia e o "soa_como".
"""
import difflib, json, os, re, sys, unicodedata
from collections import Counter

pasta, arq_vocab = sys.argv[1], sys.argv[2]
vocab = json.load(open(arq_vocab, encoding="utf-8"))
words = json.load(open(os.path.join(pasta, "transcricao.json"), encoding="utf-8"))["words"]


def base(s):
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()


def fon(s):
    """Chave de som aproximada para o português (th=t, y=i, w=v, ss=s, ce=se, h mudo, letra dobrada...)."""
    s = base(s)
    for a, b in (("th", "t"), ("ph", "f"), ("sh", "x"), ("ch", "x"), ("qu", "k"), ("gu", "g"),
                 ("y", "i"), ("w", "v"), ("ss", "s"), ("z", "s")):
        s = s.replace(a, b)
    s = re.sub(r"c(?=[ei])", "s", s).replace("c", "k")
    s = re.sub(r"h", "", s)
    s = re.sub(r"(.)\1+", r"\1", s)
    s = re.sub(r"[mn]$", "n", s)
    s = re.sub(r"e$", "i", s)
    return re.sub(r"o$", "u", s)


def limpa(w):
    return re.sub(r"^[^\w']+|[^\w']+$", "", w or "")


# palavras de tratamento ou de lugar que não são, sozinhas, nome a corrigir
TRATAMENTO = {"dona", "seu", "dom", "sao", "santa", "santo", "rio", "vila", "serra", "dos", "das"}

# formas do vocabulário: cada palavra de cada nome (>= 3 letras) aponta para a grafia certa
formas = {}
trocas = {}  # "soa_como" explícito: forma errada (1 ou 2 palavras, em base) -> grafia certa
for n in vocab.get("nomes", []):
    g = n["grafia"]
    for p in g.split():
        p = limpa(p)
        if len(p) >= 3 and base(p) not in TRATAMENTO:
            formas.setdefault(base(p), p)
    for errado in n.get("soa_como", []):
        trocas[base(errado)] = g
nunca = {base(x) for x in vocab.get("nunca_trocar", [])}
manter = set(vocab.get("manter", []))  # índices de palavras.txt que o usuário mandou manter

texto = [limpa(w["text"]) for w in words]
minusculas = Counter(base(t) for t in texto if t and t[0].islower())


def candidato(t):
    b, f = base(t), fon(t)
    melhor = None
    for vb, certo in formas.items():
        if abs(len(vb) - len(b)) > 3:
            continue
        if b in ("a" + vb, "o" + vb) and len(vb) >= 4:
            return ("CERTEZA", certo, "artigo colado")
        if f == fon(certo):
            return ("CERTEZA", certo, "mesmo som")
        nota = max(difflib.SequenceMatcher(None, b, vb).ratio(),  # pela grafia e pelo som, o que for maior
                   difflib.SequenceMatcher(None, f, fon(certo)).ratio())
        if nota >= 0.80 and min(len(b), len(vb)) >= 4 and (melhor is None or nota > melhor[0]):
            melhor = (nota, certo)
    if melhor:
        return ("PROVAVEL" if melhor[0] >= 0.85 else "DUVIDOSO", melhor[1], f"grafia {melhor[0]:.2f}")
    return None


achados = []
i = 0
while i < len(words):
    t = texto[i]
    if not t or i in manter:
        i += 1
        continue
    par = base(t + " " + texto[i + 1]) if i + 1 < len(words) else None
    if par and par in trocas:  # regra de duas palavras ganha da de uma
        achados.append((i, 2, "CERTEZA", trocas[par], "soa_como"))
        i += 2
        continue
    b = base(t)
    if b in trocas:
        achados.append((i, 1, "CERTEZA", trocas[b], "soa_como"))
    elif (b not in formas and b not in nunca and t[0].isupper() and minusculas[b] == 0 and len(b) >= 3):
        r = candidato(t)
        if r:
            achados.append((i, 1) + r)
    i += 1

linhas, saida = [], []
for nivel in ("CERTEZA", "PROVAVEL", "DUVIDOSO"):
    grupo = [a for a in achados if a[2] == nivel]
    linhas.append(f"== {nivel}: {len(grupo)}")
    for i, k, _, certo, regra in grupo:
        ouvido = " ".join(texto[i:i + k])
        ctx = " ".join(texto[max(0, i - 6):i + k + 6])
        t0 = words[i]["start"] / 1000
        linhas.append(f"{i:6d} {t0:8.2f}s  {ouvido} -> {certo}  ({regra}) | {ctx}")
        saida.append({"indice": i, "palavras": k, "tempo": round(t0, 2), "ouvido": ouvido, "certo": certo,
                      "nivel": nivel, "regra": regra, "contexto": ctx})
open(os.path.join(pasta, "nomes.txt"), "w", encoding="utf-8").write("\n".join(linhas) + "\n")
json.dump(saida, open(os.path.join(pasta, "nomes.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
resumo = Counter(a[2] for a in achados)
print(f"{len(achados)} nomes suspeitos: {resumo.get('CERTEZA', 0)} certeza, "
      f"{resumo.get('PROVAVEL', 0)} provável, {resumo.get('DUVIDOSO', 0)} duvidoso -> nomes.txt")
