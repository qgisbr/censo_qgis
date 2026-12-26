"""Gera os 15 slides institucionais em PDF a partir da planilha do Censo."""

import argparse
import fcntl
import gzip
import hashlib
import io
import json
import os
import re
import sys
from bisect import bisect_left
from datetime import date, datetime
from html import escape
from math import ceil, floor, log10
from pathlib import Path
from tempfile import NamedTemporaryFile
from zipfile import BadZipFile

from PIL import Image
from reportlab.graphics import renderPDF
from reportlab.graphics.barcode.qr import QrCodeWidget
from reportlab.graphics.shapes import Drawing
from reportlab.lib.colors import HexColor, white
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase.pdfmetrics import registerFont, stringWidth
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Paragraph

PASTA = Path(__file__).resolve().parent
PROJETO = PASTA.parents[1]
sys.path.insert(0, str(PASTA.parent / "relatorios"))

from analise import FORTALEZA, NOMES_UF, TEMPOS, UFS, analisar, normalizar, ranking
from gerar_relatorio import ler_editorial, resolver_planilha

ASSETS = PASTA / "assets"
PRIVADO = PROJETO / "arquivo_respostas"
HISTORICO = PRIVADO / "apresentacoes" / "geradas"
PLANILHA = PRIVADO / "respostas_censo_2026.xlsx"
CHAVE_V1 = "468cc2035cefe10cdbf362d1d8347ca8f6c21aa0e9dc65f169639d4783709830"
FORM = "https://tally.so/r/ArLEON"
MAPA = "https://www.ibge.gov.br/geociencias/organizacao-do-territorio/malhas-territoriais/15774-malhas.html"
LARGURA, ALTURA = 960, 540
MARGEM = 57
VERDE, ESCURO, CLARO = "#93B023", "#2c3e50", "#f4f4f4"
VERDE_ESCURO, TEXTO_SEC = "#536717", "#536577"
BORDA, TRILHO = "#DFE5E7", "#E8ECEE"
CINZAS = ("#778898", "#9CAAB5", "#BAC4CC", "#CFD7DC", "#E1E7EA")
RAMPA = (CLARO, "#E8EFBD", "#C8DA74", VERDE, "#738A1C", VERDE_ESCURO)
REGIOES = ("Sudeste", "Nordeste", "Norte", "Sul", "Centro-Oeste", "Não informado")
VINCULOS = ("Órgão Público", "Universidade", "Empresa Privada", "Autônomo/Consultor",
            "Outro", "ONG/Terceiro Setor", "Estudante")
ICONES = {
    "mapa": "\uf279", "pessoas": "\uf0c0", "pin": "\uf041", "lista": "\uf0ca",
    "folha": "\uf06c", "cidade": "\uf0f7", "estudo": "\uf19d", "campo": "\uf0ac", "caminhao": "\uf0d1",
    "windows": "\uf17a", "linux": "\uf17c", "macos": "\uf179", "engrenagem": "\uf013",
    "check": "\uf00c", "acao": "\uf135", "coracao": "\uf004",
}


def numero(n, casas=0):
    return f"{n:,.{casas}f}".translate(str.maketrans(",.", ".,"))


def percentual(n, base):
    return f"{numero(100 * n / base, 1)}%" if base else "—"


def fontes():
    locais = (
        Path("/usr/local/share/fonts"), Path("/usr/share/fonts/truetype/montserrat"),
        Path("/usr/share/fonts/truetype/open-sans"), Path.home() / ".local/share/fonts",
        Path("/usr/share/fonts/truetype/font-awesome"),
    )
    for nome, arquivo in (
        ("Titulo", "Montserrat-Bold.ttf"), ("Subtitulo", "Montserrat-SemiBold.ttf"),
        ("Texto", "OpenSans-Regular.ttf"), ("TextoForte", "OpenSans-Semibold.ttf"),
        ("Icone", "fontawesome-webfont.ttf"),
    ):
        fonte = next((pasta / arquivo for pasta in locais if (pasta / arquivo).is_file()), None)
        if fonte is None:
            raise ValueError(f"Fonte ausente: {arquivo}. Consulte scripts/apresentacoes/README.md.")
        registerFont(TTFont(nome, str(fonte)))


