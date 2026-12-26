"""
Consolida a lista de instituições públicas federais com:
- Localização (cidade/UF)
- Número de cursos
- Número de matrículas
- Organização acadêmica

Fonte: Microdados do Censo da Educação Superior (INEP)
"""

import os
from pathlib import Path
import shutil
import ssl
import tempfile
import zipfile
from urllib.error import HTTPError, URLError
import urllib.request
import pandas as pd

# ============================================================
# 1. CONFIGURAÇÃO
# ============================================================
ANO = 2025  # edição compatível com o formato abaixo
PROJETO = Path(__file__).resolve().parents[2]
PASTA_PRIVADA = PROJETO / "arquivo_respostas" / "dados_universidade"
PASTA_DADOS = PASTA_PRIVADA / f"censo_{ANO}"
PASTA_SAIDA = PASTA_PRIVADA / "saida"

# URL dos microdados (o INEP muda o padrão eventualmente; verifique em:
# https://www.gov.br/inep/pt-br/acesso-a-informacao/dados-abertos/microdados/censo-da-educacao-superior)
URL_ZIP = f"https://download.inep.gov.br/microdados/microdados_censo_educacao_superior_{ANO}.zip"

ARQUIVO_ZIP = os.path.join(PASTA_DADOS, f"censo_{ANO}.zip")

# ============================================================
# 2. DOWNLOAD
# ============================================================
def baixar_microdados():
    destino = Path(ARQUIVO_ZIP)
    if zipfile.is_zipfile(destino):
        print(f"[OK] Arquivo já existe: {ARQUIVO_ZIP}")
        return
    destino.parent.mkdir(parents=True, exist_ok=True)
    print(f"Baixando microdados do Censo {ANO}...", flush=True)
    temporario = None
    try:
        contexto = ssl.create_default_context()
        with urllib.request.urlopen(URL_ZIP, timeout=60, context=contexto) as resposta:
            with tempfile.NamedTemporaryFile(
                dir=destino.parent, suffix=".part", delete=False
            ) as arquivo:
                temporario = Path(arquivo.name)
                shutil.copyfileobj(resposta, arquivo, length=1024 * 1024)
                tamanho = resposta.headers.get("Content-Length")
                if tamanho is not None and arquivo.tell() != int(tamanho):
                    raise RuntimeError("O download terminou com tamanho diferente do esperado.")
        with zipfile.ZipFile(temporario) as pacote:
            corrompido = pacote.testzip()
            if corrompido is not None:
                raise RuntimeError(f"Arquivo corrompido dentro do ZIP: {corrompido}")
        temporario.replace(destino)
    except HTTPError as erro:
        raise RuntimeError(f"O INEP retornou HTTP {erro.code} para {URL_ZIP}.") from erro
    except URLError as erro:
        if isinstance(erro.reason, ssl.SSLCertVerificationError):
            raise RuntimeError(
                "O Python não conseguiu validar a cadeia de certificados do INEP. "
                "Verifique os certificados de confiança do sistema ou use "
                "SSL_CERT_FILE com um arquivo PEM fornecido pelo administrador da rede. "
                f"Se o navegador baixar o ZIP com HTTPS válido, salve-o em {destino}."
            ) from erro
        raise RuntimeError(f"Falha de conexão com o INEP: {erro.reason}") from erro
    finally:
        if temporario is not None:
            temporario.unlink(missing_ok=True)
    print(f"[OK] Download concluído: {ARQUIVO_ZIP}")

def ler_tabela(pacote, tabela, colunas):
    nome = f"ces{ANO}_microdados_tabela_{tabela}.csv"
    encontrados = [
        caminho for caminho in pacote.namelist()
        if Path(caminho).name.lower() == nome.lower()
    ]
    if len(encontrados) != 1:
        raise RuntimeError(
            f"Esperava um arquivo chamado {nome} dentro do ZIP, "
            f"mas encontrei {len(encontrados)}."
        )
    with pacote.open(encontrados[0]) as arquivo:
        return pd.read_csv(arquivo, sep=";", encoding="utf-8-sig", usecols=colunas)


