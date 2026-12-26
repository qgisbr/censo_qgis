#!/usr/bin/env python3
"""Prioriza municípios para divulgação territorial cruzando IES (INEP 2025), Censo QGIS e evidências curriculares."""

from __future__ import annotations

import argparse
import csv
import json
import re
import urllib.request
from pathlib import Path

PASTA_SCRIPT = Path(__file__).resolve().parent
PROJETO = PASTA_SCRIPT.parents[1]
IES_PADRAO = PROJETO / "ies_qgis_por_cidade_todas_redes_2025.geojson"
EVIDENCIAS_PADRAO = PASTA_SCRIPT / "dados" / "evidencias_qgis.json"
SAIDA_PADRAO = (
    PROJETO / "arquivo_respostas" / "dados_universidade" / "saida" / "priorizacao_divulgacao_ies_censo.csv"
)
URL_BASE_MAPA = "https://qgisbr.github.io/censo_qgis/index.html"
PADRAO_URL_HTTP = re.compile(r"^https?://[^\s@]+$", re.IGNORECASE)
PADRAO_FORMULA = re.compile(r"^[\s]*[=+\-@]")


def _extrair_api_url_index() -> str:
    html = (PROJETO / "index.html").read_text(encoding="utf-8")
    m = re.search(r"const API_URL = '([^']+)'", html)
    if not m:
        raise RuntimeError("Não foi possível localizar API_URL em index.html.")
    return m.group(1)


def carregar_censo(censo_json: Path | None, usar_api: bool) -> dict[str, int]:
    if censo_json is not None:
        dados = json.loads(censo_json.read_text(encoding="utf-8"))
    elif usar_api:
        url = _extrair_api_url_index()
        with urllib.request.urlopen(url, timeout=30) as resp:
            dados = json.loads(resp.read().decode("utf-8"))
    else:
        raise ValueError("Informe --censo-json CAMINHO.json ou --api-censo.")
    if dados.get("type") != "FeatureCollection" or not isinstance(dados.get("features"), list):
        raise ValueError("GeoJSON do Censo inválido.")
    return {
        str(f["properties"]["cd_mun"]).strip().zfill(7): int(f["properties"].get("total_usuarios") or 0)
        for f in dados["features"]
        if f.get("properties", {}).get("cd_mun")
    }


def carregar_evidencias_por_municipio(caminho: Path | None) -> dict[str, list[dict]]:
    if caminho is None or not caminho.is_file():
        return {}
    dados = json.loads(caminho.read_text(encoding="utf-8"))
    por_mun: dict[str, list[dict]] = {}
    for reg in dados.get("registros", []):
        cd = str(reg.get("codigo_ibge", "")).strip()
        if cd:
            por_mun.setdefault(cd, []).append(reg)
    return por_mun


def sanitizar_celula_csv(valor) -> str:
    if valor is None:
        return ""
    texto = str(valor)
    if isinstance(valor, str) and PADRAO_FORMULA.match(texto):
        return "'" + texto
    return texto


