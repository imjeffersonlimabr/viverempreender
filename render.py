"""Gera os carrosséis da Viver Empreender (PNG 1080x1350) a partir de uma pauta JSON.
Só precisa de Python + Pillow (pip install pillow). Não usa navegador, então roda na nuvem.

Uso:  python3 render.py posts/AAAA-MM-DD/pauta.json

Formato da pauta:
{
  "data": "AAAA-MM-DD",
  "carrosseis": [
    {
      "id": "01",                       # saída: posts/<data>/<id>/slide-NN.png
      "horario": "09:00",
      "tema": "assunto em poucas palavras",
      "inspiracao": "post/tema da G4 que inspirou",
      "legenda": "texto do post",
      "alt": "descrição curta para acessibilidade",
      "slides": [ <slide>, ... ]        # 6 a 8 slides; o último é "cta"
    }
  ]
}

Tipos de slide (**negrito** marca o trecho em destaque):
  {"t":"capa",   "tema":"dark",  "titulo":"...", "faixas":["...","..."], "img":"URL"}
  {"t":"topico", "tema":"light", "rotulo":"ERRO 1", "titulo":"...", "faixas":["...","..."], "img":"URL"}
  {"t":"lista",  "tema":"light", "titulo":"...", "itens":["**1.** ...","**2.** ...","**3.** ..."], "img":"URL"}
  {"t":"cta",    "titulo":"...", "texto":"...", "img":"URL"}   # sem img: usa uma foto de fotos-minhas/
"img" = link https do Pixabay (..._1280.jpg) — veja imagens.json.

Limites para caber: título da capa até ~45 caracteres, de tópico até ~40, cada faixa até ~55,
título do CTA até ~30, texto do CTA até ~110. O script avisa (AVISO) se algo passar do espaço.
"""
import io, json, random, re, sys, pathlib, urllib.request
from PIL import Image, ImageDraw, ImageFont, ImageOps

BASE = pathlib.Path(__file__).resolve().parent
FONTE = BASE / "fonts" / "Inter.ttf"
W, H = 1080, 1350
PRETO, CLARO = (12, 12, 12), (242, 242, 241)
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130 Safari/537.36"

_fontes = {}
def fonte(px, peso):
    k = (px, peso)
    if k not in _fontes:
        f = ImageFont.truetype(str(FONTE), px)
        f.set_variation_by_axes([min(max(px, 14), 32), peso])
        _fontes[k] = f
    return _fontes[k]

def partes(txt):
    """'a **b** c' -> [('a ',False),('b',True),(' c',False)]"""
    return [(p, i % 2 == 1) for i, p in enumerate(txt.split("**")) if p]

def palavras(txt):
    """Lista de (palavra, negrito, espaço_depois)."""
    out = []
    for p, b in partes(txt):
        for m in re.finditer(r"(\S+)(\s*)", p):
            out.append([m.group(1), b, bool(m.group(2))])
        if p and p[0].isspace() and out:
            pass
    # espaço entre segmentos: se o segmento seguinte começa com espaço, a palavra anterior já tem espaço
    return out

def larg(txt, f, track):
    return f.getlength(txt) + track * max(len(txt) - 1, 0)

def desenha_txt(d, x, y, txt, f, cor, track):
    if track == 0:
        d.text((x, y), txt, font=f, fill=cor); return
    for ch in txt:
        d.text((x, y), ch, font=f, fill=cor)
        x += f.getlength(ch) + track

def quebra(tokens, fontes, maxw, track, esp):
    """tokens: [palavra, negrito, espaço]; '\\n' força quebra. Retorna linhas de tokens."""
    linhas, atual, w = [], [], 0
    for t in tokens:
        if t[0] == "\n":
            linhas.append(atual); atual, w = [], 0; continue
        f = fontes[t[1]]
        tw = larg(t[0], f, track)
        add = tw + (esp[t[1]] if atual else 0)
        if atual and w + add > maxw:
            linhas.append(atual); atual, w = [t], tw
        else:
            atual.append(t); w += add
    if atual: linhas.append(atual)
    return linhas

