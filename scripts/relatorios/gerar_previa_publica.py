"""Gera a prévia pública do Censo QGIS Brasil em PDF."""

import argparse
import os
import re
from datetime import datetime
from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import BadZipFile

from analise import FORTALEZA, NOMES_UF, UFS, analisar, normalizar, ranking
from gerar_relatorio import DADOS, PROJETO, ler_editorial
from pdf import ARTES, LOGO, Relatorio, br, carregar_fontes, h, left, pct, w, width

TITULO = "Censo QGIS Brasil 2026: A Comunidade no Mapa"
VERDE = "#93B023"
CINZA = "#2c3e50"
VERDE_ESCURO = "#284E35"
FILA = "#D3DDD0"
TALLY = "https://tally.so/r/ArLEON"
MAPA = "https://qgisbr.github.io/censo_qgis/"
OSGEO = PROJETO / "scripts" / "apresentacoes" / "assets" / "osgeo_brasil.png"
PASTA = Path(__file__).resolve().parent
ROTULOS = ("Elogios", "Sugestões", "Críticas construtivas")
INTERESSES = (
    "Ajudar a organizar eventos",
    "Associar-se ao QGIS Brasil",
    "Doar ou adquirir produtos da comunidade",
)
TELEFONE_OU_ID = re.compile(r"(?<!\d)(?:\d[\s().+\-]*){8,}")
NOMES_ESTADOS = dict(zip(UFS, NOMES_UF))


def editorial_publico(caminho):
    dados = ler_editorial(caminho)
    sentimentos = dados.get("sentimentos", {})
    citacoes = dados.get("citacoes", [])
    if set(sentimentos) != {"Positivo", "Construtivo", "Crítico"} or len(set(citacoes)) != 3:
        raise ValueError("Informe três sínteses e três citações anônimas distintas já revisadas.")
    for texto in [*sentimentos.values(), *citacoes]:
        if any(trecho in texto.casefold() for trecho in ("@", "://", "www.")) or TELEFONE_OU_ID.search(texto):
            raise ValueError("O editorial público contém um provável identificador ou contato.")
    return dados


def vinculos_publicos(contagens):
    # Categorias muito pequenas entram na mesma categoria residual da tabulação.
    grupos = {nome: n for nome, n in contagens.items() if nome != "Outro" and n >= 5}
    outros = sum(contagens.values()) - sum(grupos.values())
    if outros:
        grupos["Outros vínculos"] = outros
    return ranking(grupos)


def engajamento_ordenado(contagens):
    return sorted(
        zip(INTERESSES, contagens, strict=True),
        key=lambda item: (
            -Fraction(*item[1]) if item[1][1] else Fraction(1),
            normalizar(item[0]),
        ),
    )


