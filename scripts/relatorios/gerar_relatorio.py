"""Gera e arquiva uma nova edição do relatório diário do Censo."""

import argparse
import fcntl
import json
import os
import re
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import BadZipFile

from analise import FORTALEZA, analisar
from pdf import ARTES, LOGO, Relatorio, carregar_fontes

PROJETO = Path(__file__).resolve().parents[2]
DADOS = PROJETO / "arquivo_respostas"
PADRAO_EDICAO = re.compile(r"\d{4}-\d{2}-\d{2}_relatorio_diario_censo_qgis_brasil_ed(\d+)(?:_v\d+)?\.pdf")


def ler_editorial(caminho):
    if caminho is None:
        return {}
    dados = json.loads(caminho.read_text(encoding="utf-8"))
    if not isinstance(dados, dict) or set(dados) - {"sentimentos", "citacoes"}:
        raise ValueError("O JSON editorial aceita apenas os campos sentimentos e citacoes.")
    sentimentos = dados.get("sentimentos", {})
    citacoes = dados.get("citacoes", [])
    rotulos = ("Positivo", "Construtivo", "Crítico")
    if not isinstance(sentimentos, dict) or set(sentimentos) - set(rotulos):
        raise ValueError("Os rótulos de sentimentos aceitos são Positivo, Construtivo e Crítico.")
    if not isinstance(citacoes, list) or len(citacoes) > 3:
        raise ValueError("Informe até três citações revisadas.")
    for texto in [*sentimentos.values(), *citacoes]:
        if not isinstance(texto, str) or not texto.strip() or len(texto) > 240:
            raise ValueError("Cada texto editorial deve ter de 1 a 240 caracteres.")
    return {
        "sentimentos": {
            rotulo: " ".join(sentimentos[rotulo].split()) for rotulo in rotulos if rotulo in sentimentos
        },
        "citacoes": [" ".join(citacao.split()) for citacao in citacoes],
    }


def arquivar(dados, editorial, assets, pasta):
    pasta.mkdir(parents=True, exist_ok=True)
    # O bloqueio cobre a atribuição do número e a publicação do PDF.
    with (pasta / ".edicao.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        edicoes = (PADRAO_EDICAO.fullmatch(arquivo.name) for arquivo in pasta.glob("*.pdf"))
        edicao = 1 + max((int(item[1]) for item in edicoes if item), default=0)
        agora = datetime.now(FORTALEZA)
        nome = f"{agora:%Y-%m-%d}_relatorio_diario_censo_qgis_brasil_ed{edicao:02d}.pdf"
        destino = pasta / nome
        with TemporaryDirectory(dir=pasta, prefix=".geracao-") as temporario:
            pdf = Path(temporario) / nome
            Relatorio(pdf, dados, edicao, agora, assets, editorial).gerar()
            # O PDF completo passa a existir de uma vez. Um arquivo anterior nunca é sobrescrito.
            os.link(pdf, destino)
        return destino


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--planilha", type=Path, default=DADOS / "respostas_censo_2026.xlsx",
                        help="base XLSX exportada do Censo")
    parser.add_argument("--artes", type=Path, default=DADOS / "artes_censo",
                        help="diretório com o logo e as artes do modelo")
    parser.add_argument("--historico", type=Path, default=DADOS / "relatorios" / "historico",
                        help="diretório em que as edições são arquivadas e numeradas")
    parser.add_argument("--editorial", type=Path,
                        help="JSON opcional com síntese de sentimentos e citações anônimas revisadas")
    parser.add_argument("--fontes", type=Path, default=Path("/usr/share/fonts/truetype/lato"),
                        help="diretório com as fontes Lato")
    args = parser.parse_args()

    try:
        faltantes = [str(args.artes / nome) for nome in (LOGO, *ARTES) if not (args.artes / nome).is_file()]
        if faltantes:
            raise ValueError("Artes do relatório ausentes: " + ", ".join(faltantes))
        carregar_fontes(args.fontes)
        dados = analisar(args.planilha)
        editorial = ler_editorial(args.editorial)
        arquivo = arquivar(dados, editorial, args.artes, args.historico.resolve())
    except (OSError, BadZipFile, KeyError, ValueError) as erro:
        parser.exit(1, f"Não foi possível gerar o relatório. {erro}\n")
    print(arquivo)


if __name__ == "__main__":
    main()
