# Relatório diário do Censo QGIS Brasil

Na raiz do projeto, execute o comando abaixo sempre que quiser emitir um relatório com a base local mais recente.

```bash
python3 scripts/relatorios/gerar_relatorio.py
```

O gerador lê `arquivo_respostas/respostas_censo_2026.xlsx` e grava um PDF de seis páginas em `arquivo_respostas/relatorios/historico/`. O PDF usa o modelo da edição 1, versão 2, com logo oficial, capa ilustrada, gráficos e as mesmas seções. A próxima edição recebe o número seguinte mesmo quando há várias emissões no mesmo dia. Revisões arquivadas com sufixo `_vN` contam como a mesma edição.

## Atualizar a base

Exporte a planilha atual do Censo com as abas `respostas`, `arquivo` e `IBGE_Municipios`. Passe o caminho explícito em `--planilha` ou use `--mais-recente` para selecionar explicitamente a última exportação datada em `arquivo_respostas/` (caso `respostas_censo_2026.xlsx` não exista, o gerador não escolhe arquivos silenciosamente):

```bash
python3 scripts/relatorios/gerar_relatorio.py --planilha "arquivo_respostas/respostas_censo_2026-12-18 20:27:46.xlsx"
# ou selecionando explicitamente a exportação datada mais recente:
python3 scripts/relatorios/gerar_relatorio.py --mais-recente
```

## Idioma parametrizável (`pt-BR` e `en`)

Tanto o relatório diário quanto a prévia pública aceitam `--idioma pt-BR` (padrão) ou `--idioma en`, compartilhando exatamente a mesma apuração (`analise.py`), os mesmos gráficos e os nomes originais de municípios/instituições:

```bash
# Relatório diário em inglês mantendo o mesmo número de edição (ex.: ed04)
python3 scripts/relatorios/gerar_relatorio.py --mais-recente --idioma en --edicao 4

# Prévia pública em inglês (com editorial revisado em inglês)
python3 scripts/relatorios/gerar_previa_publica.py --mais-recente --idioma en --editorial caminho/editorial_en.json
```

A data de emissão e o horário do último envio aparecem separadamente. O gráfico e a tabela exibem até sete datas no fuso de Fortaleza. O acumulado inclui todos os envios com consentimento, inclusive os anteriores às datas exibidas. A comparação de ritmo usa duas janelas móveis de 24 horas encerradas no último envio. A projeção usa até sete dias completos.

## Incluir a revisão qualitativa

Os indicadores, a frequência de palavras e as cidades sugeridas são calculados a cada emissão. Para acrescentar sentimentos predominantes e citações anônimas já revisadas para publicação, guarde um JSON na área local `arquivo_respostas/relatorios/` e passe o caminho ao gerador.

```json
{
  "sentimentos": {
    "Positivo": "Texto revisado para a edição.",
    "Construtivo": "Texto revisado para a edição.",
    "Crítico": "Texto revisado para a edição."
  },
  "citacoes": ["Citação anônima revisada para publicação."]
}
```

```bash
python3 scripts/relatorios/gerar_relatorio.py --editorial arquivo_respostas/relatorios/editorial.json
```

O JSON é opcional. Os dois campos podem ser omitidos. Cada texto aceita até 240 caracteres e o PDF comporta até três citações. Revise a seção qualitativa antes de compartilhar o PDF.

## Reinstalar o ambiente

Em Linux, use Python 3.10+ e as fontes Lato e DejaVu Sans. No Ubuntu/Debian, os pacotes de fontes são `fonts-lato` e `fonts-dejavu-core`.

```bash
python3 -m venv scripts/relatorios/.venv
scripts/relatorios/.venv/bin/python -m pip install -r scripts/relatorios/requirements.txt
scripts/relatorios/.venv/bin/python scripts/relatorios/gerar_relatorio.py
```

Os arquivos de referência do layout ficam em `arquivo_respostas/artes_censo/`.

| Uso | Arquivo |
| --- | --- |
| Logo oficial | `logo_oficial_qgis_brasil.png` |
| Capa | `Gemini_Generated_Image_s9rag1s9rag1s9ra.jpeg` |
| Análise qualitativa | `Gemini_Generated_Image_odijmmodijmmodij.jpeg` |
| Resumo executivo | `Gemini_Generated_Image_4s339j4s339j4s33.jpeg` |

A pasta `arquivo_respostas/` fica fora do Git. Em outro computador, copie a planilha, as artes e o histórico para manter a continuidade das edições. Use `--historico` para emitir uma cópia de teste em outro diretório e `--help` para consultar as opções disponíveis.

## Prévia pública

Gere o PDF de divulgação a partir da mesma planilha e metodologia do relatório diário.

```bash
python3 scripts/relatorios/gerar_previa_publica.py
```

A saída padrão fica em `arquivo_respostas/relatorios/publicos/`, com o nome iniciado pela data do recorte. O gerador usa as marcas QGIS Brasil e OSGeo Brasil e ordena os rankings por frequência decrescente. A tabela de engajamento usa o percentual de interesse sobre a base válida de cada pergunta. Em caso de empate no valor exato, a ordem é alfabética.

O gerador aceita `--editorial CAMINHO.json` com três sínteses e três citações anônimas revisadas. Sem esse argumento, busca `editorial_previa_AAAA-MM-DD.json` junto ao script, pela data do último envio no recorte. Use o [editorial de 12/12/2026](editorial_previa_2026-12-12.json) como referência de formato. As citações precisam de revisão humana para remover qualquer detalhe que permita identificar quem respondeu.

O logo OSGeo Brasil vem de `scripts/apresentacoes/assets/osgeo_brasil.png`. Use `--logo-osgeo CAMINHO.png` para apontar outra versão. Use `--saida CAMINHO.pdf` para conferir um arquivo de teste ou gerar uma revisão com outro nome.
