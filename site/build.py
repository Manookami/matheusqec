"""Gera o site estático (vitrine de produtos) em site/dist a partir de dados/produtos.json e dados/precos.json.

Uso: python site/build.py
"""
import hashlib
import json
import os
import re
import shutil
import sys
from datetime import date, datetime
from html import escape
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "robo"))
from comum import (ARQ_PRECOS, ARQ_PRODUTOS, atalho, lado_do_produto, ler_json, link_produto, lista_videos,  # noqa: E402
                   quedas, reais, relevancia, resumo_preco)
from icones import ic  # noqa: E402

AQUI = Path(__file__).resolve().parent
DIST = Path(os.environ.get("QEC_DIST") or AQUI / "dist")
MESES = "jan fev mar abr mai jun jul ago set out nov dez".split()
POR_SECAO = 12  # cartões por categoria na página inicial
FITA_MINIMA = 5  # % de queda REAL (pelo histórico) a partir do qual aparece a fitinha

def versao(arquivo):
    """Código curto do conteúdo do arquivo: muda o endereço quando o arquivo muda (o navegador não usa cache velho)."""
    return hashlib.md5((AQUI / "static" / arquivo).read_bytes()).hexdigest()[:8]


VERSOES = {a: versao(a) for a in ("estilo.css", "loja.js", "medir.js")}
# contagem anônima de visitas e cliques (painel-sites): vai dentro da página pra não atrasar o redirecionamento
MEDIR = f'<script>{(AQUI / "static" / "medir-base.js").read_text(encoding="utf-8").strip()}</script>'
VERSAO_BUSCA = {"v": ""}  # preenchida no main(), depois de montar static/busca.json
BANNERS = json.loads((AQUI / "banners.json").read_text(encoding="utf-8"))


def e(txt):
    return escape(str(txt or ""), quote=True)


def data_br(iso, ano=False):
    d = date.fromisoformat(iso)
    return f"{d.day:02d}/{d.month:02d}" + (f"/{d.year}" if ano else "")


def valor_html(valor):
    return f'<i>R$</i>{reais(valor)[3:]}'


# ---------- os lados do site ----------
# Tech = matheusqec.com.br (canal principal), Casa = /casa (canal Casa) e Apple = /apple (canal Apple). Cada lado tem
# início, ofertas, busca e categorias próprios, e todo link interno de uma página aponta para o mesmo lado. Não há botão
# para trocar de lado (pedido do Matheus em 23/12/2026): cada canal divulga o endereço do seu lado.
RAIZES = {"tech": "/", "casa": "/casa/", "apple": "/apple/"}
DICAS = {"tech": "Buscar celular, TV, notebook…", "casa": "Buscar ar-condicionado, robô…", "apple": "Buscar iPhone, MacBook, AirPods…"}


def raiz(lado):
    return RAIZES[lado]


def cats_do_lado(dados, lado):
    return [c for c in dados["categorias"] if (c.get("lado") or "tech") == lado]


def lados(dados):
    """Os lados que já têm categoria no catálogo (o Apple só aparece depois que as categorias dele entram)."""
    return [l for l in RAIZES if cats_do_lado(dados, l)]


def url_cat(c):
    return f'{raiz(c.get("lado") or "tech")}{c["id"]}/'


def cats_do_produto(pid, dados):
    """Um iPhone mora em Celulares (Tech) e também na categoria do lado Apple (campo `apple` do produto)."""
    prod = dados["produtos"][pid]
    return [c for c in (prod.get("categoria"), prod.get("apple")) if c]


def cat_no_lado(pid, dados, lado):
    minhas = {c["id"] for c in cats_do_lado(dados, lado)}
    return next((c for c in cats_do_produto(pid, dados) if c in minhas), "")


def do_lado(pids, dados, lado):
    return [p for p in pids if lado_do_produto(p, dados) == lado or cat_no_lado(p, dados, lado)]


def da_categoria(c, dados):
    return [p for p in dados["produtos"] if c["id"] in cats_do_produto(p, dados)]


def canal_do_lado(dados, lado):
    return dados["site"].get(f"youtube_{lado}") or dados["site"]["youtube"]


def descricao_do_lado(dados, lado):
    return dados["site"].get(f"descricao_{lado}") or dados["site"].get("descricao")


def imagem(pid, dados, precos):
    return dados["produtos"][pid].get("imagem") or precos.get(pid, {}).get("imagem") or "/static/avatar.webp"


# ---------- cartão de produto ----------

def resumo_valido(pid, dados, precos):
    """Resumo de preço só se o preço foi confirmado nos últimos dias (senão o site não mostra valor)."""
    r = resumo_preco(pid, dados, precos)
    return r if r and r["recente"] else None


def comparado(pid, dados, r, lado):
    """(preço de antes, % a menos) que o cartão mostra. No lado Apple, contra o preço oficial na loja da Apple;
    nos outros, só a queda real pelo nosso histórico."""
    oficial = dados["produtos"][pid].get("preco_apple") if lado == "apple" else None
    if oficial and r and r["atual"] < oficial * .99:
        return oficial, round(100 * (1 - r["atual"] / oficial))
    return (r["original"], r["desconto"]) if r else (None, 0)