def processar():
    print("Lendo as tabelas de IES e cursos diretamente do ZIP...")
    colunas_ies = [
        "CO_IES", "NO_IES", "SG_IES", "NO_MUNICIPIO_IES", "SG_UF_IES",
        "TP_ORGANIZACAO_ACADEMICA", "TP_CATEGORIA_ADMINISTRATIVA",
    ]
    colunas_cursos = [
        "CO_IES", "NO_CURSO", "QT_CURSO", "QT_MATRICULA_TOTAL",
    ]
    with zipfile.ZipFile(ARQUIVO_ZIP) as pacote:
        ies = ler_tabela(pacote, "ies", colunas_ies)
        cursos = ler_tabela(pacote, "curso", colunas_cursos)

    ies_fed = ies.loc[ies["TP_CATEGORIA_ADMINISTRATIVA"].eq(1)].drop(
        columns="TP_CATEGORIA_ADMINISTRATIVA"
    )
    cursos_fed = cursos.loc[cursos["CO_IES"].isin(ies_fed["CO_IES"])].copy()
    # O indicador QT_CURSO do INEP exclui áreas básicas de ingresso (ABI).
    cursos_fed["NO_CURSO_CONTABILIZADO"] = cursos_fed["NO_CURSO"].where(
        cursos_fed["QT_CURSO"].eq(1)
    )
    indicadores = cursos_fed.groupby("CO_IES", as_index=False).agg(
        qtd_cursos=("QT_CURSO", "sum"),
        qtd_cursos_distintos=("NO_CURSO_CONTABILIZADO", "nunique"),
        qtd_matriculas=("QT_MATRICULA_TOTAL", "sum"),
    )
    resultado = ies_fed.merge(indicadores, on="CO_IES", how="left", validate="one_to_one")
    contagens = ["qtd_cursos", "qtd_cursos_distintos", "qtd_matriculas"]
    resultado[contagens] = resultado[contagens].fillna(0).astype("int64")
    resultado = resultado.rename(columns={
        "CO_IES": "codigo_ies",
        "NO_IES": "nome_ies",
        "SG_IES": "sigla",
        "NO_MUNICIPIO_IES": "cidade",
        "SG_UF_IES": "uf",
        "TP_ORGANIZACAO_ACADEMICA": "org_academica_cod",
    })

    # Traduzir organização acadêmica
    mapa_org = {
        1: "Universidade",
        2: "Centro Universitário",
        3: "Faculdade",
        4: "Instituto Federal",
        5: "CEFET",
    }
    resultado["org_academica"] = resultado["org_academica_cod"].map(mapa_org)

    # Ordenar
    resultado = resultado.sort_values(["uf", "cidade", "nome_ies"])

    # --- 4.6 Exportar ---
    PASTA_SAIDA.mkdir(parents=True, exist_ok=True)
    saida_xlsx = os.path.join(PASTA_SAIDA, f"federais_{ANO}.xlsx")
    saida_csv = os.path.join(PASTA_SAIDA, f"federais_{ANO}.csv")
    resultado.to_excel(saida_xlsx, index=False)
    resultado.to_csv(saida_csv, index=False, sep=";", encoding="utf-8-sig")
    print(f"[OK] Salvo em:\n  - {saida_xlsx}\n  - {saida_csv}")
    print(resultado.head())

    return resultado

# ============================================================
# 5. EXECUÇÃO
# ============================================================
if __name__ == "__main__":
    try:
        baixar_microdados()
        df = processar()
    except (RuntimeError, OSError, ValueError, zipfile.BadZipFile) as erro:
        raise SystemExit(f"Erro ao executar o Censo {ANO}: {erro}") from None
    print(f"\nTotal de instituições federais: {len(df)}")
