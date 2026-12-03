"""Gera os carrosséis da Viver Empreender a partir de uma pauta JSON.

Uso:  python3 render.py posts/AAAA-MM-DD/pauta.json

Formato da pauta:
{
  "data": "AAAA-MM-DD",
  "carrosseis": [
    {
      "id": "01",                       # pasta de saída: posts/<data>/<id>/slide-NN.png
      "horario": "09:00",
      "tema": "assunto em poucas palavras",
      "inspiracao": "post da G4 que inspirou (link)",
      "legenda": "texto do post no Instagram",
      "alt": "descrição curta para acessibilidade",
      "slides": [ <slide>, ... ]        # 5 a 10 slides; o último é sempre "cta"
    }
  ]
}

Tipos de slide (use **negrito** para o trecho em destaque):
  {"t":"capa",   "tema":"dark",  "titulo":"...", "faixas":["...","..."], "img":"URL"}
  {"t":"topico", "tema":"light", "rotulo":"LIÇÃO 1", "titulo":"...", "faixas":["...","..."], "img":"URL"}
  {"t":"lista",  "tema":"light", "titulo":"...", "itens":["**1.** ...","**2.** ...","**3.** ..."], "img":"URL"}
  {"t":"cta",    "titulo":"...", "texto":"...", "img":"URL"}   # img opcional: sem ela usa uma foto de fotos-minhas/
Temas alternam dark/light. "img" é obrigatório (link https do Pixabay, terminando em _1280.jpg).

Limites para caber no layout: título da capa até ~45 caracteres, título de tópico até ~40,
cada faixa até ~60, título do CTA até ~30, texto do CTA até ~110.
"""
import html, json, random, subprocess, sys, pathlib

BASE = pathlib.Path(__file__).resolve().parent
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
FOTOS_MINHAS = BASE / "fotos-minhas"

def md(s):
    parts = html.escape(s).split("**")
    return "".join(f"<b>{p}</b>" if i % 2 else p for i, p in enumerate(parts))

def titulo_html(t):
    h = md(t)
    return h.replace(" <b>", "<br><b>", 1) if "<b>" in h and not h.startswith("<b>") else h

CSS = """
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;700;800&display=swap');
*{margin:0;padding:0;box-sizing:border-box}
html,body{background:#111}
.slide{width:1080px;height:1350px;position:relative;overflow:hidden;font-family:Inter,Helvetica,Arial,sans-serif;
  display:flex;flex-direction:column;align-items:center;padding:110px 90px 90px;text-align:center}
.dark{background:#0c0c0c;color:#fff}
.light{background:#f2f2f1;color:#0c0c0c}
.marca{font-size:17px;font-weight:700;letter-spacing:3px}
.rotulo{font-size:42px;font-weight:700;margin-top:50px;letter-spacing:-.5px}
h1{font-weight:300;letter-spacing:-3px;line-height:1.04;margin-top:14px}
h1 b{font-weight:800;letter-spacing:-3.5px}
.capa h1{font-size:118px;margin-top:70px}
.topico h1{font-size:92px}
.lista h1{font-size:84px;margin-top:70px}
.faixas{display:flex;flex-direction:column;align-items:center;gap:14px;margin-top:44px;width:100%}
.faixa{font-size:36px;line-height:1.3;padding:10px 24px;max-width:100%}
.dark .faixa{background:#fff;color:#0c0c0c}
.light .faixa{background:#0c0c0c;color:#fff}
.faixa b{font-weight:700}
.foto{flex:1;min-height:300px;width:100%;margin-top:44px;border-radius:32px;background-size:cover;background-position:center;background-color:#1f1f1f}
.cta{background:#1f1f1f;padding:0}
.cta .fotofull{position:absolute;inset:0;background-size:cover;background-position:center}
.cta .fotofull:after{content:"";position:absolute;inset:0;background:linear-gradient(rgba(0,0,0,.05),rgba(0,0,0,.55))}
.cta .caixa{position:absolute;left:100px;right:100px;top:664px}
.cta .topo{background:#f2f2f1;color:#0c0c0c;padding:40px 30px 36px}
.cta .topo h1{font-size:80px;margin:0}
.cta .base{background:#0c0c0c;color:#fff;font-size:36px;line-height:1.35;padding:28px 50px 32px}
.cta .base b{font-weight:700}
.cta .marca{position:absolute;bottom:110px;left:0;right:0;color:#fff}
"""

