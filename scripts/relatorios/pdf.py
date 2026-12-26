"""Diagramação em seis páginas do relatório diário do Censo QGIS Brasil (pt-BR e en)."""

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
from i18n import (
    AREAS_EN,
    REGIOES_EN,
    SENTIMENTOS_EN,
    SISTEMAS_EN,
    TEMPOS_EN,
    VINCULOS_EN,
    fmt_data_curta,
    fmt_data_extenso,
    fmt_data_hora,
    fmt_decimal,
    fmt_dia_mes,
    fmt_int,
    fmt_pct,
    fmt_variacao,
    normalizar_idioma,
    traduzir_categoria,
)

green, dark, gray = '#A7BF38', '#1D302A', '#F3F6EF'
muted, tint, forest = '#465B51', '#EDF3D9', '#284E35'
border, orange = '#D3DDD0', '#E8A650'
swatches = ['#628641', '#ABBF3C', '#244C39', '#C3863B', '#567A81', '#736489', '#A5AA9D']
institution = 'Comunidade QGIS Brasil em cooperação com OSGeo'
INSTITUTION_BY_LANG = {
    'pt-BR': institution,
    'en': 'QGIS Brazil Community in cooperation with OSGeo',
}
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
    return fmt_decimal(value, places, 'pt-BR')


def br(value):
    return fmt_int(value, 'pt-BR')


def pct(n, total):
    return fmt_pct(n, total, 'pt-BR')


def variacao(value):
    return fmt_variacao(value, 'pt-BR')


def markup(texto):
    return re.sub(r'\*\*(.*?)\*\*', r'<b>\1</b>', escape(str(texto)))


def style(size, lead, kind='Lato', color=dark, align=0):
    return ParagraphStyle('Censo', fontName=kind, fontSize=size, leading=lead, textColor=ct(color), alignment=align)


def par(texto, size=10, lead=14, kind='Lato', color=dark, align=0):
    return Paragraph(markup(texto), style(size, lead, kind, color, align))


