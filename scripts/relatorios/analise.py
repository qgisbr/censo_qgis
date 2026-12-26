"""Indicadores agregados a partir da planilha privada do Censo QGIS Brasil."""

import re
import unicodedata
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from itertools import accumulate
from pathlib import Path
from zoneinfo import ZoneInfo

from openpyxl import load_workbook
from scipy.stats import chi2_contingency

FORTALEZA = ZoneInfo("America/Fortaleza")
REGIOES = {
    "Sudeste": "ES MG RJ SP",
    "Sul": "PR RS SC",
    "Nordeste": "AL BA CE MA PB PE PI RN SE",
    "Centro-Oeste": "DF GO MS MT",
    "Norte": "AC AM AP PA RO RR TO",
}
UFS = sorted(" ".join(REGIOES.values()).split())
NOMES_UF = (
    "Acre|Alagoas|Amazonas|Amapá|Bahia|Ceará|Distrito Federal|Espírito Santo|Goiás|"
    "Maranhão|Minas Gerais|Mato Grosso do Sul|Mato Grosso|Pará|Paraíba|Pernambuco|"
    "Piauí|Paraná|Rio de Janeiro|Rio Grande do Norte|Rondônia|Roraima|"
    "Rio Grande do Sul|Santa Catarina|Sergipe|São Paulo|Tocantins"
).split("|")
PERGUNTA_AREA = "Em qual área temática você aplica o QGIS com mais frequência?"
SISTEMAS = {
    "Windows": "Windows",
    "Linux": "Linux (Ubuntu, Fedora, Mint, etc.)",
    "macOS": "macOS",
    "Outro": "Outro",
}
TEMPOS = {
    "Iniciante (<1 ano)": ("Menos de 1 ano", "Estou começando agora"),
    "1 a 2 anos": ("De 1 a 2 anos",),
    "3 a 5 anos": ("De 3 a 5 anos",),
    "5 a 10 anos": ("De 5 a 10 anos",),
    "Veterano (10+ anos)": ("Mais de 10 anos",),
    "Ainda não usa": ("Tenho interesse em usar",),
}
VINCULOS = {
    "Empresa Privada": ("Empresa (Privada/Consultoria)",),
    "Universidade": ("Universidade (Estudante ou Docente)", "Universidade - Técnico-Administrativo"),
    "Órgão Público": (
        "Órgão Público (Governo)", "Estágio na prefeitura", "Professor da rede estadual de educação",
        "Prefeitura Municipal", "Escola de Ensino Médio do setor público",
    ),
    "Autônomo/Consultor": ("Autônomo / Freelancer",),
    "Estudante": ("Ensino Tecnico - IFES - Estudante",),
    "ONG/Terceiro Setor": ("ONG (Organização Não Governamental)",),
    "Outro": (),
}
COLUNAS_CRUZAMENTO = ("Órgão Público", "Universidade", "Empresa Privada", "Autônomo/Consultor", "Outro")
PERGUNTAS = {
    "id": "Submission ID",
    "data": "Submitted at",
    "uf": "Estado (UF) onde reside",
    "vinculo": "Qual é o seu principal vínculo de trabalho ou estudo atual? (Escolha única)",
    "tempo": "Há quanto tempo usa o QGIS?",
    "cidade_evento": "Em qual cidade você sugeriria para sediar um futuro evento presencial do QGIS?",
    "evento": "Você teria interesse/possibilidade de ajudar na organização do evento?",
    "divulgacao": "De que forma você se propõe a ajudar? (Divulgação)",
    "associacao": "Você tem interesse em se associar ao QGIS Brasil?",
    "doacao": "Você tem interesse em fazer doações recorrentes ao Capítulo Brasileiro?",
    "compra": "Você teria interesse em adquirir produtos da comunidade (camisetas, canecas, adesivos etc.)?",
    "contato": "Você autoriza o contato da comunidade sobre estas iniciativas?",
    "comentario": "Tem alguma sugestão, dúvida ou crítica? Este espaço é seu.",
    "consentimento": (
        "Termo de Consentimento (LGPD) (Li e concordo com os termos da Política de Privacidade "
        "e Tratamento de Dados e autorizo o uso dos meus dados agregados para fins estatísticos "
        "e de divulgação da comunidade. )"
    ),
}


@dataclass(frozen=True)
class Variacao:
    local: str
    atual: int
    anterior: int

    @property
    def percentual(self):
        return (self.atual / self.anterior - 1) * 100 if self.anterior else None