# Confere se a imagem carregou; se não, grava IMG_ERRO no DOM (lido via --dump-dom).
CHECK = """<script>
const u=document.body.dataset.img; const im=new Image();
im.onload=()=>{document.body.setAttribute('data-ok','IMG_OK')};
im.onerror=()=>{document.body.setAttribute('data-ok','IMG_ERRO')};
im.src=u;
</script>"""

def foto_cta():
    fotos = sorted(p for p in FOTOS_MINHAS.glob("*") if p.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp"))
    return random.choice(fotos).as_uri() if fotos else None

def slide(s):
    if s["t"] == "cta":
        img = s.get("img") or foto_cta()
        return img, f"""<section class="slide cta">
  <div class="fotofull" style="background-image:url('{img}')"></div>
  <div class="caixa"><div class="topo"><h1>{titulo_html(s['titulo'])}</h1></div>
  <div class="base">{md(s['texto'])}</div></div>
  <div class="marca">VIVER EMPREENDER</div></section>"""
    img = s["img"]
    rot = f'<div class="rotulo">{html.escape(s["rotulo"])}</div>' if s.get("rotulo") else ""
    faixas = "".join(f'<div class="faixa">{md(f)}</div>' for f in (s.get("faixas") or s.get("itens")))
    return img, f"""<section class="slide {s['t']} {s.get('tema','dark')}">
  <div class="marca">VIVER EMPREENDER</div>{rot}
  <h1>{titulo_html(s['titulo'])}</h1>
  <div class="faixas">{faixas}</div>
  <div class="foto" style="background-image:url('{img}')"></div></section>"""

def chrome(*args):
    return subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                           "--allow-file-access-from-files", "--virtual-time-budget=15000", *args],
                          capture_output=True, text=True)

def main(pauta_path):
    pauta_path = pathlib.Path(pauta_path).resolve()
    pauta = json.loads(pauta_path.read_text(encoding="utf-8"))
    erros = []
    for c in pauta["carrosseis"]:
        pasta = pauta_path.parent / c["id"]
        tmp = pasta / "_html"
        tmp.mkdir(parents=True, exist_ok=True)
        for i, s in enumerate(c["slides"], 1):
            if s["t"] != "cta" and not s.get("img"):
                erros.append(f"{c['id']} slide {i}: sem imagem"); continue
            img, bloco = slide(s)
            if not img:
                erros.append(f"{c['id']} slide {i}: CTA sem imagem (adicione fotos em fotos-minhas/ ou passe img)"); continue
            f = tmp / f"{i:02d}.html"
            f.write_text(f"<!DOCTYPE html><html lang='pt-br'><head><meta charset='utf-8'><style>{CSS}</style></head>"
                         f"<body data-img=\"{html.escape(img)}\">{bloco}{CHECK}</body></html>", encoding="utf-8")
            dom = chrome("--dump-dom", f.as_uri()).stdout
            if "IMG_OK" not in dom:
                erros.append(f"{c['id']} slide {i}: imagem não carregou -> {img}")
            chrome("--force-device-scale-factor=1", "--window-size=1080,1350",
                   f"--screenshot={pasta / f'slide-{i:02d}.png'}", f.as_uri())
        print("ok", c["id"], f"({len(c['slides'])} slides)")
    if erros:
        print("\nERROS:\n" + "\n".join(erros)); sys.exit(1)

if __name__ == "__main__":
    main(sys.argv[1])
