"""Gera a prévia pública do Censo QGIS Brasil em PDF (pt-BR ou en)."""

import argparse
import os
import re
from datetime import datetime
from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import BadZipFile

from analise import FORTALEZA, NOMES_UF, UFS, analisar, normalizar, ranking
from gerar_relatorio import DADOS, PROJETO, ler_editorial, resolver_planilha
from i18n import (
    AREAS_EN,
    IDIOMAS_SUPORTADOS,
    REGIOES_EN,
    VINCULOS_EN,
    fmt_data_hora,
    normalizar_idioma,
    traduzir_categoria,
)
from pdf import ARTES, LOGO, Relatorio, carregar_fontes, h, left, w, width

TITULO_BY_LANG = {
    "pt-BR": "Censo QGIS Brasil 2026: A Comunidade no Mapa",
    "en": "QGIS Brazil Census 2026: The Community on the Map",
}
VERDE = "#93B023"
CINZA = "#2c3e50"
VERDE_ESCURO = "#284E35"
FILA = "#D3DDD0"
TALLY = "https://tally.so/r/ArLEON"
MAPA = "https://qgisbr.github.io/censo_qgis/"
OSGEO = PROJETO / "scripts" / "apresentacoes" / "assets" / "osgeo_brasil.png"
PASTA = Path(__file__).resolve().parent
ROTULOS_BY_LANG = {
    "pt-BR": ("Elogios", "Sugestões", "Críticas construtivas"),
    "en": ("Praise", "Suggestions", "Constructive feedback"),
}
INTERESSES_BY_LANG = {
    "pt-BR": (
        "Ajudar a organizar eventos",
        "Associar-se ao QGIS Brasil",
        "Doar ou adquirir produtos da comunidade",
    ),
    "en": (
        "Help organize community events",
        "Become a QGIS Brazil member",
        "Donate or purchase community merchandise",
    ),
}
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


def engajamento_ordenado(contagens, idioma="pt-BR"):
    idioma = normalizar_idioma(idioma)
    return sorted(
        zip(INTERESSES_BY_LANG[idioma], contagens, strict=True),
        key=lambda item: (
            -Fraction(*item[1]) if item[1][1] else Fraction(1),
            normalizar(item[0]),
        ),
    )


def nome_arquivo_previa(fim: datetime, idioma: str) -> str:
    idioma = normalizar_idioma(idioma)
    if idioma == "en":
        return f"{fim:%Y-%m-%d}_qgis_brazil_census_public_preview_en.pdf"
    return f"{fim:%Y-%m-%d}_relatorio_publico_previa_censo_qgis_brasil.pdf"


