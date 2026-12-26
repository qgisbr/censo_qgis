#!/usr/bin/env python3
"""Gera pontos municipais das IES federais com cursos de interesse para QGIS."""

import argparse
import json
from pathlib import Path
import re
import unicodedata
from zipfile import ZipFile

import pandas as pd


PROJETO = Path(__file__).resolve().parents[2]
PASTA = PROJETO / "arquivo_respostas" / "dados_universidade"
# Prefixos de palavras e expressões completas. SIG isolado evita falsos
# positivos em termos como "design". Ajuste o recorte conforme a análise.
CURSOS_QGIS = re.compile(
    r"\b(?:geo\w*|carto\w*|agrimens\w*|ambient\w*|topogra\w*|"
    r"sig|sensoriamento remoto|sistemas? de informacao|"
    r"ciencias? da terra|ciencias? espaciais)\b"
)


def normalizar(texto):
    sem_acentos = unicodedata.normalize("NFKD", str(texto))
    return "".join(c for c in sem_acentos if not unicodedata.combining(c)).casefold()


def codigos_municipais(coluna):
    """Padroniza o código para texto com sete dígitos antes da junção."""
    codigos = coluna.astype("string").str.strip().str.replace(r"\.0+$", "", regex=True)
    if not codigos.str.fullmatch(r"[0-9]{7}", na=False).all():
        raise ValueError("Há códigos municipais ausentes ou fora do padrão de sete dígitos.")
    return codigos


def ler_tabela_inep(pacote, tabela, colunas):
    nome = f"ces2025_microdados_tabela_{tabela}.csv"
    caminho, = [item for item in pacote.namelist() if Path(item).name.lower() == nome]
    with pacote.open(caminho) as arquivo:
        return pd.read_csv(arquivo, sep=";", encoding="utf-8-sig", usecols=colunas)


def agregar_instituicoes(csv, zip_inep):
    # O CSV publicado tem uma linha por IES. Usamos seus códigos para
    # delimitar o universo e consultamos as tabelas de 2025 para o detalhe.
    roster = pd.read_csv(
        csv, sep=None, engine="python", encoding="utf-8-sig", usecols=["codigo_ies"]
    )
    if roster.empty or roster["codigo_ies"].isna().any():
        raise ValueError("A lista de instituições está vazia ou contém código de IES ausente.")
    with ZipFile(zip_inep) as pacote:
        cadastro = ler_tabela_inep(pacote, "ies", [
            "CO_IES", "NO_IES", "SG_IES", "CO_MUNICIPIO_IES",
            "NO_MUNICIPIO_IES", "SG_UF_IES", "TP_CATEGORIA_ADMINISTRATIVA",
        ])
        cursos = ler_tabela_inep(pacote, "curso", [
            "CO_IES", "CO_CURSO", "NO_CURSO", "QT_CURSO", "QT_MATRICULA_TOTAL",
        ])

    ies = cadastro.loc[cadastro["CO_IES"].isin(roster["codigo_ies"])].copy()
    if set(ies["CO_IES"]) != set(roster["codigo_ies"]):
        raise ValueError("Há instituições do CSV ausentes no cadastro de IES do ZIP.")
    if not ies["TP_CATEGORIA_ADMINISTRATIVA"].eq(1).all():
        raise ValueError("O CSV contém instituições fora da categoria Pública Federal.")

    # QT_CURSO = 1 é o indicador do INEP que exclui Área Básica de Ingresso.
    # QT_MATRICULA_TOTAL é a contagem oficial de vínculos no curso.
    candidatos = cursos.loc[cursos["CO_IES"].isin(ies["CO_IES"]) & cursos["QT_CURSO"].eq(1)]
    relacionados = candidatos.loc[
        candidatos["NO_CURSO"].map(normalizar).str.contains(CURSOS_QGIS)
    ].copy()
    if relacionados.duplicated(["CO_IES", "CO_CURSO"]).any():
        raise ValueError("Há duplicatas de curso por IES na tabela do INEP.")
    if relacionados.empty:
        raise ValueError("Nenhum curso correspondeu ao filtro de palavras-chave.")

    por_ies = relacionados.groupby("CO_IES", as_index=False).agg(
        total_cursos_relacionados=("CO_CURSO", "nunique"),
        lista_cursos_relacionados=("NO_CURSO", lambda nomes: sorted(set(nomes), key=normalizar)),
        total_matriculas_relacionadas=("QT_MATRICULA_TOTAL", "sum"),
    )
    por_ies = por_ies.merge(ies, on="CO_IES", validate="one_to_one")
    por_ies["codigo_ibge"] = codigos_municipais(por_ies["CO_MUNICIPIO_IES"])
    return por_ies.sort_values(["codigo_ibge", "NO_IES", "CO_IES"])


