"""Gera rel/relatorio.html (depois impresso em PDF pelo Edge)."""
import array, html, json, os, re, statistics

DIR = os.path.dirname(os.path.abspath(__file__))
REL = os.path.join(DIR, "rel")
J = lambda p: json.load(open(os.path.join(DIR, p), encoding="utf-8"))
B = {l: J(f"blocos_{l}.json") for l in ("pt", "en", "es")}
LIM = {"pt": 17, "en": 20, "es": 17}
DUR = 1012.1
cuts = [float(x) for x in open(os.path.join(DIR, "cortes.txt")) if x.strip()]
en = array.array("f"); en.frombytes(open(os.path.join(DIR, "energia.bin"), "rb").read())
srv3 = open(os.path.join(DIR, "saida", "ekobe_pt-BR.srv3"), encoding="utf-8").read()
wp_por_inicio = {int(t) / 1000: int(w) for t, w in re.findall(r'<p t="(\d+)" d="\d+" wp="(\d+)"', srv3)}

INK, INK2, MUTED, GRID, SURF = "#1f2420", "#4a524c", "#7b837d", "#e3e1da", "#ffffff"
SERIES = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#6250d6"]
FALANTES = ["Ângela Maria", "Raquel Oliveira", "Moradoras", "Kaique M. Cardoso", "Chico", "Equipe em campo / rádio"]
TRECHOS = [(60, 115.4, 0), (115.4, 136.8, 1), (136.8, 184.5, 2), (184.5, 254.5, 1), (254.5, 262.5, 2),
           (262.5, 320, 0), (340, 420, 1), (430, 505, 5), (515, 619.9, 3), (619.9, 646.8, 1), (646.8, 668, 5),
           (680, 840, 4), (840, 895, 0), (895, 930, 1), (930, 962, 3), (962, 1000, 4)]


def falante(t):
    return next(i for a, z, i in TRECHOS if a <= t < z)


def cps(b):
    ch = sum(len(x) for x in b["linhas"]) + len(b["linhas"]) - 1
    return ch / (b["e"] - b["s"])


def mmss(t):
    return f"{int(t // 60)}:{int(t % 60):02d}"


