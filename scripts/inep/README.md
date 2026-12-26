# Scripts INEP — Ensino Superior (IES 2025)

Scripts para baixar e processar os microdados do Censo da Educação Superior do INEP. Por padrão, os microdados baixados e as saídas intermediárias ficam na área local `arquivo_respostas/dados_universidade/` (ignorada pelo Git).

## Dependências

```bash
python3 -m venv scripts/inep/.venv
scripts/inep/.venv/bin/python -m pip install -r scripts/inep/requirements.txt
```

## Dados curados versionados (`dados/`)

- [`dados/disciplinas_documentadas.json`](dados/disciplinas_documentadas.json): cursos com comprovação documental de disciplina relacionada a geotecnologias/QGIS utilizados pelo gerador INEP.
- [`dados/sites_institucionais.json`](dados/sites_institucionais.json): portais institucionais públicos das IES mapeadas.
- [`dados/evidencias_qgis.json`](dados/evidencias_qgis.json): registro expandido de evidências de uso do QGIS (separando `comprovado_documentalmente` e `relato_comunitario_em_verificacao`), conforme a metodologia em [`EVIDENCIAS_QGIS.md`](EVIDENCIAS_QGIS.md).

## Scripts disponíveis

### 0. Validação de evidências e priorização de divulgação territorial

Validar a base de evidências (esquema, códigos IBGE e proteção LGPD):

```bash
python3 scripts/inep/validar_evidencias.py
```

Gerar recorte priorizado e exportável (CSV com links diretos de convite `?mun=` e sites institucionais públicos) cruzando IES 2025 com a API ao vivo do Censo:

```bash
python3 scripts/inep/priorizar_divulgacao.py --api-censo --modalidade Presencial --max-respostas 2
```

### 1. Gerador reproduzível de todas as redes (`gerar_ies_todas_redes.py`)

Reproduz integralmente o contrato e os totais auditáveis da camada pública `ies_qgis_por_cidade_todas_redes_2025.geojson`, combinando as tabelas `curso`, `local_oferta` e `aluno` (nível de agregação 3) para todas as categorias administrativas, cursos em atividade (`1`) e em extinção (`3`), modalidades e evidências curriculares.

Com a malha municipal do IBGE (calculando pontos internos do maior componente em `EPSG:5880` e reaproveitando pontos históricos do Censo 2014 quando internos):

```bash
python3 scripts/inep/gerar_ies_todas_redes.py \
  --malha /caminho/para/BR_Municipios_2025.zip \
  --saida /tmp/ies_todas_redes_teste.geojson
```

Para auditar/regenerar atributos a partir dos microdados reutilizando as coordenadas já validadas (sem exigir `geopandas` nem nova malha):

```bash
python3 scripts/inep/gerar_ies_todas_redes.py \
  --coords-base ies_qgis_por_cidade_todas_redes_2025.geojson \
  --saida /tmp/ies_todas_redes_teste.geojson
```

Por segurança, `--saida` grava por padrão em `arquivo_respostas/dados_universidade/saida/ies_qgis_por_cidade_todas_redes_2025_gerado.geojson` e **nunca sobrescreve o arquivo público da raiz automaticamente**.

### 2. Download dos microdados (`baixar_dados_inep.py`)

Baixa `microdados_censo_educacao_superior_2025.zip` (reutilizando o ZIP local em `arquivo_respostas/dados_universidade/censo_2025/censo_2025.zip` se já existir) e exporta o recorte federal básico:

```bash
python3 scripts/inep/baixar_dados_inep.py
```

### 3. Script legado federal por sede (`gerar_ies_qgis_brasil.py`)

Mantido apenas como referência histórica da etapa inicial (IES públicas federais agrupadas pela sede/reitoria). **Não** usar sua saída para substituir `ies_qgis_por_cidade_todas_redes_2025.geojson`.
