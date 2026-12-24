# matheusqec.com.br — site do canal "Qual Eu Compro?"

Vitrine com ~840 produtos (celulares, TVs, notebooks, tablets, vestíveis, videogames e achados gerais). Cada botão
**Comprar** abre o link de afiliado (meli.la) do Matheus. O site não tem cadastro. Visitas e cliques são contados de forma anônima (`site/static/medir*.js`) e só aparecem no painel privado, na pasta `painel-sites` do computador do Matheus (fora deste repositório).

## Como os preços se atualizam (segurança)

O robô roda **no computador do Matheus**, não no servidor:

1. dois cliques em **`ATUALIZAR PRECOS.bat`** (ou `python robo/rodar_local.py`);
2. ele consulta os preços pela **API oficial do Mercado Livre** com a chave que fica em `.segredos/ml.json`
   (pasta fora do Git: nunca vai para o GitHub nem para o site);
3. roda os testes, gera o site e envia **só a lista de preços** para o GitHub;
4. o GitHub publica o site (`.github/workflows/diario.yml`), sem nenhuma senha ou chave guardada lá.

Se alguém invadir o site ou o GitHub, não acha acesso nenhum à conta do Mercado Livre.

**Agendado:** o Agendador de Tarefas do Windows roda `robo/agendado.bat` **todo dia às 12h** (tarefa "Qual Eu Compro -
precos"; se o PC estiver desligado, roda quando ligar). O resultado da última rodada fica em `robo/ultimo_log.txt`.

**Limite da API:** produtos de catálogo (`/p/MLB...`) são lidos pela API. Anúncios fora do catálogo (`/up/...`, ~50)
o ML não deixa ler: o site mostra o último preço por até **3 dias** e depois troca por "Ver preço no Mercado Livre".

## Botão Comprar nunca cai em página vazia

O meli.la aponta para a página de catálogo do produto. Quando ela fica sem vendedor principal, o ML mostra
"Este perfil ainda está vazio". `robo/conferir_links.py` (roda junto com o robô: novos + marcados todo dia, todos às
segundas) marca esses produtos com `afiliado_errado`; o botão então vai para a página do produto no ML (ou a busca,
se esgotado) com a tag de afiliado. Quando o vendedor volta, a marca sai sozinha.

## Fitinha de desconto (regras anti-desconto-falso)

`desconto_real` em `robo/comum.py`: só aparece se o preço de hoje estiver **5% ou mais abaixo da mediana dos últimos
30 dias** do nosso próprio histórico, com **7+ dias e 3+ leituras**. Queda acima de **60%** é tratada como anúncio
suspeito (sem fitinha). O "de R$ X por R$ Y" dos anúncios do ML é ignorado.

Produtos entram no catálogo só se o anúncio tiver **50+ vendas** (ou for loja oficial) e nota 4+.

## Quando sai vídeo novo

O Claude adiciona em `dados/produtos.json` os produtos do vídeo (`afiliado` = link meli.la, `videos` = id do vídeo)
e o vídeo em `videos`. Produtos com vídeo ganham a ⭐ "Recomendação do canal".

## Três lados: Tech, Casa e Apple
- **Tech** = `matheusqec.com.br`. **Casa** = `matheusqec.com.br/casa`. **Apple** = `matheusqec.com.br/apple`. Cada canal
  divulga o seu endereço; não existe botão para trocar de lado.
- O lado do produto vem da categoria (`"lado"` em `categorias`). Produto do Tech que também aparece na Apple leva
  `"apple": "<id da categoria Apple>"` e `"nome_apple"`.
- Só na Apple: `preco_apple` = preço oficial na loja da Apple (**digitado à mão, o robô não atualiza**; conferir quando a
  Apple mudar a tabela) e `ordem_apple` = ordem na lista. A categoria do iPad é `ipads` porque `/ipad` é link curto.
- **Banners**: `site/banners.json`. Todo dia o site mostra os 4 primeiros em queda. Produto novo na lista: rodar
  `python site/recortes.py` (tira o fundo da foto). Ícones das categorias: `site/icones.py`.
- Vídeo do Casa: em `videos`, `"lado": "casa"` + `"aba"`. Na descrição dos vídeos do Casa o link é `https://matheusqec.com.br/casa`.

## Configuração (uma vez só)

| # | O quê | Onde |
|---|---|---|
| 1 | Registrar **matheusqec.com.br** | registro.br |
| 2 | Criar conta no GitHub; o Claude cria o repositório, envia o site e liga o domínio | github.com |
| 3 | Criar o app de desenvolvedor no ML (Redirect URI `https://matheusqec.com.br/`) e rodar `python robo/autorizar_ml.py` (salva a chave em `.segredos/`) | developers.mercadolivre.com.br |

## Testar no computador

```
python site/servir.py                     # site em http://localhost:8010 (sem cache)
python testes/teste.py                    # testes com dados simulados (também rodam antes de publicar)
python site/build.py                      # gera site/dist
```

## Motion de divulgação

`motion/index.html` (animação controlada pelo tempo, com "câmera" de zoom/pan) + `node motion/gravar.js`
→ `motion/motion_site.mp4` (1080p, 60 fps, 21,5 s) e `motion/eventos.json` (tempos dos sons).
`python motion/audio.py` monta a trilha (música lo-fi do canal + pops, teclas, clique, ding e whooshes, -16 LUFS)
→ `motion/motion_site_com_som.mp4`. `node motion/gravar.js previa 5 12` gera só alguns quadros para conferir.
