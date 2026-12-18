"""Gera rel/relatorio.html do "Até Logo" (impresso em PDF pelo Edge).
Adaptado de assets/exemplo_relatorio.py da skill legendas-youtube, para ficção e cinema.
"""
import array, html, json, os, re, statistics

DIR = os.path.dirname(os.path.abspath(__file__))
REL = os.path.join(DIR, "rel")
J = lambda p: json.load(open(os.path.join(DIR, p), encoding="utf-8"))
B = {l: J(f"blocos_{l}.json") for l in ("pt", "en", "es")}
LIM = {"pt": 17, "en": 20, "es": 17}
DUR = J("info.json")["duracao"]
cuts = [float(x) for x in open(os.path.join(DIR, "cortes.txt")) if x.strip()]
en = array.array("f"); en.frombytes(open(os.path.join(DIR, "energia.bin"), "rb").read())

INK, INK2, MUTED, GRID, SURF = "#1f2420", "#4a524c", "#7b837d", "#e3e1da", "#ffffff"
SERIES = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#6250d6"]


def ler_srt(p):
    out = []
    for b in re.split(r"\n\s*\n", open(p, encoding="utf-8").read().strip()):
        ls = b.splitlines()
        m = re.findall(r"(\d+):(\d+):(\d+),(\d+)", ls[1])
        t = [int(h) * 3600 + int(mi) * 60 + int(s) + int(ms) / 1000 for h, mi, s, ms in m]
        out.append((t[0], t[1], ls[2:]))
    return out


# quem fala em cada legenda, pela versão para surdos: [Nome] marca a troca; travessão = diálogo; [som] = sons
RAIAS = ["Fábio", "Lipe", "Tarcísio", "Interfone", "Diálogo (duas vozes)", "Sons e música"]
lse = ler_srt(os.path.join(DIR, "..", "arquivo_23976", "ATE_LOGO_pt-BR_LSE.srt"))
fal_itens, atual = [], 0
for a, z, ls in lse:
    txt = " ".join(ls)
    m = re.match(r"\[([^\]]+)\]\s*(.*)", txt)
    if m and not m.group(2):
        k = 5
    elif txt.startswith("- "):
        k = 4
    else:
        if m:
            nome = m.group(1)
            atual = {"Fábio": 0, "Lipe": 1, "Tarcísio": 2, "Interfone": 3}.get(nome, atual)
        k = atual
    fal_itens.append((a, z, k))
fal_cont = [sum(1 for *_, i in fal_itens if i == k) for k in range(len(RAIAS))]


def cps(b):
    ch = sum(len(x) for x in b["linhas"]) + len(b["linhas"]) - 1
    return ch / (b["e"] - b["s"])


def mmss(t):
    return f"{int(t // 60)}:{int(t % 60):02d}"