@dataclass(frozen=True)
class Indicadores:
    total: int
    fim: datetime
    municipios: int
    ufs: Counter
    regioes: dict
    dias: list[tuple[date, int, int]]
    inicio: date
    ritmo: Variacao
    media_diaria: float | None
    dias_completos: int
    destaque_uf: Variacao | None
    destaque_municipio: Variacao | None
    areas: list[tuple[str, int]]
    vinculos: Counter
    cruzamento: list[list[int]]
    sistemas: dict
    tempos: Counter
    associacao: tuple[str, float, float, int] | None
    tempos_universidade: Counter
    interesses: list[tuple[int, int]]
    doacoes: int
    compras: int
    ambos: int
    voluntarios: int
    divulgacao: int
    autorizacoes: tuple[int, int]
    palavras: list[tuple[str, int]]
    comentarios: int
    cidades_evento: list[tuple[str, int]]
    arquivados: int


def normalizar(texto):
    return "".join(
        c for c in unicodedata.normalize("NFKD", texto.casefold().strip())
        if not unicodedata.combining(c)
    )


def ranking(contagens):
    return sorted(contagens.items(), key=lambda item: (-item[1], normalizar(item[0])))


def local(t):
    return t.replace(tzinfo=t.tzinfo or timezone.utc).astimezone(FORTALEZA)


def maior_alta(janelas, chave):
    atual, anterior = (Counter(map(chave, grupo)) for grupo in janelas)
    variacoes = [
        Variacao(nome, atual[nome], valor) for nome, valor in anterior.items()
        if nome and atual[nome] > valor
    ]
    return min(variacoes, key=lambda v: (-v.percentual, -v.atual, v.local), default=None)


def favoravel(valor):
    return isinstance(valor, str) and (valor == "Sim" or valor.startswith(("Sim,", "Sim (")))


def vinculo_inverso(grupos):
    return {opcao: grupo for grupo, opcoes in grupos.items() for opcao in opcoes}


def correlacao(rows, tempo, areas):
    faixas = tuple(TEMPOS)[:-1]
    testes = []
    for area, indice in areas:
        dados = Counter((row[indice] is True, tempo(row)) for row in rows)
        pares = [(dados[True, t], dados[False, t]) for t in faixas if dados[True, t] + dados[False, t]]
        if len(pares) < 2:
            continue
        sim, nao = map(sum, zip(*pares))
        if sim and nao:
            chi, p, _, _ = chi2_contingency(pares)
            n = sim + nao
            testes.append((area, (chi / n) ** 0.5, p, n))
    if not testes:
        return None
    area, v, p, total = max(testes, key=lambda item: item[1])
    return area, v, min(1, p * len(testes)), total


PALAVRAS_FUNCIONAIS = set('a à aí ainda além algo algumas alguns ao aos após aquela aquele aqui as às assim até através bem boa bom cada caso com como contra cuja cujo da das de dela delas dele deles demais dentro depois desde dessa desse desta deste deve devem dia dias do dos durante e é ela elas ele eles em entre essa essas esse esses esta está estamos estas este estes estou etc eu faz fazer fiz foi for forma foram gente há hoje isso isto já junto lá lhe longo maior mais mas me meio melhor menos mesma mesmo meu meus minha minhas muito muitos na não nas nem nesse neste no nós nos nossa nossas nosso nossos novas novo num numa o os onde ou outra outras outro outros para pela pelas pelo pelos pela por porque pois pouco pode podem poderia próprio qual quando quanto que quem quer queria se seja sem sempre sendo ser seu seus sim só sobre sob são sua suas também tal talvez tão tem tenha tenham tenho ter toda todas todo todos tudo um uma umas uns usar uso usado users vai Vamos ver vez vocês você gostaria acredito acho talvez penso necessário necessidade algum momento sei seria'.casefold().split())

def palavras_frequentes(comentarios):
    contagens = Counter()
    for comentario in comentarios:
        texto = re.sub(r'\S+@\S+|(?:https?://|www\.)\S+', ' ', comentario.casefold())
        contagens.update(
            termo for termo in re.findall(r'[^\W\d_]+', texto)
            if 3 <= len(termo) <= 32 and termo not in PALAVRAS_FUNCIONAIS
        )
    return [(termo, total) for termo, total in ranking(contagens) if total >= 3][:20]


