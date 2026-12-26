"""Gera e arquiva uma nova edição do relatório diário do Censo (pt-BR ou en)."""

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
from i18n import IDIOMAS_SUPORTADOS, normalizar_idioma
from pdf import ARTES, LOGO, Relatorio, carregar_fontes

PROJETO = Path(__file__).resolve().parents[2]
DADOS = PROJETO / "arquivo_respostas"
PADRAO_EDICAO = re.compile(
    r"\d{4}-\d{2}-\d{2}_(?:relatorio_diario_censo_qgis_brasil|qgis_brazil_census_daily_report)_ed(\d+)(?:_v\d+|_en)?\.pdf"
)
PADRAO_EXPORTACAO_DATADA = re.compile(
    r"^respostas_censo_(?:2026_)?(\d{4}-\d{2}-\d{2}[ _]\d{2}:\d{2}:\d{2})\.xlsx$"
)


def listar_exportacoes_datadas(pasta_dados: Path = DADOS) -> list[tuple[datetime, Path]]:
    encontradas: list[tuple[datetime, Path]] = []
    if not pasta_dados.is_dir():
        return encontradas
    for arquivo in pasta_dados.glob("respostas_censo_2026*.xlsx"):
        m = PADRAO_EXPORTACAO_DATADA.match(arquivo.name)
        if m:
            carimbo = m.group(1).replace("_", " ")
            encontradas.append((datetime.strptime(carimbo, "%Y-%m-%d %H:%M:%S"), arquivo))
    encontradas.sort(key=lambda item: item[0])
    return encontradas


def resolver_planilha(
    planilha: Path | None,
    *,
    usar_mais_recente: bool = False,
    pasta_dados: Path = DADOS,
) -> Path:
    """Resolve a planilha de entrada de forma explícita e segura (sem seleção silenciosa)."""
    if planilha is not None:
        if not planilha.is_file():
            raise FileNotFoundError(f"Planilha não encontrada: {planilha}")
        return planilha

    padrao = pasta_dados / "respostas_censo_2026.xlsx"
    if padrao.is_file():
        return padrao

    datadas = listar_exportacoes_datadas(pasta_dados)
    if usar_mais_recente:
        if not datadas:
            raise FileNotFoundError(
                f"Nenhuma exportação datada encontrada em {pasta_dados} para --mais-recente."
            )
        return datadas[-1][1]

    dica = ""
    if datadas:
        opcoes = ", ".join(p.name for _, p in datadas[-3:])
        dica = (
            f" Exportações datadas encontradas em {pasta_dados}: {opcoes}. "
            "Informe --planilha CAMINHO.xlsx ou use --mais-recente para selecionar explicitamente a última exportação."
        )
    raise FileNotFoundError(f"Planilha padrão ausente ({padrao}).{dica}")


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


def nome_arquivo_relatorio(emissao: datetime, edicao: int, idioma: str) -> str:
    idioma = normalizar_idioma(idioma)
    if idioma == "en":
        return f"{emissao:%Y-%m-%d}_qgis_brazil_census_daily_report_ed{edicao:02d}_en.pdf"
    return f"{emissao:%Y-%m-%d}_relatorio_diario_censo_qgis_brasil_ed{edicao:02d}.pdf"


def arquivar(dados, editorial, assets, pasta, *, idioma="pt-BR", edicao_forcada=None):
    idioma = normalizar_idioma(idioma)
    pasta.mkdir(parents=True, exist_ok=True)
    # O bloqueio cobre a atribuição do número e a publicação do PDF.
    with (pasta / ".edicao.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if edicao_forcada is not None:
            if edicao_forcada < 1:
                raise ValueError("--edicao deve ser um número inteiro >= 1.")
            edicao = edicao_forcada
        else:
            edicoes = (PADRAO_EDICAO.fullmatch(arquivo.name) for arquivo in pasta.glob("*.pdf"))
            edicao = 1 + max((int(item[1]) for item in edicoes if item), default=0)
        agora = datetime.now(FORTALEZA)
        nome = nome_arquivo_relatorio(agora, edicao, idioma)
        destino = pasta / nome
        with TemporaryDirectory(dir=pasta, prefix=".geracao-") as temporario:
            pdf = Path(temporario) / nome
            Relatorio(pdf, dados, edicao, agora, assets, editorial, idioma=idioma).gerar()
            # O PDF completo passa a existir de uma vez. Um arquivo anterior nunca é sobrescrito.
            os.link(pdf, destino)
        return destino


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--planilha", type=Path,
                        help="base XLSX exportada do Censo (obrigatório quando respostas_censo_2026.xlsx não existe, salvo se usar --mais-recente)")
    parser.add_argument("--mais-recente", action="store_true",
                        help="seleciona explicitamente a exportação datada mais recente em arquivo_respostas/")
    parser.add_argument("--idioma", choices=IDIOMAS_SUPORTADOS, default="pt-BR",
                        help="idioma do relatório PDF (padrão: pt-BR)")
    parser.add_argument("--edicao", type=int,
                        help="fixa o número da edição (útil para emitir a tradução EN com o mesmo número da edição PT-BR)")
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
        planilha = resolver_planilha(args.planilha, usar_mais_recente=args.mais_recente)
        faltantes = [str(args.artes / nome) for nome in (LOGO, *ARTES) if not (args.artes / nome).is_file()]
        if faltantes:
            raise ValueError("Artes do relatório ausentes: " + ", ".join(faltantes))
        carregar_fontes(args.fontes)
        dados = analisar(planilha)
        editorial = ler_editorial(args.editorial)
        arquivo = arquivar(
            dados, editorial, args.artes, args.historico.resolve(),
            idioma=args.idioma, edicao_forcada=args.edicao,
        )
    except (OSError, BadZipFile, KeyError, ValueError) as erro:
        parser.exit(1, f"Não foi possível gerar o relatório. {erro}\n")
    print(arquivo)


if __name__ == "__main__":
    main()
