#!/usr/bin/env python3
"""Gera a base GeoJSON municipal de IES (todas as redes e locais de oferta) a partir dos microdados do INEP."""

from __future__ import annotations

import argparse
import json
import re
import unicodedata
from pathlib import Path
from zipfile import ZipFile

import pandas as pd

ANO = 2025
PASTA_SCRIPT = Path(__file__).resolve().parent
PROJETO = PASTA_SCRIPT.parents[1]
PASTA_PRIVADA = PROJETO / "arquivo_respostas" / "dados_universidade"
PASTA_DADOS_PADRAO = (
    PASTA_PRIVADA / f"censo_{ANO}" / f"microdados_censo_educacao_superior_{ANO}" / "dados"
)
ZIP_INEP_PADRAO = PASTA_PRIVADA / f"censo_{ANO}" / f"censo_{ANO}.zip"

# Prefixos de palavras e expressões completas. "sig" isolado evita falsos positivos como "design".
CURSOS_QGIS = re.compile(
    r"\b(?:geo\w*|carto\w*|agrimens\w*|ambient\w*|topogra\w*|"
    r"sig|sensoriamento remoto|sistemas? de informacao|"
    r"ciencias? da terra|ciencias? espaciais)\b"
)

CATEGORIAS_INEP = {
    1: ("Pública federal", "Federal"),
    2: ("Pública estadual", "Estadual"),
    3: ("Pública municipal", "Municipal"),
    4: ("Privada com fins lucrativos", "Particular"),
    5: ("Privada sem fins lucrativos", "Particular"),
    7: ("Especial", "Especial"),
}

MODALIDADES_INEP = {
    1: "Presencial",
    2: "EaD",
    3: "Semipresencial",
}

SITUACOES_INEP = {
    1: "Em atividade",
    3: "Em extinção",
}


def normalizar(texto: str) -> str:
    sem_acentos = unicodedata.normalize("NFKD", str(texto))
    return "".join(c for c in sem_acentos if not unicodedata.combining(c)).casefold()


def padronizar_codigo_ibge(valor) -> str:
    texto = re.sub(r"\.0+$", "", str(valor).strip())
    if not re.fullmatch(r"[0-9]{7}", texto):
        raise ValueError(f"Código IBGE inválido (esperado 7 dígitos): {valor!r}")
    return texto


def _abrir_tabela(tabela: str, colunas: list[str], dados_dir: Path | None, zip_inep: Path | None, chunksize: int | None = None):
    nome = f"ces{ANO}_microdados_tabela_{tabela}.csv"
    if dados_dir is not None and (dados_dir / nome).is_file():
        return pd.read_csv(
            dados_dir / nome,
            sep=";",
            encoding="utf-8-sig",
            usecols=colunas,
            chunksize=chunksize,
            low_memory=False,
        )
    if zip_inep is not None and zip_inep.is_file():
        pacote = ZipFile(zip_inep)
        encontrados = [item for item in pacote.namelist() if Path(item).name.lower() == nome.lower()]
        if len(encontrados) != 1:
            pacote.close()
            raise FileNotFoundError(f"Esperava 1 arquivo {nome} no ZIP {zip_inep}, encontrei {len(encontrados)}.")
        arquivo = pacote.open(encontrados[0])
        if chunksize is None:
            try:
                return pd.read_csv(arquivo, sep=";", encoding="utf-8-sig", usecols=colunas, low_memory=False)
            finally:
                arquivo.close()
                pacote.close()
        # Mantém leitor em chunks e fecha ao esgotar
        def _iter_zip():
            try:
                yield from pd.read_csv(arquivo, sep=";", encoding="utf-8-sig", usecols=colunas, chunksize=chunksize, low_memory=False)
            finally:
                arquivo.close()
                pacote.close()
        return _iter_zip()
    raise FileNotFoundError(f"Tabela {nome} não encontrada em {dados_dir} nem em {zip_inep}.")


def carregar_disciplinas(caminho: Path | None) -> dict[int, dict]:
    if caminho is None or not caminho.is_file():
        return {}
    bruto = json.loads(caminho.read_text(encoding="utf-8"))
    return {int(k): v["disciplina_verificada"] for k, v in bruto.items() if v.get("disciplina_verificada")}


