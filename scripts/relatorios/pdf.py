"""Diagramação em seis páginas do relatório diário do Censo QGIS Brasil."""

import re
from html import escape
from io import BytesIO
from math import ceil, floor, log10

from PIL import Image
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from reportlab.platypus import Paragraph, Table, TableStyle

from analise import TEMPOS, UFS, VINCULOS, ranking

green, dark, gray = '#A7BF38', '#1D302A', '#F3F6EF'
muted, tint, forest = '#465B51', '#EDF3D9', '#284E35'
border, orange = '#D3DDD0', '#E8A650'
swatches = ['#628641', '#ABBF3C', '#244C39', '#C3863B', '#567A81', '#736489', '#A5AA9D']
institution = 'Comunidade QGIS Brasil em cooperação com OSGeo'
ct = colors.HexColor
w, h = A4
left = 43
width = w - 2 * left
LOGO = 'logo_oficial_qgis_brasil.png'
ARTES = (
    'Gemini_Generated_Image_s9rag1s9rag1s9ra.jpeg',
    'Gemini_Generated_Image_odijmmodijmmodij.jpeg',
    'Gemini_Generated_Image_4s339j4s339j4s33.jpeg',
)


def carregar_fontes(pasta):
    for family, file in (
        ('Lato', 'Lato-Regular.ttf'), ('Lato-Bold', 'Lato-Bold.ttf'), ('Display', 'Lato-Heavy.ttf'),
    ):
        pdfmetrics.registerFont(TTFont(family, str(pasta / file)))
    pdfmetrics.registerFont(TTFont('Blocks', '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'))
    pdfmetrics.registerFontFamily('Lato', normal='Lato', bold='Lato-Bold')


def decimal(value, places=1):
    return f'{value:,.{places}f}'.translate(str.maketrans({',': '.', '.': ','}))


def br(value):
    return decimal(value, 0)


def pct(n, total):
    return f'{decimal(100 * n / total)}%' if total else '—'


def variacao(value):
    return f'{decimal(value)}%' if value is not None else 'sem base comparável'


def markup(texto):
    return re.sub(r'\*\*(.*?)\*\*', r'<b>\1</b>', escape(str(texto)))


def style(size, lead, kind='Lato', color=dark, align=0):
    return ParagraphStyle('Censo', fontName=kind, fontSize=size, leading=lead, textColor=ct(color), alignment=align)


def par(texto, size=10, lead=14, kind='Lato', color=dark, align=0):
    return Paragraph(markup(texto), style(size, lead, kind, color, align))


