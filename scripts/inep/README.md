# Scripts INEP — Ensino Superior (IES 2025)

Scripts para baixar e processar os microdados do Censo da Educação Superior do INEP. Por padrão, os microdados baixados e as saídas intermediárias ficam na área local `arquivo_respostas/dados_universidade/` (ignorada pelo Git).

## Dependências

```bash
python3 -m venv scripts/inep/.venv
scripts/inep/.venv/bin/python -m pip install -r scripts/inep/requirements.txt
```

## Scripts disponíveis

### 1. Download e consolidação federal (`baixar_dados_inep.py`)

Baixa o pacote `microdados_censo_educacao_superior_2025.zip` (reutilizando o ZIP local em `arquivo_respostas/dados_universidade/censo_2025/censo_2025.zip` se já existir) e exporta a lista consolidada de instituições públicas federais em `arquivo_respostas/dados_universidade/saida/`:

```bash
python3 scripts/inep/baixar_dados_inep.py
```

### 2. Espacialização da camada federal por sede (`gerar_ies_qgis_brasil.py`)

Filtra cursos relacionados a geotecnologias nas IES públicas federais e gera pontos municipais pela sede/reitoria:

```bash
python3 scripts/inep/gerar_ies_qgis_brasil.py --malha /caminho/para/BR_Municipios_2025.zip
```

> **Atenção**: `gerar_ies_qgis_brasil.py` corresponde à etapa anterior (apenas IES federais agrupadas por sede) e **não** reproduz a base pública completa de todas as redes e locais de oferta (`ies_qgis_por_cidade_todas_redes_2025.geojson`). Nunca sobrescreva o GeoJSON público da raiz com a saída deste script.