def calcular_priorizacao(
    ies_geojson: dict,
    respostas_por_mun: dict[str, int],
    evidencias_por_mun: dict[str, list[dict]] | None = None,
    *,
    uf: str = "",
    rede: str = "",
    modalidade: str = "",
    situacao: int | None = 1,
    max_respostas: int | None = 2,
) -> list[dict]:
    """
    Calcula pontuação transparente de priorização territorial (critérios somativos):
    - +40: município sem nenhuma resposta no Censo (0 respostas)
    - +20: município com baixa participação (1 a 2 respostas)
    - +25: oferta Presencial relacionada a geotecnologias
    - +20: ao menos 1 curso com disciplina comprovada documentalmente
    - +10: relato comunitário de uso de QGIS em verificação no município
    - +15: presença de IES Pública Federal ou Estadual
    - +5 por IES adicional (limitado a +15)
    - +10: matrículas conhecidas >= 100 (ou +5 se > 0)
    """
    evidencias_por_mun = evidencias_por_mun or {}
    uf_norm = uf.strip().upper()
    rede_norm = rede.strip().casefold()
    mod_norm = modalidade.strip().casefold()

    linhas: list[dict] = []
    for feat in ies_geojson.get("features", []):
        props = feat.get("properties", {})
        cd_mun = str(props.get("cd_mun") or props.get("codigo_ibge") or "").strip()
        uf_mun = str(props.get("uf") or "").strip().upper()
        nm_mun = str(props.get("nome_municipio") or props.get("nm_mun") or "").strip()
        if not cd_mun or (uf_norm and uf_mun != uf_norm):
            continue

        respostas = respostas_por_mun.get(cd_mun, 0)
        if max_respostas is not None and respostas > max_respostas:
            continue

        bruto_det = props.get("ies_detalhes")
        instituicoes = json.loads(bruto_det) if isinstance(bruto_det, str) else (bruto_det or [])

        ies_filtradas = []
        redes_set: set[str] = set()
        sites_publicos: list[str] = []
        cursos_presenciais = 0
        cursos_documentados = 0
        mat_valores: list[int] = []
        matriculas_completas = True

        for ies in instituicoes:
            rede_ies = str(ies.get("rede_ensino") or "Outras")
            if rede_norm and rede_ies.casefold() != rede_norm:
                continue
            cursos_validos = []
            for c in ies.get("cursos", []):
                if situacao is not None and c.get("codigo_situacao_inep") != situacao:
                    continue
                if mod_norm and str(c.get("modalidade") or "").casefold() != mod_norm:
                    continue
                cursos_validos.append(c)
            if not cursos_validos:
                continue

            ies_filtradas.append(ies)
            redes_set.add(rede_ies)
            site = ies.get("site")
            if isinstance(site, str) and PADRAO_URL_HTTP.match(site.strip()):
                sigla = ies.get("sigla") or ies.get("nome_ies")
                rotulo = f"{sigla} ({site.strip()})"
                if rotulo not in sites_publicos:
                    sites_publicos.append(rotulo)

            for c in cursos_validos:
                if str(c.get("modalidade") or "").casefold() == "presencial":
                    cursos_presenciais += 1
                if c.get("disciplina_verificada"):
                    cursos_documentados += 1
                m = c.get("matriculas")
                if m is None:
                    matriculas_completas = False
                else:
                    mat_valores.append(int(m))
                if c.get("matriculas_completas") is False:
                    matriculas_completas = False

        if not ies_filtradas:
            continue

        ev_mun = evidencias_por_mun.get(cd_mun, [])
        tem_relato_comunitario = any(
            r.get("status_evidencia") == "relato_comunitario_em_verificacao" for r in ev_mun
        )
        total_mat = sum(mat_valores) if mat_valores else None

        score = 0
        motivos: list[str] = []
        if respostas == 0:
            score += 40
            faixa = "Sem resposta (0)"
            motivos.append("sem resposta no Censo (+40)")
        elif respostas <= 2:
            score += 20
            faixa = f"Baixa participação ({respostas})"
            motivos.append(f"baixa participação: {respostas} resp. (+20)")
        else:
            faixa = f"Com participação ({respostas})"

        if cursos_presenciais > 0:
            score += 25
            motivos.append(f"{cursos_presenciais} oferta(s) presencial(is) (+25)")
        if cursos_documentados > 0:
            score += 20
            motivos.append(f"{cursos_documentados} disciplina(s) comprovada(s) (+20)")
        if tem_relato_comunitario:
            score += 10
            motivos.append("relato comunitário de QGIS em verificação (+10)")
        if any(r in {"Federal", "Estadual"} for r in redes_set):
            score += 15
            motivos.append("presença de rede pública federal/estadual (+15)")

        bonus_ies = min(15, max(0, len(ies_filtradas) - 1) * 5)
        if bonus_ies:
            score += bonus_ies
            motivos.append(f"{len(ies_filtradas)} IES (+{bonus_ies})")

        if total_mat is not None:
            if total_mat >= 100:
                score += 10
                motivos.append(f"{total_mat} matrículas conhecidas (+10)")
            elif total_mat > 0:
                score += 5
                motivos.append(f"{total_mat} matrículas conhecidas (+5)")

        linhas.append({
            "score_prioridade": score,
            "cd_mun": cd_mun,
            "nm_mun": nm_mun,
            "uf": uf_mun,
            "respostas_censo": respostas,
            "faixa_cobertura": faixa,
            "redes": ", ".join(sorted(redes_set)),
            "total_ies": len(ies_filtradas),
            "cursos_presenciais": cursos_presenciais,
            "cursos_documentados": cursos_documentados,
            "total_matriculas": total_mat,
            "matriculas_completas": matriculas_completas,
            "sites_institucionais": " | ".join(sites_publicos),
            "link_convite_mapa": f"{URL_BASE_MAPA}?mun={cd_mun}",
            "justificativa": "; ".join(motivos),
        })

    linhas.sort(
        key=lambda r: (
            -r["score_prioridade"],
            r["respostas_censo"],
            -(r["cursos_presenciais"]),
            -(r["total_matriculas"] if r["total_matriculas"] is not None else -1),
            r["uf"],
            r["nm_mun"],
        )
    )
    for pos, item in enumerate(linhas, start=1):
        item["prioridade_rank"] = pos
    return linhas


