"""Tira o fundo branco da foto dos produtos de site/banners.json, para o produto ficar solto no banner.

Uso (só no PC do Matheus, precisa de Pillow e scipy): python site/recortes.py          -> faz só os que faltam
     python site/recortes.py --todos  -> refaz todos
Depois de recortar, olhe o resultado no fundo claro E no escuro; se ficou ruim, acrescente em AJUSTES.
Os recortes ficam em site/static/recortes/ e vão para o GitHub; o site em si não precisa do Pillow."""
import io
import json
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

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


# Ajuste por produto, quando o padrão não serve. limiar: a partir de que tom de branco é fundo (mais alto = produto
# branco; mais baixo = tira a sombra embaixo de produto escuro). furos: quantos vãos brancos fechados abrir (pulseira, alça).
AJUSTES = {
    "apple-airpods-pro-3": {"limiar": 252, "alisa": 9},
    "apple-ipad-a16-11-128-gb": {"limiar": 248},
    "apple-watch-se-3-40-mm-gps": {"furos": 1, "limiar": 225},
    "caixa-de-som-inteligente-amazon-echo-dot-max": {"limiar": 150},
    "climatizador-philco-pcl10qf": {"furos": 1},
}


def recorta(dados, limiar=243, furos=0, alisa=5):
    im = Image.open(io.BytesIO(dados)).convert("RGB")
    im.thumbnail((1200, 1200))
    rgb = np.pad(np.asarray(im).astype(float), ((4, 4), (4, 4), (0, 0)), constant_values=255)
    menor = rgb.min(axis=2)
    partes, _ = ndimage.label(menor >= limiar)
    fundo = partes == partes[0, 0]  # o fundo é o branco ligado à borda
    if furos:  # vão fechado: os maiores pedaços bem brancos que não encostam na borda
        vaos, n = ndimage.label(menor >= 250)
        areas = ndimage.sum_labels(menor >= 250, vaos, range(1, n + 1))
        areas[vaos[0, 0] - 1] = 0  # o de fora não conta
        for k in np.argsort(areas)[-furos:] + 1:
            fundo |= ndimage.binary_dilation(vaos == k, iterations=2) & (menor >= 225)
    solido = ndimage.median_filter((~fundo).astype("uint8"), alisa) > 0  # tira o serrilhado da borda
    pecas, n = ndimage.label(solido)
    centro = pecas[pecas.shape[0] // 2, pecas.shape[1] // 2]
    if centro:  # só a peça do centro: tira selinhos soltos
        solido = pecas == centro
    else:
        areas = ndimage.sum_labels(solido, pecas, range(1, n + 1))
        solido = np.isin(pecas, [k for k, a in enumerate(areas, 1) if a > areas.max() * .02])
    alfa = ndimage.gaussian_filter(ndimage.binary_erosion(solido, iterations=2).astype(float), .9)
    a = np.clip(alfa, .35, 1)[..., None]
    borda = ((alfa > 0) & (alfa < .98))[..., None]  # tira o branco misturado na borda (aparecia no fundo escuro)
    rgb = np.where(borda, np.clip((rgb - 255 * (1 - a)) / a, 0, 255), rgb)
    im = Image.fromarray(np.dstack([rgb, alfa * 255]).round().astype("uint8"), "RGBA")
    im = im.crop(im.getchannel("A").getbbox())
    im.thumbnail((720, ALTURA), Image.LANCZOS)
    return im


if __name__ == "__main__":
    PASTA.mkdir(exist_ok=True)
    produtos = ler_json(ARQ_PRODUTOS)["produtos"]
    lista = json.loads((AQUI / "banners.json").read_text(encoding="utf-8"))
    faltam = [pid for lado in ("tech", "casa", "apple") for pid, *_ in lista[lado]
              if "--todos" in sys.argv or not (PASTA / f"{pid}.webp").exists()]

    def faz(pid):
        arq = PASTA / f"{pid}.webp"
        im = recorta(baixa(produtos[pid]["imagem"]), **AJUSTES.get(pid, {}))
        im.save(arq, quality=86, method=6)
        print(pid, im.size, arq.stat().st_size // 1024, "KB", flush=True)

    with ThreadPoolExecutor(4) as fila:
        list(fila.map(faz, faltam))