def cartao(pid, dados, precos, lado="tech"):
    prod = dados["produtos"][pid]
    r = resumo_valido(pid, dados, precos)
    esgotado = precos.get(pid, {}).get("disponivel") is False
    antes = off = nota = ""
    pct = 0
    if r and not esgotado:
        de, pct = comparado(pid, dados, r, lado)
        oficial = lado == "apple" and de and de == prod.get("preco_apple")
        antes = f'{"Na Apple " if oficial else ""}{reais(de)}' if de else ""
        off = f'<em class="off">-{pct}%</em>' if pct else ""
        if r["atual"] <= r["minimo"] and len(r["pontos"]) > 3:
            nota = "Menor preço que já vi"
        elif oficial:
            nota = f"{reais(round(de - r['atual']))} a menos"
        valor = f'<s>{antes}</s><div class="pr">{valor_html(r["atual"])}{off}</div><div class="min">{ic("baixa", 13) + nota if nota else ""}</div>'
    else:
        valor = f'<p class="sem">{"Esgotou no anúncio indicado: veja outras ofertas" if esgotado else "Ver preço no Mercado Livre"}</p>'
    selo = f'<span class="selo">{ic("estrela", 14)}Recomendação do canal</span>' if prod.get("videos") else ""
    busca = f"{prod['nome']} {prod.get('busca', '')}".lower()
    atributos = (f'data-busca="{e(busca)}" data-cat="{e(cat_no_lado(pid, dados, lado) or prod.get("categoria"))}" '
                 f'data-preco="{r["atual"] if r and not esgotado else ""}" data-desc="{pct}"')
    return (f'<a class="card" href="{e(link_produto(pid, dados, precos))}" target="_blank" rel="sponsored nofollow noopener" data-p="{e(pid)}" {atributos}>'
            f'<div class="foto"><img src="{e(imagem(pid, dados, precos))}" alt="" loading="lazy" width="300" height="300"></div>'
            f'{selo}<h3>{e(lado == "apple" and prod.get("nome_apple") or prod["nome"])}</h3><div class="val">{valor}</div><span class="bt">{"Ver ofertas" if esgotado else "Comprar"}</span></a>')


def grade(pids, dados, precos, lado="tech"):
    return f'<div class="g" data-fila>{"".join(cartao(p, dados, precos, lado) for p in pids)}</div>'


# ---------- moldura da página ----------

def setas(tam):
    return (f'<button class="vai esq" type="button" aria-label="Voltar">{ic("seta", tam)}</button>'
            f'<button class="vai dir" type="button" aria-label="Ver mais">{ic("seta", tam)}</button>')