class Relatorio:
    def ink(self, hexcode):
        self.cv.setFillColor(ct(hexcode))

    def stroke(self, hexcode):
        self.cv.setStrokeColor(ct(hexcode))

    def txt(self, x, y, s, sz=10, color=dark, font='Lato'):
        self.ink(color)
        self.cv.setFont(font, sz)
        self.cv.drawString(x, y, s)

    def right(self, x, y, s, sz=10, color=dark, font='Lato'):
        self.ink(color)
        self.cv.setFont(font, sz)
        self.cv.drawRightString(x, y, s)

    def para(self, s, role='body'):
        size, lead, space, col = {
            'body': (10.4, 15, 8, dark),
            'note': (8.7, 12, 8, muted),
            'editorial': (9.4, 12, 6, dark),
        }[role]
        p = par(s, size, lead, color=col)
        _, height = p.wrap(width, 700)
        p.drawOn(self.cv, left, self.y - height)
        self.y -= height + space

    def heading(self, s, sub=False):
        font = 'Lato-Bold'
        if not sub:
            self.cv.setFillColor(ct(green))
            self.cv.rect(left, self.y - 18, 3, 17, fill=1, stroke=0)
            self.txt(left + 12, self.y - 15, s, 19, forest, 'Display')
            self.y -= 29
        else:
            self.txt(left, self.y - 12, s, 12, dark, font)
            self.y -= 18

    def box(self, s, *, compact=False):
        size, leading, padding = (9.4, 12, 6) if compact else (10.2, 14, 8)
        p = par(s, size, leading)
        _, text_height = p.wrap(width - 23, 500)
        box_height = text_height + 2 * padding + 1
        self.ink(tint)
        self.cv.roundRect(left, self.y - box_height, width, box_height, 5, fill=1, stroke=0)
        self.ink(green)
        self.cv.rect(left, self.y - box_height, 2, box_height, fill=1, stroke=0)
        p.drawOn(self.cv, left + 11, self.y - text_height - padding)
        self.y -= box_height + 8

    def table(self, headers, rows, ratios, *, wrapwidth=None, legend=False):
        actual_width = wrapwidth or width
        columns = [actual_width * ratio / sum(ratios) for ratio in ratios]
        padding = 2.4
        data = []
        for i, row in enumerate([headers, *rows]):
            cells = []
            for j, value in enumerate(row):
                cell_style = style(
                    8.8 if i == 0 else 8.6, 10.3, 'Lato-Bold' if i == 0 else 'Lato',
                    '#ffffff' if i == 0 else dark, TA_CENTER if j > 0 else 0,
                )
                content = markup(value)
                if legend and i > 0 and j == 0:
                    content = f'<font name="Blocks" color="{swatches[i - 1]}">■</font>  ' + content
                cells.append(Paragraph(content, cell_style))
            data.append(cells)
        table = Table(data, colWidths=columns, hAlign='LEFT')
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), ct(forest)),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [ct(gray), colors.white]),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('LEFTPADDING', (0, 0), (-1, -1), 7),
            ('RIGHTPADDING', (0, 0), (-1, -1), 7),
            ('TOPPADDING', (0, 0), (-1, -1), padding),
            ('BOTTOMPADDING', (0, 0), (-1, -1), padding),
            ('LINEBELOW', (0, -1), (-1, -1), 0.35, ct(border)),
        ]))
        _, table_height = table.wrap(actual_width, 700)
        table.drawOn(self.cv, left, self.y - table_height)
        self.y -= table_height + 9

    def blockbars(self, caption, members, *, unidade='Respostas', cor_barra='#628641'):
        if not members:
            self.para('Nenhuma UF informada no recorte.', 'note')
            return
        peak = max(1, max((v for _, v in members)))
        label_width = width * 0.53 if caption != 'UF' else 66
        bar_width = width - label_width - 80
        self.ink(forest)
        self.cv.roundRect(left, self.y - 20, width, 20, 3, fill=1, stroke=0)
        self.txt(left + 9, self.y - 13, caption, 9, '#FFFFFF', 'Lato-Bold')
        self.txt(left + label_width, self.y - 13, 'Barras', 9, '#FFFFFF', 'Lato-Bold')
        self.right(left + width - 9, self.y - 13, unidade, 9, '#FFFFFF', 'Lato-Bold')
        self.y -= 20
        for idx, (label, value) in enumerate(members):
            self.ink(gray if idx % 2 == 0 else '#FFFFFF')
            self.cv.rect(left, self.y - 17, width, 17, fill=1, stroke=0)
            self.txt(left + 9, self.y - 11.5, label, 9)
            self.ink('#DCE7D4')
            self.cv.roundRect(left + label_width, self.y - 11, bar_width, 5, 2.5, fill=1, stroke=0)
            if value:
                self.ink(cor_barra)
                self.cv.roundRect(left + label_width, self.y - 11, bar_width * value / peak, 5, 2.5, fill=1, stroke=0)
            self.right(left + width - 9, self.y - 11.5, br(value), 9, forest, 'Lato-Bold')
            self.y -= 17
        self.y -= 10

    def horizontal(self, items, ceiling=100, counts=None):
        label_w = 127
        available = width - label_w - (89 if counts else 58)
        for label, value in items:
            cy = self.y - 10
            self.txt(left, cy - 2, label, 9)
            self.ink(gray)
            self.cv.roundRect(left + label_w, cy - 3, available, 7, 3, fill=1, stroke=0)
            if value:
                self.ink('#628641')
                self.cv.roundRect(left + label_w, cy - 3, max(1.5, available * value / ceiling), 7, 2, fill=1, stroke=0)
            s = variacao(value) if value is not None else '—'
            if counts is not None:
                s += f' · {br(counts[label])}'
            self.right(left + width, cy - 2, s, 9, dark, 'Lato-Bold')
            self.y -= 15
        self.y -= 6

    def sectors(self, values, total, center_y, *, donut=False, center=''):
        cx = left + width - 67
        radius = 45
        start = 90
        for value, color in zip(values, swatches):
            sweep = 360 * value / total
            if sweep:
                self.ink(color)
                self.cv.wedge(cx - radius, center_y - radius, cx + radius, center_y + radius, start, -sweep, fill=1, stroke=0)
                start -= sweep
        if donut:
            self.ink('#ffffff')
            self.cv.circle(cx, center_y, 25, fill=1, stroke=0)
            self.cv.setFont('Lato-Bold', 12)
            self.ink(dark)
            self.cv.drawCentredString(cx, center_y - 4, center)

    def timeline(self):
        dates, series, accum = zip(*self.dados.dias)
        raw = max(accum) / 4
        magnitude = 10 ** floor(log10(raw))
        axis_step = max(1, ceil(raw / magnitude) * int(magnitude))
        top = axis_step * 4
        chart_top = self.y
        ox = left + 42
        rightx = w - left - 19
        bottom = self.y - 87
        chart_height = 66
        step = (rightx - ox - 26) / max(1, len(dates) - 1)
        first = ox + 13 if len(dates) > 1 else (ox + rightx) / 2
        self.ink(gray)
        self.cv.roundRect(left, bottom - 25, width, 112, 6, fill=1, stroke=0)
        for val in range(0, top + 1, axis_step):
            py = bottom + chart_height * val / top
            self.stroke(border)
            self.cv.setLineWidth(0.45)
            self.cv.line(ox, py, rightx, py)
            self.right(ox - 8, py - 3, br(val), 8, muted)
        for seq, color, name, xoff in [(series, forest, 'Respostas do dia', 0), (accum, '#426478', 'Acumulado', 118)]:
            draw = [(first + i * step, bottom + chart_height * v / top) for i, v in enumerate(seq)]
            self.stroke(color)
            self.cv.setLineWidth(2.0)
            for a, b in zip(draw, draw[1:]):
                self.cv.line(*a, *b)
            self.ink(color)
            for x, yy in draw:
                self.cv.circle(x, yy, 3, stroke=0, fill=1)
            self.stroke(color)
            self.cv.line(ox + xoff, chart_top - 13, ox + xoff + 15, chart_top - 13)
            self.txt(ox + xoff + 20, chart_top - 16, name, 8.6, dark)
        for i, d in enumerate(dates):
            self.cv.setFont('Lato', 8.1)
            self.ink(muted)
            self.cv.drawCentredString(first + i * step, bottom - 13, d.strftime('%d/%m'))
        self.y = bottom - 32

    def wordcloud(self):
        words = self.dados.palavras
        if not words:
            self.para('Sem termos com três ou mais ocorrências no recorte.', 'note')
            return
        maior = words[0][1]
        terms = []
        for word, count in words:
            size = round(9 + 9 * count / maior, 1)
            color = forest if count >= 7 else dark
            term = f'<b>{escape(word)}</b>' if count >= 7 else escape(word)
            terms.append(f'<font size="{size}" color="{color}">{term} <font size="8">({br(count)})</font></font>')
        p = Paragraph(' &nbsp;·&nbsp; '.join(terms), style(9, 20))
        _, th = p.wrap(width - 20, 500)
        self.ink(gray)
        self.cv.roundRect(left, self.y - th - 12, width, th + 12, 5, fill=1, stroke=0)
        p.drawOn(self.cv, left + 10, self.y - th - 4)
        self.y -= th + 19

    def draw_art(self, filename, x, bottom, img_width, img_height):
        with Image.open(self.assets / filename) as original:
            im = original.convert('RGB')
            im.thumbnail((1900, 1000), Image.Resampling.LANCZOS)
            expected = img_width / img_height
            cropped_h = round(im.width / expected)
            cropped_w = round(im.height * expected)
            if cropped_h < im.height:
                margin = (im.height - cropped_h) // 2
                im = im.crop((0, margin, im.width, margin + cropped_h))
            elif cropped_w < im.width:
                margin = (im.width - cropped_w) // 2
                im = im.crop((margin, 0, margin + cropped_w, im.height))
            jpg = BytesIO()
            im.save(jpg, format='JPEG', quality=89, optimize=True)
            self.cv.drawImage(ImageReader(jpg), x, bottom, img_width, img_height)

    def footer(self):
        self.stroke(border)
        self.cv.setLineWidth(0.6)
        self.cv.line(left, 43, w - left, 43)
        self.txt(left, 27, institution, 8.5, muted)
        self.right(w - left, 27, f'Página {self.page} de {self.total_pages}', 8.5, muted)

    def start_page(self, label):
        self.page += 1
        if self.page > 1:
            self.cv.showPage()
        self.cv.bookmarkPage(f'pagina{self.page}')
        self.cv.addOutlineEntry(label, f'pagina{self.page}')
        if self.page == 1:
            return
        self.ink(forest)
        self.cv.rect(0, h - 6, w, 6, fill=1, stroke=0)
        self.header()
        self.stroke(border)
        self.cv.setLineWidth(0.6)
        self.cv.line(left, h - 50, w - left, h - 50)
        self.footer()
        self.y = h - 68

    def header(self):
        self.cv.drawImage(str(self.logo), left, h - 43, 21, 21, mask='auto')
        self.txt(left + 29, h - 36, 'QGIS Brasil', 12, dark, 'Display')
        self.right(w - left, h - 35, f'Edição nº {self.edicao}  /  {self.data}', 9, muted, 'Lato-Bold')

    def finish_page(self):
        if self.y < 52:
            raise ValueError(f'O conteúdo ultrapassou a área útil da página {self.page}.')

    def indicators(self, bottom, cover=False):
        values = [(br(self.dados.total), 'Total de respostas'), (br(self.dados.municipios), 'Municípios alcançados'), (f'{len(self.dados.ufs)}/{len(UFS)}', 'Estados (UFs)')]
        gap = 10
        card_width = (width - 2 * gap) / 3
        card_h = 90 if cover else 70
        for idx, (number, label) in enumerate(values):
            x = left + idx * (card_width + gap)
            self.ink(forest if cover and idx == 0 else tint)
            self.cv.roundRect(x, bottom, card_width, card_h, 6, fill=1, stroke=0)
            self.ink(orange if cover and idx == 0 else '#628641')
            self.cv.roundRect(x + 13, bottom + card_h - 15, 23, 3, 1.5, fill=1, stroke=0)
            self.txt(x + 13, bottom + (33 if cover else 25), number, 32 if cover else 26, '#FFFFFF' if cover and idx == 0 else forest, 'Display')
            self.txt(x + 14, bottom + (16 if cover else 11), label, 10, '#FFFFFF' if cover and idx == 0 else dark, 'Lato-Bold')

    total_pages = 6

    def __init__(self, arquivo, dados, edicao, emissao, assets, editorial):
        self.cv = canvas.Canvas(str(arquivo), pagesize=A4, pageCompression=1, lang='pt-BR')
        self.dados = dados
        self.edicao = edicao
        self.emissao = emissao
        self.data = emissao.strftime('%d/%m/%Y')
        self.assets = assets
        self.logo = assets / LOGO
        self.editorial = editorial
        self.page = 0
        self.y = h - 68
        self.cv.setTitle('Censo QGIS Brasil — Relatório Diário de Acompanhamento')
        self.cv.setAuthor(institution)
        self.cv.setSubject(f'Edição nº {edicao} — {self.data}')

    def gerar(self):
        self.capa()
        for secao in (
            self.metricas, self.perfil, self.tecnica_e_engajamento, self.qualitativa, self.resumo,
        ):
            secao()
            self.finish_page()
        self.cv.save()

    def capa(self):
        self.start_page('Capa')
        self.ink('#F1F5E9')
        self.cv.rect(0, 0, w, h, fill=1, stroke=0)
        self.ink(forest)
        self.cv.rect(0, h - 8, w, 8, fill=1, stroke=0)
        self.ink('#FFFFFF')
        self.cv.roundRect(left, 710, 69, 69, 9, fill=1, stroke=0)
        self.cv.drawImage(str(self.logo), left + 9, 719, 51, 49.6, mask='auto')
        self.txt(left + 81, 747, 'QGIS Brasil', 17, dark, 'Display')
        self.txt(left + 81, 729, 'Em cooperação com OSGeo', 10.5, muted)
        self.right(w - left, 748, f'EDIÇÃO Nº {self.edicao}', 10.5, forest, 'Lato-Bold')
        meses = ('janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro').split()
        self.right(w - left, 730, f'{self.emissao.day} de {meses[self.emissao.month - 1]} de {self.emissao.year}', 10.5, muted)
        self.stroke(border)
        self.cv.setLineWidth(.7)
        self.cv.line(left, 687, w - left, 687)
        self.txt(left, 650, 'Relatório diário de acompanhamento', 18, forest, 'Lato-Bold')
        self.txt(left, 586, 'Censo da comunidade', 43, dark, 'Display')
        self.txt(left, 526, 'QGIS Brasil', 55, forest, 'Display')
        self.ink(orange)
        self.cv.roundRect(left, 497, 52, 4, 2, fill=1, stroke=0)
        self.draw_art(ARTES[0], 0, 209, w, 252.5)
        self.indicators(91, cover=True)
        self.txt(left, 59, f'Dados até {self.dados.fim:%d/%m/%Y às %Hh%M}, horário de Fortaleza', 9, muted)
        self.footer()

    def metricas(self):
        d = self.dados
        self.start_page('Métricas gerais e evolução temporal')
        self.heading('1. Métricas gerais')
        self.indicators(self.y - 70)
        self.y -= 82
        self.box(f'**Novas respostas nas últimas 24h: {br(d.ritmo.atual)}** · Variação: {variacao(d.ritmo.percentual)}.')
        self.para(
            f'Comparação com as 24h anteriores ({br(d.ritmo.anterior)} respostas), até o último envio '
            f'em {d.fim:%d/%m/%Y às %Hh%M}. A coluna Submitted at foi convertida de UTC para America/Fortaleza.',
            'note',
        )
        self.heading('2. Evolução temporal')
        self.timeline()
        self.table(
            ['Data', 'Respostas do dia', 'Acumulado'],
            [[f'{dia:%d/%m/%Y}' + (' (parcial)' if dia in (d.inicio, d.fim.date()) else ''),
              br(total), br(acumulado)] for dia, total, acumulado in d.dias],
            [1.5, 1, 1],
        )
        if d.media_diaria is None:
            self.para('Ainda não há dias completos para estimar o ritmo diário.', 'note')
        else:
            self.para(
                f'Média de {decimal(d.media_diaria)} respostas por dia nos {d.dias_completos} '
                f'dias completos disponíveis (até sete). Projeção indicativa para sete dias: '
                f'**{br(round(d.media_diaria * 7))} novas respostas**, se o ritmo se mantiver.',
            )
        self.heading('3. Regionalização')
        self.heading('3.1 Top 5 estados', True)
        self.blockbars('UF', ranking(d.ufs)[:5])

    def perfil(self):
        d = self.dados
        self.start_page('Regionalização e perfil do usuário')
        self.heading('3.2 Distribuição por região', True)
        top = self.y
        self.table(
            ['Região', 'Usuários', '%', 'Setor'],
            [[nome, br(n), pct(n, d.total), decimal(n / d.total * 360) + '°'] for nome, n in d.regioes.items()],
            [1.45, .75, .7, .7], wrapwidth=width - 150, legend=True,
        )
        self.sectors(d.regioes.values(), d.total, (top + self.y + 7) / 2)
        altas = [v for v in (d.destaque_uf, d.destaque_municipio) if v]
        if altas:
            destaques = ' · '.join(
                f'{v.local} +{decimal(v.percentual)}% ({br(v.anterior)} → {br(v.atual)})' for v in altas
            )
            self.box('**Destaque do dia** · ' + destaques)
        else:
            self.box('**Destaque do dia** · Nenhuma alta identificada nas localidades com envios na janela anterior.')
        self.para('O ranking compara as janelas de 24h e considera localidades com ao menos um envio na janela anterior.', 'note')
        self.heading('4. Perfil do usuário')
        self.heading('4.1 Top 5 áreas de atuação', True)
        self.blockbars('Área temática declarada', d.areas)
        self.heading('4.2 Vínculos institucionais', True)
        top = self.y
        self.table(
            ['Vínculo', 'Usuários', '%'],
            [[nome, br(d.vinculos[nome]), pct(d.vinculos[nome], d.total)] for nome in VINCULOS],
            [2, .65, .7], wrapwidth=width - 150, legend=True,
        )
        self.sectors([d.vinculos[v] for v in VINCULOS], d.total, (top + self.y + 7) / 2, donut=True, center=br(d.total))
        self.para('Universidade inclui estudantes e docentes que escolheram esse vínculo. Outro reúne categorias sem vínculo equivalente.', 'note')
        self.heading('4.3 Área de atuação × vínculo institucional', True)
        self.table(
            ['Área temática', 'Órgão Público', 'Universidade', 'Empresa Privada', 'Autônomo / Consultor', 'Outro'],
            [[nome, *map(br, linha)] for (nome, _), linha in zip(d.areas, d.cruzamento)],
            [2.36, .83, .9, .85, .94, .54],
        )
        self.para('Áreas temáticas aceitam múltiplas marcações. Cada célula conta os envios que assinalaram a área e declararam o vínculo.', 'note')

    def tecnica_e_engajamento(self):
        d = self.dados
        self.start_page('Perfil técnico e engajamento')
        self.heading('5. Perfil técnico')
        self.heading('5.1 Sistemas operacionais', True)
        self.horizontal([(nome, 100 * n / d.total) for nome, n in d.sistemas.items()], counts=d.sistemas)
        self.para('Seleção múltipla. As proporções usam o total de envios e podem ultrapassar 100% em conjunto.', 'note')
        self.heading('5.2 Tempo de uso do QGIS', True)
        top = self.y
        faixas = list(TEMPOS) + (['Não informado'] if d.tempos['Não informado'] else [])
        self.table(
            ['Faixa de tempo', 'Usuários', '%'],
            [[nome, br(d.tempos[nome]), pct(d.tempos[nome], d.total)] for nome in faixas],
            [2, .65, .7], wrapwidth=width - 150, legend=True,
        )
        self.sectors([d.tempos[nome] for nome in faixas], d.total, (top + self.y + 7) / 2)
        self.para('A categoria “Ainda não usa” representa quem declarou interesse em começar.', 'note')
        self.heading('5.3 Análise de correlação', True)
        if d.associacao:
            area, v, p, n = d.associacao
            self.para(
                f'Entre as áreas líderes, {area} apresentou a maior associação com o tempo de uso '
                f'(V de Cramér = {decimal(v, 2)}, p ajustado = {decimal(p, 4)}, {br(n)} usuários com tempo declarado).',
            )
        else:
            self.para('A distribuição das respostas ainda não permite estimar a associação.', 'note')
        if d.tempos_universidade:
            faixa, n = ranking(d.tempos_universidade)[0]
            self.para(
                f'Na Universidade, a faixa mais comum foi {faixa} ({br(n)} de {br(d.vinculos["Universidade"])}), '
                f'com {br(d.tempos_universidade["Iniciante (<1 ano)"])} iniciantes e '
                f'{br(d.tempos_universidade["Veterano (10+ anos)"])} veteranos.', 'note',
            )
        self.heading('6. Engajamento')
        self.horizontal(
            [(nome, 100 * n / total if total else None) for nome, (n, total) in zip(
                ['Ajudar em eventos', 'Associar-se', 'Doar ou comprar produtos'], d.interesses,
            )],
        )
        itens = [
            'Interesse em ajudar na organização de eventos', 'Interesse em se associar ao QGIS Brasil',
            'Interesse em doar / comprar produtos (camisetas, canecas)',
        ]
        self.table(
            ['Indicador', 'Sim', '%', 'Potencial estimado (nº pessoas)'],
            [[nome, f'{br(n)} de {br(total)}', pct(n, total), br(n)] for nome, (n, total) in zip(itens, d.interesses)],
            [3.45, 1, .75, 1.25],
        )
        self.para(
            f'Percentuais sobre respostas válidas. São {br(d.doacoes)} interessados em doação, '
            f'{br(d.compras)} em compra e {br(d.ambos)} em ambas. Cada pessoa conta uma vez no total combinado.',
            'note',
        )
        self.box(
            f'**Potencial imediato de captação de voluntários: {br(d.voluntarios)} pessoas.** '
            f'Desse total, {br(d.divulgacao)} autorizaram e-mail e se ofereceram para divulgar o Censo.',
        )
        self.para(
            f'O e-mail foi autorizado em {br(d.autorizacoes[0])} de {br(d.autorizacoes[1])} respostas sobre contato.',
            'note',
        )

    def qualitativa(self):
        d = self.dados
        self.start_page('Análise qualitativa')
        self.heading('7. Análise qualitativa')
        sentimentos = self.editorial.get('sentimentos', {})
        citacoes = self.editorial.get('citacoes', [])
        altura_arte = 105 if sentimentos and citacoes else 145
        self.draw_art(ARTES[1], left, self.y - altura_arte, width, altura_arte)
        self.y -= altura_arte + 16
        self.heading('7.1 Nuvem de palavras', True)
        self.wordcloud()
        self.para(f'Frequência nos {br(d.comentarios)} comentários. A contagem exclui palavras funcionais, endereços de e-mail e URLs.', 'note')
        self.heading('7.2 Sentimentos predominantes', True)
        if sentimentos:
            for rotulo, texto in sentimentos.items():
                self.para(f'**{rotulo}.** {texto}', 'editorial')
        else:
            self.para('Síntese editorial pendente de revisão nesta edição.', 'note')
        self.heading('7.3 Top 3 cidades sugeridas para eventos presenciais', True)
        for i, (cidade, total) in enumerate(d.cidades_evento, 1):
            self.para(f'{i}. **{cidade}** · {br(total)} menções', 'note')
        self.para(
            'Grafias e sufixos de UF foram padronizados. Uma resposta pode citar mais de uma cidade.'
            if d.cidades_evento else 'Nenhuma cidade reconhecida nas sugestões desta edição.',
            'note',
        )
        self.heading('7.4 Citações anônimas representativas', True)
        if citacoes:
            for citacao in citacoes:
                self.box(f'“{citacao}”', compact=True)
        else:
            self.para('Sem citações revisadas para publicação nesta edição.', 'note')

    def resumo(self):
        d = self.dados
        self.start_page('Resumo executivo')
        self.heading('8. Resumo executivo')
        self.draw_art(ARTES[2], left, self.y - 192, width, 192)
        self.y -= 196
        self.para('Ilustração da campanha do Censo QGIS Brasil.', 'note')
        self.y -= 7
        if d.destaque_uf:
            v = d.destaque_uf
            descoberta = f'{v.local} passou de {br(v.anterior)} para {br(v.atual)} respostas nas janelas comparáveis.'
        else:
            descoberta = f'O Censo soma {br(d.total)} respostas em {br(d.municipios)} municípios.'
        if d.ritmo.percentual is None:
            ritmo = f'As últimas 24h tiveram {br(d.ritmo.atual)} respostas. A janela anterior ainda não oferece base comparável.'
        else:
            ritmo = f'As últimas 24h tiveram {br(d.ritmo.atual)} respostas. A variação frente à janela anterior foi de {variacao(d.ritmo.percentual)}.'
        ausentes = [uf for uf in UFS if not d.ufs[uf]]
        if not ausentes:
            passo = 'Reforçar a divulgação nos estados com menor participação.'
        elif len(ausentes) <= 5:
            passo = f'Mobilizar redes locais nas UFs ainda sem respostas ({", ".join(ausentes)}).'
        else:
            passo = f'Ampliar a divulgação nas {len(ausentes)} UFs ainda sem respostas.'
        meta = f'Alcançar {br(ceil(d.media_diaria))} novas respostas, referência da média dos dias completos.' if d.media_diaria is not None else 'Aguardar dias completos de coleta para estabelecer a referência diária.'
        for rotulo, texto in (
            ('Descoberta do dia', descoberta),
            ('Oportunidade imediata', f'{br(d.voluntarios)} interessados em organizar eventos autorizaram contato por e-mail.'),
            ('Ponto de atenção', ritmo),
            ('Próximo passo', passo),
            ('Meta sugerida', meta),
        ):
            self.box(f'**{rotulo}.** {texto}')
        self.para(f'**Comunidade QGIS Brasil | OSGeo** · Relatório gerado em {self.emissao:%d/%m/%Y às %H:%M}', 'note')
        self.para(f'Fonte: Censo de Usuários QGIS Brasil — base de {br(d.total)} respostas', 'note')
        self.para(
            f'**Auditoria:** {br(d.total)} respostas com consentimento processadas na aba “respostas”, '
            f'uma por ID. A aba “arquivo” contém {br(d.arquivados)} registros históricos excluídos.',
            'note',
        )
