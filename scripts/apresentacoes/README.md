# Apresentações institucionais do Censo QGIS Brasil

Quando for solicitada uma nova apresentação, emita o PDF a partir da planilha atual. Na raiz do projeto, execute:

```bash
python3 scripts/apresentacoes/gerar_apresentacao.py
```

O gerador usa `arquivo_respostas/respostas_censo_2026.xlsx`, a mesma apuração dos [relatórios diários](../relatorios/README.md) e o modelo visual dos [15 slides](roteiro_censo_qgis_brasil_v1.md). O PDF é gravado em `arquivo_respostas/apresentacoes/geradas/` com versão sequencial. A emissão acrescenta os dados do recorte ao [changelog](historico/changelog_apresentacoes.md).

Para incluir contexto na capa, use os campos do evento. Se forem omitidos, o PDF usa a capa institucional e a data do recorte.

```bash
python3 scripts/apresentacoes/gerar_apresentacao.py \
  --planilha arquivo_respostas/respostas_censo_2026.xlsx \
  --evento "Nome do encontro" --data-evento 2026-12-15 \
  --apresentador "Nome de quem apresenta"
```

Para outra edição, use `--editorial arquivo_respostas/apresentacoes/editorial.json` com as chaves `sentimentos` e `citacoes` descritas no guia dos relatórios. Prefira textos curtos para projeção. Os comentários revisados da v1 só são reutilizados automaticamente quando a planilha é idêntica à base original. Todas as edições mantêm a sequência de 15 slides.

Use `--saida CAMINHO.pdf` para conferir o resultado em outro diretório. Essa opção gera uma cópia avulsa e deixa a numeração oficial fora da emissão de teste.

## Ambiente e fontes

- Linux e Python 3.10 ou mais recente. Use as dependências de [scripts/relatorios/requirements.txt](../relatorios/requirements.txt).
- Instale Montserrat, Open Sans e Font Awesome 4. O gerador busca as fontes no diretório do usuário e nos diretórios de fontes do sistema. Os nomes esperados são `Montserrat-Bold.ttf`, `Montserrat-SemiBold.ttf`, `OpenSans-Regular.ttf`, `OpenSans-Semibold.ttf` e `fontawesome-webfont.ttf`.
- O logo QGIS Brasil vem de `arquivo_respostas/artes_censo/logo_oficial_qgis_brasil.png`. A marca do capítulo OSGeo Brasil deriva do [SVG oficial](https://osgeobrasil.org.br/images/OSGEO_Brasil.svg).
- O mapa usa as 27 UFs da [malha territorial do IBGE de 2025](https://www.ibge.gov.br/geociencias/organizacao-do-territorio/malhas-territoriais/15774-malhas.html), simplificada para projeção em slides. O arquivo em `assets/` preserva as siglas utilizadas para unir a malha às contagens.
