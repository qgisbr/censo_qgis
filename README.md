# 🗺️ Censo de Usuários QGIS Brasil — Mapa Interativo em Tempo Real

[![Licença: CC BY-SA 4.0](https://img.shields.io/badge/Dados-CC%20BY--SA%204.0-589632.svg)](https://creativecommons.org/licenses/by-sa/4.0/)
[![Código: MIT](https://img.shields.io/badge/C%C3%B3digo-MIT-93b023.svg)](LICENSE)
[![Comunidade: QGIS Brasil](https://img.shields.io/badge/Comunidade-QGIS%20Brasil-2d5a12.svg)](https://br.qgis.org)

Repositório oficial do painel geográfico e pipeline de dados abertos do **Censo Nacional de Usuários QGIS Brasil**, iniciativa conduzida pela comunidade **QGIS Brasil** em cooperação institucional com a **ABrGeo (OSGeo Brasil)**.

O projeto coleta informações sobre o perfil, distribuição territorial e formas de uso do QGIS no país, processa e anonimiza as respostas em tempo real e exibe os resultados em um mapa interativo aberto à comunidade.

- [Abrir o mapa interativo do Censo](https://qgisbr.github.io/censo_qgis/index.html)
- [Responder ao Censo](https://tally.so/r/ArLEON)
- [Conhecer a comunidade QGIS Brasil](https://br.qgis.org)

## Funcionalidades

| Recurso | O que o painel oferece |
|---|---|
| Mapa de respostas | Círculos proporcionais, mapa de calor, densidade por UF e respostas por cidade. As camadas podem ser combinadas. |
| Navegação cartográfica | Busca por município (inclusive sem respostas), escolha do mapa base, geolocalização e limites do IBGE. Os limites municipais são ativados automaticamente acima do zoom 6, com controle manual. |
| Indicadores e filtros | Rankings de UFs e municípios, participação territorial, sistemas operacionais e áreas temáticas. O painel acompanha o recorte selecionado. |
| Metas do Censo | Acompanhamento das metas de respostas e de municípios alcançados, com referência à edição de 2014. |
| Ensino Superior (IES 2025) | Camada complementar carregada sob demanda com instituições, cursos, matrículas e portais institucionais. Inclui filtros por rede, situação do curso (`Em atividade` por padrão), modalidade e evidência curricular, além do relatório **IES × Censo** com exportação CSV. |
| Compartilhamento | Convites personalizados por município, UF ou Brasil, com atalhos para WhatsApp, LinkedIn e X. Links territoriais (`?uf=CE`, `?mun=2304400`) abrem o recorte correspondente no mapa. |
| Exportação | Dados nacionais agregados em CSV (UTF-8 com BOM, `;`) e GeoJSON, além do mapa e da legenda em PNG. |
| Histórico e privacidade | [Mapa da edição de 2014](https://qgisbr.github.io/censo_qgis/censo_2014.html) e [política de privacidade do Censo](https://qgisbr.github.io/censo_qgis/privacidade.html). |

## Como executar localmente

O painel é 100% estático (HTML, CSS e JavaScript nativos com MapLibre GL JS `4.7.1`), sem necessidade de etapa de build ou servidor de aplicação:

```bash
git clone https://github.com/qgisbr/censo_qgis.git
cd censo_qgis
python3 -m http.server 8000 --bind 127.0.0.1
```

Acesse [http://localhost:8000/index.html](http://localhost:8000/index.html), [http://localhost:8000/censo_2014.html](http://localhost:8000/censo_2014.html) e [http://localhost:8000/privacidade.html](http://localhost:8000/privacidade.html).

> **Segurança local**: vincule o servidor apenas a `127.0.0.1` caso mantenha planilhas privadas localmente em `arquivo_respostas/`.

### Testes de regressão

A suíte automatizada usa apenas fixtures sintéticas (sem planilhas privadas) e executa sem dependências externas extras via Node.js e Python:

```bash
bash tests/run_tests.sh
```

Consulte detalhes da cobertura em [`tests/README.md`](tests/README.md).

## Arquitetura e contratos de dados

```text
┌──────────────┐     ┌─────────────────────┐     ┌────────────────────────┐     ┌─────────────────────────┐
│   Tally.so   │ ──▶ │    Google Sheets    │ ──▶ │  Google Apps Script    │ ──▶ │   WebMap (MapLibre GL)  │
│ (Formulário) │     │ (Planilha Privada)  │     │ (API GeoJSON + LGPD)   │     │   GitHub Pages / Site   │
└──────────────┘     └─────────────────────┘     └────────────────────────┘     └─────────────────────────┘
```

1. O Tally recebe as respostas e as envia a uma planilha privada no Google Sheets.
2. O Google Apps Script processa os registros e disponibiliza contagens agregadas por município (código IBGE de 7 dígitos, coordenadas `EPSG:4326` em `[longitude, latitude]`) em uma API GeoJSON pública. O código de referência e o contrato completo estão documentados em [`scripts/apps-script/README.md`](scripts/apps-script/README.md).
3. O mapa publicado no GitHub Pages consulta a API periodicamente (a cada 2 minutos) e cruza os dados territoriais com as malhas oficiais do IBGE.

## Metodologia de Ensino Superior (INEP 2025)

A camada `ies_qgis_por_cidade_todas_redes_2025.geojson` é produzida a partir dos microdados oficiais do Censo da Educação Superior do INEP 2025 (`curso`, `local_oferta` e `aluno`, nível 3), combinados à malha municipal do IBGE 2025 em `EPSG:5880` (ponto interno no maior componente municipal, exportado em `EPSG:4326`).

- **Triagem vs. comprovação**: a seleção por nome de curso (`triagem_nome`) indica potencial relação com geotecnologias e **não** comprova uso efetivo do QGIS. Apenas registros com fonte pública verificável recebem classificação documental (`disciplina_documentada`).
- **Matrículas**: valores indisponíveis são preservados como `null` (nunca convertidos indevidamente em `0`), e totais parciais são sinalizados por `matriculas_completas=false`.
- **Reprodutibilidade e evidências**: veja o pipeline completo, o priorizador de divulgação territorial e a metodologia de registro de evidências em [`scripts/inep/README.md`](scripts/inep/README.md) e [`scripts/inep/EVIDENCIAS_QGIS.md`](scripts/inep/EVIDENCIAS_QGIS.md).

## Estrutura do repositório

- **Raiz**: arquivos públicos do painel web servidos pelo GitHub Pages (`index.html`, `ies.js`, `censo_2014.html`, `privacidade.html`, `obrigado.html` e bases GeoJSON agregadas).
- **[`scripts/`](scripts/README.md)**: códigos reproduzíveis de suporte — backend Google Apps Script (`scripts/apps-script/`), geração de relatórios em PT-BR e EN (`scripts/relatorios/`), apresentações institucionais (`scripts/apresentacoes/`) e processamento INEP / evidências / priorização (`scripts/inep/`).
- **[`tests/`](tests/README.md)**: testes automatizados de regressão com fixtures sintéticas.
- **`arquivo_respostas/`** *(privado, ignorado pelo Git)*: planilhas individuais, cruzamentos nominais, microdados brutos e PDFs gerados localmente, mantidos fora do repositório público em conformidade com a [política de privacidade](privacidade.html).

## Como replicar a experiência

Use o **Modelo de Pesquisa Territorial** para criar uma pesquisa por município voltada à sua comunidade, evento ou projeto. O repositório inclui uma demonstração com dados fictícios e tutoriais para definir a cobertura, gerar o formulário no Tally, georreferenciar as respostas com Google Sheets e Apps Script e publicar o mapa no GitHub Pages: [Acessar o repositório modelo](https://github.com/narceliodesa/censo-territorial-modelo).

## Contribuições

Contribuições da comunidade são bem-vindas por meio de Issues e Pull Requests:

- **Evidências de uso do QGIS em IES**: envie novas disciplinas, laboratórios e links institucionais públicos seguindo [`scripts/inep/EVIDENCIAS_QGIS.md`](scripts/inep/EVIDENCIAS_QGIS.md) e valide com `python3 scripts/inep/validar_evidencias.py`.
- **Código e documentação**: faça alterações incrementais, preserve a separação estrita entre dados públicos agregados e dados privados (nunca envie e-mails pessoais, planilhas ou chaves de API) e execute `bash tests/run_tests.sh` antes de abrir o Pull Request.

## Licenças e atribuições

- **Código-fonte**: licenciado sob a [Licença MIT](LICENSE).
- **Dados públicos agregados do Censo**: licenciados sob [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).
- **Fontes e mapas-base**: malhas territoriais, localidades e população do IBGE; microdados do Censo da Educação Superior do INEP; visualização com MapLibre GL JS e mapas-base Esri, OpenStreetMap e OpenTopoMap (respeitando as atribuições exibidas no mapa).