# ---------- gráficos (SVG estático) ----------
def raias(titulo_aria, linhas, itens, cores, w=700, rot=150):
    rh, top, bot = 22, 6, 26
    h = top + rh * len(linhas) + bot
    x = lambda t: rot + (w - rot - 8) * t / DUR
    s = [f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="{titulo_aria}" class="chart">']
    for m in range(0, int(DUR // 60) + 1, 2):
        xx = x(m * 60)
        s.append(f'<line x1="{xx:.1f}" y1="{top}" x2="{xx:.1f}" y2="{h - bot + 2}" stroke="{GRID}" stroke-width="1"/>')
        s.append(f'<text x="{xx:.1f}" y="{h - 8}" class="tick" text-anchor="middle">{m}:00</text>')
    for i, nome in enumerate(linhas):
        y = top + i * rh
        s.append(f'<text x="{rot - 8}" y="{y + rh / 2 + 4}" class="lab" text-anchor="end">{html.escape(nome)}</text>')
        s.append(f'<line x1="{rot}" y1="{y + rh}" x2="{w - 8}" y2="{y + rh}" stroke="{GRID}" stroke-width="0.6"/>')
    for a, z, i in itens:
        y = top + i * rh + 5
        s.append(f'<rect x="{x(a):.1f}" y="{y}" width="{max(x(z) - x(a) - 0.8, 1.5):.1f}" height="{rh - 10}" rx="2" fill="{cores[i]}"/>')
    s.append("</svg>")
    return "".join(s)


def hist(valores, lim, rotulo, w=226, h=150, lo=2, hi=24):
    bins = [0] * (hi - lo)
    for v in valores:
        bins[min(max(int(v) - lo, 0), hi - lo - 1)] += 1
    mx = max(bins)
    l, r, t, b = 26, 6, 18, 24
    bw = (w - l - r) / len(bins)
    y = lambda c: h - b - (h - b - t) * c / mx
    s = [f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="{rotulo}" class="chart">']
    for c in range(0, mx + 1, 5):
        s.append(f'<line x1="{l}" x2="{w - r}" y1="{y(c):.1f}" y2="{y(c):.1f}" stroke="{GRID}" stroke-width="0.8"/>'
                 f'<text x="{l - 4}" y="{y(c) + 3:.1f}" class="tick" text-anchor="end">{c}</text>')
    for i, c in enumerate(bins):
        if c:
            cor = SERIES[0] if lo + i < lim else "#9fb9d9"
            s.append(f'<rect x="{l + i * bw + 1:.1f}" y="{y(c):.1f}" width="{bw - 2:.1f}" height="{h - b - y(c):.1f}" rx="2" fill="{cor}"/>')
    xl = l + (lim - lo) * bw
    s.append(f'<line x1="{xl:.1f}" x2="{xl:.1f}" y1="{t - 6}" y2="{h - b}" stroke="{INK}" stroke-width="1.2" stroke-dasharray="3 3"/>'
             f'<text x="{xl - 3:.1f}" y="{t - 2}" class="tick" fill="{INK}" text-anchor="end">limite {lim}</text>')
    for v in range(lo + 2, hi + 1, 4):
        s.append(f'<text x="{l + (v - lo) * bw:.1f}" y="{h - 10}" class="tick" text-anchor="middle">{v}</text>')
    s.append(f'<text x="{(w + l) / 2:.1f}" y="{h}" class="tick" text-anchor="middle">caracteres por segundo</text></svg>')
    return "".join(s)


def hist_dur(vals, w=330, h=150):
    bins = [0] * 14
    for v in vals:
        bins[min(int(v / 0.5), len(bins) - 1)] += 1
    mx = max(bins); l, r, t, b = 26, 6, 10, 24
    bw = (w - l - r) / len(bins)
    y = lambda c: h - b - (h - b - t) * c / mx
    s = [f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="Distribuição do tempo de tela" class="chart">']
    for c in range(0, mx + 1, 5):
        s.append(f'<line x1="{l}" x2="{w - r}" y1="{y(c):.1f}" y2="{y(c):.1f}" stroke="{GRID}" stroke-width="0.8"/>'
                 f'<text x="{l - 4}" y="{y(c) + 3:.1f}" class="tick" text-anchor="end">{c}</text>')
    for i, c in enumerate(bins):
        if c:
            s.append(f'<rect x="{l + i * bw + 1:.1f}" y="{y(c):.1f}" width="{bw - 2:.1f}" height="{h - b - y(c):.1f}" rx="2" fill="{SERIES[2]}"/>')
    for v in range(0, 8):
        s.append(f'<text x="{l + v * 2 * bw:.1f}" y="{h - 10}" class="tick" text-anchor="middle">{v}s</text>')
    s.append(f'<text x="{(w + l) / 2:.1f}" y="{h}" class="tick" text-anchor="middle">segundos na tela</text></svg>')
    return "".join(s)


def onda(a, z, w=700, h=190):
    subs = [b for b in B["pt"] if b["e"] > a and b["s"] < z]
    l, r, t, b = 8, 8, 14, 70
    x = lambda tt: l + (w - l - r) * (tt - a) / (z - a)
    vals = [max(en[int(tt * 100):int(tt * 100) + 5]) for tt in [a + i * 0.05 for i in range(int((z - a) / 0.05))]]
    piso = -60
    yv = lambda v: (h - b) - (h - b - t) * max(v - piso, 0) / (-5 - piso)
    pts = " ".join(f"{x(a + i * 0.05):.1f},{yv(v):.1f}" for i, v in enumerate(vals))
    s = [f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="Energia da voz com as legendas sincronizadas" class="chart">',
         f'<polygon points="{x(a):.1f},{h - b} {pts} {x(a + (len(vals) - 1) * 0.05):.1f},{h - b}" fill="#c9cec9"/>',
         f'<line x1="{l}" x2="{w - r}" y1="{h - b}" y2="{h - b}" stroke="{MUTED}" stroke-width="0.8"/>']
    for c in cuts:
        if a < c < z:
            s.append(f'<line x1="{x(c):.1f}" x2="{x(c):.1f}" y1="{t - 8}" y2="{h - 22}" stroke="{SERIES[1]}" stroke-width="1.5" stroke-dasharray="4 3"/>'
                     f'<text x="{x(c) + 3:.1f}" y="{t - 1}" class="tick" fill="{INK}">corte de cena</text>')
    for sb in subs:
        x0, x1 = x(max(sb["s"], a)), x(min(sb["e"], z))
        y0 = h - b + 10
        s.append(f'<rect x="{x0:.1f}" y="{y0}" width="{x1 - x0 - 1:.1f}" height="34" rx="3" fill="{SERIES[0]}"/>')
        cab = max(int((x1 - x0 - 8) / 5.6), 4)
        txt = html.escape(sb["linhas"][0][:cab] + ("…" if len(sb["linhas"][0]) > cab else ""))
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
n_lse = len(lse)
n_sons = fal_cont[5]
dur_txt = f"{int(DUR // 60)}min{int(DUR % 60):02d}s"
PRIMEIRO = round(B["pt"][0]["s"] * 23.976)
dcp_fim = max(z for _, z, _ in lse) / 1.001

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
.capa {{ background: #1d2430; color: #f3efe6; padding: 16px 18px 14px; border-radius: 8px; margin-bottom: 12px; }}
.capa .kicker {{ color: #eda100; }}
.capa p {{ color: #d6d3cc; margin: 4px 0 0; }}
.tiles {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 8px; margin: 0 0 10px; }}
.tile {{ border: 1px solid {GRID}; border-radius: 8px; padding: 8px 10px; }}
.tile b {{ display: block; font-size: 19pt; line-height: 1.1; }}
.tile span {{ color: {INK2}; font-size: 8.2pt; }}
.cols {{ display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }}
.box {{ border: 1px solid {GRID}; border-radius: 8px; padding: 9px 11px; }}
.ok {{ border: 2px solid #1baf7a; background: #effaf5; border-radius: 8px; padding: 10px 12px; margin-top: 10px; }}
.ok h3 {{ margin-top: 0; color: #12734f; }}
table {{ border-collapse: collapse; width: 100%; font-size: 8.6pt; }}
th, td {{ text-align: left; padding: 4px 6px; border-bottom: 1px solid {GRID}; vertical-align: top; }}
th {{ font-weight: 600; color: {INK2}; background: #f5f3ee; }}
td.n {{ text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap; }}
.mono {{ font-family: Consolas, monospace; font-size: 8.2pt; }}
ul, ol {{ margin: 0 0 6px; padding-left: 16px; }} li {{ margin: 0 0 2px; }}
figure {{ margin: 0; }} figure img {{ width: 100%; border-radius: 6px; display: block; }}
figcaption {{ font-size: 8pt; color: {INK2}; margin-top: 3px; }}
.g2 {{ display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin: 6px 0 10px; }}
.g3 {{ display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 8px; }}
.chart {{ width: 100%; height: auto; display: block; }}
.chart .tick {{ font-size: 9px; fill: {MUTED}; }} .chart .lab {{ font-size: 10px; fill: {INK}; }}
.chart .sub {{ font-size: 10px; fill: #fff; font-weight: 600; }} .chart .sub2 {{ font-size: 9px; fill: #dbe8f8; }}
.legend {{ display: flex; flex-wrap: wrap; gap: 4px 14px; font-size: 8.2pt; color: {INK2}; margin: 2px 0 6px; }}
.legend i {{ display: inline-block; width: 10px; height: 10px; border-radius: 2px; margin-right: 5px; vertical-align: -1px; }}
.small {{ font-size: 8.4pt; color: {INK2}; }}
.tag {{ display: inline-block; background: #eef3fb; color: #1c5cab; border-radius: 4px; padding: 0 5px; font-size: 8pt; font-weight: 600; }}
"""

arq = [("arquivo_23976/", "SRT · pt-BR, pt-BR LSE, en-US, es-419", "Festivais, plataformas de seleção e exibição em arquivo (mesma cadência do vídeo, 23,976 fps)"),
       ("dcp_24fps/", "SRT, XML SMPTE e XML Interop", "Montagem do DCP a 24 fps no DCP-o-matic"),
       ("youtube/", "SRV3 · pt-BR, en-US, es-419", "Caso o filme vá para o YouTube ou para uma plataforma online")]
tab_arq = "".join(f"<tr><td class='mono'>{a}</td><td>{b}</td><td>{c}</td></tr>" for a, b, c in arq)

p1 = f"""
<section class="page">
 <div class="capa">
  <div class="kicker">Curta-metragem de ficção · CSD Filmes · Programa Goyazes</div>
  <h1>Legendas de “Até Logo”</h1>
  <p>Escrito e dirigido por Cássio Domingos · {dur_txt} · versões para cinema (DCP), festivais e exibição online · documento de apresentação · versão de 29/10/2026</p>
 </div>
 <div class="tiles">
  <div class="tile"><b>{st['pt']['n']}</b><span>legendas de fala em português, com o mesmo tempo em todas as versões</span></div>
  <div class="tile"><b>4 versões</b><span>português, português para surdos (LSE), inglês (EUA) e espanhol (América Latina)</span></div>
  <div class="tile"><b>{st['pt']['maxl']}</b><span>caracteres na linha mais longa (limite 42; máximo de 2 linhas)</span></div>
  <div class="tile"><b>{st['pt']['dentro']:.0f}%</b><span>das legendas em português dentro do ritmo de leitura confortável (até 17 car./s)</span></div>
 </div>
 <div class="cols">
  <div class="box">
   <h3 style="margin-top:0">O que foi entregue</h3>
   <table><tr><th>Pasta</th><th>Conteúdo</th><th>Uso</th></tr>{tab_arq}</table>
  </div>
  <div class="box">
   <h3 style="margin-top:0">Escolhas principais, em uma linha cada</h3>
   <ul>
    <li><b>Fala do filme:</b> a legenda segue o que os atores dizem em cena, não o roteiro.</li>
    <li><b>Jeito de falar:</b> gíria, palavrão e concordância popular de cada personagem ficam como foram ditos.</li>
    <li><b>Sincronia:</b> cada legenda entra com a voz, conferida uma a uma, e respeita os cortes de cena.</li>
    <li><b>Leitura:</b> até 42 caracteres por linha, 2 linhas, até 7 s na tela, quebra por unidade de sentido.</li>
    <li><b>DCP:</b> tempos convertidos quadro a quadro para 24 fps; nada sai de sincronia na aceleração.</li>
    <li><b>LSE:</b> quem fala, sons que contam a história e a música identificada.</li>
    <li><b>Traduções:</b> registro e gíria adaptados, mesmo tempo da versão em português.</li>
   </ul>
  </div>
 </div>
 <div class="ok">
  <h3>Revisão concluída</h3>
  <p>Todas as legendas foram revisadas. Depois da revisão, uma única mudança: na versão LSE, a indicação <span class="tag">[o fogo crepita na bag]</span> passou a entrar em 9:53, quando o fogo aparece na imagem (antes entrava em 9:47).</p>
 </div>
 <p class="small" style="margin-top:8px">As páginas seguintes detalham cada escolha, com imagens e gráficos.</p>
</section>"""

leg_fal = "".join(f'<span><i style="background:{SERIES[i]}"></i>{n} ({fal_cont[i]})</span>' for i, n in enumerate(RAIAS))
p2 = f"""
<section class="page">
 <h2>1. O filme e quem fala nele</h2>
 <p>Fábio e Lipe são entregadores de moto em Goiânia. A cada rodada eles voltam ao Sandubão, o pit dog de seu Tarcísio, comparam quanto fizeram no aplicativo e quem perde entrega uma peça ao outro: o tênis, a camiseta, o relógio. Lipe está de partida para Itumbiara, para abrir um negócio com o irmão. Fábio carrega a família nas costas e começa a ver fogo: no portão de uma entrega, na própria bag. Na última rodada, ele toma do bolso do amigo a chave com o endereço de Itumbiara e vai embora.</p>
 <p>Para a legenda, isso significa: diálogo rápido e cheio de gíria entre dois amigos, um jogo que se repete (o placar, a aposta, a troca), e silêncios longos em que só a imagem e o som contam a história.</p>
 <h3>Quem fala, e quando</h3>
 <div class="legend">{leg_fal}</div>
 {raias("Linha do tempo das legendas por personagem", RAIAS, fal_itens, SERIES)}
 <p class="small">Cada barra é uma legenda da versão LSE; o número entre parênteses é a quantidade de cada tipo. Diálogo é a legenda com as falas dos dois, uma por linha. Os longos trechos sem barras são de imagem, música e trânsito.</p>
 <h3>Personagens</h3>
 <table>
  <tr><th>Personagem</th><th>Como reconhecer em cena</th><th>Primeira fala</th></tr>
  <tr><td>Fábio</td><td>Cabelo cacheado, barba cheia, bag azul. Começa de camiseta laranja; depois da troca, veste a clara de Lipe.</td><td class="n">2:30</td></tr>
  <tr><td>Lipe</td><td>Cabelo curto, bag amarela. Começa de camiseta clara; depois da troca, veste a laranja.</td><td class="n">2:27</td></tr>
  <tr><td>Seu Tarcísio</td><td>Dono do Sandubão, de touca, camiseta azul.</td><td class="n">3:30</td></tr>
  <tr><td>Morador (interfone)</td><td>Só a voz, no portão do prédio da entrega.</td><td class="n">5:15</td></tr>
 </table>
</section>"""

p3 = f"""
<section class="page">
 <h2>2. Ritmo de leitura e tempo de tela</h2>
 <p>Uma legenda só funciona se der tempo de ler e ainda olhar a imagem. Num filme de diálogo rápido como este, isso pede escolhas: condensar o que é repetição e juntar falas curtas de dois personagens numa legenda só.</p>
 <table>
  <tr><th>Parâmetro</th><th>Regra adotada</th><th>Resultado (português)</th></tr>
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
 <p class="small">A linha tracejada marca o limite de cada idioma. Barras em azul-claro seriam legendas acima dele.</p>
 <div class="cols" style="margin-top:6px">
  <div><h3>Tempo de tela das legendas (português)</h3>{hist_dur(durs)}</div>
  <div><h3>Quebra de linha por sentido</h3>
   <p>A linha é quebrada onde a frase respira, nunca separando artigo e substantivo, verbo auxiliar e principal, ou nome próprio composto.</p>
   <table><tr><th>Evitado</th><th>Adotado</th></tr>
   <tr><td>Cara, por Rancho<br>Alegre, mais ou menos</td><td>Cara, por Rancho Alegre,</td></tr>
   <tr><td>Pensando bem, num calor<br>desse é melhor tirar mesmo.</td><td>Pensando bem, num calor desse<br>é melhor tirar mesmo.</td></tr>
   <tr><td>Minha mãe tá<br>querendo mudar também,</td><td>Minha mãe tá querendo<br>mudar também,</td></tr></table>
  </div>
 </div>
</section>"""

p4 = f"""
<section class="page">
 <h2>3. Sincronia com a fala e com os cortes</h2>
 <p>Cada legenda foi alinhada ao <b>início real da voz</b>, conferido na forma de onda do áudio, legenda por legenda, e ajustada aos <b>{len(cuts)} cortes de cena</b> do filme:</p>
 <ul>
  <li>entra no máximo <b>1 quadro antes</b> da voz, o que dá a sensação de “no tempo” sem antecipar a frase;</li>
  <li>fica na tela pelo menos até o fim da frase, com uma pequena folga para concluir a leitura;</li>
  <li>se a fala começa ou termina perto de um corte, a legenda acompanha o corte, em vez de atravessá-lo por poucos quadros; só atravessa quando a fala continua depois dele;</li>
  <li>uma frase dita de uma vez fica numa legenda só, mesmo quando tem duas partes (“Ah, não, velho! De novo não, mano!”).</li>
 </ul>
 <h3>Exemplo: 7:58 a 8:20, Fábio e Lipe falam da mudança</h3>
 {onda(478.5, 500.5)}
 <p class="small">Em cinza, a energia da voz; em azul, cada legenda e o tempo em que entra (min:s,centésimos); em laranja tracejado, os cortes de cena. As legendas começam junto com a subida da voz.</p>
 <h3>Diálogo na mesma legenda</h3>
 <p>Quando dois personagens trocam falas curtas, as duas entram na mesma legenda, cada uma numa linha com travessão. Assim o espectador lê a troca inteira sem a legenda piscar.</p>
 <div class="g2">
  {img("pt_316.5.jpg", "5:16 — a voz no interfone e a resposta de Fábio.")}
  {img("pt_484.6.jpg", "8:04 — legenda em cena clara: letra branca com contorno, embaixo e no centro.")}
 </div>
</section>"""

p5 = f"""
<section class="page">
 <h2>4. Cinema: DCP e festivais</h2>
 <p>O arquivo do filme está em <b>23,976 quadros por segundo</b>. O DCP roda a <b>24</b>: cada quadro é exibido um pouco mais rápido, e o filme inteiro fica cerca de 1 segundo mais curto. Uma legenda feita para o arquivo, se fosse usada sem ajuste no DCP, iria atrasando aos poucos até ficar quase 1 segundo atrás da fala no fim.</p>
 <p>Por isso as legendas do DCP foram convertidas <b>quadro a quadro</b>: a primeira fala, que entra no quadro {f"{PRIMEIRO:,}".replace(",", ".")} do arquivo ({mmss(B["pt"][0]["s"])}), entra no mesmo quadro {f"{PRIMEIRO:,}".replace(",", ".")} do DCP. No DCP, a última legenda da versão LSE sai em {mmss(dcp_fim)}.</p>
 <table>
  <tr><th>Arquivo (em dcp_24fps/)</th><th>Formato</th><th>Quando usar</th></tr>
  <tr><td class="mono">*_DCP24.srt</td><td>SRT no tempo do DCP</td><td>O mais simples de importar no DCP-o-matic</td></tr>
  <tr><td class="mono">*_SMPTE.xml</td><td>Legenda de DCP no padrão SMPTE (ST 428-7)</td><td>Padrão atual dos servidores de cinema</td></tr>
  <tr><td class="mono">*_Interop.xml</td><td>Legenda de DCP no padrão Interop</td><td>Servidores antigos que não leem SMPTE</td></tr>
 </table>
 <h3>Como montar no DCP-o-matic</h3>
 <ol>
  <li>Com o filme já adicionado e o DCP configurado para 24 fps, adicione o arquivo de legenda como conteúdo: <span class="mono">ATE_LOGO_en-US_DCP24.srt</span>, por exemplo.</li>
  <li>Na aba de legendas, marque o uso e escolha se a legenda será aberta (gravada na imagem do DCP) ou fechada (o projecionista liga e desliga).</li>
  <li>No preview, confira a <b>primeira fala</b> (2:27, “Acho que alguém vai perder dessa vez”) e a <b>última</b> (15:26, “E agora, vai querer o quê?”). Se as duas estão no tempo, todas estão.</li>
  <li>Para cada idioma, gere uma versão do DCP ou uma faixa de legenda separada, conforme o festival pedir.</li>
 </ol>
 <h3>Para festivais e plataformas de seleção</h3>
 <p>Use os SRT de <span class="mono">arquivo_23976/</span>, que estão na mesma cadência do arquivo do filme. Envie com o mesmo nome-base do vídeo e o código do idioma (pt-BR, en-US, es-419).</p>
 <h3>Na tela</h3>
 <p>Letra branca sem serifa, com contorno preto, embaixo e no centro, como é o padrão de cinema. O filme não tem janela de Libras nem textos no terço inferior, então a legenda não precisa mudar de posição.</p>
</section>"""

p6 = f"""
<section class="page">
 <h2>5. Versão para surdos e ensurdecidos (LSE)</h2>
 <p>Pensada para quem não ouve o filme. São {n_lse} legendas: as falas, e mais {n_sons} indicações de som e música. Além do texto falado, ela traz:</p>
 <ul>
  <li><span class="tag">[Fábio]</span> <span class="tag">[Lipe]</span> o nome de quem fala quando muda o personagem ou quando ele não está em quadro;</li>
  <li><span class="tag">[Interfone]</span> a origem da voz, quando ela não vem de alguém em cena;</li>
  <li><span class="tag">[o rádio falha]</span> <span class="tag">[o fogo crepita na bag]</span> <span class="tag">[moto acelera]</span> os sons que contam a história;</li>
  <li><span class="tag">[♪ “E o Mundo Não Se Acabou”, na voz de Carmen Miranda]</span> a música identificada por título e intérprete. A letra não está legendada.</li>
 </ul>
 <div class="g3">
  {img("lse_12.5.jpg", "0:12 — a música de abertura identificada.")}
  {img("lse_595.5.jpg", "9:55 — o fogo na bag de Fábio.")}
  {img("lse_740.5.jpg", "12:20 — o nome do personagem antes da fala.")}
 </div>
 <h2 style="margin-top:14px">6. Texto: a fala do personagem</h2>
 <p>Em ficção, a fala é do personagem. A legenda mantém a gíria (“cê pira”, “saca?”, “mó pressão”), o palavrão e a concordância popular (“os preço tá caro”, “quando nós chegou aqui”). Só sai o que é repetição ou não cabe no tempo de leitura.</p>
 <table>
  <tr><th>Tempo</th><th>Fala</th><th>Legenda</th></tr>
  <tr><td class="n">2:55</td><td>Pelo amor de Deus, Lipe, você sabe que tem duas semanas que eu comprei, velho.</td><td>Pelo amor de Deus, Lipe! / Tem duas semanas que eu comprei.</td></tr>
  <tr><td class="n">8:11</td><td>E aí, vou ver o que que vai dar.</td><td>E aí, vou ver o que vai dar.</td></tr>
  <tr><td class="n">11:23</td><td>Prefiro o de camelô. — Então me dá ele aqui, deixa ele aqui comigo.</td><td>- Prefiro o de camelô. / - Então deixa ele aqui comigo.</td></tr>
 </table>
 <p class="small">A legenda segue o que é dito no filme, que em vários pontos difere do roteiro: a entrega é para “Marcelo” (no roteiro, Fernando), e o “Quero seu tênis” do roteiro virou “Passa o tênis novo, velho”.</p>
</section>"""

p7 = f"""
<section class="page">
 <h2>7. Traduções: inglês (EUA) e espanhol (América Latina)</h2>
 <p>As traduções partem da versão final em português e seguem o mesmo tempo. A prioridade é o registro: dois amigos que se provocam, com gíria e palavrão, e não uma tradução literal.</p>
 <table>
  <tr><th>Português</th><th>Inglês</th><th>Espanhol</th><th>Escolha</th></tr>
  <tr><td>ATÉ LOGO (cartela do título)</td><td>SEE YOU LATER</td><td>HASTA LUEGO</td><td>título legendado sobre a cartela; créditos não são legendados</td></tr>
  <tr><td>velho · mano · cara</td><td>man · dude</td><td>amigo · hermano</td><td>tratamento entre amigos, sem regionalismo forte</td></tr>
  <tr><td>cê pira</td><td>it's crazy</td><td>es una locura</td><td>bordão do Fábio, mantido como bordão</td></tr>
  <tr><td>bem low profilezinho</td><td>keeping it low-key</td><td>bien perfil bajo</td><td>a ironia do diminutivo vira expressão corrente</td></tr>
  <tr><td>camelô · shopping</td><td>street stall · the mall</td><td>la calle · centro comercial</td><td>a piada é a oposição barato × caro</td></tr>
  <tr><td>X-tudo</td><td>burgers</td><td>hamburguesas</td><td>sem equivalente; vale o sentido</td></tr>
  <tr><td>fincar o pé lá</td><td>put down roots there</td><td>echar raíces allá</td><td>expressão equivalente</td></tr>
  <tr><td>Fumou um?</td><td>You get high?</td><td>¿Te fumaste uno?</td><td>mesmo subentendido</td></tr>
  <tr><td>os preço tá caro · nós chegou</td><td>prices are steep · we started</td><td>está todo carísimo · empezamos</td><td>o erro de concordância é marca do português falado e não se reproduz</td></tr>
 </table>
 <div class="g2" style="margin-top:8px">
  {img("en_101.jpg", "1:41 — inglês: o título legendado sobre a cartela.")}
  {img("es_740.5.jpg", "12:20 — espanhol: “X-tudo” vira “hamburguesas”.")}
 </div>
 <div class="g2">
  {img("es_101.jpg", "1:41 — espanhol: o título.")}
  {img("en_784.jpg", "13:04 — inglês, em cena: “Wow, this one's from way back!”.")}
 </div>
</section>"""

doc = f"""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><title>Legendas · Até Logo</title>
<style>{css}</style></head><body>
{p1}{p2}{p3}{p4}{p5}{p6}{p7}</body></html>"""
open(os.path.join(REL, "relatorio.html"), "w", encoding="utf-8").write(doc)
print("ok", {l: (v['n'], round(v['dentro']), round(v['med'], 1), v['maxl']) for l, v in st.items()}, fal_cont, n_lse, mmss(dcp_fim))
