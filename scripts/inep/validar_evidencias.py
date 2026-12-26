#!/usr/bin/env python3
"""Valida o esquema, integridade geográfica e ausência de dados pessoais em evidencias_qgis.json."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

PASTA_SCRIPT = Path(__file__).resolve().parent
ARQUIVO_PADRAO = PASTA_SCRIPT / "dados" / "evidencias_qgis.json"

STATUS_VALIDOS = {"comprovado_documentalmente", "relato_comunitario_em_verificacao"}
OBRIGATORIEDADES_VALIDAS = {"obrigatoria", "optativa", "mista", "nao_informada"}
TIPOS_FONTE_VALIDOS = {
    "ementa",
    "ppc",
    "horario_oficial",
    "publicacao_institucional",
    "pagina_laboratorio",
    "relato_comunitario",
}
PADRAO_EMAIL = re.compile(r"[^\s@]+@[^\s@]+\.[^\s@]+")
PADRAO_TELEFONE = re.compile(r"(?<!\d)(?:\+55\s*)?(?:\(?\d{2}\)?\s*)?\d{4,5}[-\s]\d{4}(?!\d)")


def validar_registro(reg: dict, indice: int) -> list[str]:
    erros: list[str] = []
    prefixo = f"registro[{indice}] ({reg.get('id', 'sem-id')})"

    for campo in (
        "id", "instituicao", "campus", "codigo_ibge", "municipio", "uf",
        "curso", "componente_curricular", "obrigatoriedade", "data_verificacao", "status_evidencia",
    ):
        val = reg.get(campo)
        if not isinstance(val, str) or not val.strip():
            erros.append(f"{prefixo}: campo obrigatório '{campo}' ausente ou vazio.")

    if not re.fullmatch(r"\d{7}", str(reg.get("codigo_ibge", ""))):
        erros.append(f"{prefixo}: codigo_ibge deve ter exatamente 7 dígitos.")
    if not re.fullmatch(r"[A-Z]{2}", str(reg.get("uf", ""))):
        erros.append(f"{prefixo}: uf deve ser sigla de 2 letras maiúsculas.")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(reg.get("data_verificacao", ""))):
        erros.append(f"{prefixo}: data_verificacao deve seguir AAAA-MM-DD.")
    if reg.get("obrigatoriedade") not in OBRIGATORIEDADES_VALIDAS:
        erros.append(f"{prefixo}: obrigatoriedade inválida ({reg.get('obrigatoriedade')!r}).")
    if reg.get("status_evidencia") not in STATUS_VALIDOS:
        erros.append(f"{prefixo}: status_evidencia inválido ({reg.get('status_evidencia')!r}).")
    if reg.get("uso_confirmado_qgis") not in (True, False, None):
        erros.append(f"{prefixo}: uso_confirmado_qgis deve ser booleano ou null.")

    qtd = reg.get("qtd_equipamentos")
    if qtd is not None and (not isinstance(qtd, int) or isinstance(qtd, bool) or qtd < 0):
        erros.append(f"{prefixo}: qtd_equipamentos deve ser inteiro >= 0 ou null.")

    fonte = reg.get("fonte_institucional")
    if not isinstance(fonte, dict):
        erros.append(f"{prefixo}: fonte_institucional deve ser um objeto JSON.")
    else:
        if fonte.get("tipo") not in TIPOS_FONTE_VALIDOS:
            erros.append(f"{prefixo}: fonte_institucional.tipo inválido ({fonte.get('tipo')!r}).")
        url = fonte.get("url")
        if reg.get("status_evidencia") == "comprovado_documentalmente":
            if not isinstance(url, str) or not re.match(r"^https?://[^\s]+$", url):
                erros.append(f"{prefixo}: comprovado_documentalmente exige fonte_institucional.url HTTP(S) válida.")
        elif url is not None and (not isinstance(url, str) or not re.match(r"^https?://[^\s]+$", url)):
            erros.append(f"{prefixo}: fonte_institucional.url inválida.")

    texto_serializado = json.dumps(reg, ensure_ascii=False)
    if PADRAO_EMAIL.search(texto_serializado):
        erros.append(f"{prefixo}: contém possível e-mail pessoal/contato não permitido na base de evidências.")
    if PADRAO_TELEFONE.search(texto_serializado):
        erros.append(f"{prefixo}: contém possível número de telefone não permitido na base de evidências.")

    return erros


def validar_base(dados: dict) -> list[str]:
    erros: list[str] = []
    registros = dados.get("registros")
    if not isinstance(registros, list) or not registros:
        return ["O campo 'registros' deve ser uma lista não vazia."]
    ids_vistos: set[str] = set()
    for i, reg in enumerate(registros):
        if not isinstance(reg, dict):
            erros.append(f"registro[{i}]: deve ser objeto JSON.")
            continue
        rid = reg.get("id")
        if isinstance(rid, str):
            if rid in ids_vistos:
                erros.append(f"registro[{i}]: id duplicado ({rid!r}).")
            ids_vistos.add(rid)
        erros.extend(validar_registro(reg, i))
    return erros


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--arquivo", type=Path, default=ARQUIVO_PADRAO)
    args = parser.parse_args()

    dados = json.loads(args.arquivo.read_text(encoding="utf-8"))
    erros = validar_base(dados)
    if erros:
        for erro in erros:
            print(f"[ERRO] {erro}")
        raise SystemExit(1)

    regs = dados["registros"]
    comp = sum(1 for r in regs if r["status_evidencia"] == "comprovado_documentalmente")
    rel = sum(1 for r in regs if r["status_evidencia"] == "relato_comunitario_em_verificacao")
    print(f"[OK] {len(regs)} registros válidos ({comp} comprovados documentalmente, {rel} relatos comunitários em verificação).")


if __name__ == "__main__":
    main()
