"""Mostra o pico de energia da voz (dB) por janela, para conferir onde a fala começa.
Use quando duas leituras discordam do horário de uma frase: a subida brusca (10–15 dB) marca o início da voz.
uso: python energia_perfil.py <pasta_trabalho> <inicio> <fim> [passo=0.5]
"""
import array, os, sys

pasta, a, z = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
passo = float(sys.argv[4]) if len(sys.argv) > 4 else 0.5
e = array.array("f"); e.frombytes(open(os.path.join(pasta, "energia.bin"), "rb").read())
t = a
while t < z:
    seg = e[int(t * 100):int((t + passo) * 100)]
    print(f"{t:8.2f} {max(seg):6.1f} " + "#" * max(0, int((max(seg) + 70) / 2)))
    t += passo