def pagina(titulo, corpo, dados, descricao="", caminho="/", ativo="", lado="tech"):
    site = dados["site"]
    url = site["url"].rstrip("/") + caminho
    r, dica = raiz(lado), DICAS[lado]
    canal = f'href="{e(canal_do_lado(dados, lado))}" target="_blank" rel="noopener"'
    links = [("inicio", "Início", r), ("ofertas", "Ofertas", f"{r}ofertas/")] + [(c["id"], c["nome"], url_cat(c)) for c in cats_do_lado(dados, lado)]
    cats = "".join(f'<a href="{h}" data-i="{k}"{" class=on aria-current=page" if k == ativo else ""}>{ic(k, 26)}{e(n)}</a>' for k, n, h in links)
    lista = "".join(f'<a href="{h}" data-i="{k}" style="--n:{i}">{ic(k, 23)}{e(n)}</a>' for i, (k, n, h) in enumerate(links))
    temas = "".join(f'<button type="button" data-tema="{k}">{ic(i, 21)}{n}</button>'
                    for k, i, n in (("sistema", "tela", "Automático"), ("claro", "sol", "Claro"), ("escuro", "lua", "Escuro")))
    marca = f'<a class="marca" href="{r}"><img src="/static/avatar.webp" alt="" width="40" height="40"><span>Qual Eu <b>Compro?</b></span></a>'
    precos = ler_json(ARQ_PRECOS)
    datas = sorted(p.get("atualizado", "") for p in precos.values() if p.get("atualizado"))
    conferido = f"Preços conferidos em {datetime.fromisoformat(datas[-1]):%d/%m/%Y às %H:%M}." if datas else ""
    solto = " Site independente, sem ligação com a Apple." if lado == "apple" else ""
    fontes = "https://fonts.googleapis.com/css2?family=Inter:opsz,wght@14..32,400..700&family=Poppins:wght@600;700&display=swap"
    return f"""<!doctype html>
<html lang="pt-BR" class="{lado}"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(titulo)}</title>
<meta name="description" content="{e(descricao)}">
<link rel="canonical" href="{e(url)}">
<meta property="og:title" content="{e(titulo)}"><meta property="og:description" content="{e(descricao)}">
<meta property="og:image" content="{e(site['url'].rstrip('/'))}/static/og.jpg"><meta property="og:url" content="{e(url)}">
<meta name="theme-color" content="{'#000000' if lado == 'apple' else '#080d1a'}">
<link rel="icon" href="/static/favicon.png">
<script>
// tema aplicado antes de desenhar a página: segue o aparelho, a não ser que a pessoa tenha escolhido no menu
(function () {{ var t; try {{ t = localStorage.getItem('tema'); }} catch (e) {{}}
if (t === 'claro' || (t !== 'escuro' && !matchMedia('(prefers-color-scheme: dark)').matches)) document.documentElement.classList.add('claro'); }})();
</script>
<style>@view-transition {{ navigation: auto; }}</style>
<link rel="stylesheet" href="/static/estilo.css?v={VERSOES['estilo.css']}">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin><link rel="preconnect" href="https://http2.mlstatic.com">
<link rel="stylesheet" href="{e(fontes)}" media="print" onload="this.media='all'">
<script type="speculationrules">{{"prefetch":[{{"where":{{"and":[{{"href_matches":"/*"}},{{"not":{{"href_matches":"/ir/*"}}}}]}},"eagerness":"moderate"}}]}}</script>
</head><body>
<header class="topo"><div class="w"><div class="l1">
<button class="redondo barras so-cel" type="button" data-menu aria-label="Abrir menu"><div><span></span><span></span><span></span></div></button>
{marca}
<button class="campo so-pc" type="button" data-lupa>{ic("busca", 20)}{dica}</button>
<a class="redondo so-cel" href="{r}busca/" data-lupa aria-label="Buscar">{ic("busca", 24)}</a>
<div class="acoes so-pc"><button class="redondo" type="button" data-vira-tema aria-label="Trocar entre claro e escuro">{ic("lua", 21)}{ic("sol", 21)}</button>
<a class="canal" {canal}>{ic("play", 23)}Ver o canal</a></div></div>
<div class="cats-caixa" data-anda>{setas(17)}<nav class="cats" data-fila aria-label="Categorias">{cats}</nav></div></div></header>
{corpo if corpo.startswith("<main") else f'<main class="w">{corpo}</main>'}
<footer class="rodape"><div class="w"><p><b>Qual Eu Compro?</b> · {e(descricao_do_lado(dados, lado))} <a {canal}>Ver o canal no YouTube</a></p>
<p>Os botões levam ao Mercado Livre pelo link de afiliado do Matheus: se você comprar, ele ganha uma comissão e você não paga nada a mais.
{conferido} O preço final é sempre o que aparece no Mercado Livre.{solto}</p>
<p><a href="/static/privacidade.html">Privacidade</a></p></div></footer>
<dialog class="menu" aria-label="Menu"><div class="cab">{marca}<button class="redondo" type="button" data-fecha aria-label="Fechar">{ic("x", 22)}</button></div>
<nav>{lista}<hr><a {canal} style="--n:{len(links)}">{ic("play", 23)}Ver o canal no YouTube</a></nav><h3>Tema do site</h3><div class="tema">{temas}</div></dialog>
<dialog class="lupa" aria-label="Buscar" data-lado="{lado}" data-itens="/static/busca.json?v={VERSAO_BUSCA['v']}"><form action="{r}busca/" role="search">{ic("busca", 21)}<input type="search" name="q" placeholder="{dica}" aria-label="Buscar" autocomplete="off">
<button type="button" class="redondo" data-fecha aria-label="Fechar">{ic("x", 21)}</button></form><div class="res" aria-live="polite"></div></dialog>
{MEDIR}
<script src="/static/loja.js?v={VERSOES['loja.js']}" defer></script>
<script src="/static/medir.js?v={VERSOES['medir.js']}" defer></script>
</body></html>"""


def preco_hoje(pid, dados, precos):
    r = resumo_valido(pid, dados, precos)
    return r["atual"] if r and precos.get(pid, {}).get("disponivel") is not False else None


def escolhidos(pids, dados, precos, n, lado="tech"):
    """Ordem do site: o que o canal mais fala primeiro (comum.relevancia); dentro do mesmo nível, maior
    desconto real e depois mais vendidos. Achados gerais e genéricos vão para o fim."""
    if lado == "apple":  # na Apple a ordem é a da linha: lançamento primeiro
        return sorted(pids, key=lambda p: dados["produtos"][p].get("ordem_apple", 9999))[:n]

    def chave(pid):
        r = resumo_valido(pid, dados, precos) or {}
        return (relevancia(pid, dados), -r.get("desconto", 0), -(dados["produtos"][pid].get("vendidos") or 0))
    return sorted(pids, key=chave)[:n]


def slide_marca(dados, lado):
    l2 = "Sua casa agradece." if lado == "casa" else "Você compra certo."
    return (f'<a class="slide" href="{e(canal_do_lado(dados, lado))}" target="_blank" rel="noopener"><div class="tx"><h2>Eu pesquiso.<br>{l2}</h2>'
            f'<p>{e(descricao_do_lado(dados, lado))}</p></div><img class="prod avatar" src="/static/avatar.webp" alt="" loading="lazy"></a>')


