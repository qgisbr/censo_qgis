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
import gerar_ies_todas_redes as inep_todas  # noqa: E402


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

    def test_gerador_todas_redes_monta_geojson_preservando_nulos_e_evidencia(self):
        import json
        import pandas as pd

        cursos_df = pd.DataFrame([
            {
                "CO_IES": 10, "NO_IES": "Universidade Federal Teste", "SG_IES": "UFT",
                "TP_CATEGORIA_ADMINISTRATIVA": 1, "CO_CURSO": 100, "NO_CURSO": "Geografia",
                "TP_MODALIDADE_ENSINO": 1, "TP_SITUACAO": 1, "QT_CURSO": 1,
            },
            {
                "CO_IES": 20, "NO_IES": "Faculdade Privada Teste", "SG_IES": "FPT",
                "TP_CATEGORIA_ADMINISTRATIVA": 4, "CO_CURSO": 200, "NO_CURSO": "Agronomia",
                "TP_MODALIDADE_ENSINO": 2, "TP_SITUACAO": 3, "QT_CURSO": 1,
            },
            {
                "CO_IES": 20, "NO_IES": "Faculdade Privada Teste", "SG_IES": "FPT",
                "TP_CATEGORIA_ADMINISTRATIVA": 4, "CO_CURSO": 300, "NO_CURSO": "Design Gráfico",
                "TP_MODALIDADE_ENSINO": 1, "TP_SITUACAO": 1, "QT_CURSO": 1,
            },
        ])
        disciplinas = {200: {"disciplina": "Topografia", "tipo": "ementa", "url": "https://fpt.edu.br/ementa"}}
        sel = inep_todas.selecionar_cursos(cursos_df, disciplinas)
        self.assertEqual(sorted(sel["CO_CURSO"].tolist()), [100, 200])

        ofertas = pd.DataFrame([
            {"cd_mun": "2304400", "CO_IES": 10, "CO_CURSO": 100, "total_locais_oferta": 1, "matriculas": 50, "locais_sem_dado_matriculas": 0, "matriculas_completas": True},
            {"cd_mun": "2304400", "CO_IES": 20, "CO_CURSO": 200, "total_locais_oferta": 1, "matriculas": None, "locais_sem_dado_matriculas": 1, "matriculas_completas": False},
        ])
        muns = pd.DataFrame([{"cd_mun": "2304400", "nome_municipio": "Fortaleza", "uf": "CE"}])
        coords = {"2304400": ([-38.54, -3.73], "censo_qgis_historico")}
        geo = inep_todas.montar_geojson(sel, ofertas, muns, disciplinas, {10: "https://uft.edu.br/"}, coords, {"municipios_georreferenciados": 1})

        self.assertEqual(geo["type"], "FeatureCollection")
        self.assertEqual(geo["metadata"]["total_municipios"], 1)
        self.assertEqual(geo["metadata"]["total_ies_distintas"], 2)
        self.assertEqual(geo["metadata"]["total_cursos_distintos_com_disciplina_documentada"], 1)
        self.assertEqual(geo["metadata"]["total_matriculas_conhecidas"], 50)

        props = geo["features"][0]["properties"]
        self.assertEqual(props["cd_mun"], "2304400")
        self.assertEqual(props["matriculas_completas"], False)
        detalhes = json.loads(props["ies_detalhes"])
        fpt = next(x for x in detalhes if x["codigo_ies"] == 20)
        self.assertIsNone(fpt["matriculas"])
        self.assertEqual(fpt["cursos"][0]["criterio_inclusao"], "disciplina_documentada")
        self.assertEqual(fpt["cursos"][0]["codigo_situacao_inep"], 3)


if __name__ == "__main__":
    unittest.main()
