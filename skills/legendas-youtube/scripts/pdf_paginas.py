"""Converte páginas de um PDF em PNG para conferência visual (sem PIL nem poppler; requer pypdfium2).
uso: python pdf_paginas.py <arquivo.pdf> <pasta_saida> [escala=1.6]
"""
import ctypes, os, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comum import ffmpeg
import pypdfium2 as pdfium

pdf, out = sys.argv[1], sys.argv[2]
esc = float(sys.argv[3]) if len(sys.argv) > 3 else 1.6
os.makedirs(out, exist_ok=True)
d = pdfium.PdfDocument(pdf)
for i in range(len(d)):
    b = d[i].render(scale=esc)
    raw = ctypes.string_at(ctypes.addressof(b.buffer), b.stride * b.height)
    rows = b"".join(raw[r * b.stride:r * b.stride + b.width * 3] for r in range(b.height))
    rgb = bytearray(rows); rgb[0::3], rgb[2::3] = rows[2::3], rows[0::3]
    ppm = os.path.join(out, f"pag_{i + 1}.ppm")
    open(ppm, "wb").write(b"P6 %d %d 255\n" % (b.width, b.height) + bytes(rgb))
    subprocess.run([ffmpeg(), "-v", "error", "-y", "-i", ppm, os.path.join(out, f"pag_{i + 1}.png")], check=True)
    os.remove(ppm)
print(len(d), "páginas em", out)