def largura_linha(linha, fontes, track, esp):
    w = 0
    for i, t in enumerate(linha):
        if i: w += esp[linha[i - 1][1]]
        w += larg(t[0], fontes[t[1]], track)
    return w

def bloco_texto(d, tokens, y, px, pesos, cor, track, lh, maxw=900, cx=W / 2):
    fontes = {False: fonte(px, pesos[0]), True: fonte(px, pesos[1])}
    esp = {b: fontes[b].getlength(" ") + track for b in (False, True)}
    linhas = quebra(tokens, fontes, maxw, track, esp)
    for ln in linhas:
        lw = largura_linha(ln, fontes, track, esp)
        x = cx - lw / 2
        for i, t in enumerate(ln):
            if i: x += esp[ln[i - 1][1]]
            desenha_txt(d, x, y, t[0], fontes[t[1]], cor, track)
            x += larg(t[0], fontes[t[1]], track)
        y += px * lh
    return y, len(linhas)

def tokens_titulo(titulo):
    toks = palavras(titulo)
    # como no modelo: o trecho em negrito começa em linha nova (se não abre o título)
    for i, t in enumerate(toks):
        if t[1] and i > 0:
            toks.insert(i, ["\n", False, False]); break
    return toks

def faixas(d, img, linhas, y, escuro, px=36):
    fundo, cor = ((255, 255, 255), PRETO) if escuro else (PRETO, (255, 255, 255))
    fontes = {False: fonte(px, 400), True: fonte(px, 700)}
    esp = {b: fontes[b].getlength(" ") for b in (False, True)}
    for txt in linhas:
        toks = palavras(txt)
        ls = quebra(toks, fontes, 900 - 48, 0, esp)
        h = int(len(ls) * px * 1.3 + 20)
        bw = max(largura_linha(l, fontes, 0, esp) for l in ls) + 48
        d.rectangle([W / 2 - bw / 2, y, W / 2 + bw / 2, y + h], fill=fundo)
        yy = y + 10 + px * 0.12
        for l in ls:
            lw = largura_linha(l, fontes, 0, esp); x = W / 2 - lw / 2
            for i, t in enumerate(l):
                if i: x += esp[l[i - 1][1]]
                d.text((x, yy), t[0], font=fontes[t[1]], fill=cor); x += fontes[t[1]].getlength(t[0])
            yy += px * 1.3
        y += h + 14
    return y - 14

_cache = {}
def baixa(url):
    if url in _cache: return _cache[url]
    if url.startswith("http"):
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Referer": "https://pixabay.com/"})
        dados = urllib.request.urlopen(req, timeout=30).read()
        im = Image.open(io.BytesIO(dados))
    else:
        im = Image.open(url)
    im = ImageOps.exif_transpose(im).convert("RGB")
    _cache[url] = im
    return im

def cola_foto(base, im, caixa, raio=32):
    x0, y0, x1, y1 = [int(v) for v in caixa]
    foto = ImageOps.fit(im, (x1 - x0, y1 - y0), Image.LANCZOS)
    mask = Image.new("L", foto.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, foto.size[0] - 1, foto.size[1] - 1], raio, fill=255)
    base.paste(foto, (x0, y0), mask)

def marca(d, y, cor):
    f = fonte(17, 700)
    desenha_txt(d, W / 2 - larg("VIVER EMPREENDER", f, 3) / 2, y, "VIVER EMPREENDER", f, cor, 3)

