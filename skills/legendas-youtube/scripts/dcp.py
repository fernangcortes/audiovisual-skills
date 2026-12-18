"""Converte SRT (na cadência do arquivo de vídeo) em legendas de DCP.
uso: python dcp.py <pasta_saida> <titulo> <fps_origem> <arquivo.srt> [mais.srt ...]

Para cada SRT escreve em <pasta_saida>/dcp/:
  *_DCP24.srt      mesmo quadro de entrada e saída, retemporizado para 24 fps (DCP de 23,976 acelerado para 24)
  *_SMPTE.xml      SMPTE ST 428-7 (DCP SMPTE, o padrão atual)
  *_Interop.xml    CineCanvas (DCP Interop, servidores antigos)
O idioma vem do nome: ..._pt-BR.srt, ..._en-US_CC.srt etc.
A conversão é por quadro: o quadro n do vídeo continua sendo o quadro n no DCP, então nada sai de sincronia.
"""
import os, re, sys, uuid, datetime
from xml.sax.saxutils import escape

saida, titulo, fps_src = sys.argv[1], sys.argv[2], float(sys.argv[3])
FPS = 24
os.makedirs(os.path.join(saida, "dcp"), exist_ok=True)
IDIOMA = {"pt": "Portuguese", "en": "English", "es": "Spanish"}


def ler_srt(p):
    blocos = []
    for b in re.split(r"\n\s*\n", open(p, encoding="utf-8-sig").read().strip()):
        ls = b.strip().splitlines()
        m = re.match(r"(\d+):(\d+):(\d+)[,.](\d+)\s*-->\s*(\d+):(\d+):(\d+)[,.](\d+)", ls[1])
        h1, m1, s1, ms1, h2, m2, s2, ms2 = map(int, m.groups())
        a = h1 * 3600 + m1 * 60 + s1 + ms1 / 1000
        z = h2 * 3600 + m2 * 60 + s2 + ms2 / 1000
        blocos.append((round(a * fps_src), round(z * fps_src), ls[2:]))      # em quadros
    return blocos


def tc(n, sub):           # sub = divisões do segundo no último campo (24 = quadros SMPTE, 250 = ticks Interop)
    s, f = divmod(n, FPS)
    h, r = divmod(s, 3600); m, s = divmod(r, 60)
    return f"{h:02d}:{m:02d}:{s:02d}:" + (f"{f:02d}" if sub == FPS else f"{round(f * 250 / FPS):03d}")


def srt_ts(n):
    t = n / FPS
    h, r = divmod(t, 3600); m, s = divmod(r, 60)
    return f"{int(h):02d}:{int(m):02d}:{int(s):02d},{int(round((s % 1) * 1000)):03d}"


def textos(linhas, interop):
    """Uma <Text> por linha, de baixo para cima (8% da base, 6,5% de entrelinha)."""
    out = []
    for i, ln in enumerate(reversed(linhas)):
        pos = f"{8 + i * 6.5:g}"
        attr = f'VAlign="bottom" VPosition="{pos}"' if interop else f'Valign="bottom" Vposition="{pos}" Halign="center"'
        out.append(f"        <Text {attr}>{escape(ln)}</Text>")
    return "\n".join(reversed(out))


for p in sys.argv[4:]:
    nome = os.path.splitext(os.path.basename(p))[0]
    m = re.search(r"_([a-z]{2})-([A-Za-z0-9]+)", nome)
    rfc = f"{m.group(1)}-{m.group(2)}" if m else "pt-BR"
    blocos = ler_srt(p)
    base = os.path.join(saida, "dcp", nome)

    open(base + "_DCP24.srt", "w", encoding="utf-8").write("\n".join(
        f"{i}\n{srt_ts(a)} --> {srt_ts(z)}\n" + "\n".join(t) + "\n" for i, (a, z, t) in enumerate(blocos, 1)))

    subs = "\n".join(
        f'      <Subtitle SpotNumber="{i}" TimeIn="{tc(a, FPS)}" TimeOut="{tc(z, FPS)}" '
        f'FadeUpTime="00:00:00:00" FadeDownTime="00:00:00:00">\n{textos(t, False)}\n      </Subtitle>'
        for i, (a, z, t) in enumerate(blocos, 1))
    open(base + "_SMPTE.xml", "w", encoding="utf-8").write(f"""<?xml version="1.0" encoding="UTF-8"?>
<SubtitleReel xmlns="http://www.smpte-ra.org/schemas/428-7/2010/DCST" xmlns:xs="http://www.w3.org/2001/XMLSchema">
  <Id>urn:uuid:{uuid.uuid4()}</Id>
  <ContentTitleText>{escape(titulo)}</ContentTitleText>
  <AnnotationText>{escape(nome)}</AnnotationText>
  <IssueDate>{datetime.datetime.now().replace(microsecond=0).isoformat()}</IssueDate>
  <ReelNumber>1</ReelNumber>
  <Language>{rfc}</Language>
  <EditRate>{FPS} 1</EditRate>
  <TimeCodeRate>{FPS}</TimeCodeRate>
  <StartTime>00:00:00:00</StartTime>
  <LoadFont ID="Font1">urn:uuid:{uuid.uuid4()}</LoadFont>
  <SubtitleList>
    <Font ID="Font1" Size="42" Weight="normal" Color="FFFFFFFF" Effect="border" EffectColor="FF000000">
{subs}
    </Font>
  </SubtitleList>
</SubtitleReel>
""")

    subs = "\n".join(
        f'      <Subtitle SpotNumber="{i}" TimeIn="{tc(a, 250)}" TimeOut="{tc(z, 250)}" FadeUpTime="0" FadeDownTime="0">\n'
        f'{textos(t, True)}\n      </Subtitle>' for i, (a, z, t) in enumerate(blocos, 1))
    open(base + "_Interop.xml", "w", encoding="utf-8").write(f"""<?xml version="1.0" encoding="UTF-8"?>
<DCSubtitle Version="1.0">
  <SubtitleID>{uuid.uuid4()}</SubtitleID>
  <MovieTitle>{escape(titulo)}</MovieTitle>
  <ReelNumber>1</ReelNumber>
  <Language>{IDIOMA.get(rfc[:2], rfc)}</Language>
  <LoadFont Id="Font1" URI="font.ttf"/>
  <Font Id="Font1" Size="42" Weight="normal" Color="FFFFFFFF" Effect="border" EffectColor="FF000000">
{subs}
  </Font>
</DCSubtitle>
""")
    print(f"{nome}: {len(blocos)} legendas, última sai em {tc(blocos[-1][1], FPS)} (24 fps)")