def slides(dados, precos, lado):
    """4 banners de produto escolhidos sozinhos a cada atualização: da lista site/banners.json, primeiro os que estão
    com preço em queda hoje. Produto esgotado, sem preço ou sem foto recortada fica de fora."""
    vale = [x for x in BANNERS.get(lado, []) if x[0] in dados["produtos"] and preco_hoje(x[0], dados, precos)
            and (AQUI / "static" / "recortes" / f"{x[0]}.webp").exists()]
    queda = [x for x in vale if comparado(x[0], dados, resumo_valido(x[0], dados, precos), lado)[1] >= FITA_MINIMA]
    out = []
    for i, (pid, titulo, frase) in enumerate((queda + [x for x in vale if x not in queda])[:4]):
        r = resumo_valido(pid, dados, precos)
        de, pct = comparado(pid, dados, r, lado)
        oficial = lado == "apple" and de and de == dados["produtos"][pid].get("preco_apple")
        if oficial:
            frase = f"{reais(round(de - r['atual']))} a menos do que na Apple"
        elif pct and r["atual"] <= r["minimo"] and len(r["pontos"]) > 3:
            frase = "No menor preço que eu já vi"
        antes = f'<s>{"Na Apple" if oficial else "Era"} {reais(de)}</s>' if de else ""
        out.append(f'<a class="slide" href="{e(link_produto(pid, dados, precos))}" target="_blank" rel="sponsored nofollow noopener" data-p="{e(pid)}" data-preco="{r["atual"]}"><div class="tx"><h2>{e(titulo)}</h2>'
                   f'<p>{e(frase)}</p><div class="ln"><span class="bp">{antes}<b>{valor_html(r["atual"])}</b></span><span class="bt">Comprar</span></div></div>'
                   f'<img class="prod" src="/static/recortes/{pid}.webp" alt="" {"fetchpriority=high" if i == 0 else "loading=lazy"}></a>')
    return out + [slide_marca(dados, lado)]


def carrossel(dados, precos, lado="tech"):
    ss = slides(dados, precos, lado)
    pontos = "".join(f'<button type="button" aria-label="Banner {i + 1}"><span></span></button>' for i in range(len(ss)))
    return (f'<div class="palco"><div class="w"><section class="car" aria-roledescription="carrossel" aria-label="Ofertas em destaque">{"".join(ss)}'
            f'<div class="pts">{pontos}</div></section></div></div>')


def secao(icone, titulo, pids, dados, precos, link=None, sid="", total=0, lado="tech"):
    if not pids:
        return ""
    ver = f'<a class="ver" href="{link}">Ver todos{ic("seta", 15)}</a>' if link else ""
    conta = f'<small>{total}<span class="so-pc">&nbsp;produto{"s" if total != 1 else ""}</span></small>' if total else ""
    return (f'<section class="sec {e(sid)}" data-secao="{e(sid)}"><div class="topo-sec"><h2>{ic(icone, 24)}{e(titulo)}</h2>{conta}{ver}</div>'
            f'<div class="fila" data-anda>{setas(22)}{grade(pids, dados, precos, lado)}</div></section>')


def do_canal(dados, precos, lado):
    todos = do_lado(list(dados["produtos"]), dados, lado)
    return [p for p in escolhidos(todos, dados, precos, len(todos), lado) if dados["produtos"][p].get("videos")]


def em_oferta(pids, dados, precos, lado):
    """Com desconto de verdade hoje; no Apple também conta estar mais barato que na loja da Apple (maior economia antes)."""
    def pct(p):
        return comparado(p, dados, resumo_valido(p, dados, precos), lado)[1] if preco_hoje(p, dados, precos) else 0
    lista = [p for p in escolhidos(pids, dados, precos, len(pids), lado) if pct(p) >= FITA_MINIMA]
    return sorted(lista, key=lambda p: -pct(p)) if lado == "apple" else lista


TITULOS = {
    "tech": ("Qual Eu Compro? · as indicações do Matheus com o menor preço",
             "Celulares, TVs, notebooks, tablets, videogames e smartwatches indicados no canal Qual Eu Compro, com o preço de hoje no Mercado Livre."),
    "casa": ("Qual Eu Compro? Casa · as indicações do Matheus para a sua casa",
             "Ar-condicionado, climatizador, air fryer, robô aspirador, câmeras e casa inteligente indicados no canal "
             "Qual Eu Compro? Casa, com o preço de hoje no Mercado Livre."),
    "apple": ("Qual Eu Compro? · iPhone, Mac, iPad e Apple Watch pelo menor preço",
              "iPhone, MacBook, iPad, Apple Watch e AirPods com o preço de hoje no Mercado Livre, comparado com o da loja da Apple."),
}


def modelo_apple(prod):
    """'iPhone Air 256 GB' e 'iPhone Air 1 TB' -> 'iPhone Air'; 'iPad Air 11" (128 GB)' -> 'iPad Air 11"'."""
    return re.sub(r"\s*(\(.*|\d+ [GT]B)$", "", prod.get("nome_apple") or prod["nome"])