def carregar_sites(caminho: Path | None) -> dict[int, str]:
    if caminho is None or not caminho.is_file():
        return {}
    bruto = json.loads(caminho.read_text(encoding="utf-8"))
    return {int(k): v["site"] for k, v in bruto.items() if v.get("site")}


def selecionar_cursos(cursos_df: pd.DataFrame, disciplinas_doc: dict[int, dict]) -> pd.DataFrame:
    """Seleciona cursos em atividade (1) ou em extinção (3), QT_CURSO == 1, por nome ou disciplina documentada."""
    validos = cursos_df.loc[
        cursos_df["TP_SITUACAO"].isin(SITUACOES_INEP) & cursos_df["QT_CURSO"].eq(1)
    ].copy()
    eh_doc = validos["CO_CURSO"].isin(disciplinas_doc)
    eh_triagem = validos["NO_CURSO"].map(normalizar).str.contains(CURSOS_QGIS)
    selecao = validos.loc[eh_doc | eh_triagem].copy()
    if selecao.empty:
        raise ValueError("Nenhum curso correspondeu aos critérios de seleção.")
    if selecao["CO_CURSO"].duplicated().any():
        raise ValueError("Há códigos de curso duplicados na tabela de cursos do INEP.")
    selecao["criterio_inclusao"] = [
        "disciplina_documentada" if int(cid) in disciplinas_doc else "triagem_nome"
        for cid in selecao["CO_CURSO"]
    ]
    return selecao