def slide_normal(s, avisos, nome):
    escuro = s.get("tema", "dark") == "dark"
    fundo, cor = (PRETO, CLARO) if escuro else (CLARO, PRETO)
    cor_txt = (255, 255, 255) if escuro else PRETO
    im = Image.new("RGB", (W, H), fundo); d = ImageDraw.Draw(im)
    marca(d, 110, cor_txt)
    y = 110 + 21
    if s.get("rotulo"):
        y += 50
        f = fonte(42, 700); r = s["rotulo"]
        desenha_txt(d, W / 2 - larg(r, f, -0.5) / 2, y, r, f, cor_txt, -0.5); y += 51
    px = {"capa": 118, "topico": 92, "lista": 84}[s["t"]]
    y += 70 if s["t"] in ("capa", "lista") else 14
    y, n = bloco_texto(d, tokens_titulo(s["titulo"]), y, px, (300, 800), cor_txt, -3, 1.04)
    y += 44 - px * 0.04
    y = faixas(d, im, s.get("faixas") or s.get("itens"), y, escuro)
    y0 = y + 44
    if H - 90 - y0 < 300:
        avisos.append(f"{nome}: pouco espaço para a foto ({int(H - 90 - y0)}px) — encurte o texto")
    cola_foto(im, baixa(s["img"]), (90, y0, W - 90, max(H - 90, y0 + 200)))
    return im

def slide_cta(s, avisos, nome, fotos_minhas):
    img = s.get("img") or (random.choice(fotos_minhas) if fotos_minhas else None)
    if not img: raise ValueError(f"{nome}: CTA sem imagem (passe img ou coloque fotos em fotos-minhas/)")
    im = Image.new("RGB", (W, H), (31, 31, 31))
    foto = ImageOps.fit(baixa(img), (W, H), Image.LANCZOS)
    grad = Image.new("L", (1, H)); grad.putdata([int(13 + (140 - 13) * i / H) for i in range(H)])
    foto = Image.composite(Image.new("RGB", (W, H), (0, 0, 0)), foto, grad.resize((W, H)))
    im.paste(foto); d = ImageDraw.Draw(im)
    # mede o título
    tmp = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    toks = tokens_titulo(s["titulo"])
    fontes = {False: fonte(80, 300), True: fonte(80, 800)}
    esp = {b: fontes[b].getlength(" ") - 3 for b in (False, True)}
    nl = len(quebra(toks, fontes, 880 - 60, -3, esp))
    topo_h = 40 + nl * 80 * 1.04 + 36
    d.rectangle([100, 664, W - 100, 664 + topo_h], fill=CLARO)
    bloco_texto(d, toks, 664 + 40, 80, (300, 800), PRETO, -3, 1.04, maxw=820)
    fb = {False: fonte(36, 400), True: fonte(36, 700)}
    espb = {b: fb[b].getlength(" ") for b in (False, True)}
    lb = quebra(palavras(s["texto"]), fb, 880 - 100, 0, espb)
    base_y = 664 + topo_h
    base_h = 28 + len(lb) * 36 * 1.35 + 32
    d.rectangle([100, base_y, W - 100, base_y + base_h], fill=PRETO)
    bloco_texto(d, palavras(s["texto"]), base_y + 28, 36, (400, 700), (255, 255, 255), 0, 1.35, maxw=780)
    if base_y + base_h > H - 140:
        avisos.append(f"{nome}: chamada final encosta na marca — encurte título ou texto")
    marca(d, H - 110 - 17, (255, 255, 255))
    return im

def main(pauta_path):
    pauta_path = pathlib.Path(pauta_path).resolve()
    pauta = json.loads(pauta_path.read_text(encoding="utf-8"))
    fm = BASE / "fotos-minhas"
    fotos_minhas = sorted(str(p) for p in fm.glob("*") if p.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp")) if fm.exists() else []
    erros, avisos = [], []
    for c in pauta["carrosseis"]:
        pasta = pauta_path.parent / c["id"]; pasta.mkdir(parents=True, exist_ok=True)
        for i, s in enumerate(c["slides"], 1):
            nome = f"{c['id']} slide {i}"
            try:
                im = slide_cta(s, avisos, nome, fotos_minhas) if s["t"] == "cta" else slide_normal(s, avisos, nome)
                im.save(pasta / f"slide-{i:02d}.png", optimize=True)
            except Exception as e:
                erros.append(f"{nome}: {e}")
        print("ok", c["id"], f"({len(c['slides'])} slides)")
    if avisos: print("\nAVISOS:\n" + "\n".join(avisos))
    if erros:
        print("\nERROS:\n" + "\n".join(erros)); sys.exit(1)

if __name__ == "__main__":
    main(sys.argv[1])