def gerar_home(dados, precos, lado="tech"):
    todos = do_lado(list(dados["produtos"]), dados, lado)
    com_preco = [p for p in todos if preco_hoje(p, dados, precos)]
    queda = em_oferta(com_preco, dados, precos, lado)
    if lado == "apple":  # um por modelo, senão os destaques viram três iPhone Air seguidos
        vistos = set()
        queda = [p for p in queda if (m := modelo_apple(dados["produtos"][p])) not in vistos and not vistos.add(m)]
    # destaques: primeiro os relevantes que estão com desconto real, depois completa com os do canal
    destaques = (queda[:POR_SECAO] + [p for p in escolhidos(com_preco, dados, precos, POR_SECAO * 2, lado) if p not in queda])[:POR_SECAO]
    corpo = f'<main class="home"><h1 class="oculto">{e(TITULOS[lado][0])}</h1>{carrossel(dados, precos, lado)}<div class="w">'
    corpo += secao("estrela", "Destaques", destaques, dados, precos, f"{raiz(lado)}ofertas/", "destaques", lado=lado)
    if lado == "tech":
        canal = do_canal(dados, precos, lado)
        corpo += secao("play", "Recomendados no canal", canal[:POR_SECAO], dados, precos, f"{raiz(lado)}recomendados/", "do-canal", len(canal), lado)
    for c in cats_do_lado(dados, lado):
        pids = escolhidos(da_categoria(c, dados), dados, precos, 999, lado)
        # na página inicial só uma vitrine de cada categoria; o resto fica na página dela
        corpo += secao(c["id"], c["nome"], pids[:POR_SECAO], dados, precos, url_cat(c), c["id"], len(pids), lado)
    return pagina(TITULOS[lado][0], corpo + "</div></main>", dados, TITULOS[lado][1], raiz(lado), "inicio", lado)


def lista_com_filtros(icone, titulo, conta, pids, dados, precos, lado, sub="", busca=False):
    vazio = "Nenhum produto encontrado. Tente outra palavra." if busca else "Nenhum produto com esses filtros."
    return f"""<div class="cat-topo"><div><h1>{ic(icone, 30)}{titulo}<small>{conta}</small></h1>{f"<p>{sub}</p>" if sub else ""}</div>{ORDENS}</div>
<div class="cat-corpo">{filtros(pids, dados, precos, lado)}
<div{" data-busca-pagina" if busca else ""}>{grade(pids, dados, precos, lado)}<p id="vazio" class="vazio" hidden>{vazio}</p></div></div>"""


def gerar_busca(dados, precos, lado="tech"):
    """Todos os produtos numa página só; o loja.js mostra apenas os que batem com ?q=. A busca acha produto de
    todos os lados (quem procura "air fryer" no Tech também encontra), mas os do lado atual vêm primeiro."""
    meus = set(do_lado(list(dados["produtos"]), dados, lado))
    pids = sorted(dados["produtos"], key=lambda p: p not in meus)
    corpo = f"""<form class="busca-pg" role="search">{ic("busca", 21)}<input name="q" type="search" placeholder="{DICAS[lado]}" aria-label="Buscar" autocomplete="off"></form>
""" + lista_com_filtros("busca", "<span data-termo>Buscar</span>", "<span data-contagem>0</span> produtos", pids, dados, precos, lado, busca=True)
    return pagina("Buscar · Qual Eu Compro?", corpo, dados, "Busque entre todos os produtos do Qual Eu Compro?",
                  f"{raiz(lado)}busca/", lado=lado)


def gerar_recomendados(dados, precos):
    pids = do_canal(dados, precos, "tech")
    corpo = lista_com_filtros("play", "Recomendados no canal", f"<span data-contagem>{len(pids)}</span> de {len(pids)} produtos", pids, dados, precos, "tech")
    return pagina("Recomendados no canal · Qual Eu Compro?", corpo, dados,
                  "Os produtos que o Matheus indicou nos vídeos do canal, com o preço de hoje.", "/recomendados/")


def json_busca(dados, precos):
    """Lista enxuta para a busca da lupa: [nome, preço, foto, link, lados, palavras extras, id]."""
    itens = []
    for pid in escolhidos(list(dados["produtos"]), dados, precos, 9999):
        p, v = dados["produtos"][pid], preco_hoje(pid, dados, precos)
        meus = " ".join(l for l in RAIZES if do_lado([pid], dados, l))
        itens.append([p["nome"], reais(v) if v else "", imagem(pid, dados, precos), link_produto(pid, dados, precos), meus, p.get("busca", ""), pid])
    return json.dumps(itens, ensure_ascii=False, separators=(",", ":"))