class Relatorio:
    total_pages = 6

    def __init__(self, arquivo, dados, edicao, emissao, assets, editorial, idioma='pt-BR'):
        self.idioma = normalizar_idioma(idioma)
        self.en = self.idioma == 'en'
        self.cv = canvas.Canvas(str(arquivo), pagesize=A4, pageCompression=1, lang=self.idioma)
        self.dados = dados
        self.edicao = edicao
        self.emissao = emissao
        self.data = fmt_data_curta(emissao, self.idioma)
        self.assets = assets
        self.logo = assets / LOGO
        self.editorial = editorial
        self.page = 0
        self.y = h - 68
        self.cv.setTitle(
            'QGIS Brazil Census — Daily Tracking Report' if self.en
            else 'Censo QGIS Brasil — Relatório Diário de Acompanhamento'
        )
        self.cv.setAuthor(INSTITUTION_BY_LANG[self.idioma])
        self.cv.setSubject(
            f'Edition #{edicao} — {self.data}' if self.en else f'Edição nº {edicao} — {self.data}'
        )

    def n(self, valor):
        return fmt_int(valor, self.idioma)

    def dec(self, valor, casas=1):
        return fmt_decimal(valor, casas, self.idioma)

    def pc(self, num, total):
        return fmt_pct(num, total, self.idioma)

    def var(self, valor):
        return fmt_variacao(valor, self.idioma)

    def t(self, pt, en):
        return en if self.en else pt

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

    def blockbars(self, caption, members, *, unidade=None, cor_barra='#628641'):
        if unidade is None:
            unidade = self.t('Respostas', 'Responses')
        if not members:
            self.para(self.t('Nenhuma UF informada no recorte.', 'No federative unit reported in this slice.'), 'note')
            return
        peak = max(1, max((v for _, v in members)))
        label_width = width * 0.53 if caption not in ('UF', 'State (UF)') else 66
        bar_width = width - label_width - 80
        self.ink(forest)
        self.cv.roundRect(left, self.y - 20, width, 20, 3, fill=1, stroke=0)
        self.txt(left + 9, self.y - 13, caption, 9, '#FFFFFF', 'Lato-Bold')
        self.txt(left + label_width, self.y - 13, self.t('Barras', 'Distribution'), 9, '#FFFFFF', 'Lato-Bold')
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
            self.right(left + width - 9, self.y - 11.5, self.n(value), 9, forest, 'Lato-Bold')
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
            s = self.var(value) if value is not None else '—'
            if counts is not None:
                s += f' · {self.n(counts[label])}'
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
            self.right(ox - 8, py - 3, self.n(val), 8, muted)
        for seq, color, name, xoff in [
            (series, forest, self.t('Respostas do dia', 'Daily responses'), 0),
            (accum, '#426478', self.t('Acumulado', 'Cumulative'), 118),
        ]:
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
            self.cv.drawCentredString(first + i * step, bottom - 13, fmt_dia_mes(d, self.idioma))
        self.y = bottom - 32

    def wordcloud(self):
        words = self.dados.palavras
        if not words:
            self.para(
                self.t(
                    'Sem termos com três ou mais ocorrências no recorte.',
                    'No terms with three or more occurrences in this slice.',
                ),
                'note',
            )
            return
        maior = words[0][1]
        terms = []
        for word, count in words:
            size = round(9 + 9 * count / maior, 1)
            color = forest if count >= 7 else dark
            term = f'<b>{escape(word)}</b>' if count >= 7 else escape(word)
            terms.append(f'<font size="{size}" color="{color}">{term} <font size="8">({self.n(count)})</font></font>')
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
        self.txt(left, 27, INSTITUTION_BY_LANG[self.idioma], 8.5, muted)
        self.right(
            w - left, 27,
            self.t(f'Página {self.page} de {self.total_pages}', f'Page {self.page} of {self.total_pages}'),
            8.5, muted,
        )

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
        self.txt(left + 29, h - 36, self.t('QGIS Brasil', 'QGIS Brazil'), 12, dark, 'Display')
        self.right(
            w - left, h - 35,
            self.t(f'Edição nº {self.edicao}  /  {self.data}', f'Edition #{self.edicao}  /  {self.data}'),
            9, muted, 'Lato-Bold',
        )

    def finish_page(self):
        if self.y < 52:
            raise ValueError(f'O conteúdo ultrapassou a área útil da página {self.page}.')

    def indicators(self, bottom, cover=False):
        values = [
            (self.n(self.dados.total), self.t('Total de respostas', 'Total responses')),
            (self.n(self.dados.municipios), self.t('Municípios alcançados', 'Municipalities reached')),
            (f'{len(self.dados.ufs)}/{len(UFS)}', self.t('UFs representadas', 'Federative Units (UFs)')),
        ]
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

    def gerar(self):
        self.capa()
        for secao in (
            self.metricas, self.perfil, self.tecnica_e_engajamento, self.qualitativa, self.resumo,
        ):
            secao()
            self.finish_page()
        self.cv.save()

    def capa(self):
        self.start_page(self.t('Capa', 'Cover'))
        self.ink('#F1F5E9')
        self.cv.rect(0, 0, w, h, fill=1, stroke=0)
        self.ink(forest)
        self.cv.rect(0, h - 8, w, 8, fill=1, stroke=0)
        self.ink('#FFFFFF')
        self.cv.roundRect(left, 710, 69, 69, 9, fill=1, stroke=0)
        self.cv.drawImage(str(self.logo), left + 9, 719, 51, 49.6, mask='auto')
        self.txt(left + 81, 747, self.t('QGIS Brasil', 'QGIS Brazil'), 17, dark, 'Display')
        self.txt(left + 81, 729, self.t('Em cooperação com OSGeo', 'In cooperation with OSGeo'), 10.5, muted)
        self.right(w - left, 748, self.t(f'EDIÇÃO Nº {self.edicao}', f'EDITION #{self.edicao}'), 10.5, forest, 'Lato-Bold')
        self.right(w - left, 730, fmt_data_extenso(self.emissao, self.idioma), 10.5, muted)
        self.stroke(border)
        self.cv.setLineWidth(.7)
        self.cv.line(left, 687, w - left, 687)
        self.txt(left, 650, self.t('Relatório diário de acompanhamento', 'Daily tracking report'), 18, forest, 'Lato-Bold')
        self.txt(left, 586, self.t('Censo da comunidade', 'Community Census'), 43, dark, 'Display')
        self.txt(left, 526, self.t('QGIS Brasil', 'QGIS Brazil'), 55, forest, 'Display')
        self.ink(orange)
        self.cv.roundRect(left, 497, 52, 4, 2, fill=1, stroke=0)
        self.draw_art(ARTES[0], 0, 209, w, 252.5)
        self.indicators(91, cover=True)
        self.txt(
            left, 59,
            self.t(
                f'Dados até {fmt_data_hora(self.dados.fim, "pt-BR")}, horário de Fortaleza',
                f'Data through {fmt_data_hora(self.dados.fim, "en")} (America/Fortaleza)',
            ),
            9, muted,
        )
        self.footer()

    def metricas(self):
        d = self.dados
        self.start_page(self.t('Métricas gerais e evolução temporal', 'General metrics and timeline'))
        self.heading(self.t('1. Métricas gerais', '1. General metrics'))
        self.indicators(self.y - 70)
        self.y -= 82
        self.box(
            self.t(
                f'**Novas respostas nas últimas 24h: {self.n(d.ritmo.atual)}** · Variação: {self.var(d.ritmo.percentual)}.',
                f'**New responses in the last 24h: {self.n(d.ritmo.atual)}** · Change: {self.var(d.ritmo.percentual)}.',
            )
        )
        self.para(
            self.t(
                f'Comparação com as 24h anteriores ({self.n(d.ritmo.anterior)} respostas), até o último envio '
                f'em {fmt_data_hora(d.fim, "pt-BR")}. A coluna Submitted at foi convertida de UTC para America/Fortaleza.',
                f'Comparison against the previous 24h window ({self.n(d.ritmo.anterior)} responses), up to the latest submission '
                f'on {fmt_data_hora(d.fim, "en")}. Submitted at timestamps were converted from UTC to America/Fortaleza.',
            ),
            'note',
        )
        self.heading(self.t('2. Evolução temporal', '2. Timeline'))
        self.timeline()
        parcial = self.t(' (parcial)', ' (partial)')
        self.table(
            [self.t('Data', 'Date'), self.t('Respostas do dia', 'Daily responses'), self.t('Acumulado', 'Cumulative')],
            [[fmt_data_curta(dia, self.idioma) + (parcial if dia in (d.inicio, d.fim.date()) else ''),
              self.n(total), self.n(acumulado)] for dia, total, acumulado in d.dias],
            [1.5, 1, 1],
        )
        if d.media_diaria is None:
            self.para(
                self.t(
                    'Ainda não há dias completos para estimar o ritmo diário.',
                    'There are not enough full collection days yet to estimate the daily pace.',
                ),
                'note',
            )
        else:
            self.para(
                self.t(
                    f'Média de {self.dec(d.media_diaria)} respostas por dia nos {d.dias_completos} '
                    f'dias completos disponíveis (até sete). Projeção indicativa para sete dias: '
                    f'**{self.n(round(d.media_diaria * 7))} novas respostas**, se o ritmo se mantiver.',
                    f'Average of {self.dec(d.media_diaria)} responses/day across {d.dias_completos} '
                    f'complete days available (up to seven). Indicative 7-day projection: '
                    f'**{self.n(round(d.media_diaria * 7))} new responses** if pace holds.',
                ),
            )
        self.heading(self.t('3. Regionalização', '3. Regional distribution'))
        self.heading(self.t('3.1 Top 5 UFs', '3.1 Top 5 Federative Units (UFs)'), True)
        self.blockbars(self.t('UF', 'UF'), ranking(d.ufs)[:5])

    def perfil(self):
        d = self.dados
        self.start_page(self.t('Regionalização e perfil do usuário', 'Regional distribution and user profile'))
        self.heading(self.t('3.2 Distribuição por região', '3.2 Distribution by region'), True)
        top = self.y
        self.table(
            [self.t('Região', 'Region'), self.t('Usuários', 'Users'), '%', self.t('Setor', 'Arc')],
            [[traduzir_categoria(nome, REGIOES_EN, self.idioma), self.n(n), self.pc(n, d.total), self.dec(n / d.total * 360) + '°']
             for nome, n in d.regioes.items()],
            [1.45, .75, .7, .7], wrapwidth=width - 150, legend=True,
        )
        self.sectors(d.regioes.values(), d.total, (top + self.y + 7) / 2)
        altas = [v for v in (d.destaque_uf, d.destaque_municipio) if v]
        if altas:
            destaques = ' · '.join(
                f'{v.local} +{self.dec(v.percentual)}% ({self.n(v.anterior)} → {self.n(v.atual)})' for v in altas
            )
            self.box(self.t('**Destaque do dia** · ', '**Daily highlight** · ') + destaques)
        else:
            self.box(
                self.t(
                    '**Destaque do dia** · Nenhuma alta identificada nas localidades com envios na janela anterior.',
                    '**Daily highlight** · No surge identified among localities active in the prior window.',
                )
            )
        self.para(
            self.t(
                'O ranking compara as janelas de 24h e considera localidades com ao menos um envio na janela anterior.',
                'The ranking compares 24h windows for localities with at least one submission in the prior window.',
            ),
            'note',
        )
        self.heading(self.t('4. Perfil do usuário', '4. User profile'))
        self.heading(self.t('4.1 Top 5 áreas de atuação', '4.1 Top 5 thematic areas'), True)
        self.blockbars(
            self.t('Área temática declarada', 'Declared thematic area'),
            [(traduzir_categoria(nome, AREAS_EN, self.idioma), n) for nome, n in d.areas],
        )
        self.heading(self.t('4.2 Vínculos institucionais', '4.2 Institutional affiliations'), True)
        top = self.y
        self.table(
            [self.t('Vínculo', 'Affiliation'), self.t('Usuários', 'Users'), '%'],
            [[traduzir_categoria(nome, VINCULOS_EN, self.idioma), self.n(d.vinculos[nome]), self.pc(d.vinculos[nome], d.total)]
             for nome in VINCULOS],
            [2, .65, .7], wrapwidth=width - 150, legend=True,
        )
        self.sectors([d.vinculos[v] for v in VINCULOS], d.total, (top + self.y + 7) / 2, donut=True, center=self.n(d.total))
        self.para(
            self.t(
                'Universidade inclui estudantes e docentes que escolheram esse vínculo. Outro reúne categorias sem vínculo equivalente.',
                'University includes students and faculty who selected this affiliation. Other groups remaining categories.',
            ),
            'note',
        )
        self.heading(self.t('4.3 Área de atuação × vínculo institucional', '4.3 Thematic area × institutional affiliation'), True)
        self.table(
            [
                self.t('Área temática', 'Thematic area'),
                self.t('Órgão Público', 'Public Sector'),
                self.t('Universidade', 'University'),
                self.t('Empresa Privada', 'Private Co.'),
                self.t('Autônomo / Consultor', 'Freelancer'),
                self.t('Outro', 'Other'),
            ],
            [[traduzir_categoria(nome, AREAS_EN, self.idioma), *(self.n(v) for v in linha)]
             for (nome, _), linha in zip(d.areas, d.cruzamento)],
            [2.36, .83, .9, .85, .94, .54],
        )
        self.para(
            self.t(
                'Áreas temáticas aceitam múltiplas marcações. Cada célula conta os envios que assinalaram a área e declararam o vínculo.',
                'Thematic areas allow multiple selections. Each cell counts submissions matching both area and affiliation.',
            ),
            'note',
        )

    def tecnica_e_engajamento(self):
        d = self.dados
        self.start_page(self.t('Perfil técnico e engajamento', 'Technical profile and engagement'))
        self.heading(self.t('5. Perfil técnico', '5. Technical profile'))
        self.heading(self.t('5.1 Sistemas operacionais', '5.1 Operating systems'), True)
        sistemas_trad = {traduzir_categoria(k, SISTEMAS_EN, self.idioma): v for k, v in d.sistemas.items()}
        self.horizontal([(nome, 100 * n / d.total) for nome, n in sistemas_trad.items()], counts=sistemas_trad)
        self.para(
            self.t(
                'Seleção múltipla. As proporções usam o total de envios e podem ultrapassar 100% em conjunto.',
                'Multiple selection. Shares use total submissions and may sum above 100%.',
            ),
            'note',
        )
        self.heading(self.t('5.2 Tempo de uso do QGIS', '5.2 QGIS experience'), True)
        top = self.y
        faixas = list(TEMPOS) + (['Não informado'] if d.tempos['Não informado'] else [])
        self.table(
            [self.t('Faixa de tempo', 'Experience bracket'), self.t('Usuários', 'Users'), '%'],
            [[traduzir_categoria(nome, TEMPOS_EN, self.idioma), self.n(d.tempos[nome]), self.pc(d.tempos[nome], d.total)]
             for nome in faixas],
            [2, .65, .7], wrapwidth=width - 150, legend=True,
        )
        self.sectors([d.tempos[nome] for nome in faixas], d.total, (top + self.y + 7) / 2)
        self.para(
            self.t(
                'A categoria “Ainda não usa” representa quem declarou interesse em começar.',
                '“Not using yet” represents respondents interested in getting started with QGIS.',
            ),
            'note',
        )
        self.heading(self.t('5.3 Análise de correlação', '5.3 Correlation analysis'), True)
        if d.associacao:
            area, v, p, n = d.associacao
            area_label = traduzir_categoria(area, AREAS_EN, self.idioma)
            self.para(
                self.t(
                    f'Entre as áreas líderes, {area_label} apresentou a maior associação com o tempo de uso '
                    f'(V de Cramér = {self.dec(v, 2)}, p ajustado = {self.dec(p, 4)}, {self.n(n)} usuários com tempo declarado).',
                    f'Among leading areas, {area_label} showed the strongest association with experience '
                    f'(Cramér’s V = {self.dec(v, 2)}, adjusted p = {self.dec(p, 4)}, {self.n(n)} respondents with declared tenure).',
                ),
            )
        else:
            self.para(
                self.t(
                    'A distribuição das respostas ainda não permite estimar a associação.',
                    'Current response distribution does not yet allow estimating correlation.',
                ),
                'note',
            )
        if d.tempos_universidade:
            faixa, n = ranking(d.tempos_universidade)[0]
            faixa_label = traduzir_categoria(faixa, TEMPOS_EN, self.idioma)
            self.para(
                self.t(
                    f'Na Universidade, a faixa mais comum foi {faixa_label} ({self.n(n)} de {self.n(d.vinculos["Universidade"])}), '
                    f'com {self.n(d.tempos_universidade["Iniciante (<1 ano)"])} iniciantes e '
                    f'{self.n(d.tempos_universidade["Veterano (10+ anos)"])} veteranos.',
                    f'In Academia, the most common bracket was {faixa_label} ({self.n(n)} of {self.n(d.vinculos["Universidade"])}), '
                    f'with {self.n(d.tempos_universidade["Iniciante (<1 ano)"])} beginners and '
                    f'{self.n(d.tempos_universidade["Veterano (10+ anos)"])} veterans.',
                ),
                'note',
            )
        self.heading(self.t('6. Engajamento', '6. Community engagement'))
        self.horizontal(
            [(nome, 100 * n / total if total else None) for nome, (n, total) in zip(
                [
                    self.t('Ajudar em eventos', 'Help with events'),
                    self.t('Associar-se', 'Become a member'),
                    self.t('Doar ou comprar produtos', 'Donate or buy merch'),
                ],
                d.interesses,
            )],
        )
        itens = [
            self.t('Interesse em ajudar na organização de eventos', 'Interest in helping organize events'),
            self.t('Interesse em se associar ao QGIS Brasil', 'Interest in joining QGIS Brazil'),
            self.t('Interesse em doar / comprar produtos (camisetas, canecas)', 'Interest in donating / buying community merch'),
        ]
        self.table(
            [
                self.t('Indicador', 'Indicator'),
                self.t('Sim', 'Yes'),
                '%',
                self.t('Potencial estimado (nº pessoas)', 'Estimated reach (people)'),
            ],
            [[nome, f'{self.n(n)} {self.t("de", "of")} {self.n(total)}', self.pc(n, total), self.n(n)]
             for nome, (n, total) in zip(itens, d.interesses)],
            [3.45, 1, .75, 1.25],
        )
        self.para(
            self.t(
                f'Percentuais sobre respostas válidas. São {self.n(d.doacoes)} interessados em doação, '
                f'{self.n(d.compras)} em compra e {self.n(d.ambos)} em ambas. Cada pessoa conta uma vez no total combinado.',
                f'Percentages over valid answers: {self.n(d.doacoes)} interested in donating, '
                f'{self.n(d.compras)} in merchandise, and {self.n(d.ambos)} in both (unique count in combined total).',
            ),
            'note',
        )
        self.box(
            self.t(
                f'**Potencial imediato de captação de voluntários: {self.n(d.voluntarios)} pessoas.** '
                f'Desse total, {self.n(d.divulgacao)} autorizaram e-mail e se ofereceram para divulgar o Censo.',
                f'**Immediate volunteer outreach potential: {self.n(d.voluntarios)} people.** '
                f'Of these, {self.n(d.divulgacao)} authorized email contact and offered to help promote the Census.',
            )
        )
        self.para(
            self.t(
                f'O e-mail foi autorizado em {self.n(d.autorizacoes[0])} de {self.n(d.autorizacoes[1])} respostas sobre contato.',
                f'Email contact was authorized in {self.n(d.autorizacoes[0])} of {self.n(d.autorizacoes[1])} responses.',
            ),
            'note',
        )

    def qualitativa(self):
        d = self.dados
        self.start_page(self.t('Análise qualitativa', 'Qualitative analysis'))
        self.heading(self.t('7. Análise qualitativa', '7. Qualitative analysis'))
        sentimentos = self.editorial.get('sentimentos', {})
        citacoes = self.editorial.get('citacoes', [])
        altura_arte = 105 if sentimentos and citacoes else 145
        self.draw_art(ARTES[1], left, self.y - altura_arte, width, altura_arte)
        self.y -= altura_arte + 16
        self.heading(self.t('7.1 Nuvem de palavras', '7.1 Word frequency cloud'), True)
        self.wordcloud()
        self.para(
            self.t(
                f'Frequência nos {self.n(d.comentarios)} comentários. A contagem exclui palavras funcionais, endereços de e-mail e URLs.',
                f'Term frequency across {self.n(d.comentarios)} comments (original Portuguese terms; excludes stopwords, emails, and URLs).',
            ),
            'note',
        )
        self.heading(self.t('7.2 Sentimentos predominantes', '7.2 Predominant sentiments'), True)
        if sentimentos:
            for rotulo, texto in sentimentos.items():
                rotulo_exib = traduzir_categoria(rotulo, SENTIMENTOS_EN, self.idioma)
                self.para(f'**{rotulo_exib}.** {texto}', 'editorial')
        else:
            self.para(
                self.t(
                    'Síntese editorial pendente de revisão nesta edição.',
                    'Editorial synthesis pending human review for this edition.',
                ),
                'note',
            )
        self.heading(self.t('7.3 Top 3 cidades sugeridas para eventos presenciais', '7.3 Top 3 suggested host cities for in-person events'), True)
        for i, (cidade, total) in enumerate(d.cidades_evento, 1):
            self.para(f'{i}. **{cidade}** · {self.n(total)} {self.t("menções", "mentions")}', 'note')
        self.para(
            self.t(
                'Grafias e sufixos de UF foram padronizados. Uma resposta pode citar mais de uma cidade.',
                'City spellings and UF codes were standardized. One respondent could suggest multiple cities.',
            )
            if d.cidades_evento else self.t(
                'Nenhuma cidade reconhecida nas sugestões desta edição.',
                'No city recognized among suggestions in this edition.',
            ),
            'note',
        )
        self.heading(self.t('7.4 Citações anônimas representativas', '7.4 Representative anonymous quotes'), True)
        if citacoes:
            for citacao in citacoes:
                self.box(f'“{citacao}”', compact=True)
        else:
            self.para(
                self.t(
                    'Sem citações revisadas para publicação nesta edição.',
                    'No reviewed quotes included for publication in this edition.',
                ),
                'note',
            )

    def resumo(self):
        d = self.dados
        self.start_page(self.t('Resumo executivo', 'Executive summary'))
        self.heading(self.t('8. Resumo executivo', '8. Executive summary'))
        self.draw_art(ARTES[2], left, self.y - 192, width, 192)
        self.y -= 196
        self.para(self.t('Ilustração da campanha do Censo QGIS Brasil.', 'QGIS Brazil Census campaign artwork.'), 'note')
        self.y -= 7
        if d.destaque_uf:
            v = d.destaque_uf
            descoberta = self.t(
                f'{v.local} passou de {self.n(v.anterior)} para {self.n(v.atual)} respostas nas janelas comparáveis.',
                f'{v.local} grew from {self.n(v.anterior)} to {self.n(v.atual)} responses across comparable 24h windows.',
            )
        else:
            descoberta = self.t(
                f'O Censo soma {self.n(d.total)} respostas em {self.n(d.municipios)} municípios.',
                f'The Census totals {self.n(d.total)} responses across {self.n(d.municipios)} municipalities.',
            )
        if d.ritmo.percentual is None:
            ritmo = self.t(
                f'As últimas 24h tiveram {self.n(d.ritmo.atual)} respostas. A janela anterior ainda não oferece base comparável.',
                f'The last 24h recorded {self.n(d.ritmo.atual)} responses. Prior window has no comparable baseline yet.',
            )
        else:
            ritmo = self.t(
                f'As últimas 24h tiveram {self.n(d.ritmo.atual)} respostas. A variação frente à janela anterior foi de {self.var(d.ritmo.percentual)}.',
                f'The last 24h recorded {self.n(d.ritmo.atual)} responses ({self.var(d.ritmo.percentual)} vs. prior window).',
            )
        ausentes = [uf for uf in UFS if not d.ufs[uf]]
        if not ausentes:
            passo = self.t(
                'Reforçar a divulgação nas UFs com menor participação.',
                'Strengthen outreach in Federative Units (UFs) with lower participation.',
            )
        elif len(ausentes) <= 5:
            passo = self.t(
                f'Mobilizar redes locais nas UFs ainda sem respostas ({", ".join(ausentes)}).',
                f'Mobilize local networks in UFs still without responses ({", ".join(ausentes)}).',
            )
        else:
            passo = self.t(
                f'Ampliar a divulgação nas {len(ausentes)} UFs ainda sem respostas.',
                f'Expand outreach across the {len(ausentes)} UFs still without responses.',
            )
        meta = (
            self.t(
                f'Alcançar {self.n(ceil(d.media_diaria))} novas respostas, referência da média dos dias completos.',
                f'Reach {self.n(ceil(d.media_diaria))} new responses based on the full-day collection average.',
            )
            if d.media_diaria is not None else self.t(
                'Aguardar dias completos de coleta para estabelecer a referência diária.',
                'Await full collection days to establish a daily benchmark.',
            )
        )
        for rotulo, texto in (
            (self.t('Descoberta do dia', 'Key finding'), descoberta),
            (
                self.t('Oportunidade imediata', 'Immediate opportunity'),
                self.t(
                    f'{self.n(d.voluntarios)} interessados em organizar eventos autorizaram contato por e-mail.',
                    f'{self.n(d.voluntarios)} respondents interested in organizing events authorized email contact.',
                ),
            ),
            (self.t('Ponto de atenção', 'Watchpoint'), ritmo),
            (self.t('Próximo passo', 'Next step'), passo),
            (self.t('Meta sugerida', 'Suggested target'), meta),
        ):
            self.box(f'**{rotulo}.** {texto}')
        self.para(
            self.t(
                f'**Comunidade QGIS Brasil | OSGeo** · Relatório gerado em {self.emissao:%d/%m/%Y às %H:%M}',
                f'**QGIS Brazil Community | OSGeo** · Report generated on {self.emissao:%Y-%m-%d at %H:%M}',
            ),
            'note',
        )
        self.para(
            self.t(
                f'Fonte: Censo de Usuários QGIS Brasil — base de {self.n(d.total)} respostas',
                f'Source: QGIS Brazil User Census — dataset of {self.n(d.total)} responses',
            ),
            'note',
        )
        self.para(
            self.t(
                f'**Auditoria:** {self.n(d.total)} respostas com consentimento processadas na aba “respostas”, '
                f'uma por ID. A aba “arquivo” contém {self.n(d.arquivados)} registros históricos excluídos.',
                f'**Audit:** {self.n(d.total)} consented responses processed from the “respostas” sheet, '
                f'deduplicated by ID. The “arquivo” sheet holds {self.n(d.arquivados)} excluded legacy records.',
            ),
            'note',
        )