class PreviaPublica(Relatorio):
    total_pages = 5

    def __init__(self, arquivo, dados, emissao, assets, logo_osgeo, editorial, idioma="pt-BR"):
        super().__init__(arquivo, dados, 1, emissao, assets, editorial, idioma=idioma)
        self.logo_osgeo = logo_osgeo
        self.cv.setTitle(TITULO_BY_LANG[self.idioma])
        self.cv.setSubject(
            self.t(
                "Prévia pública de resultados agregados do Censo QGIS Brasil 2026",
                "Public preview of aggregated results from the QGIS Brazil Census 2026",
            )
        )

    def gerar(self):
        for pagina in (self.capa, self.territorio, self.perfil, self.voz, self.convite):
            pagina()
            self.finish_page()
        self.cv.save()

    def header(self):
        self.marcas(h - 43)
        self.right(
            w - left, h - 35,
            self.t(f"Prévia pública  /  {self.data}", f"Public preview  /  {self.data}"),
            9, CINZA, "Lato-Bold",
        )

    def marcas(self, base, *, capa=False):
        tamanho = 47 if capa else 21
        self.cv.drawImage(str(self.logo), left, base, tamanho, tamanho, mask="auto",
                          preserveAspectRatio=True, anchor="c")
        x = left + tamanho + 12
        self.txt(x, base + (18 if capa else 7), self.t("QGIS Brasil", "QGIS Brazil"), 18 if capa else 12, CINZA, "Display")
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
        self.start_page(self.t("Capa", "Cover"))
        self.ink("#F1F5E9")
        self.cv.rect(0, 0, w, h, fill=1, stroke=0)
        self.ink(VERDE_ESCURO)
        self.cv.rect(0, h - 8, w, 8, fill=1, stroke=0)
        self.marcas(723, capa=True)
        self.right(w - left, 750, self.t("PRÉVIA PÚBLICA", "PUBLIC PREVIEW"), 10, VERDE_ESCURO, "Lato-Bold")
        self.right(w - left, 730, self.data, 10, CINZA)
        self.stroke(FILA)
        self.cv.line(left, 703, w - left, 703)
        self.txt(left, 641, self.t("Censo QGIS Brasil 2026:", "QGIS Brazil Census 2026:"), 37, CINZA, "Display")
        self.txt(left, 585, self.t("A Comunidade no Mapa", "The Community on the Map"), 38, VERDE_ESCURO, "Display")
        self.ink(VERDE)
        self.cv.roundRect(left, 558, 52, 4, 2, fill=1, stroke=0)
        self.y = 537
        self.para(
            self.t(
                "Boas-vindas à prévia pública do Censo! Se você já respondeu, obrigado por colocar "
                "sua experiência no mapa. Se ainda vai responder, queremos conhecer sua história com o QGIS.",
                "Welcome to the public Census preview! If you have already participated, thank you for putting "
                "your experience on the map. If not yet, we would love to learn how you use QGIS.",
            )
        )
        self.draw_art(ARTES[0], 0, 210, w, 248)
        self.indicators(93, cover=True)
        self.txt(
            left, 61,
            self.t(
                f"Dados até {fmt_data_hora(self.dados.fim, 'pt-BR')}, horário de Fortaleza",
                f"Data through {fmt_data_hora(self.dados.fim, 'en')} (America/Fortaleza)",
            ),
            9, CINZA,
        )
        self.footer()
        self.y = 60

    def territorio(self):
        d = self.dados
        self.start_page(self.t("Por que fazer o Censo? · O Mapa da Força", "Why run the Census? · Reach across Brazil"))
        self.secao(self.t("1. Por que fazer o Censo?", "1. Why run the Census?"))
        self.para(
            self.t(
                "O Censo ajuda a comunidade QGIS Brasil a entender onde o QGIS é usado, por quem e para quê. "
                "Com essas respostas, podemos planejar melhor encontros, oficinas e cursos e mostrar à OSGeo "
                "o alcance da comunidade brasileira.",
                "The Census helps the QGIS Brazil community understand where QGIS is used, by whom, and for what purposes. "
                "These aggregated insights guide local meetups, workshops, and courses, and showcase Brazil’s community reach to OSGeo.",
            )
        )
        self.y -= 11
        self.secao(self.t("2. Prévia dos Dados · O Mapa da Força", "2. Data Preview · Reach Across Brazil"))
        self.heading(self.t("Top 5 UFs por número de respostas", "Top 5 Federative Units (UFs) by responses"), True)
        top_estados = [(NOMES_ESTADOS[uf], n) for uf, n in ranking(d.ufs)[:5]]
        self.blockbars(self.t("UF", "State / UF"), top_estados, cor_barra=VERDE)
        self.y -= 12
        self.heading(self.t("Distribuição por região", "Distribution by region"), True)
        topo = self.y
        regioes = ranking(d.regioes)
        self.table(
            [self.t("Região", "Region"), self.t("Respostas", "Responses"), self.t("% do total", "% of total")],
            [[traduzir_categoria(nome, REGIOES_EN, self.idioma), self.n(n), self.pc(n, d.total)] for nome, n in regioes],
            [1.7, .8, .9], wrapwidth=width - 150, legend=True,
        )
        self.sectors([n for _, n in regioes], d.total, (topo + self.y + 7) / 2,
                     donut=True, center=self.n(d.total))
        self.y -= 18
        cobertura = (
            self.t(
                "As 27 unidades da Federação já estão no mapa.",
                "All 27 Federative Units (26 States + Federal District) are already on the map.",
            )
            if len(d.ufs) == len(UFS)
            else self.t(
                f"Já temos participação de {len(d.ufs)} das {len(UFS)} unidades da Federação.",
                f"We already have participation from {len(d.ufs)} of {len(UFS)} Federative Units.",
            )
        )
        self.para(
            self.t(
                f"{cobertura} São **{self.n(d.municipios)} municípios** representados. "
                "Cada resposta amplia o retrato de como o QGIS faz parte do trabalho, do estudo e dos projetos pelo Brasil.",
                f"{cobertura} **{self.n(d.municipios)} municipalities** are represented. "
                "Every response broadens our understanding of how QGIS supports work, study, and projects across Brazil.",
            )
        )
        self.y -= 10
        self.ilustracao(ARTES[2], 159)
        self.para(
            self.t(
                "Esta prévia apresenta os resultados agregados do recorte. A coleta continua.",
                "This preview reports aggregated snapshot results. Data collection remains open.",
            ),
            "note",
        )

    def perfil(self):
        d = self.dados
        self.start_page(self.t("Perfil da Comunidade · O Engajamento", "Community Profile · Engagement"))
        self.secao(self.t("3. Perfil da Comunidade", "3. Community Profile"))
        self.heading(self.t("Áreas de atuação mais citadas", "Most cited thematic areas"), True)
        self.blockbars(
            self.t("Área de atuação", "Thematic area"),
            [(traduzir_categoria(nome, AREAS_EN, self.idioma), n) for nome, n in ranking(dict(d.areas))],
            unidade=self.t("Marcações", "Selections"),
            cor_barra=VERDE,
        )
        self.para(
            self.t(
                "Cada participante podia marcar mais de uma área.",
                "Each respondent could select more than one thematic area.",
            ),
            "note",
        )
        self.heading(self.t("Vínculos institucionais", "Institutional affiliations"), True)
        self.blockbars(
            self.t("Vínculo", "Affiliation"),
            [(traduzir_categoria(nome, VINCULOS_EN, self.idioma), n) for nome, n in vinculos_publicos(d.vinculos)],
            cor_barra=VERDE,
        )
        self.para(
            self.t(
                "Do setor público à academia, das empresas ao trabalho autônomo, o Censo reúne pessoas "
                "que usam o QGIS em contextos diferentes e têm experiências para compartilhar.",
                "From public agencies to universities, private companies, and freelancers, the Census brings together "
                "people using QGIS across diverse contexts.",
            )
        )
        if any(0 < n < 5 for nome, n in d.vinculos.items() if nome != "Outro"):
            self.para(
                self.t(
                    "Categorias com menos de cinco respostas foram agrupadas em Outros vínculos.",
                    "Categories with fewer than five responses were grouped under Other affiliations.",
                ),
                "note",
            )
        self.y -= 12
        self.secao(self.t("4. O Engajamento", "4. Community Engagement"))
        self.table(
            [
                self.t("Interesse", "Interest"),
                self.t("Sim", "Yes"),
                self.t("Respostas válidas", "Valid responses"),
                self.t("% de interesse", "% interested"),
            ],
            [[nome, self.n(sim), self.n(base), self.pc(sim, base)]
             for nome, (sim, base) in engajamento_ordenado(d.interesses, self.idioma)],
            [3.5, .7, 1.12, 1.03],
        )
        eventos, base = d.interesses[0]
        if base:
            self.para(
                self.t(
                    f"**{self.n(eventos)} pessoas** disseram que têm interesse em ajudar a organizar eventos. "
                    "É um convite para trocar experiências, aproximar quem já usa o QGIS e acolher quem está começando.",
                    f"**{self.n(eventos)} people** expressed interest in helping organize community events — "
                    "a strong signal for local meetups, workshops, and welcoming newcomers.",
                )
            )
        self.para(
            self.t(
                "Ordem pelo percentual de interesse. Cada pergunta tem sua própria base de respostas válidas. "
                "Doação ou aquisição de produtos conta cada pessoa uma vez.",
                "Sorted by share of positive responses. Each question uses its own valid response base. "
                "Donations and merchandise count each person once.",
            ),
            "note",
        )

    def voz(self):
        d = self.dados
        self.start_page(self.t("A Voz da Comunidade", "The Voice of the Community"))
        self.secao(self.t("5. A Voz da Comunidade", "5. The Voice of the Community"))
        self.para(
            self.t(
                f"Lemos **{self.n(d.comentarios)} comentários** neste recorte. Veja alguns temas que a comunidade trouxe.",
                f"We reviewed **{self.n(d.comentarios)} open comments** in this snapshot. Here are key themes shared by the community.",
            )
        )
        for rotulo, sintese in zip(ROTULOS_BY_LANG[self.idioma], self.editorial["sentimentos"].values(), strict=True):
            self.para(f"**{rotulo}.** {sintese}", "editorial")
        self.y -= 8
        self.heading(self.t("Top 3 cidades sugeridas para encontros", "Top 3 suggested cities for meetups"), True)
        self.blockbars(
            self.t("Cidade", "City"),
            ranking(dict(d.cidades_evento)),
            unidade=self.t("Menções", "Mentions"),
            cor_barra=VERDE,
        )
        self.para(
            self.t(
                "Uma pessoa podia sugerir mais de uma cidade.",
                "Each respondent could suggest more than one city.",
            ),
            "note",
        )
        self.y -= 8
        self.heading(self.t("Três vozes da comunidade", "Three community voices"), True)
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
        self.start_page(self.t("O Convite", "Join the Census"))
        self.secao(self.t("6. O Convite", "6. Join the Census"))
        self.para(
            self.t(
                "Usa QGIS para estudar, trabalhar, pesquisar ou participar de projetos? "
                "Conte como ele faz parte da sua rotina. **Responder leva cerca de 3 minutos.**",
                "Do you use QGIS for study, work, research, or community projects? "
                "Share how it fits into your routine. **It takes about 3 minutes.**",
            )
        )
        self.para(
            self.t(
                "**1.** Abra o formulário. **2.** Conte como usa o QGIS. **3.** Revise e envie suas respostas.",
                "**1.** Open the form. **2.** Share how you use QGIS. **3.** Review and submit your responses.",
            )
        )
        self.y -= 9
        self.link_destacado(self.t("Responder ao Censo", "Take the Census"), TALLY)
        self.link_destacado(self.t("Ver o mapa em tempo real", "Explore the live interactive map"), MAPA)
        self.para(
            self.t(
                "Cada resposta preenche um espaço no mapa. Se você já participou, compartilhe o formulário "
                "com quem usa QGIS na sua cidade ou região.",
                "Every response puts another point on the map. If you have already participated, please share the form "
                "with fellow QGIS users in your city or region.",
            )
        )
        self.y -= 13
        self.ilustracao(ARTES[0], 214)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--planilha", type=Path,
                        help="base XLSX exportada do Censo (obrigatório quando respostas_censo_2026.xlsx não existe, salvo se usar --mais-recente)")
    parser.add_argument("--mais-recente", action="store_true",
                        help="seleciona explicitamente a exportação datada mais recente em arquivo_respostas/")
    parser.add_argument("--idioma", choices=IDIOMAS_SUPORTADOS, default="pt-BR",
                        help="idioma da prévia pública em PDF (padrão: pt-BR)")
    parser.add_argument("--editorial", type=Path, help="JSON com as três sínteses e três citações revisadas")
    parser.add_argument("--artes", type=Path, default=DADOS / "artes_censo")
    parser.add_argument("--logo-osgeo", type=Path, default=OSGEO)
    parser.add_argument("--fontes", type=Path, default=Path("/usr/share/fonts/truetype/lato"))
    parser.add_argument("--saida", type=Path, help="PDF a criar. O gerador preserva arquivos já existentes.")
    args = parser.parse_args()
    try:
        planilha = resolver_planilha(args.planilha, usar_mais_recente=args.mais_recente)
        for recurso in (args.logo_osgeo, *(args.artes / nome for nome in (LOGO, *ARTES))):
            if not recurso.is_file():
                raise ValueError(f"Recurso visual ausente: {recurso}")
        carregar_fontes(args.fontes)
        dados = analisar(planilha)
        sufixo = "_en" if args.idioma == "en" else ""
        editorial_padrao = PASTA / f"editorial_previa_{dados.fim:%Y-%m-%d}{sufixo}.json"
        editorial = editorial_publico(args.editorial or editorial_padrao)
        pasta = DADOS / "relatorios" / "publicos"
        saida = (args.saida or pasta / nome_arquivo_previa(dados.fim, args.idioma)).resolve()
        saida.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=saida.parent, prefix=".previa-") as temp:
            pdf = Path(temp) / saida.name
            PreviaPublica(
                pdf, dados, datetime.now(FORTALEZA), args.artes, args.logo_osgeo, editorial, idioma=args.idioma
            ).gerar()
            os.link(pdf, saida)
    except (OSError, BadZipFile, ValueError, KeyError) as erro:
        parser.exit(1, f"Não foi possível gerar a prévia pública. {erro}\n")
    print(saida)


if __name__ == "__main__":
    main()