def faixas_preco(valores):
    """Três faixas de preço "redondas" a partir dos preços da categoria (terços)."""
    v = sorted(valores)
    if len(v) < 3:
        return []
    passo = 500 if v[-1] > 3000 else 100
    t1 = max(passo, round(v[len(v) // 3] / passo) * passo)
    t2 = max(t1 + passo, round(v[2 * len(v) // 3] / passo) * passo)
    return [(0, t1, f"Até {reais(t1)}"), (t1, t2, f"{reais(t1)} a {reais(t2)}"), (t2, 10 ** 9, f"Acima de {reais(t2)}")]


def filtros(pids, dados, precos, lado="tech"):
    valores = [x for p in pids if (x := preco_hoje(p, dados, precos))]
    com_desc = sum(1 for p in pids if preco_hoje(p, dados, precos)
                   and comparado(p, dados, resumo_valido(p, dados, precos), lado)[1] > 0)
    opcoes = [f'<label><input type="radio" name="faixa" value="" checked><span>Qualquer preço</span><i>{len(pids)}</i></label>']
    for a, b, rotulo in faixas_preco(valores):
        n = sum(1 for x in valores if a < x <= b)
        opcoes.append(f'<label><input type="radio" name="faixa" value="{a}-{b}"><span>{rotulo}</span><i>{n}</i></label>')
    # <details>: aberto no computador, recolhido no celular (o loja.js fecha em tela pequena)
    return f"""<details class="filtros" open>
  <summary class="filtros-topo"><b>Filtros</b><span class="filtros-seta" aria-hidden="true">{ic("seta", 18)}</span></summary>
  <fieldset><legend>Preço</legend>{''.join(opcoes)}</fieldset>
  <label class="chave"><span><b>{"Só mais barato que na Apple" if lado == "apple" else "Só com desconto real"}</b><small>{com_desc} produto{'s' if com_desc != 1 else ''}{'' if lado == "apple" else ' com preço em queda'}</small></span>
  <input type="checkbox" data-so-desconto><i></i></label>
  <button type="button" class="limpar" data-limpar>Limpar filtros</button>
</details>"""


ORDENS = '''<div class="ordem" role="group" aria-label="Ordenar por"><span>Ordenar por</span>
<button class="ativo" data-ordem="relevancia">Relevância</button><button data-ordem="menor">Menor preço</button>
<button data-ordem="maior">Maior preço</button><button data-ordem="desconto">Maior desconto</button></div>'''


def menor_da_categoria(pids, dados, precos):
    """"A partir de": o mais barato que ainda faz sentido na categoria (acessório perdido não conta)."""
    valores = sorted(v for p in pids if (v := preco_hoje(p, dados, precos)))
    return min(v for v in valores if v >= valores[len(valores) // 2] * 0.15) if valores else None


def gerar_categoria(c, dados, precos):
    lado = c.get("lado") or "tech"
    pids = escolhidos(da_categoria(c, dados), dados, precos, 999, lado)
    menor = menor_da_categoria(pids, dados, precos)
    sub = e(c.get("banner_sub")) + (f" A partir de <b>{reais(menor)}</b>." if menor else "")
    corpo = lista_com_filtros(c["id"], e(c["nome"]), f"<span data-contagem>{len(pids)}</span> de {len(pids)} produtos", pids, dados, precos, lado, sub)
    return pagina(f'{c["nome"]} · Qual Eu Compro?', corpo, dados,
                  f'{c["nome"]}: {c.get("banner_sub") or "indicados no canal Qual Eu Compro"} Com o preço de hoje.', url_cat(c), c["id"], lado)


def gerar_ofertas(dados, precos, lado="tech"):
    todos = do_lado(list(dados["produtos"]), dados, lado)
    pids = em_oferta(todos, dados, precos, lado)
    caiu = escolhidos([q["produto"] for q in quedas(dados, precos)
                       if q["produto"] in todos and q["produto"] not in pids and resumo_valido(q["produto"], dados, precos)],
                      dados, precos, 999, lado)
    usadas = [c for c in cats_do_lado(dados, lado) if any(cat_no_lado(p, dados, lado) == c["id"] for p in pids + caiu)]
    corpo = f'<h1 class="oculto">Ofertas</h1>'
    if len(usadas) > 1:
        corpo += ('<div class="chips" role="group" aria-label="Filtrar por categoria"><button type="button" class="on" data-cat="">Todas</button>'
                  + "".join(f'<button type="button" data-cat="{c["id"]}">{ic(c["id"], 18)}{e(c["nome"])}</button>' for c in usadas) + "</div>")
    corpo += secao("ofertas", "Mais barato que na Apple" if lado == "apple" else "Preço caiu de verdade", pids, dados, precos, None, "ofertas", len(pids), lado)
    corpo += secao("baixa", "Caiu nos últimos dias", caiu, dados, precos, None, "caiu", len(caiu), lado)
    if not pids and not caiu:
        corpo += ('<div class="painel"><h3>Nenhuma queda de preço de verdade agora</h3>'
                  '<p>Aqui só entra produto cujo preço caiu em relação ao que ele custou nos últimos 30 dias. '
                  'O "de R$ X por R$ Y" dos anúncios não conta.</p></div>')
    if lado == "casa":  # ponte discreta para quem também quer ver celular
        corpo += ('<p class="ponte"><span>Procurando celular, TV ou notebook em oferta?</span>'
                  '<a href="/ofertas/">Ver ofertas de tecnologia</a></p>')
    titulo, desc = {
        "tech": ("Ofertas · Qual Eu Compro?", "Os produtos indicados no canal Qual Eu Compro que baixaram de preço de verdade."),
        "casa": ("Ofertas de casa · Qual Eu Compro?", "Ar-condicionado, air fryer, robô aspirador e outros itens de casa indicados no canal que baixaram de preço de verdade."),
        "apple": ("Ofertas da Apple · Qual Eu Compro?", "iPhone e outros produtos da Apple que estão mais baratos no Mercado Livre do que na loja da Apple."),
    }[lado]
    return pagina(titulo, f'<main class="ofertas-pg"><div class="w">{corpo}</div></main>', dados, desc, f"{raiz(lado)}ofertas/", "ofertas", lado)


# ---------- página de análise (vídeo) ----------

def grafico(pontos):
    """Histórico de preço em SVG puro (eixo x proporcional ao tempo)."""
    if len(pontos) < 2:
        return ""
    W, H, ml, mr, mt, mb = 640, 220, 8, 8, 28, 30
    dias = [date.fromisoformat(p["data"]).toordinal() for p in pontos]
    vals = [p["preco"] for p in pontos]
    d0, d1 = min(dias), max(dias)
    v0, v1 = min(vals) * 0.8, max(vals) * 1.05
    x = lambda d: ml + (d - d0) / max(1, d1 - d0) * (W - ml - mr)
    y = lambda v: mt + (v1 - v) / (v1 - v0) * (H - mt - mb)
    xy = [(x(d), y(v)) for d, v in zip(dias, vals)]
    linha = " ".join(f"{a:.1f},{b:.1f}" for a, b in xy)
    area = f"{xy[0][0]:.1f},{H - mb} " + linha + f" {xy[-1][0]:.1f},{H - mb}"
    imin = vals.index(min(vals))
    pts = "".join(f'<circle cx="{a:.1f}" cy="{b:.1f}" r="{5 if i in (imin, len(xy) - 1) else 3.5}" '
                  f'fill="{"var(--vd)" if i == imin else "var(--acento)"}"><title>{data_br(p["data"])}: {reais(p["preco"])}</title></circle>'
                  for i, ((a, b), p) in enumerate(zip(xy, pontos)))
    rotulos = ""
    for i, cor, pref in ((imin, "var(--vd)", "menor "), (len(xy) - 1, "var(--acento)", "hoje ")):
        if pref == "hoje " and imin == len(xy) - 1:
            continue
        a, b = xy[i]
        b = b + 36 if pref == "menor " else b
        anc = "end" if a > W * .75 else ("start" if a < W * .25 else "middle")
        rotulos += (f'<text x="{a:.1f}" y="{b - 12:.1f}" fill="{cor}" font-size="18" font-weight="700" '
                    f'text-anchor="{anc}">{pref}{reais(vals[i])}</text>')
    eixo = "".join(
        f'<text x="{x(d):.1f}" y="{H - 8}" fill="currentColor" opacity=".6" font-size="14" text-anchor="{"start" if d == d0 else "end"}">'
        f'{MESES[date.fromisoformat(p["data"]).month - 1]} {date.fromisoformat(p["data"]).year}</text>'
        for d, p in ((dias[0], pontos[0]), (dias[-1], pontos[-1])))
    return (f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Histórico de preço">'
            f'<defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="var(--acento)" stop-opacity=".25"/>'
            f'<stop offset="1" stop-color="var(--acento)" stop-opacity="0"/></linearGradient></defs>'
            f'<line x1="{ml}" x2="{W - mr}" y1="{H - mb}" y2="{H - mb}" stroke="currentColor" stroke-opacity=".15"/>'
            f'<polygon points="{area}" fill="url(#g)"/>'
            f'<polyline points="{linha}" fill="none" stroke="var(--acento)" stroke-width="3" stroke-linejoin="round" stroke-linecap="round"/>'
            + pts + rotulos + eixo + "</svg>")


def gerar_analise(pg, dados, precos):
    esc = pg["escolha"]
    pid = esc["produto"]
    r = resumo_preco(pid, dados, precos)
    datas = "".join(
        f'<div class="data"><b>{(date.fromisoformat(d["data"]) - date.today()).days} dias</b>{e(d["nome"])} · {data_br(d["data"])}</div>'
        for d in pg.get("datas", []) if date.fromisoformat(d["data"]) >= date.today())
    alts = [a["produto"] for a in pg.get("alternativas", []) if a["produto"] in dados["produtos"]]
    para = "".join(f'<li><b>{e(dados["produtos"][a["produto"]]["nome"])}</b>: {e(a["para"])}</li>'
                   for a in pg.get("alternativas", []) if a["produto"] in dados["produtos"])
    corpo = f"""<section class="analise">
  <div class="analise-card">{cartao(pid, dados, precos)}</div>
  <div class="painel"><span class="selo">{ic("estrela", 14)}{e(esc.get('selo', 'Minha escolha'))}</span>
  <h1>{e(pg['titulo'])}</h1><p>{e(pg.get('resumo'))}</p>
  {f'<div class="grafico"><h3>Histórico de preço</h3>{grafico(r["pontos"])}</div>' if r and len(r["pontos"]) > 1 else ''}
  </div>
</section>
<section class="duas">
  <div class="painel"><h3>Por que eu escolhi</h3><ul class="lista pros">{''.join(f'<li>{e(x)}</li>' for x in esc.get('pros', []))}</ul></div>
  <div class="painel"><h3>Pontos fracos</h3><ul class="lista contras">{''.join(f'<li>{e(x)}</li>' for x in esc.get('contras', []))}</ul></div>
</section>
{f'<section class="painel"><h3>Quando comprar</h3><p>{e(pg["quando_comprar"])}</p><div class="datas">{datas}</div></section>' if pg.get('quando_comprar') else ''}
{f'<section class="painel"><h3>Pra quem ele não é</h3><ul class="lista">{para}</ul></section>' if para else ''}
{secao('ofertas', 'Alternativas', alts, dados, precos, sid='alternativas')}"""
    return pagina(f"{pg['titulo']} · Qual Eu Compro?", corpo, dados, pg.get("resumo", ""), f"/{pg['slug']}/")


# ---------- link curto (descrição do vídeo) ----------

def gerar_redirecionamento(pid, dados, precos):
    """Página do link curto: manda direto pro link de afiliado (meta refresh + JS, com botão de reserva)."""
    destino = link_produto(pid, dados, precos)
    nome = dados["produtos"][pid]["nome"]
    js = json.dumps(destino).replace("</", "<\\/")
    pj, lj = json.dumps(pid), json.dumps(lado_do_produto(pid, dados))
    return f"""<!doctype html>
<html lang="pt-BR"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex, nofollow"><meta name="referrer" content="no-referrer-when-downgrade">
<title>{e(nome)} · Mercado Livre</title>
<meta property="og:title" content="{e(nome)} · Qual Eu Compro?"><meta property="og:image" content="{e(imagem(pid, dados, precos))}">
<meta http-equiv="refresh" content="0;url={e(destino)}">
{MEDIR}
<script>try{{qec.ev('atalho',{{i:{pj},l:{lj}}},true)}}catch(e){{}}location.replace({js});</script>
<link rel="icon" href="/static/favicon.png">
<style>body{{margin:0;min-height:100vh;display:grid;place-items:center;background:#071026;color:#f2f2f2;
font:16px system-ui,sans-serif;text-align:center;padding:16px}}img{{width:96px;height:96px;border-radius:18px}}
a{{display:inline-block;margin-top:16px;background:#FFF300;color:#000;font-weight:700;padding:14px 22px;
border-radius:8px;text-decoration:none}}</style>
</head><body><div><img src="/static/avatar.webp" alt=""><p>Te levando pro <b>{e(nome)}</b> no Mercado Livre…</p>
<a href="{e(destino)}" rel="sponsored nofollow">Abrir no Mercado Livre</a></div></body></html>"""


def main():
    dados = ler_json(ARQ_PRODUTOS)
    precos = ler_json(ARQ_PRECOS)
    reservados = ({"static", "ofertas", "busca", "ir", "casa", "apple", "recomendados", "index.html", "404.html"} | {pg["slug"] for pg in dados["paginas"]}
                  | {c["id"] for c in dados["categorias"]})
    atalhos = {}
    for pid in dados["produtos"]:
        a = atalho(pid, dados)
        if not re.fullmatch(r"[a-z0-9-]+(/[a-z0-9-]+)?", a) or a in reservados or a in atalhos:
            raise SystemExit(f"ERRO: atalho inválido ou repetido para {pid}: {a!r}")
        atalhos[a] = pid
    if DIST.exists():
        shutil.rmtree(DIST)
    (DIST / "static").mkdir(parents=True)
    shutil.copytree(AQUI / "static", DIST / "static", dirs_exist_ok=True)

    busca = json_busca(dados, precos)
    VERSAO_BUSCA["v"] = hashlib.md5(busca.encode()).hexdigest()[:8]
    (DIST / "static" / "busca.json").write_text(busca, encoding="utf-8")
    arquivos = {"recomendados/index.html": gerar_recomendados(dados, precos)}
    for lado in lados(dados):
        pasta = raiz(lado).lstrip("/")
        arquivos[f"{pasta}index.html"] = gerar_home(dados, precos, lado)
        arquivos[f"{pasta}ofertas/index.html"] = gerar_ofertas(dados, precos, lado)
        arquivos[f"{pasta}busca/index.html"] = gerar_busca(dados, precos, lado)
    for c in dados["categorias"]:
        arquivos[url_cat(c).strip("/") + "/index.html"] = gerar_categoria(c, dados, precos)
    for pg in dados["paginas"]:
        arquivos[f"{pg['slug']}/index.html"] = gerar_analise(pg, dados, precos)
    for pid in dados["produtos"]:
        arquivos[f"ir/{pid}/index.html"] = arquivos[f"{atalho(pid, dados)}/index.html"] = gerar_redirecionamento(pid, dados, precos)
    arquivos["404.html"] = pagina("Página não encontrada", '<section class="painel erro"><h1>Ops, essa página não existe.</h1>'
                                  '<p><a class="bt" href="/">Voltar para o início</a></p></section>', dados)
    for nome, html in arquivos.items():
        (DIST / nome).parent.mkdir(parents=True, exist_ok=True)
        (DIST / nome).write_text(html, encoding="utf-8")

    base = dados["site"]["url"].rstrip("/")
    urls = ([base + raiz(l) + s for l in lados(dados) for s in ("", "ofertas/")] + [base + "/recomendados/"]
            + [base + url_cat(c) for c in dados["categorias"]]
            + [f"{base}/{pg['slug']}/" for pg in dados["paginas"]])
    (DIST / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
                                      + "".join(f"<url><loc>{u}</loc><lastmod>{date.today()}</lastmod></url>" for u in urls)
                                      + "</urlset>\n", encoding="utf-8")
    (DIST / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {base}/sitemap.xml\n", encoding="utf-8")
    if dados["site"].get("dominio"):
        (DIST / "CNAME").write_text(dados["site"]["dominio"] + "\n", encoding="utf-8")
    linhas = [f"{base}/{a}  ->  {dados['produtos'][pid]['nome']}"
              + ("" if dados["produtos"][pid].get("afiliado") else "   (SEM link de afiliado: vai pra busca)")
              for a, pid in atalhos.items()]
    (DIST / "links.txt").write_text("\n".join(linhas) + "\n", encoding="utf-8")
    print(f"site gerado em {DIST} ({len(arquivos)} páginas)\nLinks curtos para a descrição:\n  " + "\n  ".join(linhas))


if __name__ == "__main__":
    main()