def carregar_malha():
    with gzip.open(ASSETS / "ufs_ibge_2025.geojson.gz", "rt", encoding="utf-8") as arquivo:
        features = json.load(arquivo)["features"]
    malha = {}
    for feature in features:
        geometria = feature["geometry"]
        coordenadas = geometria["coordinates"]
        malha[feature["properties"]["SIGLA_UF"]] = (
            [coordenadas] if geometria["type"] == "Polygon" else coordenadas
        )
    if set(malha) != set(UFS):
        raise ValueError("A malha estadual deve conter as 27 UFs.")
    return malha


class Apresentacao:
    def __init__(self, arquivo, dados, evento, data_evento, apresentador, editorial):
        self.pdf = Canvas(str(arquivo), pagesize=(LARGURA, ALTURA), pageCompression=1, lang="pt-BR")
        self.pdf.setTitle("Censo QGIS Brasil | Apresentação institucional")
        self.pdf.setAuthor("Comunidade QGIS Brasil em cooperação com OSGeo")
        self.pdf.setSubject(f"Dados até {dados.fim:%d/%m/%Y às %Hh%M}, horário de Fortaleza")
        self.d = dados
        self.evento = evento
        self.data_evento = data_evento
        self.apresentador = apresentador
        self.editorial = editorial
        self.malha = carregar_malha()
        self.logo_qgis = ImageReader(str(PRIVADO / "artes_censo" / "logo_oficial_qgis_brasil.png"))
        self.logo_osgeo = ImageReader(str(ASSETS / "osgeo_brasil.png"))
        self.pagina = 0

    def texto(self, valor, x, y, tamanho=20, cor=ESCURO, fonte="Texto", alinhar="esquerda",
              limite=None):
        valor = str(valor)
        if limite and stringWidth(valor, fonte, tamanho) > limite:
            tamanho *= limite / stringWidth(valor, fonte, tamanho)
        self.pdf.setFillColor(HexColor(cor))
        self.pdf.setFont(fonte, tamanho)
        desenhar = {
            "esquerda": self.pdf.drawString, "direita": self.pdf.drawRightString,
            "centro": self.pdf.drawCentredString,
        }
        desenhar[alinhar](x, ALTURA - y, valor)

    def paragrafo(self, valor, x, y, w, tamanho=20, leading=27, cor=ESCURO, fonte="Texto"):
        estilo = ParagraphStyle("Slide", fontName=fonte, fontSize=tamanho, leading=leading,
                                textColor=HexColor(cor))
        objeto = Paragraph(escape(valor).replace("\n", "<br/>"), estilo)
        _, altura = objeto.wrap(w, ALTURA)
        objeto.drawOn(self.pdf, x, ALTURA - y - altura)
        return altura

    def bloco(self, x, y, w, h, cor=CLARO, raio=0):
        self.pdf.setFillColor(HexColor(cor))
        if raio:
            self.pdf.roundRect(x, ALTURA - y - h, w, h, raio, stroke=0, fill=1)
        else:
            self.pdf.rect(x, ALTURA - y - h, w, h, stroke=0, fill=1)

    def linha(self, x1, y1, x2, y2, cor=BORDA, espessura=1):
        self.pdf.setStrokeColor(HexColor(cor))
        self.pdf.setLineWidth(espessura)
        self.pdf.line(x1, ALTURA-y1, x2, ALTURA-y2)

    def imagem(self, imagem, x, y, w, h):
        self.pdf.drawImage(imagem, x, ALTURA - y - h, w, h, mask="auto",
                           preserveAspectRatio=True, anchor="c")

    def icone(self, nome, x, y, tamanho=20):
        self.texto(ICONES[nome], x, y, tamanho, VERDE_ESCURO, "Icone")

    def destaque(self, valor, x, y, tamanho=72, limite=265):
        self.texto(valor, x, y, tamanho, VERDE, "Titulo", limite=limite)

    def nota(self, texto, x=MARGEM, y=474, limite=840):
        self.texto(texto, x, y, 13, TEXTO_SEC, limite=limite)

    def iniciar(self, titulo, exibir_titulo=True):
        self.pagina += 1
        chave = f"slide-{self.pagina}"
        self.pdf.bookmarkPage(chave)
        self.pdf.addOutlineEntry(titulo, chave)
        if exibir_titulo:
            self.texto(titulo, MARGEM, 83, 39, ESCURO, "Titulo", limite=840)
            self.bloco(MARGEM, 101, 42, 3, VERDE)

    def finalizar(self):
        self.linha(MARGEM, 491, LARGURA-MARGEM, 491)
        self.texto(f"{self.pagina:02d} / 15", MARGEM, 520, 12, TEXTO_SEC, "TextoForte")
        self.texto(f"Censo QGIS Brasil · {self.d.fim:%d/%m/%Y} · Comunidade QGIS Brasil em cooperação com OSGeo",
                   465, 520, 11, TEXTO_SEC, alinhar="centro")
        self.imagem(self.logo_qgis, 758, 500, 28, 28)
        self.imagem(self.logo_osgeo, 797, 500, 106, 28)
        self.pdf.showPage()

    def mapa(self, x, y, w, h, contagens=None):
        # Enquadramento continental. As ilhas continuam na base cartográfica.
        xmin, ymin, xmax, ymax = -74, -34, -34, 5.5
        escala = min(w / (xmax - xmin), h / (ymax - ymin))
        origem_x = x + (w - (xmax - xmin) * escala) / 2
        origem_y = ALTURA - y - (h - (ymax - ymin) * escala) / 2
        self.pdf.saveState()
        clip = self.pdf.beginPath()
        clip.rect(x, ALTURA-y-h, w, h)
        self.pdf.clipPath(clip, stroke=0)
        self.pdf.setStrokeColor(white)
        self.pdf.setLineWidth(.85)
        for uf, polys in self.malha.items():
            fill = "#EDF2DF" if contagens is None else RAMPA[bisect_left((0, 20, 40, 60, 80), contagens[uf])]
            self.pdf.setFillColor(HexColor(fill))
            figura = self.pdf.beginPath()
            for poligono in polys:
                for anel in poligono:
                    vertices = [(origem_x+(lon-xmin)*escala, origem_y-(ymax-lat)*escala) for lon, lat in anel]
                    figura.moveTo(*vertices[0])
                    for ponto in vertices[1:]:
                        figura.lineTo(*ponto)
                    figura.close()
            self.pdf.drawPath(figura, stroke=1, fill=1, fillMode=0)
        self.pdf.restoreState()

    def barras(self, linhas, x, y, w, passo, teto, *, proporcao=False, rotulo=235,
               realces=(0,), icones=()):
        if not linhas:
            self.texto("Dado não disponível", x, y+35, 19, TEXTO_SEC)
            return
        x_grafico = x + rotulo
        w_grafico = w - rotulo - 78
        base = y + (len(linhas)-1)*passo + 34
        teto = max(1, teto)
        for i in range(5):
            pos = x_grafico + i * w_grafico/4
            self.linha(pos, y-20, pos, base, CLARO)
            valor = i * teto / 4
            self.texto(numero(valor) + ("%" if proporcao else ""), pos, base+18, 11,
                       TEXTO_SEC, alinhar="centro")
        for i, (nome, valor, legenda) in enumerate(linhas):
            yy = y + i*passo
            if i < len(icones):
                self.icone(icones[i], x, yy+5, 16)
            margem_rotulo = 28 if icones else 0
            self.texto(nome, x+margem_rotulo, yy+4, 17, ESCURO, "TextoForte",
                       limite=rotulo-margem_rotulo-10)
            self.bloco(x_grafico, yy-8, w_grafico, 12, TRILHO, 5)
            if valor:
                self.bloco(x_grafico, yy-8, w_grafico*valor/teto, 12,
                           VERDE if i in realces else "#ACC0CC", 5)
            self.texto(legenda, x_grafico+w_grafico+14, yy+5, 16, ESCURO, "TextoForte", limite=60)

    def rosca(self, itens, x, y, legenda_x, passo=39):
        base = self.d.total
        cores = (VERDE, VERDE_ESCURO, *CINZAS)
        raio = 123
        self.pdf.setStrokeColor(white)
        self.pdf.setLineWidth(1.7)
        angulo = 90
        for (_, n), cor in zip(itens, cores):
            abertura = -360*n/base
            if n:
                self.pdf.setFillColor(HexColor(cor))
                self.pdf.wedge(x-raio, ALTURA-y-raio, x+raio, ALTURA-y+raio,
                               angulo, abertura, stroke=1, fill=1)
            angulo += abertura
        self.pdf.setFillColor(white)
        self.pdf.circle(x, ALTURA-y, 79, stroke=0, fill=1)
        self.texto(numero(base), x, y+5, 38, ESCURO, "Titulo", "centro", limite=135)
        self.texto("respostas", x, y+30, 14, TEXTO_SEC, alinhar="centro")
        primeiro = y - (len(itens)-1)*passo/2
        for i, ((nome, n), cor) in enumerate(zip(itens, cores)):
            yy = primeiro + i*passo
            self.bloco(legenda_x, yy-11, 11, 11, cor, 2)
            self.texto(nome, legenda_x+21, yy-1, 15, ESCURO, limite=159)
            self.texto(percentual(n, base), legenda_x+232, yy-1, 15, ESCURO,
                       "TextoForte", "direita")

    def capa(self):
        self.iniciar("CENSO QGIS BRASIL", False)
        self.mapa(506, 65, 405, 374)
        self.bloco(0, 532, LARGURA, 8, VERDE)
        self.texto("CENSO", MARGEM, 211, 76, ESCURO, "Titulo")
        self.texto("QGIS BRASIL", MARGEM, 283, 65, ESCURO, "Titulo", limite=490)
        self.bloco(MARGEM, 308, 53, 4, VERDE)
        self.texto("Quem somos, onde estamos,", MARGEM, 352, 25, ESCURO, "Subtitulo")
        self.texto("para onde vamos", MARGEM, 383, 25, ESCURO, "Subtitulo")
        contexto = " · ".join(p for p in (self.evento, self.data_evento) if p)
        self.nota(contexto or f"Dados até {self.d.fim:%d/%m/%Y às %Hh%M} · horário de Fortaleza", y=427)
        ident = f"{self.apresentador} · Comunidade QGIS Brasil" if self.apresentador else "Comunidade QGIS Brasil"
        self.texto(ident, MARGEM, 452, 15, TEXTO_SEC, "TextoForte", limite=460)

    def sobre(self):
        self.iniciar("O QUE É O CENSO")
        self.icone("lista", MARGEM, 173, 27)
        for i, frase in enumerate((
            "Uma escuta da comunidade QGIS no Brasil.",
            "Mapeamos quem usa o QGIS, onde e para quê.",
            "As respostas orientam ações e encontros.",
        )):
            self.texto(frase, MARGEM, 230+i*43, 21, ESCURO, limite=530)
        self.linha(588, 167, 588, 400)
        self.destaque(numero(self.d.total), 632, 286, 78)
        self.texto("respostas", 637, 330, 26, ESCURO, "Subtitulo")

    def numeros(self):
        self.iniciar("NÚMEROS QUE FALAM")
        for i, (valor, legenda, icone) in enumerate((
            (numero(self.d.total), "respostas", "pessoas"),
            (numero(self.d.municipios), "municípios", "mapa"),
            (f"{len(self.d.ufs)} de {len(UFS)}", "UFs", "pin"),
        )):
            x = MARGEM+i*286
            self.bloco(x, 143, 271, 203, CLARO, 11)
            self.icone(icone, x+26, 191, 24)
            self.destaque(valor, x+26, 277, 72, limite=221)
            self.texto(legenda, x+28, 316, 23, ESCURO, "Subtitulo")
        self.bloco(MARGEM, 372, 843, 63, "#EDF2DF", 6)
        variacao = self.d.ritmo.percentual
        valor = f"{numero(variacao, 1).replace('-', '−')}% nas últimas 24h" if variacao is not None else "Variação sem base comparável"
        self.texto(valor, MARGEM+22, 412, 23, ESCURO, "Subtitulo")
        if self.d.ritmo.anterior:
            self.texto(f"{numero(self.d.ritmo.atual)} envios ante {numero(self.d.ritmo.anterior)}",
                       879, 410, 16, TEXTO_SEC, alinhar="direita")

    def evolucao(self):
        self.iniciar("EVOLUÇÃO DO CENSO")
        dias = self.d.dias
        self.texto("Respostas acumuladas", MARGEM, 141, 17, ESCURO, "TextoForte")
        teto_bruto = self.d.total/4
        escala = 10**max(0, floor(log10(teto_bruto)))
        passo = escala*ceil(teto_bruto/escala)
        teto = passo*4
        x0, x1, y0, y1 = 115, 606, 420, 177
        for i in range(5):
            yy = y0-(y0-y1)*i/4
            self.linha(x0, yy, x1, yy, CLARO, 1.2)
            self.texto(numero(i*passo), x0-9, yy+5, 12, TEXTO_SEC, alinhar="direita")
        posicoes = []
        for i, (dia, _, acumulado) in enumerate(dias):
            x = x0+18+i*(x1-x0-42)/max(1, len(dias)-1) if len(dias)>1 else (x0+x1)/2
            y = y0-(y0-y1)*acumulado/teto
            posicoes.append((x,y))
            sufixo = "*" if dia in (self.d.inicio,self.d.fim.date()) else ""
            self.texto(dia.strftime("%d/%m")+sufixo, x, 444, 13, TEXTO_SEC, alinhar="centro")
        for (x,y),(xx,yy) in zip(posicoes,posicoes[1:]):
            self.linha(x, y, xx, yy, VERDE, 3)
        for (x,y), (_, _, acumulado) in zip(posicoes,dias):
            self.pdf.setFillColor(HexColor(VERDE_ESCURO))
            self.pdf.circle(x, ALTURA-y, 4, stroke=0, fill=1)
            self.texto(numero(acumulado), x, y-12, 14, ESCURO, "TextoForte", "centro")
        pico_dia, pico, _ = max(dias, key=lambda dia: dia[1])
        self.linha(635, 143, 635, 426)
        self.texto(f"{numero(pico)} respostas em {pico_dia:%d/%m}", 667, 203, 21, ESCURO, "Subtitulo", limite=225)
        self.texto("Maior volume do período exibido", 667, 230, 14, TEXTO_SEC, limite=225)
        if self.d.media_diaria is not None:
            self.destaque(numero(self.d.media_diaria, 1), 662, 338, 70, 226)
            self.texto("respostas por dia completo", 667, 370, 17, ESCURO, "TextoForte", limite=226)
            self.nota(f"Média de {self.d.dias_completos} dia(s) completo(s)", 667, 398)
        else:
            self.nota("Média sem dias completos", 667, 338)
        self.nota("* Dia parcial")

    def territorio(self):
        self.iniciar("ONDE ESTAMOS")
        self.texto("Respostas por UF", MARGEM, 141, 17, ESCURO, "TextoForte")
        self.mapa(57, 148, 522, 277, self.d.ufs)
        for i,(rotulo,cor) in enumerate(zip(("0","1–20","21–40","41–60","61–80","81+"),RAMPA)):
            x = MARGEM+i*76
            self.bloco(x,439,15,12,cor,2)
            self.texto(rotulo,x+20,449,12,TEXTO_SEC)
        self.nota("Malha territorial · IBGE 2025", y=474)
        self.pdf.linkURL(MAPA, (MARGEM, 61, 280, 78), relative=0, thickness=0)
        self.linha(608, 154, 608, 433)
        for i,(uf,n) in enumerate(ranking(self.d.ufs)[:3]):
            y=218+i*91
            self.destaque(numero(n), 642, y, 62, 195)
            self.texto(uf, 868, y-2, 25, ESCURO, "Subtitulo", "direita")
            if i<2:
                self.linha(644,y+17,873,y+17)
        if not self.d.ufs:
            self.nota("Dado não disponível", 642, 227)

    def regional(self):
        self.iniciar("DISTRIBUIÇÃO REGIONAL")
        itens=[(regiao,self.d.regioes[regiao]) for regiao in REGIOES if regiao in self.d.regioes]
        self.rosca(itens, 201, 292, 356, 42)
        validas=[(regiao,n) for regiao,n in itens if regiao!="Não informado"]
        regiao,n=max(validas, key=lambda item:item[1])
        self.linha(620, 155, 620, 433)
        if n:
            self.destaque(percentual(n,self.d.total), 653, 283, 71, 245)
            origem = f"do {regiao}"
            self.paragrafo(f"das respostas vieram {origem}", 660, 310, 230, 21, 29)
        else:
            self.paragrafo("Dado regional não disponível", 660, 275, 230, 21, 29)
        self.nota("Base · todos os envios válidos")

    def areas(self):
        self.iniciar("QUEM SOMOS")
        self.texto("As cinco áreas de atuação mais citadas", MARGEM, 143, 22, ESCURO, "Subtitulo")
        linhas=[(nome,n,numero(n)) for nome,n in self.d.areas]
        mapa_icones = {"Meio Ambiente e Recursos Naturais":"folha",
                       "Planejamento Urbano e Gestão Territorial":"cidade", "Educação e Pesquisa":"estudo",
                       "Agricultura e Agronegócio":"campo",
                       "Infraestrutura, Logística e Transportes":"caminhao"}
        teto=max(4,ceil(max(n for _,n in self.d.areas)/100)*100)
        self.barras(linhas, MARGEM, 195, 833, 50, teto, rotulo=362,
                    icones=[mapa_icones.get(nome,"engrenagem") for nome,_ in self.d.areas])
        lider, total = self.d.areas[0]
        self.nota(f"{lider} lidera com {numero(total)} marcações · Seleção múltipla")

    def vinculos(self):
        self.iniciar("VÍNCULO INSTITUCIONAL")
        self.rosca([(nome,self.d.vinculos[nome]) for nome in VINCULOS], 201, 292, 356, 33)
        n=self.d.vinculos["Órgão Público"]+self.d.vinculos["Universidade"]
        self.linha(620,155,620,433)
        self.destaque(percentual(n,self.d.total),653,280,70,245)
        self.paragrafo("em órgãos públicos ou universidades",660,307,229,21,29)
        self.nota(f"{numero(n)} de {numero(self.d.total)} respostas",660,396)

    def sistemas(self):
        self.iniciar("SISTEMA OPERACIONAL")
        sistemas=sorted(("Windows","Linux","macOS"),key=lambda s:-self.d.sistemas[s])
        maior=sistemas[0]
        linux=percentual(self.d.sistemas["Linux"],self.d.total)
        chamada=(f"{maior} lidera · Linux aparece em {linux} das respostas"
                 if maior!="Linux" else f"Linux lidera com {linux} das respostas")
        self.texto(chamada,MARGEM,147,22,ESCURO,"Subtitulo",limite=842)
        self.barras([(s,self.d.sistemas[s]/self.d.total*100,percentual(self.d.sistemas[s],self.d.total))
                     for s in sistemas], MARGEM,217,833,81,100,proporcao=True,
                    icones=tuple(s.lower() for s in sistemas))
        self.nota(f"Seleção múltipla · Outro: {percentual(self.d.sistemas['Outro'],self.d.total)}")

    def experiencia(self):
        self.iniciar("TEMPO DE USO DO QGIS")
        faixas=list(TEMPOS)+(["Não informado"] if self.d.tempos["Não informado"] else [])
        linhas=[(f,self.d.tempos[f]/self.d.total*100,percentual(self.d.tempos[f],self.d.total)) for f in faixas]
        linhas[4]=("Mais de 10 anos",*linhas[4][1:])
        teto=max(20,ceil(max(x[1] for x in linhas)/20)*20)
        self.barras(linhas,MARGEM,166,588,41,teto,proporcao=True,rotulo=176,realces=(0,1))
        self.linha(652,144,652,428)
        self.destaque(percentual(sum(self.d.tempos[f] for f in faixas[:2]),self.d.total),679,279,68,220)
        self.paragrafo("nas duas faixas de entrada",685,310,206,21,29)
        self.nota("Faixas do formulário · percentual sobre todos os envios válidos")

    def engajamento(self):
        self.iniciar("ENGAJAMENTO")
        linhas=[(r,100*n/t if t else 0,percentual(n,t)) for r,(n,t) in zip(
            ("Ajudar em eventos","Associar-se","Doar ou adquirir produtos"),self.d.interesses)]
        self.barras(linhas,MARGEM,198,577,77,100,proporcao=True,rotulo=203)
        self.linha(641,145,641,430)
        self.destaque(numero(self.d.voluntarios),674,269,77,219)
        self.paragrafo("interessados em organizar eventos com contato autorizado",680,303,213,19,28)
        self.nota("Respostas afirmativas · percentual sobre a base válida de cada pergunta")

    def comunidade(self):
        self.iniciar("O QUE A COMUNIDADE DIZ")
        self.texto("Termos mais citados",MARGEM,151,19,ESCURO,"Subtitulo")
        palavras=self.d.palavras[:10]
        if not palavras:
            self.nota("Dado não disponível", y=216)
        else:
            x,y = MARGEM, 210
            for i,(palavra,n) in enumerate(palavras):
                tamanho = 16+34*n/palavras[0][1]
                largura = stringWidth(palavra,"Titulo",tamanho)
                if x+largura > 498 and x>MARGEM:
                    x,y = MARGEM,y+48
                self.texto(palavra,x,y,tamanho,VERDE if i<3 else ESCURO,"Titulo",limite=440)
                x += largura+18
            self.nota(f"Frequência nos {numero(self.d.comentarios)} comentários",y=453)
        self.linha(530,144,530,440)
        for i,rotulo in enumerate(("Positivo","Construtivo","Crítico")):
            texto=self.editorial.get("sentimentos",{}).get(rotulo,"Dado não disponível")
            self.texto(rotulo,561,173+i*57,15,VERDE_ESCURO,"TextoForte")
            self.texto(texto,561,196+i*57,17,ESCURO,limite=334)
        citacoes=self.editorial.get("citacoes",[])
        self.bloco(547,335,354,102,CLARO,7)
        if citacoes:
            tamanho = 18 if len(citacoes[0]) < 100 else 14
            self.paragrafo(f"“{citacoes[0]}”",567,351,310,tamanho,tamanho+3,fonte="Subtitulo")
        else:
            self.texto("Citação anônima · dado não disponível",566,389,15,TEXTO_SEC)

    def encontros(self):
        self.iniciar("ONDE NOS ENCONTRAR")
        self.texto("Cidades mais sugeridas para encontros",MARGEM,147,22,ESCURO,"Subtitulo")
        linhas=[(cidade,n,numero(n)) for cidade,n in self.d.cidades_evento]
        teto=max(20,ceil(max((n for _,n in self.d.cidades_evento),default=0)/20)*20)
        self.barras(linhas,MARGEM,207,833,67,teto,rotulo=236,icones=("pin","pin","pin"))
        self.bloco(MARGEM,415,843,42,CLARO,5)
        self.texto("Agenda regional · acompanhe os canais da comunidade",MARGEM+17,442,17,ESCURO,"TextoForte")

    def conclusoes(self):
        self.iniciar("CONCLUSÕES")
        prioridade=sorted(UFS,key=lambda uf:(self.d.ufs[uf],uf))[:2]
        locais=dict(zip(UFS,NOMES_UF))
        citadas=" e ".join(locais[uf] for uf in prioridade)
        for i,(icone,tema,linha) in enumerate((
            ("check","O que aprendemos",f"O Censo alcançou {len(self.d.ufs)} UFs."),
            ("acao","O que vamos fazer",f"Reforçar a divulgação · {citadas}."),
            ("coracao","Como participar","Responda, compartilhe e ajude a organizar encontros."),
        )):
            y=141+i*100
            self.bloco(MARGEM,y,843,82,CLARO,8)
            self.icone(icone,MARGEM+21,y+47,24)
            self.texto(tema,MARGEM+68,y+31,17,VERDE_ESCURO,"Subtitulo")
            self.texto(linha,MARGEM+68,y+60,22,ESCURO)

    def encerramento(self):
        self.iniciar("FAÇA PARTE DO CENSO QGIS BRASIL",False)
        self.texto("FAÇA PARTE DO",MARGEM,161,53,ESCURO,"Titulo")
        self.texto("CENSO QGIS BRASIL",MARGEM,221,51,ESCURO,"Titulo",limite=534)
        self.bloco(MARGEM,242,45,4,VERDE)
        self.texto("Responda pelo QR Code ou em",MARGEM,310,19,ESCURO,"Subtitulo")
        self.texto("tally.so/r/ArLEON",385,310,20,VERDE_ESCURO,"TextoForte")
        self.pdf.linkURL(FORM,(385,222,552,250),relative=0,thickness=0)
        self.texto("Associe-se · Voluntarie-se · Compartilhe",MARGEM,373,19,ESCURO)
        self.texto("Obrigado!",MARGEM,427,23,ESCURO,"Subtitulo")
        self.nota("qgisbrasil.org · YouTube @QGISBrasil · LinkedIn /company/qgisbrasil",y=467,limite=620)
        self.pdf.linkURL("https://qgisbrasil.org/",(MARGEM,70,145,87),relative=0,thickness=0)
        qr=QrCodeWidget(FORM,barBorder=4)
        _,_,w,h=qr.getBounds()
        tamanho=209
        desenho=Drawing(tamanho,tamanho,transform=[tamanho/w,0,0,tamanho/h,0,0])
        desenho.add(qr)
        self.bloco(648,135,252,253,CLARO,12)
        self.bloco(667,154,214,214,"#FFFFFF",5)
        renderPDF.draw(desenho,self.pdf,670,ALTURA-157-tamanho)
        self.pdf.linkURL(FORM,(648,ALTURA-388,900,ALTURA-135),relative=0,thickness=0)

    def gerar(self):
        for slide in (
            self.capa,self.sobre,self.numeros,self.evolucao,self.territorio,self.regional,
            self.areas,self.vinculos,self.sistemas,self.experiencia,self.engajamento,
            self.comunidade,self.encontros,self.conclusoes,self.encerramento,
        ):
            slide()
            self.finalizar()
        self.pdf.save()