def exportar_csv(linhas: list[dict], destino: Path) -> None:
    colunas = [
        "prioridade_rank",
        "score_prioridade",
        "cd_mun",
        "nm_mun",
        "uf",
        "respostas_censo",
        "faixa_cobertura",
        "redes",
        "total_ies",
        "cursos_presenciais",
        "cursos_documentados",
        "total_matriculas",
        "matriculas_completas",
        "sites_institucionais",
        "link_convite_mapa",
        "justificativa",
    ]
    destino.parent.mkdir(parents=True, exist_ok=True)
    with destino.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f, delimiter=";", quoting=csv.QUOTE_ALL)
        writer.writerow(colunas)
        for item in linhas:
            writer.writerow([sanitizar_celula_csv(item.get(c)) for c in colunas])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ies", type=Path, default=IES_PADRAO)
    parser.add_argument("--evidencias", type=Path, default=EVIDENCIAS_PADRAO)
    parser.add_argument("--censo-json", type=Path, help="GeoJSON do Censo exportado localmente")
    parser.add_argument("--api-censo", action="store_true", help="Consulta a API pública ao vivo do Censo")
    parser.add_argument("--uf", default="", help="Filtra por sigla da UF (ex.: CE)")
    parser.add_argument("--rede", default="", help="Filtra por rede (Federal, Estadual, Particular)")
    parser.add_argument("--modalidade", default="", help="Filtra por modalidade (Presencial, EaD, Semipresencial)")
    parser.add_argument("--todas-situacoes", action="store_true", help="Inclui também cursos em extinção (padrão: apenas Em atividade)")
    parser.add_argument("--max-respostas", type=int, default=2, help="Limite máximo de respostas no Censo (use -1 para sem limite)")
    parser.add_argument("--top", type=int, default=0, help="Limita exportação aos N primeiros municípios (0 = todos)")
    parser.add_argument("--saida", type=Path, default=SAIDA_PADRAO)
    args = parser.parse_args()

    ies_geo = json.loads(args.ies.read_text(encoding="utf-8"))
    respostas = carregar_censo(args.censo_json, args.api_censo)
    evidencias = carregar_evidencias_por_municipio(args.evidencias)

    linhas = calcular_priorizacao(
        ies_geo,
        respostas,
        evidencias,
        uf=args.uf,
        rede=args.rede,
        modalidade=args.modalidade,
        situacao=None if args.todas_situacoes else 1,
        max_respostas=None if args.max_respostas < 0 else args.max_respostas,
    )
    if args.top > 0:
        linhas = linhas[: args.top]

    exportar_csv(linhas, args.saida)
    print(f"[OK] {len(linhas)} municípios priorizados exportados em: {args.saida}")
    for r in linhas[:5]:
        print(
            f"  #{r['prioridade_rank']} [{r['score_prioridade']} pts] {r['nm_mun']}/{r['uf']} "
            f"(resp={r['respostas_censo']}, pres={r['cursos_presenciais']}, doc={r['cursos_documentados']}) "
            f"-> {r['link_convite_mapa']}"
        )


if __name__ == "__main__":
    main()