def cidades_sugeridas(respostas, referencia):
    chaves = defaultdict(dict)
    for item, *_ in referencia:
        if isinstance(item, str) and "-" in item:
            uf, cidade = item.split("-", 1)
            chaves[normalizar(cidade)][uf] = cidade

    nomes = dict(zip(map(normalizar, NOMES_UF), UFS))
    opcoes_uf = "|".join(re.escape(v) for v in sorted([*nomes, *map(str.lower, UFS)], key=len, reverse=True))
    opcoes_cidade = "|".join(re.escape(v) for v in sorted(chaves, key=len, reverse=True))
    if not opcoes_cidade:
        return []
    padrao = re.compile(
        r'^(?:\d+\s*[°ºª.)-]\s*)?(' + opcoes_cidade
        + r')(?![\w])(?:\s*[,/(–—-]?\s*(' + opcoes_uf + r')(?!\w)\)?)?[.!\s]*$'
    )
    quebra = re.compile(r'(\b(?:' + opcoes_uf + r')\)?|\)),\s+(?=(?:' + opcoes_cidade + r')\b)')
    homonimos = {"belem": "PA", "sao paulo": "SP", "vitoria": "ES", "rio de janeiro": "RJ"}
    contagens = Counter()
    for resposta in respostas:
        if not isinstance(resposta, str):
            continue
        texto = normalizar(resposta)
        for de, para in (
            ("belem do para", "belem - pa"), ("vitoria ou sp", "vitoria - es ou sp"),
            ("salvador/feira de santana", "salvador - ba; feira de santana"),
            ("niteroi - rio de janeiro", "niteroi - rj"),
        ):
            texto = texto.replace(de, para)
        texto = re.sub(r'\s*[,/-]\s*(?=\d+\s*[°ºª])', ';', texto)
        texto = re.sub(r'(?<=\b[a-z]{2})\.\s+(?=[a-z])', '; ', texto)
        texto = quebra.sub(r'\1;', texto)
        encontradas = set()
        for trecho in re.split(r'\s+ou\s+|[;|\n]+', texto):
            entrada = padrao.fullmatch(trecho.strip())
            if entrada is None:
                continue
            cidade, uf = entrada.groups()
            opcoes = chaves[cidade]
            if uf:
                uf = nomes.get(uf, uf.upper())
            elif len(opcoes) == 1:
                uf = next(iter(opcoes))
            else:
                uf = homonimos.get(cidade)
            if uf in opcoes:
                encontradas.add(f"{opcoes[uf]}/{uf}")
        contagens.update(encontradas)
    return ranking(contagens)[:3]