def agregar_municipios(ies):
    # Agrupamento pelo município da sede/reitoria, conforme cadastro de IES.
    registros = []
    for codigo, grupo in ies.groupby("codigo_ibge"):
        detalhes = [
            {
                "codigo_ies": int(linha.CO_IES),
                "nome_ies": linha.NO_IES,
                "sigla": None if pd.isna(linha.SG_IES) else linha.SG_IES,
                "cursos": linha.lista_cursos_relacionados,
                "total_cursos_relacionados": int(linha.total_cursos_relacionados),
                "total_matriculas_relacionadas": int(linha.total_matriculas_relacionadas),
            }
            for linha in grupo.itertuples(index=False)
        ]
        registros.append({
            "codigo_ibge": codigo,
            "nome_municipio": grupo["NO_MUNICIPIO_IES"].iloc[0],
            "uf": grupo["SG_UF_IES"].iloc[0],
            "total_ies": len(grupo),
            "total_cursos_relacionados": int(grupo["total_cursos_relacionados"].sum()),
            "total_matriculas_relacionadas": int(grupo["total_matriculas_relacionadas"].sum()),
            "ies_detalhes": json.dumps(detalhes, ensure_ascii=False),
        })
    return pd.DataFrame(registros)


def espacializar(municipios, caminho_malha):
    import geopandas as gpd

    malha = gpd.read_file(caminho_malha)
    # A malha de download usa CD_MUN. A API de Malhas usa codarea.
    chave = "CD_MUN" if "CD_MUN" in malha.columns else "codarea"
    if chave not in malha.columns or malha.crs is None:
        raise ValueError("A malha precisa ter CD_MUN ou codarea e um CRS definido.")
    malha["codigo_ibge"] = codigos_municipais(malha[chave])
    selecao = malha.loc[
        malha["codigo_ibge"].isin(municipios["codigo_ibge"]), ["codigo_ibge", "geometry"]
    ].copy()
    faltantes = sorted(set(municipios["codigo_ibge"]) - set(selecao["codigo_ibge"]))
    if faltantes:
        raise ValueError(f"Municípios ausentes na malha do IBGE: {', '.join(faltantes)}")
    if not selecao.geom_type.isin(["Polygon", "MultiPolygon"]).all() or selecao.is_empty.any():
        raise ValueError("A malha deve conter polígonos municipais não vazios.")

    # Dissolve eventuais partes separadas de um mesmo município. Calcule
    # centroides em CRS métrico brasileiro e exporte em longitude/latitude.
    selecao = selecao.to_crs("EPSG:5880").dissolve(by="codigo_ibge", as_index=False)
    selecao.geometry = selecao.centroid
    pontos = selecao.to_crs("EPSG:4326")
    return pontos.merge(municipios, on="codigo_ibge", validate="one_to_one")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, default=PASTA / "saida/federais_2025.csv")
    parser.add_argument("--zip-inep", type=Path, default=PASTA / "censo_2025/censo_2025.zip")
    parser.add_argument("--malha", required=True, help="Malha IBGE em SHP, ZIP, GeoJSON ou URL")
    parser.add_argument("--saida", type=Path, default=PASTA / "saida/ies_qgis_brasil.geojson")
    args = parser.parse_args()

    ies = agregar_instituicoes(args.csv, args.zip_inep)
    municipios = agregar_municipios(ies)
    pontos = espacializar(municipios, args.malha)
    args.saida.parent.mkdir(parents=True, exist_ok=True)
    args.saida.write_text(
        pontos.to_json(drop_id=True, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(f"{len(ies)} IES, {len(pontos)} municípios, "
          f"{ies['total_cursos_relacionados'].sum()} cursos e "
          f"{ies['total_matriculas_relacionadas'].sum()} matrículas. Arquivo: {args.saida}")


if __name__ == "__main__":
    main()
