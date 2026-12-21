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


def ler_vocabulario(arg):
    """Vocabulário do filme: caminho de um .json (formato de assets/exemplo_vocabulario.json) ou
    termos separados por vírgula. Devolve (termos, trocas), trocas = {grafia certa: [formas erradas]}."""
    if not arg:
        return [], {}
    if arg.lower().endswith(".json") and os.path.exists(arg):
        v = json.load(open(arg, encoding="utf-8"))
        termos = [n["grafia"] for n in v.get("nomes", [])] + list(v.get("termos", []))
        trocas = {n["grafia"]: n["soa_como"] for n in v.get("nomes", []) if n.get("soa_como")}
        return termos, trocas
    return [t.strip() for t in arg.split(",") if t.strip()], {}


def config_vocabulario(termos, trocas):
    """Tentativas em ordem: termos-chave do modelo atual (keyterms_prompt) + grafia forçada
    (custom_spelling); depois o parâmetro antigo (word_boost); depois só a grafia forçada.
    custom_spelling só leva trocas de UMA palavra para UMA palavra (o resto fica para revisar_nomes.py)."""
    termos = [t for t in dict.fromkeys(termos) if len(t.split()) <= 6][:1000]
    grafia = [{"from": [e for e in errados if len(e.split()) == 1], "to": certo}
              for certo, errados in trocas.items() if len(certo.split()) == 1]
    grafia = [g for g in grafia if g["from"]]
    extra_grafia = {"custom_spelling": grafia} if grafia else {}
    tentativas = []
    if termos:
        tentativas.append(("keyterms_prompt", {"keyterms_prompt": termos, **extra_grafia}))
        tentativas.append(("word_boost", {"word_boost": termos, "boost_param": "high", **extra_grafia}))
    if extra_grafia:
        tentativas.append(("custom_spelling", extra_grafia))
    tentativas.append(("sem vocabulário", {}))
    return tentativas


def transcrever_arquivo(caminho, idioma, extra=None, termos=(), trocas=None):
    """Sobe um áudio e devolve a transcrição completa (dict da AssemblyAI).
    Com vocabulário, tenta do jeito mais novo ao mais antigo e AVISA qual foi aceito:
    vocabulário recusado em silêncio já fez nome sair errado sem ninguém perceber."""
    import time
    up = req("POST", ASSEMBLY + "/upload", open(caminho, "rb").read(), "application/octet-stream")
    base_cfg = {"audio_url": up["upload_url"], "language_code": idioma, "punctuate": True, "format_text": True}
    base_cfg.update(extra or {})
    tentativas = config_vocabulario(list(termos), trocas or {})
    for n, (nome, voc) in enumerate(tentativas):
        cfg = {**base_cfg, **voc}
        try:
            job = req("POST", ASSEMBLY + "/transcript", cfg)
        except urllib.error.HTTPError:
            if n == len(tentativas) - 1:
                raise
            continue
        if len(tentativas) > 1:
            aviso = "" if n == 0 else "  (ATENÇÃO: as formas anteriores foram recusadas)"
            print(f"vocabulário enviado como: {nome}{aviso}")
        break
    while True:
        t = req("GET", ASSEMBLY + "/transcript/" + job["id"])
        if t["status"] in ("completed", "error"):
            break
        time.sleep(4)
    if t["status"] == "error":
        sys.exit("erro na transcrição: " + str(t.get("error")))
    return t
