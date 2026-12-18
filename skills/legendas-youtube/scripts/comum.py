"""Utilitários compartilhados: ffmpeg, chave da AssemblyAI, chamadas HTTP."""
import json, os, shutil, sys, urllib.request

ASSEMBLY = "https://api.assemblyai.com/v2"


def ffmpeg(nome="ffmpeg"):
    """Caminho do ffmpeg/ffprobe: variável FFMPEG_DIR, PATH ou C:\\yt-dlp."""
    d = os.environ.get("FFMPEG_DIR")
    for cand in ([os.path.join(d, nome + ".exe"), os.path.join(d, nome)] if d else []) + \
                [shutil.which(nome), rf"C:\yt-dlp\{nome}.exe"]:
        if cand and os.path.exists(cand):
            return cand
    sys.exit(f"{nome} não encontrado: defina FFMPEG_DIR ou coloque no PATH")


def chave():
    """Lê ASSEMBLYAI_API_KEY do ambiente (ou do registro do usuário no Windows). Nunca imprime o valor."""
    k = os.environ.get("ASSEMBLYAI_API_KEY")
    if not k and os.name == "nt":
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as r:
                k = winreg.QueryValueEx(r, "ASSEMBLYAI_API_KEY")[0]
        except OSError:
            pass
    if not k:
        sys.exit("ASSEMBLYAI_API_KEY não configurada (peça ao usuário: setx ASSEMBLYAI_API_KEY \"...\")")
    return k


def req(method, url, data=None, ctype="application/json"):
    body = data if isinstance(data, (bytes, type(None))) else json.dumps(data).encode()
    r = urllib.request.Request(url, data=body, method=method,
                               headers={"authorization": chave(), "content-type": ctype})
    try:
        with urllib.request.urlopen(r, timeout=600) as resp:
            return json.loads(resp.read())
    except urllib.error.HTTPError as e:
        print("HTTP", e.code, e.read().decode()[:400])
        raise


def transcrever_arquivo(caminho, idioma, extra=None):
    """Sobe um áudio e devolve a transcrição completa (dict da AssemblyAI)."""
    import time
    up = req("POST", ASSEMBLY + "/upload", open(caminho, "rb").read(), "application/octet-stream")
    cfg = {"audio_url": up["upload_url"], "language_code": idioma, "punctuate": True, "format_text": True}
    cfg.update(extra or {})
    try:
        job = req("POST", ASSEMBLY + "/transcript", cfg)
    except urllib.error.HTTPError:
        for k in ("word_boost", "boost_param"):
            cfg.pop(k, None)
        job = req("POST", ASSEMBLY + "/transcript", cfg)
    while True:
        t = req("GET", ASSEMBLY + "/transcript/" + job["id"])
        if t["status"] in ("completed", "error"):
            break
        time.sleep(4)
    if t["status"] == "error":
        sys.exit("erro na transcrição: " + str(t.get("error")))
    return t
