"""Tira o fundo branco da foto dos produtos de site/banners.json, para o produto ficar solto no banner.

Uso (só no PC do Matheus, precisa do Pillow): python site/recortes.py          -> faz só os que faltam
Os recortes ficam em site/static/recortes/ e vão para o GitHub; o site em si não precisa do Pillow."""
import io
import json
import sys
import urllib.request
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent / "robo"))
from comum import ARQ_PRODUTOS, ler_json  # noqa: E402

PASTA = AQUI / "static" / "recortes"
ALTURA = 440  # o dobro do tamanho em que aparece no computador


def baixa(url):
    grande = url.replace("D_NQ_NP_2X_", "D_NQ_NP_").replace("D_NQ_NP_", "D_NQ_NP_2X_").rsplit("-", 1)[0] + "-F.webp"
    for u in (grande, url):
        try:
            pedido = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
            return urllib.request.urlopen(pedido, timeout=20).read()
        except OSError:
            continue
    raise SystemExit(f"não consegui baixar a foto {url}")


def recorta(dados):
    im = Image.open(io.BytesIO(dados)).convert("RGB")
    im.thumbnail((640, 640))
    claro = Image.fromarray(((np.asarray(im).min(axis=2) >= 243) * 255).astype("uint8"))
    tela = Image.new("L", (im.width + 2, im.height + 2), 255)  # moldura branca: o fundo é o branco ligado à borda
    tela.paste(claro, (1, 1))
    ImageDraw.floodfill(tela, (0, 0), 128)
    fundo = np.asarray(tela)[1:-1, 1:-1] == 128
    solido = Image.fromarray((~fundo * 255).astype("uint8")).copy()
    if solido.getpixel((im.width // 2, im.height // 2)) == 255:
        ImageDraw.floodfill(solido, (im.width // 2, im.height // 2), 200)  # só a peça do centro: tira selinhos soltos
        solido = Image.fromarray(((np.asarray(solido) == 200) * 255).astype("uint8"))
    alfa = solido.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(.8))
    im.putalpha(alfa)
    im = im.crop(alfa.getbbox())
    im.thumbnail((720, ALTURA), Image.LANCZOS)
    return im


if __name__ == "__main__":
    PASTA.mkdir(exist_ok=True)
    produtos = ler_json(ARQ_PRODUTOS)["produtos"]
    lista = json.loads((AQUI / "banners.json").read_text(encoding="utf-8"))
    for lado in ("tech", "casa", "apple"):
        for pid, *_ in lista[lado]:
            arq = PASTA / f"{pid}.webp"
            if arq.exists():
                continue
            im = recorta(baixa(produtos[pid]["imagem"]))
            im.save(arq, quality=86, method=6)
            print(pid, im.size, arq.stat().st_size // 1024, "KB")