def gerar_pdf(saida, dados, evento, data_evento, apresentador, editorial):
    saida = saida.resolve()
    saida.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=saida.parent, suffix=".pdf", delete=False) as arquivo:
        temporario = Path(arquivo.name)
    try:
        Apresentacao(temporario, dados, evento, data_evento, apresentador, editorial).gerar()
        os.link(temporario, saida)
    finally:
        temporario.unlink(missing_ok=True)
    return saida


def arquivar(dados, evento, data_evento, apresentador, editorial):
    HISTORICO.mkdir(parents=True, exist_ok=True)
    with (HISTORICO / ".edicao.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        versoes = (re.search(r"_v(\d+)\.pdf$", p.name) for p in HISTORICO.glob("*.pdf"))
        versao = 1 + max((int(m[1]) for m in versoes if m), default=0)
        slug = re.sub(r"[^a-z0-9]+", "_", normalizar(evento)).strip("_")[:60] or "institucional"
        emissao = datetime.now(FORTALEZA).date()
        destino = HISTORICO / f"apresentacao_censo_{slug}_{emissao}_v{versao}.pdf"
        saida = gerar_pdf(destino, dados, evento, data_evento, apresentador, editorial)
        changelog = PASTA / "historico" / "changelog_apresentacoes.md"
        pico_dia, pico, _ = max(dados.dias, key=lambda dia: dia[1])
        with changelog.open("a", encoding="utf-8") as arquivo:
            arquivo.write(
                f"\n## {emissao:%d/%m/%Y} · PDF v{versao}\n\n"
                f"- Evento — {evento or 'Institucional · evento a definir'}\n"
                f"- Recorte — {dados.fim:%d/%m/%Y às %Hh%M}, horário de Fortaleza\n"
                f"- Total — {numero(dados.total)} respostas\n"
                f"- Destaques — {numero(dados.municipios)} municípios, {len(dados.ufs)} UFs, "
                f"{numero(pico)} envios em {pico_dia:%d/%m} (pico no período exibido) e "
                f"{numero(dados.voluntarios)} interessados em organizar eventos com contato autorizado.\n"
                f"- Arquivo — `{saida.relative_to(PROJETO)}`\n"
            )
        return saida


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--planilha",type=Path)
    parser.add_argument("--mais-recente",action="store_true",help="seleciona explicitamente a exportação datada mais recente em arquivo_respostas/")
    parser.add_argument("--evento",default="")
    parser.add_argument("--data-evento",type=date.fromisoformat,metavar="AAAA-MM-DD")
    parser.add_argument("--apresentador",default="")
    parser.add_argument("--editorial",type=Path,help="JSON da edição com sentimentos e citações revisados")
    parser.add_argument("--saida",type=Path,help="caminho de saída para teste ou exportação personalizada")
    args=parser.parse_args()
    try:
        fontes()
        planilha=resolver_planilha(args.planilha,usar_mais_recente=args.mais_recente)
        # O mesmo conjunto de bytes alimenta a análise e identifica a revisão editorial.
        conteudo=planilha.read_bytes()
        dados=analisar(io.BytesIO(conteudo))
        editorial=args.editorial
        if editorial is None and hashlib.sha256(conteudo).hexdigest()==CHAVE_V1:
            editorial=ASSETS/"editorial_ed01.json"
        editorial=ler_editorial(editorial)
        data_evento = args.data_evento.strftime("%d/%m/%Y") if args.data_evento else ""
        conteudo_slides = (dados, args.evento, data_evento, args.apresentador, editorial)
        saida = gerar_pdf(args.saida, *conteudo_slides) if args.saida else arquivar(*conteudo_slides)
        print(saida)
    except (OSError,ValueError,KeyError,BadZipFile) as erro:
        parser.exit(1,f"Não foi possível gerar a apresentação. {erro}\n")


if __name__=="__main__":
    main()
