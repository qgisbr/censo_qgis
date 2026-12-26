"""Testes de regressão Python (apenas fixtures sintéticas em memória)."""

import io
import sys
import unittest
from datetime import datetime
from pathlib import Path

from openpyxl import Workbook

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "relatorios"))
sys.path.insert(0, str(ROOT / "scripts" / "inep"))

import analise  # noqa: E402
import gerar_ies_qgis_brasil as inep  # noqa: E402


def _planilha_sintetica(linhas):
    wb = Workbook()
    ws = wb.active
    ws.title = "respostas"
    headers = [
        analise.PERGUNTAS["id"],
        analise.PERGUNTAS["data"],
        analise.PERGUNTAS["uf"],
        *[f"Município ({uf})" for uf in analise.UFS],
        f"{analise.PERGUNTA_AREA} (Acadêmico (Ensino de Geotecnologias))",
        f"{analise.PERGUNTA_AREA} (Meio Ambiente)",
        analise.PERGUNTAS["vinculo"],
        analise.PERGUNTAS["tempo"],
        *[f"Em qual sistema operacional você usa o QGIS? ({v})" for v in analise.SISTEMAS.values()],
        analise.PERGUNTAS["cidade_evento"],
        analise.PERGUNTAS["evento"],
        analise.PERGUNTAS["divulgacao"],
        analise.PERGUNTAS["associacao"],
        analise.PERGUNTAS["doacao"],
        analise.PERGUNTAS["compra"],
        analise.PERGUNTAS["contato"],
        analise.PERGUNTAS["comentario"],
        analise.PERGUNTAS["consentimento"],
    ]
    ws.append(headers)
    idx = {nome: i for i, nome in enumerate(headers)}
    for item in linhas:
        row = [None] * len(headers)
        for chave, valor in item.items():
            row[idx[chave]] = valor
        ws.append(row)

    arq = wb.create_sheet("arquivo")
    arq.append(["Submission ID"])
    arq.append(["LEGACY-1"])

    ibge = wb.create_sheet("IBGE_Municipios")
    ibge.append(["Chave"])
    ibge.append(["CE-Fortaleza"])
    ibge.append(["SP-São Paulo"])

    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf


class AnaliseRelatoriosTest(unittest.TestCase):
    def test_filtra_consentimento_e_calcula_indicadores(self):
        buf = _planilha_sintetica([
            {
                analise.PERGUNTAS["id"]: "SUB-1",
                analise.PERGUNTAS["data"]: datetime(2026, 12, 10, 15, 0, 0),
                analise.PERGUNTAS["uf"]: "CE",
                "Município (CE)": "Fortaleza",
                f"{analise.PERGUNTA_AREA} (Acadêmico (Ensino de Geotecnologias))": True,
                analise.PERGUNTAS["vinculo"]: "Universidade (Estudante ou Docente)",
                analise.PERGUNTAS["tempo"]: "De 3 a 5 anos",
                "Em qual sistema operacional você usa o QGIS? (Windows)": True,
                "Em qual sistema operacional você usa o QGIS? (Linux (Ubuntu, Fedora, Mint, etc.))": True,
                analise.PERGUNTAS["cidade_evento"]: "Fortaleza/CE",
                analise.PERGUNTAS["evento"]: "Sim",
                analise.PERGUNTAS["contato"]: "Sim",
                analise.PERGUNTAS["consentimento"]: True,
            },
            {
                analise.PERGUNTAS["id"]: "SUB-2",
                analise.PERGUNTAS["data"]: datetime(2026, 12, 11, 18, 0, 0),
                analise.PERGUNTAS["uf"]: "SP",
                "Município (SP)": "São Paulo",
                f"{analise.PERGUNTA_AREA} (Meio Ambiente)": True,
                analise.PERGUNTAS["vinculo"]: "Empresa (Privada/Consultoria)",
                analise.PERGUNTAS["tempo"]: "Mais de 10 anos",
                "Em qual sistema operacional você usa o QGIS? (Windows)": True,
                analise.PERGUNTAS["consentimento"]: False,  # deve ser ignorada
            },
        ])
        ind = analise.analisar(buf)
        self.assertEqual(ind.total, 1)
        self.assertEqual(ind.municipios, 1)
        self.assertEqual(ind.ufs["CE"], 1)
        self.assertEqual(ind.arquivados, 1)
        self.assertEqual(ind.fim.tzinfo, analise.FORTALEZA)
        self.assertEqual(ind.fim.hour, 12)  # 15:00 UTC -> 12:00 Fortaleza

    def test_rejeita_submission_id_duplicado(self):
        linha = {
            analise.PERGUNTAS["id"]: "DUP-1",
            analise.PERGUNTAS["data"]: datetime(2026, 12, 10, 15, 0, 0),
            analise.PERGUNTAS["uf"]: "CE",
            "Município (CE)": "Fortaleza",
            analise.PERGUNTAS["consentimento"]: True,
        }
        buf = _planilha_sintetica([linha, linha])
        with self.assertRaisesRegex(ValueError, "duplicados"):
            analise.analisar(buf)

    def test_ranking_desempate_alfabetico(self):
        ordenado = analise.ranking({"Zeta": 5, "Água": 5, "Beta": 10})
        self.assertEqual(ordenado, [("Beta", 10), ("Água", 5), ("Zeta", 5)])


class InepScriptsTest(unittest.TestCase):
    def test_codigos_municipais_valida_sete_digitos(self):
        import pandas as pd

        serie = pd.Series(["2304400", "3550308.0", " 3106200 "])
        limpa = inep.codigos_municipais(serie)
        self.assertEqual(limpa.tolist(), ["2304400", "3550308", "3106200"])

        with self.assertRaises(ValueError):
            inep.codigos_municipais(pd.Series(["230440"]))

    def test_filtro_cursos_qgis_sem_falso_positivo_design(self):
        positivos = [
            "Geografia",
            "Engenharia Cartográfica e de Agrimensura",
            "Engenharia Ambiental",
            "Tecnologia em SIG",
            "Sensoriamento Remoto",
            "Ciências da Terra",
        ]
        negativos = [
            "Design Gráfico",
            "Design de Interiores",
            "Direito",
            "Medicina Veterinária",
        ]
        for nome in positivos:
            self.assertRegex(inep.normalizar(nome), inep.CURSOS_QGIS, f"deveria casar: {nome}")
        for nome in negativos:
            self.assertNotRegex(inep.normalizar(nome), inep.CURSOS_QGIS, f"não deveria casar: {nome}")


if __name__ == "__main__":
    unittest.main()