def consolidar_ofertas_e_matriculas(
    cursos_sel: pd.DataFrame,
    dados_dir: Path | None,
    zip_inep: Path | None,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Une locais de oferta (local_oferta ∪ aluno nível 3) no Brasil e agrega matrículas preservando nulos."""
    codigos_alvo = set(cursos_sel["CO_CURSO"].astype(int))

    lo_chunks = []
    for chunk in _abrir_tabela(
        "local_oferta",
        ["CO_IES", "CO_CURSO", "CO_LOCAL_OFERTA", "CO_MUNICIPIO_LO", "NO_MUNICIPIO_LO", "SG_UF_LO", "IN_LO_EXTERIOR"],
        dados_dir,
        zip_inep,
        chunksize=250_000,
    ):
        filtro = (
            chunk["CO_CURSO"].isin(codigos_alvo)
            & chunk["IN_LO_EXTERIOR"].eq(0)
            & chunk["CO_MUNICIPIO_LO"].notna()
            & chunk["CO_LOCAL_OFERTA"].notna()
        )
        if filtro.any():
            lo_chunks.append(chunk.loc[filtro])
    lo_df = pd.concat(lo_chunks, ignore_index=True) if lo_chunks else pd.DataFrame()

    al_chunks = []
    for chunk in _abrir_tabela(
        "aluno",
        ["CO_IES", "CO_CURSO", "CO_LOCAL_OFERTA", "CO_MUNICIPIO_LO", "NO_MUNICIPIO_LO", "SG_UF_LO", "IN_LO_EXTERIOR", "TP_NIVEL_AGREGACAO", "QT_MAT"],
        dados_dir,
        zip_inep,
        chunksize=250_000,
    ):
        filtro = (
            chunk["CO_CURSO"].isin(codigos_alvo)
            & chunk["TP_NIVEL_AGREGACAO"].eq(3)
            & chunk["IN_LO_EXTERIOR"].eq(0)
            & chunk["CO_MUNICIPIO_LO"].notna()
            & chunk["CO_LOCAL_OFERTA"].notna()
        )
        if filtro.any():
            al_chunks.append(chunk.loc[filtro])
    al_df = pd.concat(al_chunks, ignore_index=True) if al_chunks else pd.DataFrame()

    chaves = ["CO_IES", "CO_CURSO", "CO_LOCAL_OFERTA", "CO_MUNICIPIO_LO"]
    base_locais = pd.concat(
        [lo_df[chaves + ["NO_MUNICIPIO_LO", "SG_UF_LO"]], al_df[chaves + ["NO_MUNICIPIO_LO", "SG_UF_LO"]]],
        ignore_index=True,
    ).drop_duplicates(subset=chaves)

    base_locais["cd_mun"] = base_locais["CO_MUNICIPIO_LO"].map(padronizar_codigo_ibge)
    municipios_meta = (
        base_locais[["cd_mun", "NO_MUNICIPIO_LO", "SG_UF_LO"]]
        .drop_duplicates(subset=["cd_mun"])
        .rename(columns={"NO_MUNICIPIO_LO": "nome_municipio", "SG_UF_LO": "uf"})
    )

    al_dedup = al_df[chaves + ["QT_MAT"]].drop_duplicates(subset=chaves)
    unido = base_locais[chaves + ["cd_mun"]].merge(al_dedup, on=chaves, how="left", validate="one_to_one")

    ofertas = unido.groupby(["cd_mun", "CO_IES", "CO_CURSO"], as_index=False).agg(
        total_locais_oferta=("CO_LOCAL_OFERTA", "nunique"),
        matriculas=("QT_MAT", lambda s: None if s.isna().all() else int(s.sum())),
        locais_sem_dado_matriculas=("QT_MAT", lambda s: int(s.isna().sum())),
    )
    ofertas["matriculas_completas"] = ofertas["locais_sem_dado_matriculas"].eq(0)
    return ofertas, municipios_meta


def resolver_coordenadas_malha(
    codigos_mun: list[str],
    caminho_malha: Path,
    caminho_historico: Path | None,
) -> tuple[dict[str, tuple[list[float], str]], dict]:
    """Calcula ponto interno no maior componente municipal em EPSG:5880, reaproveitando histórico quando contido."""
    import geopandas as gpd
    from shapely.geometry import Point

    malha = gpd.read_file(caminho_malha)
    chave = "CD_MUN" if "CD_MUN" in malha.columns else "codarea"
    if chave not in malha.columns or malha.crs is None:
        raise ValueError("A malha municipal precisa conter CD_MUN ou codarea e CRS definido.")
    malha["cd_mun"] = malha[chave].map(padronizar_codigo_ibge)
    selecao = malha.loc[malha["cd_mun"].isin(codigos_mun), ["cd_mun", "geometry"]].copy()
    faltantes = sorted(set(codigos_mun) - set(selecao["cd_mun"]))
    if faltantes:
        raise ValueError(f"Municípios ausentes na malha IBGE ({len(faltantes)}): {', '.join(faltantes[:10])}")

    metrica = selecao.to_crs("EPSG:5880").dissolve(by="cd_mun", as_index=False)

    # Carrega coordenadas históricas do Censo (WGS84 -> EPSG:5880) para reaproveitamento validado
    historico_pts: dict[str, tuple[float, float]] = {}
    if caminho_historico is not None and caminho_historico.is_file():
        hist = json.loads(caminho_historico.read_text(encoding="utf-8"))
        for feat in hist.get("features", []):
            cd = feat.get("properties", {}).get("cd_mun")
            coords = feat.get("geometry", {}).get("coordinates")
            if cd and isinstance(coords, list) and len(coords) >= 2:
                historico_pts[padronizar_codigo_ibge(cd)] = (float(coords[0]), float(coords[1]))

    hist_gdf = (
        gpd.GeoDataFrame(
            {"cd_mun": list(historico_pts.keys())},
            geometry=[Point(lon, lat) for lon, lat in historico_pts.values()],
            crs="EPSG:4326",
        ).to_crs("EPSG:5880").set_index("cd_mun")
        if historico_pts else None
    )

    pontos_wgs: dict[str, tuple[list[float], str]] = {}
    contagem_fonte = {"ibge_ponto_interno": 0, "censo_qgis_historico": 0}
    a_converter_ids = []
    a_converter_geoms = []

    for row in metrica.itertuples(index=False):
        geom = row.geometry
        maior = max(geom.geoms, key=lambda g: g.area) if geom.geom_type == "MultiPolygon" else geom
        usou_hist = False
        if hist_gdf is not None and row.cd_mun in hist_gdf.index:
            pt_hist = hist_gdf.loc[row.cd_mun, "geometry"]
            if maior.contains(pt_hist):
                lon, lat = historico_pts[row.cd_mun]
                pontos_wgs[row.cd_mun] = ([lon, lat], "censo_qgis_historico")
                contagem_fonte["censo_qgis_historico"] += 1
                usou_hist = True
        if not usou_hist:
            a_converter_ids.append(row.cd_mun)
            a_converter_geoms.append(maior.representative_point())
            contagem_fonte["ibge_ponto_interno"] += 1

    if a_converter_ids:
        conv = gpd.GeoSeries(a_converter_geoms, crs="EPSG:5880").to_crs("EPSG:4326")
        for cd, pt in zip(a_converter_ids, conv, strict=True):
            pontos_wgs[cd] = ([float(pt.x), float(pt.y)], "ibge_ponto_interno")

    meta_geo = {
        "fonte": "Censo QGIS histórico e Malha Municipal 2025 do IBGE",
        "arquivo": caminho_malha.name,
        "chave_camada": "cd_mun",
        "chave_malha": chave,
        "metodo": "Ponto histórico contido no maior componente municipal ou ponto interno calculado nesse componente em EPSG:5880",
        "crs_saida": "EPSG:4326",
        "ordem_coordenadas": ["longitude", "latitude"],
        "municipios_georreferenciados": len(pontos_wgs),
        "municipios_por_fonte": contagem_fonte,
    }
    return pontos_wgs, meta_geo


def resolver_coordenadas_base(
    codigos_mun: list[str],
    caminho_coords_base: Path,
) -> tuple[dict[str, tuple[list[float], str]], dict]:
    """Reaproveita coordenadas municipais previamente validadas em GeoJSON quando a malha não for passada."""
    base = json.loads(caminho_coords_base.read_text(encoding="utf-8"))
    mapa: dict[str, tuple[list[float], str]] = {}
    contagem: dict[str, int] = {}
    for feat in base.get("features", []):
        props = feat.get("properties", {})
        cd = props.get("cd_mun") or props.get("codigo_ibge")
        coords = feat.get("geometry", {}).get("coordinates")
        if cd and isinstance(coords, list) and len(coords) >= 2:
            cd_norm = padronizar_codigo_ibge(cd)
            fonte = props.get("fonte_coordenadas") or "base_coordenadas_validada"
            mapa[cd_norm] = ([float(coords[0]), float(coords[1])], fonte)
    faltantes = sorted(set(codigos_mun) - set(mapa))
    if faltantes:
        raise ValueError(f"Municípios ausentes na base de coordenadas ({len(faltantes)}): {', '.join(faltantes[:10])}")
    selecionados = {}
    for cd in codigos_mun:
        selecionados[cd] = mapa[cd]
        fonte = mapa[cd][1]
        contagem[fonte] = contagem.get(fonte, 0) + 1
    meta_geo = base.get("metadata", {}).get("georreferenciamento") or {
        "fonte": f"Coordenadas reutilizadas de {caminho_coords_base.name}",
        "crs_saida": "EPSG:4326",
        "ordem_coordenadas": ["longitude", "latitude"],
        "municipios_georreferenciados": len(selecionados),
        "municipios_por_fonte": contagem,
    }
    return selecionados, meta_geo


def montar_geojson(
    cursos_sel: pd.DataFrame,
    ofertas: pd.DataFrame,
    municipios_meta: pd.DataFrame,
    disciplinas_doc: dict[int, dict],
    sites: dict[int, str],
    coordenadas: dict[str, tuple[list[float], str]],
    meta_geo: dict,
) -> dict:
    """Monta FeatureCollection municipal compatível com ies.js."""
    cursos_idx = cursos_sel.set_index("CO_CURSO")
    muns_idx = municipios_meta.set_index("cd_mun")

    features = []
    ies_distintas: set[int] = set()
    ies_com_site: set[int] = set()
    cursos_distintos: set[int] = set()
    cursos_doc_distintos: set[int] = set()
    total_ofertas = 0
    total_matriculas_conhecidas = 0

    for cd_mun, grupo_mun in ofertas.groupby("cd_mun", sort=True):
        coords, fonte_coord = coordenadas[cd_mun]
        mun_info = muns_idx.loc[cd_mun]

        ies_lista = []
        mun_mat_valores = []
        mun_sem_dado = 0
        mun_cursos_doc = 0
        mun_cursos_total = 0

        for co_ies, grupo_ies in grupo_mun.groupby("CO_IES", sort=True):
            co_ies_int = int(co_ies)
            ies_distintas.add(co_ies_int)
            site = sites.get(co_ies_int)
            if site:
                ies_com_site.add(co_ies_int)

            primeiro_curso = cursos_idx.loc[int(grupo_ies["CO_CURSO"].iloc[0])]
            cat_cod = int(primeiro_curso["TP_CATEGORIA_ADMINISTRATIVA"])
            cat_nome, rede = CATEGORIAS_INEP.get(cat_cod, ("Outra", "Outras"))
            sigla = None if pd.isna(primeiro_curso["SG_IES"]) else str(primeiro_curso["SG_IES"]).strip() or None

            cursos_det = []
            ies_mat_valores = []
            ies_sem_dado = 0

            for row in grupo_ies.sort_values("CO_CURSO").itertuples(index=False):
                co_curso_int = int(row.CO_CURSO)
                cinfo = cursos_idx.loc[co_curso_int]
                cursos_distintos.add(co_curso_int)
                total_ofertas += 1
                mun_cursos_total += 1

                disc = disciplinas_doc.get(co_curso_int)
                if disc:
                    cursos_doc_distintos.add(co_curso_int)
                    mun_cursos_doc += 1

                mat = None if pd.isna(row.matriculas) else int(row.matriculas)
                if mat is not None:
                    ies_mat_valores.append(mat)
                    mun_mat_valores.append(mat)
                    total_matriculas_conhecidas += mat

                sem_dado = int(row.locais_sem_dado_matriculas)
                ies_sem_dado += sem_dado
                mun_sem_dado += sem_dado

                cursos_det.append({
                    "codigo_curso": co_curso_int,
                    "nome_curso": str(cinfo["NO_CURSO"]),
                    "modalidade": MODALIDADES_INEP.get(int(cinfo["TP_MODALIDADE_ENSINO"]), "Outra"),
                    "criterio_inclusao": str(cinfo["criterio_inclusao"]),
                    "disciplina_verificada": disc,
                    "total_locais_oferta": int(row.total_locais_oferta),
                    "matriculas": mat,
                    "matriculas_completas": bool(row.matriculas_completas),
                    "locais_sem_dado_matriculas": sem_dado,
                    "codigo_situacao_inep": int(cinfo["TP_SITUACAO"]),
                })

            ies_lista.append({
                "codigo_ies": co_ies_int,
                "nome_ies": str(primeiro_curso["NO_IES"]),
                "sigla": sigla,
                "codigo_categoria_inep": cat_cod,
                "categoria_administrativa": cat_nome,
                "rede_ensino": rede,
                "site": site,
                "total_cursos_relacionados": len(cursos_det),
                "matriculas": sum(ies_mat_valores) if ies_mat_valores else None,
                "matriculas_completas": ies_sem_dado == 0,
                "locais_sem_dado_matriculas": ies_sem_dado,
                "cursos": cursos_det,
            })

        ies_lista.sort(key=lambda item: (normalizar(item["nome_ies"]), item["codigo_ies"]))
        features.append({
            "type": "Feature",
            "geometry": {
                "type": "Point",
                "coordinates": coords,
            },
            "properties": {
                "codigo_ibge": cd_mun,
                "cd_mun": cd_mun,
                "nome_municipio": str(mun_info["nome_municipio"]),
                "uf": str(mun_info["uf"]),
                "total_ies": len(ies_lista),
                "total_cursos_com_disciplina_documentada": mun_cursos_doc,
                "total_cursos_relacionados": mun_cursos_total,
                "total_matriculas_relacionadas": sum(mun_mat_valores) if mun_mat_valores else None,
                "matriculas_completas": mun_sem_dado == 0,
                "locais_sem_dado_matriculas": mun_sem_dado,
                "ies_detalhes": json.dumps(ies_lista, ensure_ascii=False),
                "fonte_coordenadas": fonte_coord,
            },
        })

    return {
        "type": "FeatureCollection",
        "metadata": {
            "ano": ANO,
            "criterio": (
                "Todas as categorias administrativas do INEP. Cursos em atividade ou em extinção, "
                "selecionados pelo nome ou por disciplina documentada. Triagem pelo nome indica candidato; "
                "somente disciplina_documentada indica fonte curricular ou institucional consultada. "
                "A verificação documental é parcial."
            ),
            "fontes": [
                f"INEP, Censo da Educação Superior {ANO}, tabelas cursos, local de oferta e aluno (nível 3)",
                f"IBGE, malha municipal {ANO}",
                "Portais institucionais públicos",
            ],
            "geometria": (
                "Ponto municipal em WGS 84. Coordenada histórica do Censo QGIS quando situada no maior "
                "componente do município; nos demais casos, ponto interno desse componente da malha do IBGE 2025."
            ),
            "georreferenciamento": meta_geo,
            "matriculas": (
                "Vínculos locais de matrícula, inclusive os de concluintes segundo o indicador do INEP. "
                "Null indica ausência de contagem disponível. Totais parciais são sinalizados por matriculas_completas=false."
            ),
            "situacao_curso_inep": {str(k): v for k, v in SITUACOES_INEP.items()},
            "total_municipios": len(features),
            "total_ies_distintas": len(ies_distintas),
            "total_cursos_distintos": len(cursos_distintos),
            "total_ofertas_curso_municipio": total_ofertas,
            "total_matriculas_conhecidas": total_matriculas_conhecidas,
            "total_ies_com_site": len(ies_com_site),
            "total_cursos_distintos_com_disciplina_documentada": len(cursos_doc_distintos),
        },
        "features": features,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dados-inep", type=Path, default=PASTA_DADOS_PADRAO,
                        help="Diretório com os CSVs extraídos do Censo da Educação Superior 2025")
    parser.add_argument("--zip-inep", type=Path, default=ZIP_INEP_PADRAO,
                        help="ZIP oficial dos microdados INEP (usado se --dados-inep não existir)")
    parser.add_argument("--disciplinas", type=Path, default=PASTA_SCRIPT / "dados" / "disciplinas_documentadas.json",
                        help="JSON de cursos com disciplina documentada")
    parser.add_argument("--sites", type=Path, default=PASTA_SCRIPT / "dados" / "sites_institucionais.json",
                        help="JSON de sites institucionais das IES")
    parser.add_argument("--malha", type=Path,
                        help="Malha municipal IBGE (BR_Municipios_2025.zip / SHP / GeoJSON) para gerar pontos internos em EPSG:5880")
    parser.add_argument("--historico", type=Path, default=PROJETO / "censo_qgis_brasil_historico.geojson",
                        help="GeoJSON histórico do Censo 2014 para reaproveitamento validado de coordenadas")
    parser.add_argument("--coords-base", type=Path,
                        help="GeoJSON municipal com coordenadas já validadas (alternativa quando --malha não for informada)")
    parser.add_argument("--saida", type=Path,
                        default=PASTA_PRIVADA / "saida" / f"ies_qgis_por_cidade_todas_redes_{ANO}_gerado.geojson",
                        help="Caminho do GeoJSON de saída (não sobrescreve a raiz pública por padrão)")
    args = parser.parse_args()

    if not args.malha and not args.coords_base:
        parser.error("Informe --malha (recomendado para recálculo geográfico em EPSG:5880) ou --coords-base.")

    disciplinas_doc = carregar_disciplinas(args.disciplinas)
    sites = carregar_sites(args.sites)

    cursos_df = _abrir_tabela(
        "curso",
        ["CO_IES", "NO_IES", "SG_IES", "TP_CATEGORIA_ADMINISTRATIVA", "CO_CURSO", "NO_CURSO", "TP_MODALIDADE_ENSINO", "TP_SITUACAO", "QT_CURSO"],
        args.dados_inep,
        args.zip_inep,
    )
    cursos_sel = selecionar_cursos(cursos_df, disciplinas_doc)
    ofertas, municipios_meta = consolidar_ofertas_e_matriculas(cursos_sel, args.dados_inep, args.zip_inep)

    codigos = sorted(ofertas["cd_mun"].unique().tolist())
    if args.malha:
        coordenadas, meta_geo = resolver_coordenadas_malha(codigos, args.malha, args.historico)
    else:
        coordenadas, meta_geo = resolver_coordenadas_base(codigos, args.coords_base)

    geojson = montar_geojson(cursos_sel, ofertas, municipios_meta, disciplinas_doc, sites, coordenadas, meta_geo)
    args.saida.parent.mkdir(parents=True, exist_ok=True)
    args.saida.write_text(json.dumps(geojson, ensure_ascii=False) + "\n", encoding="utf-8")

    m = geojson["metadata"]
    print(
        f"[OK] {m['total_municipios']} municípios, {m['total_ies_distintas']} IES ({m['total_ies_com_site']} com site), "
        f"{m['total_cursos_distintos']} cursos ({m['total_cursos_distintos_com_disciplina_documentada']} documentados), "
        f"{m['total_ofertas_curso_municipio']} ofertas e {m['total_matriculas_conhecidas']} matrículas conhecidas.\n"
        f"Arquivo gerado: {args.saida}"
    )


if __name__ == "__main__":
    main()