class PreviaPublica(Relatorio):
    total_pages = 5

    def __init__(self, arquivo, dados, emissao, assets, logo_osgeo, editorial):
        super().__init__(arquivo, dados, 1, emissao, assets, editorial)
        self.logo_osgeo = logo_osgeo
        self.cv.setTitle(TITULO)
        self.cv.setSubject("Prévia pública de resultados agregados do Censo QGIS Brasil 2026")

    def gerar(self):
        for pagina in (self.capa, self.territorio, self.perfil, self.voz, self.convite):
            pagina()
            self.finish_page()
        self.cv.save()

    def header(self):
        self.marcas(h - 43)
        self.right(w - left, h - 35, f"Prévia pública  /  {self.data}", 9, CINZA, "Lato-Bold")

    def marcas(self, base, *, capa=False):
        tamanho = 47 if capa else 21
        self.cv.drawImage(str(self.logo), left, base, tamanho, tamanho, mask="auto",
                          preserveAspectRatio=True, anchor="c")
        x = left + tamanho + 12
        self.txt(x, base + (18 if capa else 7), "QGIS Brasil", 18 if capa else 12, CINZA, "Display")
        divisor = x + (113 if capa else 76)
        self.stroke(FILA)
        self.cv.setLineWidth(.65)
        self.cv.line(divisor, base + 1, divisor, base + tamanho - 1)
        self.cv.drawImage(str(self.logo_osgeo), divisor + 10, base, 108 if capa else 68, tamanho,
                          mask="auto", preserveAspectRatio=True, anchor="c")

    def secao(self, texto):
        self.ink(VERDE)
        self.cv.rect(left, self.y - 18, 3, 17, fill=1, stroke=0)
        self.txt(left + 12, self.y - 15, texto, 19, CINZA, "Display")
        self.y -= 29

    def ilustracao(self, arquivo, altura):
        self.draw_art(arquivo, left, self.y - altura, width, altura)
        self.y -= altura + 16

    def capa(self):
        self.start_page("Capa")
        self.ink("#F1F5E9")
        self.cv.rect(0, 0, w, h, fill=1, stroke=0)
        self.ink(VERDE_ESCURO)
        self.cv.rect(0, h - 8, w, 8, fill=1, stroke=0)
        self.marcas(723, capa=True)
        self.right(w - left, 750, "PRÉVIA PÚBLICA", 10, VERDE_ESCURO, "Lato-Bold")
        self.right(w - left, 730, self.data, 10, CINZA)
        self.stroke(FILA)
        self.cv.line(left, 703, w - left, 703)
        self.txt(left, 641, "Censo QGIS Brasil 2026:", 37, CINZA, "Display")
        self.txt(left, 585, "A Comunidade no Mapa", 38, VERDE_ESCURO, "Display")
        self.ink(VERDE)
        self.cv.roundRect(left, 558, 52, 4, 2, fill=1, stroke=0)
        self.y = 537
        self.para(
            "Boas-vindas à primeira prévia do Censo! Se você já respondeu, obrigado por colocar "
            "sua experiência no mapa. Se ainda vai responder, queremos conhecer sua história com o QGIS."
        )
        self.draw_art(ARTES[0], 0, 210, w, 248)
        self.indicators(93, cover=True)
        self.txt(left, 61, f"Dados até {self.dados.fim:%d/%m/%Y às %Hh%M}, horário de Fortaleza", 9, CINZA)
        self.footer()
        self.y = 60

    def territorio(self):
        d = self.dados
        self.start_page("Por que fazer o Censo? · O Mapa da Força")
        self.secao("1. Por que fazer o Censo?")
        self.para(
            "O Censo ajuda a comunidade QGIS Brasil a entender onde o QGIS é usado, por quem e para quê. "
            "Com essas respostas, podemos planejar melhor encontros, oficinas e cursos e mostrar à OSGeo "
            "o alcance da comunidade brasileira."
        )
        self.y -= 11
        self.secao("2. Prévia dos Dados · O Mapa da Força")
        self.heading("Top 5 estados por número de respostas", True)
        top_estados = [(NOMES_ESTADOS[uf], n) for uf, n in ranking(d.ufs)[:5]]
        self.blockbars("Estado", top_estados, cor_barra=VERDE)
        self.y -= 12
        self.heading("Distribuição por região", True)
        topo = self.y
        regioes = ranking(d.regioes)
        self.table(
            ["Região", "Respostas", "% do total"],
            [[nome, br(n), pct(n, d.total)] for nome, n in regioes],
            [1.7, .8, .9], wrapwidth=width - 150, legend=True,
        )
        self.sectors([n for _, n in regioes], d.total, (topo + self.y + 7) / 2,
                     donut=True, center=br(d.total))
        self.y -= 18
        cobertura = (
            "As 27 unidades da Federação já estão no mapa."
            if len(d.ufs) == len(UFS)
            else f"Já temos participação de {len(d.ufs)} das {len(UFS)} unidades da Federação."
        )
        self.para(
            f"{cobertura} São **{br(d.municipios)} municípios** representados. "
            "Cada resposta amplia o retrato de como o QGIS faz parte do trabalho, do estudo e dos projetos pelo Brasil."
        )
        self.y -= 10
        self.ilustracao(ARTES[2], 159)
        self.para("Esta prévia apresenta os resultados agregados do recorte. A coleta continua.", "note")

    def perfil(self):
        d = self.dados
        self.start_page("Perfil da Comunidade · O Engajamento")
        self.secao("3. Perfil da Comunidade")
        self.heading("Áreas de atuação mais citadas", True)
        self.blockbars("Área de atuação", ranking(dict(d.areas)), unidade="Marcações", cor_barra=VERDE)
        self.para("Cada participante podia marcar mais de uma área.", "note")
        self.heading("Vínculos institucionais", True)
        self.blockbars("Vínculo", vinculos_publicos(d.vinculos), cor_barra=VERDE)
        self.para(
            "Do setor público à academia, das empresas ao trabalho autônomo, o Censo reúne pessoas "
            "que usam o QGIS em contextos diferentes e têm experiências para compartilhar."
        )
        if any(0 < n < 5 for nome, n in d.vinculos.items() if nome != "Outro"):
            self.para("Categorias com menos de cinco respostas foram agrupadas em Outros vínculos.", "note")
        self.y -= 12
        self.secao("4. O Engajamento")
        self.table(
            ["Interesse", "Sim", "Respostas válidas", "% de interesse"],
            [[nome, br(sim), br(base), pct(sim, base)] for nome, (sim, base) in engajamento_ordenado(d.interesses)],
            [3.5, .7, 1.12, 1.03],
        )
        eventos, base = d.interesses[0]
        if base:
            self.para(
                f"**{br(eventos)} pessoas** disseram que têm interesse em ajudar a organizar eventos. "
                "É um convite para trocar experiências, aproximar quem já usa o QGIS e acolher quem está começando."
            )
        self.para(
            "Ordem pelo percentual de interesse. Cada pergunta tem sua própria base de respostas válidas. "
            "Doação ou aquisição de produtos conta cada pessoa uma vez.",
            "note",
        )

    def voz(self):
        d = self.dados
        self.start_page("A Voz da Comunidade")
        self.secao("5. A Voz da Comunidade")
        self.para(f"Lemos **{br(d.comentarios)} comentários** neste recorte. Veja alguns temas que a comunidade trouxe.")
        for rotulo, sintese in zip(ROTULOS, self.editorial["sentimentos"].values(), strict=True):
            self.para(f"**{rotulo}.** {sintese}", "editorial")
        self.y -= 8
        self.heading("Top 3 cidades sugeridas para encontros", True)
        self.blockbars("Cidade", ranking(dict(d.cidades_evento)), unidade="Menções", cor_barra=VERDE)
        self.para("Uma pessoa podia sugerir mais de uma cidade.", "note")
        self.y -= 8
        self.heading("Três vozes da comunidade", True)
        for citacao in self.editorial["citacoes"]:
            self.box(f"“{citacao}”", compact=True)
        self.y -= 12
        self.ilustracao(ARTES[1], 166)

    def link_destacado(self, titulo, url):
        altura = 59
        fundo = self.y - altura
        self.ink("#EDF3D9")
        self.cv.roundRect(left, fundo, width, altura, 6, fill=1, stroke=0)
        self.ink(VERDE)
        self.cv.rect(left, fundo, 3, altura, fill=1, stroke=0)
        self.txt(left + 15, self.y - 22, titulo, 13, CINZA, "Lato-Bold")
        self.txt(left + 15, self.y - 42, url.removeprefix("https://"), 11, VERDE_ESCURO)
        self.cv.linkURL(url, (left, fundo, w - left, self.y), relative=0, thickness=0)
        self.y -= altura + 13

    def convite(self):
        self.start_page("O Convite")
        self.secao("6. O Convite")
        self.para(
            "Usa QGIS para estudar, trabalhar, pesquisar ou participar de projetos? "
            "Conte como ele faz parte da sua rotina. **Responder leva cerca de 3 minutos.**"
        )
        self.para("**1.** Abra o formulário. **2.** Conte como usa o QGIS. **3.** Revise e envie suas respostas.")
        self.y -= 9
        self.link_destacado("Responder ao Censo", TALLY)
        self.link_destacado("Ver o mapa em tempo real", MAPA)
        self.para(
            "Cada resposta preenche um espaço no mapa. Se você já participou, compartilhe o formulário "
            "com quem usa QGIS na sua cidade ou região."
        )
        self.y -= 13
        self.ilustracao(ARTES[0], 214)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--planilha", type=Path, default=DADOS / "respostas_censo_2026.xlsx")
    parser.add_argument("--editorial", type=Path, help="JSON com as três sínteses e três citações revisadas")
    parser.add_argument("--artes", type=Path, default=DADOS / "artes_censo")
    parser.add_argument("--logo-osgeo", type=Path, default=OSGEO)
    parser.add_argument("--fontes", type=Path, default=Path("/usr/share/fonts/truetype/lato"))
    parser.add_argument("--saida", type=Path, help="PDF a criar. O gerador preserva arquivos já existentes.")
    args = parser.parse_args()
    try:
        for recurso in (args.logo_osgeo, *(args.artes / nome for nome in (LOGO, *ARTES))):
            if not recurso.is_file():
                raise ValueError(f"Recurso visual ausente: {recurso}")
        carregar_fontes(args.fontes)
        dados = analisar(args.planilha)
        editorial = editorial_publico(args.editorial or PASTA / f"editorial_previa_{dados.fim:%Y-%m-%d}.json")
        pasta = DADOS / "relatorios" / "publicos"
        saida = (args.saida or pasta / f"{dados.fim:%Y-%m-%d}_relatorio_publico_previa_censo_qgis_brasil.pdf").resolve()
        saida.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=saida.parent, prefix=".previa-") as temp:
            pdf = Path(temp) / saida.name
            PreviaPublica(pdf, dados, datetime.now(FORTALEZA), args.artes, args.logo_osgeo, editorial).gerar()
            os.link(pdf, saida)
    except (OSError, BadZipFile, ValueError, KeyError) as erro:
        parser.exit(1, f"Não foi possível gerar a prévia pública. {erro}\n")
    print(saida)


if __name__ == "__main__":
    main()