def analisar(planilha: Path) -> Indicadores:
    workbook = load_workbook(planilha, read_only=True, data_only=True)
    try:
        aba = iter(workbook["respostas"].values)
        cabecalho = next(aba, ())
        perguntas = {
            **PERGUNTAS,
            **{uf: f"Município ({uf})" for uf in UFS},
            **{s: f"Em qual sistema operacional você usa o QGIS? ({v})" for s, v in SISTEMAS.items()},
        }
        faltantes = [nome for nome in perguntas.values() if nome not in cabecalho]
        if faltantes:
            raise ValueError("Colunas ausentes na aba respostas: " + "; ".join(faltantes))
        col = {chave: cabecalho.index(nome) for chave, nome in perguntas.items()}
        prefixo = f"{PERGUNTA_AREA} ("
        mapa_areas = {
            nome[len(prefixo):-1].replace(" (Ensino de Geotecnologias)", ""): pos
            for pos, nome in enumerate(cabecalho)
            if isinstance(nome, str) and nome.startswith(prefixo) and nome.endswith(")")
        }
        if not mapa_areas:
            raise ValueError("Colunas de área temática ausentes na aba respostas.")

        rows = [row for row in aba if row[col["consentimento"]] is True]
        arquivados = sum(bool(row[0]) for row in list(workbook["arquivo"].values)[1:])
        cidades = cidades_sugeridas(
            (row[col["cidade_evento"]] for row in rows),
            iter(list(workbook["IBGE_Municipios"].values)[1:]),
        )
    finally:
        workbook.close()

    total = len(rows)
    if not total:
        raise ValueError("A planilha não contém respostas com consentimento.")
    ids = {row[col["id"]] for row in rows}
    if len(ids) != total or any(not id_envio for id_envio in ids):
        raise ValueError("A aba respostas contém IDs de envio ausentes ou duplicados.")
    if any(not isinstance(row[col["data"]], datetime) for row in rows):
        raise ValueError("A coluna Submitted at deve conter datas válidas do Excel.")

    def data_local(row):
        return local(row[col["data"]])

    fim = max(map(data_local, rows))
    por_dia = Counter(data_local(row).date() for row in rows)
    inicio = min(por_dia)
    primeiro_dia = max(inicio, fim.date() - timedelta(days=6))
    datas = [primeiro_dia + timedelta(days=i) for i in range((fim.date() - primeiro_dia).days + 1)]
    diarios = [por_dia[dia] for dia in datas]
    anterior = sum(n for dia, n in por_dia.items() if dia < primeiro_dia)
    dias = [(dia, total_dia, anterior + soma) for dia, total_dia, soma in zip(datas, diarios, accumulate(diarios))]
    dias_fechados = [
        por_dia[fim.date() - timedelta(days=i)] for i in range(1, 8)
        if fim.date() - timedelta(days=i) > inicio
    ]
    media = sum(dias_fechados) / len(dias_fechados) if dias_fechados else None
    janelas = [
        [row for row in rows if fim - timedelta(days=i+1) < data_local(row) <= fim - timedelta(days=i)]
        for i in (0, 1)
    ]

    def uf(row):
        valor = row[col["uf"]]
        return valor if valor in UFS else ""

    def municipio(row):
        estado = uf(row)
        valor = row[col[estado]] if estado else None
        return f"{valor.strip()}/{estado}" if isinstance(valor, str) and valor.strip() else ""

    contagem_ufs = Counter(filter(None, map(uf, rows)))
    regioes = {nome: sum(contagem_ufs[u] for u in ufs.split()) for nome, ufs in REGIOES.items()}
    if sum(regioes.values()) != total:
        regioes["Não informado"] = total - sum(regioes.values())

    opcao_vinculo = vinculo_inverso(VINCULOS)
    opcao_tempo = vinculo_inverso(TEMPOS)

    def vinculo(row):
        return opcao_vinculo.get(row[col["vinculo"]], "Outro")

    def tempo(row):
        return opcao_tempo.get(row[col["tempo"]], "Não informado")

    areas = ranking(Counter({
        nome: sum(row[indice] is True for row in rows) for nome, indice in mapa_areas.items()
    }))[:5]
    cruzamento = [
        [
            sum(row[mapa_areas[nome]] is True and vinculo(row) == categoria for row in rows)
            for categoria in COLUNAS_CRUZAMENTO
        ]
        for nome, _ in areas
    ]
    vinculos = Counter(map(vinculo, rows))
    tempos = Counter(map(tempo, rows))
    sistemas = {nome: sum(row[col[nome]] is True for row in rows) for nome in SISTEMAS}

    def interesse(row, chave):
        return favoravel(row[col[chave]])

    def autoriza(row):
        return normalizar(str(row[col["contato"]] or "")) == "sim, por e-mail."

    doacoes = sum(interesse(row, "doacao") for row in rows)
    compras = sum(interesse(row, "compra") for row in rows)
    ambos = sum(interesse(row, "doacao") and interesse(row, "compra") for row in rows)
    interesses = [
        (sum(interesse(row, chave) for row in rows), sum(bool(row[col[chave]]) for row in rows))
        for chave in ("evento", "associacao")
    ]
    interesses.append((
        doacoes + compras - ambos,
        sum(bool(row[col["doacao"]] or row[col["compra"]]) for row in rows),
    ))
    voluntarios = [row for row in rows if interesse(row, "evento") and autoriza(row)]
    comentarios = [
        row[col["comentario"]].strip() for row in rows
        if isinstance(row[col["comentario"]], str) and row[col["comentario"]].strip()
    ]
    return Indicadores(
        total=total, fim=fim, municipios=len(set(filter(None, map(municipio, rows)))),
        ufs=contagem_ufs, regioes=regioes, dias=dias, inicio=inicio,
        ritmo=Variacao("Respostas", len(janelas[0]), len(janelas[1])),
        media_diaria=media, dias_completos=len(dias_fechados),
        destaque_uf=maior_alta(janelas, uf), destaque_municipio=maior_alta(janelas, municipio),
        areas=areas, vinculos=vinculos, cruzamento=cruzamento, sistemas=sistemas, tempos=tempos,
        associacao=correlacao(rows, tempo, [(nome, mapa_areas[nome]) for nome, _ in areas]),
        tempos_universidade=Counter(tempo(row) for row in rows if vinculo(row) == "Universidade"),
        interesses=interesses, doacoes=doacoes, compras=compras, ambos=ambos,
        voluntarios=len(voluntarios), divulgacao=sum(row[col["divulgacao"]] is True for row in voluntarios),
        autorizacoes=(sum(map(autoriza, rows)), sum(bool(row[col["contato"]]) for row in rows)),
        palavras=palavras_frequentes(comentarios), comentarios=len(comentarios),
        cidades_evento=cidades, arquivados=arquivados,
    )