# ---------- gráficos (SVG estático) ----------
def raias(titulo_aria, linhas, itens, cores, w=700, rot=170):
    """Linha do tempo em raias: itens = [(inicio, fim, indice_raia)]."""
    rh, top, bot = 22, 6, 26
    h = top + rh * len(linhas) + bot
    x = lambda t: rot + (w - rot - 8) * t / DUR
    s = [f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="{titulo_aria}" class="chart">']
    for m in range(0, 17, 2):
        xx = x(m * 60)
        s.append(f'<line x1="{xx:.1f}" y1="{top}" x2="{xx:.1f}" y2="{h - bot + 2}" stroke="{GRID}" stroke-width="1"/>')
        s.append(f'<text x="{xx:.1f}" y="{h - 8}" class="tick" text-anchor="middle">{m}:00</text>')
    for i, nome in enumerate(linhas):
        y = top + i * rh
        s.append(f'<text x="{rot - 8}" y="{y + rh / 2 + 4}" class="lab" text-anchor="end">{html.escape(nome)}</text>')
        s.append(f'<line x1="{rot}" y1="{y + rh}" x2="{w - 8}" y2="{y + rh}" stroke="{GRID}" stroke-width="0.6"/>')
    for a, z, i in itens:
        y = top + i * rh + 5
        s.append(f'<rect x="{x(a):.1f}" y="{y}" width="{max(x(z) - x(a) - 0.8, 1):.1f}" height="{rh - 10}" rx="2" fill="{cores[i]}"/>')
    s.append("</svg>")
    return "".join(s)


def hist(valores, lim, rotulo, w=226, h=150, lo=4, hi=24):
    bins = [0] * (hi - lo)
    for v in valores:
        bins[min(max(int(v) - lo, 0), hi - lo - 1)] += 1
    mx = max(bins)
    l, r, t, b = 26, 6, 18, 24
    bw = (w - l - r) / len(bins)
    y = lambda c: h - b - (h - b - t) * c / mx
    s = [f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="{rotulo}" class="chart">']
    for c in range(0, mx + 1, 10):
        s.append(f'<line x1="{l}" x2="{w - r}" y1="{y(c):.1f}" y2="{y(c):.1f}" stroke="{GRID}" stroke-width="0.8"/>'
                 f'<text x="{l - 4}" y="{y(c) + 3:.1f}" class="tick" text-anchor="end">{c}</text>')
    for i, c in enumerate(bins):
        if c:
            cor = SERIES[0] if lo + i < lim else "#9fb9d9"
            s.append(f'<rect x="{l + i * bw + 1:.1f}" y="{y(c):.1f}" width="{bw - 2:.1f}" height="{h - b - y(c):.1f}" rx="2" fill="{cor}"/>')
    xl = l + (lim - lo) * bw
    s.append(f'<line x1="{xl:.1f}" x2="{xl:.1f}" y1="{t - 6}" y2="{h - b}" stroke="{INK}" stroke-width="1.2" stroke-dasharray="3 3"/>'
             f'<text x="{xl + 3:.1f}" y="{t - 2}" class="tick" fill="{INK}">limite {lim}</text>')
    for v in range(lo, hi + 1, 4):
        s.append(f'<text x="{l + (v - lo) * bw:.1f}" y="{h - 10}" class="tick" text-anchor="middle">{v}</text>')
    s.append(f'<text x="{(w + l) / 2:.1f}" y="{h}" class="tick" text-anchor="middle">caracteres por segundo</text></svg>')
    return "".join(s)


def hist_dur(vals, w=330, h=150):
    edges = [i * 0.5 for i in range(0, 15)]
    bins = [0] * (len(edges) - 1)
    for v in vals:
        bins[min(int(v / 0.5), len(bins) - 1)] += 1
    mx = max(bins); l, r, t, b = 26, 6, 10, 24
    bw = (w - l - r) / len(bins)
    y = lambda c: h - b - (h - b - t) * c / mx
    s = [f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="Distribuição do tempo de tela" class="chart">']
    for c in range(0, mx + 1, 10):
        s.append(f'<line x1="{l}" x2="{w - r}" y1="{y(c):.1f}" y2="{y(c):.1f}" stroke="{GRID}" stroke-width="0.8"/>'
                 f'<text x="{l - 4}" y="{y(c) + 3:.1f}" class="tick" text-anchor="end">{c}</text>')
    for i, c in enumerate(bins):
        if c:
            s.append(f'<rect x="{l + i * bw + 1:.1f}" y="{y(c):.1f}" width="{bw - 2:.1f}" height="{h - b - y(c):.1f}" rx="2" fill="{SERIES[2]}"/>')
    for v in range(0, 8):
        s.append(f'<text x="{l + v * 2 * bw:.1f}" y="{h - 10}" class="tick" text-anchor="middle">{v}s</text>')
    s.append(f'<text x="{(w + l) / 2:.1f}" y="{h}" class="tick" text-anchor="middle">segundos na tela</text></svg>')
    return "".join(s)


def onda(a=63.0, z=80.5, w=700, h=190):
    subs = [b for b in B["pt"] if b["e"] > a and b["s"] < z]
    l, r, t, b = 8, 8, 14, 70
    x = lambda tt: l + (w - l - r) * (tt - a) / (z - a)
    vals = [max(en[int(tt * 100):int(tt * 100) + 5]) for tt in [a + i * 0.05 for i in range(int((z - a) / 0.05))]]
    piso = -70
    yv = lambda v: (h - b) - (h - b - t) * max(v - piso, 0) / (-10 - piso)
    pts = " ".join(f"{x(a + i * 0.05):.1f},{yv(v):.1f}" for i, v in enumerate(vals))
    s = [f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="Forma de onda da voz com as legendas sincronizadas" class="chart">',
         f'<polygon points="{x(a):.1f},{h - b} {pts} {x(a + (len(vals) - 1) * 0.05):.1f},{h - b}" fill="#c9cec9"/>',
         f'<line x1="{l}" x2="{w - r}" y1="{h - b}" y2="{h - b}" stroke="{MUTED}" stroke-width="0.8"/>']
    for c in cuts:
        if a < c < z:
            s.append(f'<line x1="{x(c):.1f}" x2="{x(c):.1f}" y1="{t - 8}" y2="{h - 22}" stroke="{SERIES[1]}" stroke-width="1.5" stroke-dasharray="4 3"/>'
                     f'<text x="{x(c) + 3:.1f}" y="{t - 1}" class="tick" fill="{INK}">corte de cena</text>')
    for k, sb in enumerate(subs):
        x0, x1 = x(max(sb["s"], a)), x(min(sb["e"], z))
        y0 = h - b + 10
        s.append(f'<rect x="{x0:.1f}" y="{y0}" width="{x1 - x0 - 1:.1f}" height="34" rx="3" fill="{SERIES[0]}"/>')
        txt = html.escape(sb["linhas"][0][:34] + ("…" if len(sb["linhas"][0]) > 34 else ""))
        s.append(f'<text x="{x0 + 5:.1f}" y="{y0 + 14}" class="sub">{txt}</text>'
                 f'<text x="{x0 + 5:.1f}" y="{y0 + 28}" class="sub2">{int(sb["s"] // 60)}:{sb["s"] % 60:05.2f}</text>')
    for tt in range(int(a) + 1, int(z) + 1, 2):
        s.append(f'<text x="{x(tt):.1f}" y="{h - 4}" class="tick" text-anchor="middle">{mmss(tt)}</text>')
    s.append("</svg>")
    return "".join(s)


# ---------- números ----------
st = {}
for l, bl in B.items():
    c = [cps(b) for b in bl]
    st[l] = dict(n=len(bl), dentro=100 * sum(v <= LIM[l] + 0.5 for v in c) / len(c), med=statistics.median(c),
                 maxl=max(len(x) for b in bl for x in b["linhas"]))
durs = [b["e"] - b["s"] for b in B["pt"]]
pos_nomes = {0: "Libras à direita → legenda à esquerda do centro", 1: "Libras à esquerda → legenda à direita do centro",
             2: "Sem janela de Libras → legenda centralizada", 3: "GC na tela → legenda no topo"}
pos_cont = {k: 0 for k in pos_nomes}
pos_itens = []
for b in B["pt"]:
    k = min(wp_por_inicio, key=lambda t: abs(t - b["s"]))
    pos_cont[wp_por_inicio[k]] += 1
    pos_itens.append((b["s"], b["e"], wp_por_inicio[k]))
fal_itens = [(b["s"], b["e"], falante((b["s"] + b["e"]) / 2)) for b in B["pt"]]
fal_cont = [sum(1 for *_, i in fal_itens if i == k) for k in range(6)]

# notas de ajuste, em linguagem final
TROCAS = [
    (r".*cooptando.*", "termo confirmado na escuta: “cooptando”"),
    (r".*nós criado nela.*", "fala preservada como dita (variante oral)"),
    (r".*Deus mandar.*", "fala preservada como dita"),
    (r".*peãozinho.*", "fala preservada como dita (“feijãozinho”, “milhinho”)"),
    (r".*CBL.*", "CBL: Companhia Brasileira de Lítio"),
    (r".*salinidade.*", "termos de medição confirmados na escuta"),
    (r".*Raíssa.*", "nome confirmado na escuta"),
    (r".*Taquara.*", "comunidade Taquaral (Taquaral Seco, Itinga)"),
    (r".*poeira em excesso.*|.*quitar a tempeira.*", "omitido “que ficou” (frase interrompida)"),
    (r".*desfossilização.*", "termo confirmado na escuta"),
    (r".*pouquinho.*", "fala: “Espera um pouquinho até estabilizar aí”"),
    (r".*D'Ânta.*", "grafia: Poço Dantas"),
    (r".*COPAN.*", "grafia: COPAM (Conselho Estadual de Política Ambiental de MG)"),
    (r".*pista de rejeito.*", "“pilha de rejeito”, termo usado no filme"),
]


def nota_final(n):
    for rx, novo in TROCAS:
        if re.match(rx, n, re.S):
            return novo
    for a, z in (("tirei a ", "removida a "), ("tirei uma ", "removida uma "), ("tirei ", "removido "), ("reordenei:", "reordenado:"),
                 ("reorganizei", "reorganizado"), ("reconstruí o sentido", "sentido reconstruído"), ("acrescentei", "acrescentado")):
        n = n.replace(a, z)
    return n


ajustes = [(b["s"], " / ".join(b["linhas"]), nota_final(b["nota"])) for b in B["pt"] if b["nota"]]

img = lambda nome, legenda, cls="": f'<figure class="{cls}"><img src="{nome}"><figcaption>{legenda}</figcaption></figure>'

css = f"""
@page {{ size: A4; margin: 14mm 14mm 16mm 14mm; }}
* {{ box-sizing: border-box; }}
body {{ font-family: "Segoe UI", Arial, sans-serif; color: {INK}; font-size: 9.6pt; line-height: 1.45; margin: 0; background: {SURF}; }}
h1 {{ font-size: 21pt; line-height: 1.15; margin: 0 0 4px; letter-spacing: -0.3px; }}
h2 {{ font-size: 13.5pt; margin: 0 0 8px; padding-bottom: 4px; border-bottom: 2px solid #2b3a2f; }}
h3 {{ font-size: 10.5pt; margin: 12px 0 4px; }}
p {{ margin: 0 0 7px; }}
.page {{ page-break-after: always; }}
.page:last-child {{ page-break-after: auto; }}
.kicker {{ text-transform: uppercase; letter-spacing: 1.2px; font-size: 7.6pt; color: {INK2}; font-weight: 600; }}
.capa {{ background: #2b3a2f; color: #f3efe6; padding: 16px 18px 14px; border-radius: 8px; margin-bottom: 12px; }}
.capa .kicker {{ color: #e9a48c; }}
.capa p {{ color: #dcd7cc; margin: 4px 0 0; }}
.tiles {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 8px; margin: 0 0 10px; }}
.tile {{ border: 1px solid {GRID}; border-radius: 8px; padding: 8px 10px; }}
.tile b {{ display: block; font-size: 19pt; line-height: 1.1; }}
.tile span {{ color: {INK2}; font-size: 8.2pt; }}
.cols {{ display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }}
.box {{ border: 1px solid {GRID}; border-radius: 8px; padding: 9px 11px; }}
.alerta {{ border: 2px solid #c0552c; background: #fdf3ee; border-radius: 8px; padding: 10px 12px; margin-top: 10px; }}
.alerta h3 {{ margin-top: 0; color: #9c3f1c; }}
table {{ border-collapse: collapse; width: 100%; font-size: 8.6pt; }}
th, td {{ text-align: left; padding: 4px 6px; border-bottom: 1px solid {GRID}; vertical-align: top; }}
th {{ font-weight: 600; color: {INK2}; background: #f5f3ee; }}
td.n {{ text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap; }}
.mono {{ font-family: Consolas, monospace; font-size: 8.4pt; }}
ul {{ margin: 0 0 6px; padding-left: 16px; }} li {{ margin: 0 0 2px; }}
figure {{ margin: 0; }} figure img {{ width: 100%; border-radius: 6px; display: block; }}
figcaption {{ font-size: 8pt; color: {INK2}; margin-top: 3px; }}
.g2 {{ display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin: 6px 0 10px; }}
.g3 {{ display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 8px; }}
.chart {{ width: 100%; height: auto; display: block; }}
.chart .tick {{ font-size: 9px; fill: {MUTED}; }} .chart .lab {{ font-size: 10px; fill: {INK}; }}
.chart .sub {{ font-size: 10px; fill: #fff; font-weight: 600; }} .chart .sub2 {{ font-size: 9px; fill: #dbe8f8; }}
.legend {{ display: flex; flex-wrap: wrap; gap: 4px 14px; font-size: 8.2pt; color: {INK2}; margin: 2px 0 6px; }}
.legend i {{ display: inline-block; width: 10px; height: 10px; border-radius: 2px; margin-right: 5px; vertical-align: -1px; }}
.foot {{ position: fixed; bottom: -9mm; left: 0; right: 0; font-size: 7.4pt; color: {MUTED}; display: flex; justify-content: space-between; }}
.small {{ font-size: 8.4pt; color: {INK2}; }}
.tag {{ display: inline-block; background: #eef3fb; color: #1c5cab; border-radius: 4px; padding: 0 5px; font-size: 8pt; font-weight: 600; }}
"""

arq = [("ekobe_pt-BR.srv3", "Português (Brasil)", "Faixa principal, com estilo e posição ajustados"),
       ("ekobe_pt-BR_CC.srt", "Português (Portugal) ou Português", "Closed caption (CC): falantes e sons identificados"),
       ("ekobe_en-US.srv3", "Inglês (Estados Unidos)", "Tradução com estilo e posição ajustados"),
       ("ekobe_es-419.srv3", "Espanhol (América Latina)", "Tradução com estilo e posição ajustados"),
       ("ekobe_*.srt (sem CC)", "Reserva", "Mesmo texto e tempo, sem estilo; usar se o SRV3 falhar")]
tab_arq = "".join(f"<tr><td class='mono'>{a}</td><td>{b}</td><td>{c}</td></tr>" for a, b, c in arq)

p1 = f"""
<section class="page">
 <div class="capa">
  <div class="kicker">Série Ekobé · 2ª temporada · Episódio 1 · TV UFMG</div>
  <h1>Legendas de “As terras do vale”<br>Rejeitos da mineração de lítio no Jequitinhonha</h1>
  <p>Estreia programada para 2 de novembro de 2026 no canal da UEG TV · Vídeo de 16min52s (versão com Libras) · Documento de apresentação e pedido de revisão · versão de 29/10/2026</p>
 </div>
 <div class="tiles">
  <div class="tile"><b>{st['pt']['n']}</b><span>legendas por idioma, com o mesmo tempo nos três</span></div>
  <div class="tile"><b>4 faixas</b><span>pt-BR, pt-BR CC, inglês (EUA) e espanhol (América Latina)</span></div>
  <div class="tile"><b>{st['pt']['maxl']}</b><span>caracteres na linha mais longa (limite 42; máximo de 2 linhas)</span></div>
  <div class="tile"><b>{st['pt']['dentro']:.0f}%</b><span>das legendas em pt-BR dentro do ritmo de leitura confortável (até 17 car./s)</span></div>
 </div>
 <div class="cols">
  <div class="box">
   <h3 style="margin-top:0">O que foi entregue</h3>
   <table><tr><th>Arquivo</th><th>Idioma no YouTube</th><th>Uso</th></tr>{tab_arq}</table>
  </div>
  <div class="box">
   <h3 style="margin-top:0">Escolhas principais, em uma linha cada</h3>
   <ul>
    <li><b>Sincronia:</b> a legenda entra com a voz (no máximo 1 quadro antes), sai quando a frase termina e respeita os cortes de cena.</li>
    <li><b>Leitura:</b> até 42 caracteres por linha, 2 linhas, de 0,8 s a 7 s na tela, com quebras por unidade de sentido.</li>
    <li><b>Libras e GCs:</b> a legenda desvia da janela de Libras, que muda de lado, e sobe para o topo quando há GC na tela.</li>
    <li><b>Texto:</b> fala limpa (sem hesitações e repetições), preservando o jeito de falar de cada pessoa.</li>
    <li><b>Nomes:</b> grafias checadas (Poço Dantas, Taquaral, COPAM, CONAMA, Cinta Vermelha-Jundiba…).</li>
    <li><b>CC:</b> nome de quem fala quando a pessoa não está em quadro, sons relevantes e diálogos com travessão.</li>
    <li><b>Traduções:</b> adaptadas a partir da versão final em pt-BR, com glossário único para termos técnicos.</li>
   </ul>
  </div>
 </div>
 <div class="alerta">
  <h3>Pedido de revisão até a manhã de segunda-feira, 2 de novembro</h3>
  <p>Antes da estreia, pedimos que a equipe confira as legendas e envie as correções <b>até a manhã do dia 2 de novembro</b>. Sem retorno até lá, sobem as versões deste documento.</p>
  <ul>
   <li><b>O que conferir:</b> nomes e grafias, sentido das falas, os ajustes de texto do Anexo e, se possível, as versões em inglês e espanhol.</li>
   <li><b>Como enviar:</b> tempo no vídeo (mm:ss), o texto atual e a correção. Exemplo: <span class="mono">12:31 · “passei pelo monitor” → “passei pelos monitores”</span>.</li>
  </ul>
 </div>
 <p class="small" style="margin-top:8px">As páginas seguintes detalham cada escolha, com imagens e gráficos. O anexo lista todos os ajustes de texto em relação à fala original.</p>
</section>"""

leg_fal = "".join(f'<span><i style="background:{SERIES[i]}"></i>{n} ({fal_cont[i]})</span>' for i, n in enumerate(FALANTES))
p2 = f"""
<section class="page">
 <h2>1. O filme e quem fala nele</h2>
 <p>O episódio acompanha a disputa em torno da mineração de lítio no Vale do Jequitinhonha (MG), região que empresas passaram a chamar de “Vale do Lítio”. Falam no filme moradoras e lideranças da <b>Comunidade Quilombola Mutuca de Cima</b> (Coronel Murta) e da comunidade rural <b>Piauí Poço Dantas</b> (Itinga), além de pesquisadores da UFMG e do IFNMG. Conhecer o tema importa para a legenda: termos técnicos (pilha de rejeito, barragem, mineração a seco, deliberação normativa, montante e jusante), nomes de lugares e siglas precisam aparecer certos e com o mesmo sentido nos três idiomas.</p>
 <h3>Quem fala, e quando</h3>
 <div class="legend">{leg_fal}</div>
 {raias("Linha do tempo das falas por pessoa", FALANTES, fal_itens, SERIES)}
 <p class="small">Cada barra é uma legenda, e o número entre parênteses é a quantidade de legendas de cada pessoa. Os trechos sem barras são de imagem e música, sem fala.</p>
 <h3>Entrevistados e grafias adotadas</h3>
 <table>
  <tr><th>Pessoa</th><th>Identificação</th><th>Onde aparece</th></tr>
  <tr><td>Ângela Maria</td><td>Quilombola, Comunidade Mutuca de Cima</td><td>1:05, 4:24, 14:23</td></tr>
  <tr><td>Raquel Oliveira</td><td>Professora de Sociologia da UFMG, coordenadora do GESTA UFMG</td><td>1:55, 3:06, 5:51, 10:20, 14:56</td></tr>
  <tr><td>Moradoras</td><td>Duas senhoras da comunidade, que falam juntas e por cima uma da outra</td><td>2:16, 4:14</td></tr>
  <tr><td>Kaique Mesquita Cardoso</td><td>Professor e pesquisador do IFNMG, campus Araçuaí</td><td>8:41, 15:32</td></tr>
  <tr><td>Chico (José Wellington)</td><td>Morador de Poço Dantas</td><td>11:29, 12:50, 16:03</td></tr>
  <tr><td>Equipe em campo / rádio</td><td>Coleta de água no Rio Piauí; contagem regressiva da detonação na mina</td><td>7:18, 10:47</td></tr>
 </table>
 <h3>Glossário de nomes e siglas</h3>
 <table>
  <tr><th>Como aparece na legenda</th><th>O que é</th></tr>
  <tr><td>Mutuca de Cima · Rio Salinas</td><td>Comunidade quilombola em Coronel Murta; rio afluente do Jequitinhonha</td></tr>
  <tr><td>Poço Dantas · Piauí · Taquaral</td><td>Comunidades rurais vizinhas às pilhas de rejeito (Itinga e Araçuaí)</td></tr>
  <tr><td>Rio Piauí</td><td>Rio onde foi feita a coleta de água e sedimentos; deságua no Jequitinhonha</td></tr>
  <tr><td>GESTA UFMG</td><td>Grupo de Estudos em Temáticas Ambientais</td></tr>
  <tr><td>COPAM · CONAMA</td><td>Conselho Estadual de Política Ambiental (MG) · Conselho Nacional do Meio Ambiente</td></tr>
  <tr><td>Sigma · CBL</td><td>Mineradoras citadas (Sigma Lithium; Companhia Brasileira de Lítio)</td></tr>
  <tr><td>IFNMG</td><td>Instituto Federal do Norte de Minas Gerais, campus Araçuaí</td></tr>
  <tr><td>Cinta Vermelha-Jundiba</td><td>Aldeia indígena citada por Kaique</td></tr>
 </table>
</section>"""

p3 = f"""
<section class="page">
 <h2>2. Ritmo de leitura e tempo de tela</h2>
 <p>Uma legenda só funciona se der tempo de ler e ainda olhar a imagem. Foram usados os parâmetros de referência das grandes plataformas de streaming:</p>
 <table>
  <tr><th>Parâmetro</th><th>Regra adotada</th><th>Resultado (pt-BR)</th></tr>
  <tr><td>Caracteres por linha</td><td>até 42</td><td class="n">máx. {st['pt']['maxl']}</td></tr>
  <tr><td>Linhas por legenda</td><td>até 2</td><td class="n">100% com 1 ou 2</td></tr>
  <tr><td>Tempo mínimo / máximo na tela</td><td>0,8 s / 7 s</td><td class="n">{min(durs):.1f} s / {max(durs):.1f} s</td></tr>
  <tr><td>Velocidade de leitura</td><td>até 17 car./s (pt e es) · até 20 (en)</td><td class="n">mediana {st['pt']['med']:.1f} car./s</td></tr>
  <tr><td>Intervalo entre legendas</td><td>no mínimo 2 quadros (83 ms)</td><td class="n">100%</td></tr>
 </table>
 <h3>Velocidade de leitura de cada legenda, por idioma</h3>
 <div class="g3">
  <div><b>Português</b> <span class="small">— {st['pt']['dentro']:.0f}% até 17</span>{hist([cps(b) for b in B['pt']], 17, 'Português')}</div>
  <div><b>Inglês</b> <span class="small">— {st['en']['dentro']:.0f}% até 20</span>{hist([cps(b) for b in B['en']], 20, 'Inglês')}</div>
  <div><b>Espanhol</b> <span class="small">— {st['es']['dentro']:.0f}% até 17</span>{hist([cps(b) for b in B['es']], 17, 'Espanhol')}</div>
 </div>
 <p class="small">Barras em azul-claro: legendas acima do limite. São poucas, e todas em falas muito rápidas (Raquel, no ônibus; a citação do CONAMA), em que condensar mais mudaria o sentido. Ficam até 2–3 car./s acima, o que ainda dá para ler.</p>
 <div class="cols" style="margin-top:6px">
  <div><h3>Tempo de tela das legendas (pt-BR)</h3>{hist_dur(durs)}</div>
  <div><h3>Quebra de linha por sentido</h3>
   <p>A linha é quebrada onde a frase respira, nunca separando artigo e substantivo, preposição e complemento ou nome composto. Quando possível, as duas linhas ficam com tamanhos parecidos.</p>
   <table><tr><th>Evitado</th><th>Adotado</th></tr>
   <tr><td>O primeiro ponto, área mais conservada, com<br>água destinada ao abastecimento humano.</td><td>com água destinada<br>ao abastecimento humano.</td></tr>
   <tr><td>…de montante a jusante do rio, do<br>Rio Piauí, que deságua no Jequitinhonha.</td><td>o Rio Piauí,<br>que deságua no Jequitinhonha.</td></tr></table>
  </div>
 </div>
</section>"""

p4 = f"""
<section class="page">
 <h2>3. Sincronia com a fala e com os cortes</h2>
 <p>Legendas geradas automaticamente costumam entrar antes da fala, sumir no meio da frase ou piscar na troca de plano. Aqui, cada legenda foi alinhada ao <b>início real da voz</b>, conferido na forma de onda do áudio, e ajustada aos <b>{len(cuts)} cortes de cena</b> do filme:</p>
 <ul>
  <li>entra no máximo <b>1 quadro antes</b> da voz (1/24 s), o que dá a sensação de “no tempo” sem antecipar a frase;</li>
  <li>fica na tela pelo menos até o fim da frase, com uma pequena folga para concluir a leitura;</li>
  <li>se a fala começa ou termina perto de um corte, a legenda acompanha o corte, em vez de atravessá-lo por poucos quadros;</li>
  <li>entre duas legendas há pelo menos 2 quadros, para o olho perceber que o texto mudou.</li>
 </ul>
 <h3>Exemplo: 1:03 a 1:20, primeira fala de Ângela</h3>
 {onda()}
 <p class="small">Em cinza, a energia da voz; em azul, cada legenda e o tempo em que entra (min:s,centésimos); em laranja tracejado, os cortes de cena. A terceira legenda começa exatamente no corte de 1:15, colada ao início da frase.</p>
 <h3>Falas sobrepostas e diálogos</h3>
 <p>Quando duas pessoas falam na mesma legenda, cada fala começa com travessão, uma por linha. Assim fica claro que são duas vozes, mesmo para quem não ouve.</p>
 <div class="g2">
  {img("pt_157.5.jpg", "2:37 — as duas moradoras falam por cima uma da outra.")}
  {img("pt_141.5.jpg", "2:21 — moradoras em off imitam a fala da mineradora.")}
 </div>
</section>"""

leg_pos = "".join(f'<span><i style="background:{SERIES[k]}"></i>{n} ({pos_cont[k]})</span>' for k, n in pos_nomes.items())
p5 = f"""
<section class="page">
 <h2>4. Posição na tela: Libras e GCs</h2>
 <p>O filme tem janela de Libras em quase toda a duração, e ela <b>muda de lado</b>: fica à direita na maior parte do tempo, vai para a esquerda nas cenas do ônibus e em parte do final, e some em alguns planos. Também há GCs (nome e função) no canto inferior esquerdo. A legenda padrão do YouTube fica sempre embaixo, no centro, e em vários momentos cobriria o intérprete ou o GC.</p>
 <div class="g2">
  {img("centro_88.jpg", "Posição padrão: a legenda encosta no intérprete.")}
  {img("pt_88.jpg", "Posição ajustada: a legenda se afasta da janela de Libras.")}
 </div>
 <h3>Onde a legenda fica ao longo do filme</h3>
 <div class="legend">{leg_pos}</div>
 {raias("Posição da legenda ao longo do filme", list(pos_nomes.values()), pos_itens, SERIES[:4], rot=250)}
 <div class="g3" style="margin-top:8px">
  {img("pt_400.jpg", "Ônibus: Libras à esquerda, legenda à direita.")}
  {img("pt_205.jpg", "GC na tela: a legenda sobe para o topo.")}
  {img("pt_472.jpg", "Sem Libras: legenda centralizada.")}
 </div>
 <h3>Visual escolhido</h3>
 <p>Letra branca sem serifa (Roboto, a fonte do player), sobre tarja preta com 60% de opacidade e contorno suave. É legível em céu claro e em cenas escuras, sem esconder a imagem como uma tarja opaca esconderia.</p>
</section>"""

p6 = f"""
<section class="page">
 <h2>5. Formatos: SRV3, SRT e o que esperar no YouTube</h2>
 <p>O YouTube aceita a legenda como arquivo separado, e por isso ela continua ativável e desativável pelo espectador, sem ficar gravada na imagem.</p>
 <table>
  <tr><th>Formato</th><th>O que permite</th><th>Limitações</th></tr>
  <tr><td><b>SRV3</b> (formato próprio do YouTube)</td><td>Posição por legenda, cor, tarja e contorno</td><td>Funciona plenamente no navegador do computador. Em celulares, TVs e alguns apps pode aparecer no visual padrão, ainda legível.</td></tr>
  <tr><td><b>SRT</b></td><td>Texto e tempo</td><td>Sempre embaixo, no centro, no visual padrão do YouTube.</td></tr>
 </table>
 <p class="small">Em qualquer formato, o espectador pode mudar fonte, tamanho e cor nas configurações de legenda do player, e essa preferência pessoal se sobrepõe ao estilo do arquivo.</p>
 <h3>Como subir no YouTube Studio</h3>
 <ol>
  <li>Studio → Conteúdo → o vídeo → <b>Legendas</b> → Adicionar idioma.</li>
  <li>Em cada idioma, <b>Legendas → Adicionar → Enviar arquivo → Com sincronização</b>, e escolher o arquivo correspondente.</li>
  <li>O Studio permite uma faixa por idioma. Por isso a versão CC entra como <b>Português (Portugal)</b> ou <b>Português</b> (sem país), aparecendo no menu ao lado da pt-BR.</li>
  <li>Assistir trechos com Libras à direita (1:30), à esquerda (6:40) e com GC (3:25) para conferir a posição.</li>
 </ol>
 <h2 style="margin-top:14px">6. Versão CC (closed caption)</h2>
 <p>Pensada para pessoas surdas ou ensurdecidas que leem português. Além da fala, ela traz:</p>
 <ul>
  <li><span class="tag">[Ângela]</span> o nome de quem fala quando a pessoa não está em quadro, por exemplo em narração sobre imagens;</li>
  <li><span class="tag">[música]</span> <span class="tag">[explosão]</span> os sons que fazem parte da narrativa: vinheta, detonação na mina, créditos;</li>
  <li><span class="tag">[Voz no rádio]</span> a origem da voz, quando ela não vem de alguém em cena.</li>
 </ul>
 <div class="g2">
  {img("cc_66.jpg", "1:06 — Ângela fala sobre imagens da comunidade.")}
  {img("cc_670.jpg", "11:10 — detonação na mina, após a contagem pelo rádio.")}
 </div>
</section>"""

p7 = f"""
<section class="page">
 <h2>7. Texto: fala limpa, jeito de falar preservado</h2>
 <p>A legenda não transcreve palavra por palavra. Hesitações, repetições e muletas (“né”, “aí”, “então” de abertura) saem quando não acrescentam sentido, e frases longas são condensadas para caber no tempo de leitura. O que <b>não</b> se muda é o modo de falar: as moradoras falam “nós planta”, “nós colhe”, “nós foi criado nela”, e é assim que aparece na legenda.</p>
 <table>
  <tr><th>Tempo</th><th>Fala</th><th>Legenda</th></tr>
  <tr><td class="n">2:25</td><td>Mas esse dinheiro aí nós não precisa, nós não precisa dele, nós não precisa dele.</td><td>Mas esse dinheiro aí nós não precisa, / nós não precisa dele.</td></tr>
  <tr><td class="n">3:26</td><td>…como Ângela falou, eucalipto nem barragem, mas a questão da mineração, a mineração do lítio.</td><td>Não mais eucalipto nem barragem, / como a Ângela falou, / mas a mineração do lítio.</td></tr>
  <tr><td class="n">11:53</td><td>Ela pega daqui, ela deve dar o quê? Dá quase uns 2 km circulando a comunidade só de pedra.</td><td>Ela pega daqui e dá quase 2 km / circulando a comunidade, só de pedra.</td></tr>
  <tr><td class="n">15:19</td><td>…não existe salvação tecnológica, né, para um problema dessa simples, para um problema dessa complexidade.</td><td>…porque não existe salvação tecnológica / para um problema dessa complexidade.</td></tr>
 </table>
 <h3>Correções de nomes e termos</h3>
 <table>
  <tr><th>Tempo</th><th>Correção</th></tr>
  <tr><td class="n">6:56</td><td>COPAM (Conselho Estadual de Política Ambiental de MG)</td></tr>
  <tr><td class="n">10:36</td><td>Taquaral (comunidade Taquaral Seco, em Itinga)</td></tr>
  <tr><td class="n">11:34</td><td>Poço Dantas (comunidade Piauí Poço Dantas)</td></tr>
  <tr><td class="n">11:45</td><td>“pilha de rejeito”, termo usado em todo o filme</td></tr>
  <tr><td class="n">15:36</td><td>Aldeia Cinta Vermelha-Jundiba</td></tr>
 </table>
 <p class="small">Trechos inaudíveis ou de sentido incerto foram ouvidos e confirmados. Uma frase em 2:59 foi retirada de todas as versões porque não é compreensível nem na escuta atenta. A lista completa de ajustes está no Anexo.</p>
</section>
<section class="page">
 <h2>8. Traduções: inglês (EUA) e espanhol (América Latina)</h2>
 <p>As traduções partem da versão final em português e seguem o mesmo tempo, para que as três faixas fiquem sincronizadas. A prioridade é o sentido e o registro de cada fala, não a tradução literal.</p>
 <table>
  <tr><th>Português</th><th>Inglês</th><th>Espanhol</th><th>Escolha</th></tr>
  <tr><td>pilha de rejeito · barragem</td><td>tailings pile · dam</td><td>pila de relaves · represa</td><td>termos técnicos da mineração em cada língua</td></tr>
  <tr><td>mineração a seco</td><td>dry mining</td><td>minería en seco</td><td>idem</td></tr>
  <tr><td>quilombola</td><td>quilombola</td><td>quilombola</td><td>mantido: identidade sem equivalente direto</td></tr>
  <tr><td>Vale do Lítio</td><td>Lithium Valley</td><td>Valle del Litio</td><td>traduzido: é o nome comercial em inglês</td></tr>
  <tr><td>“aprendam a falar Vale do Jequitinhonha”</td><td>“learn to say Vale do Jequitinhonha”</td><td>“aprendan a decir Vale do Jequitinhonha”</td><td>mantido em português: a frase defende o nome original</td></tr>
  <tr><td>feijãozinho, milhinho</td><td>our little beans, our little corn</td><td>frijolitos, maicito</td><td>diminutivo afetivo e vocabulário latino-americano</td></tr>
  <tr><td>zona de sacrifício</td><td>sacrifice zone</td><td>zona de sacrificio</td><td>termo consolidado na justiça ambiental</td></tr>
  <tr><td>3.300 caminhões · 56,5 ppm</td><td>3,300 trucks · 56.5 ppm</td><td>3300 camiones · 56,5 ppm</td><td>formato numérico de cada idioma</td></tr>
 </table>
 <div class="g2" style="margin-top:8px">
  {img("en_949.jpg", "15:49 — inglês: “Lithium Valley” traduzido, por ser o nome comercial.")}
  {img("es_953.jpg", "15:53 — espanhol: “Vale do Jequitinhonha” mantido em português, como pede a frase.")}
 </div>
</section>"""

linhas_aj = "".join(f"<tr><td class='n'>{mmss(t)}</td><td>{html.escape(txt)}</td><td>{html.escape(n)}</td></tr>" for t, txt, n in ajustes)
p8 = f"""
<section class="page">
 <h2>Anexo — Ajustes de texto em relação à fala ({len(ajustes)})</h2>
 <p class="small">Use esta lista para revisar. Em cada linha: o momento no vídeo, a legenda como está e o que foi ajustado em relação à fala.</p>
 <table><tr><th style="width:40px">Tempo</th><th style="width:48%">Legenda (pt-BR)</th><th>Ajuste</th></tr>{linhas_aj}</table>
</section>"""

doc = f"""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><title>Legendas · Ekobé · As terras do vale</title>
<style>{css}</style></head><body>
{p1}{p2}{p3}{p4}{p5}{p6}{p7}{p8}</body></html>"""
open(os.path.join(REL, "relatorio.html"), "w", encoding="utf-8").write(doc)
print("ok", st, pos_cont, fal_cont, len(ajustes))
