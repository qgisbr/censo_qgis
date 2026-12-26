"""Internacionalização (pt-BR e en) compartilhada pelos geradores de relatórios PDF."""

from __future__ import annotations

IDIOMAS_SUPORTADOS = ("pt-BR", "en")

MESES = {
    "pt-BR": (
        "janeiro", "fevereiro", "março", "abril", "maio", "junho",
        "julho", "agosto", "setembro", "outubro", "novembro", "dezembro",
    ),
    "en": (
        "January", "February", "March", "April", "May", "June",
        "July", "August", "September", "October", "November", "December",
    ),
}

REGIOES_EN = {
    "Sudeste": "Southeast",
    "Sul": "South",
    "Nordeste": "Northeast",
    "Centro-Oeste": "Central-West",
    "Norte": "North",
    "Não informado": "Not informed",
}

VINCULOS_EN = {
    "Empresa Privada": "Private Company",
    "Universidade": "University",
    "Órgão Público": "Public Sector",
    "Autônomo/Consultor": "Freelancer / Consultant",
    "Estudante": "Student",
    "ONG/Terceiro Setor": "NGO / Third Sector",
    "Outro": "Other",
    "Outros vínculos": "Other affiliations",
}

TEMPOS_EN = {
    "Iniciante (<1 ano)": "Beginner (<1 year)",
    "1 a 2 anos": "1 to 2 years",
    "3 a 5 anos": "3 to 5 years",
    "5 a 10 anos": "5 to 10 years",
    "Veterano (10+ anos)": "Veteran (10+ years)",
    "Ainda não usa": "Not using yet",
    "Não informado": "Not informed",
}

SISTEMAS_EN = {
    "Windows": "Windows",
    "Linux": "Linux",
    "macOS": "macOS",
    "Outro": "Other",
}

AREAS_EN = {
    "Meio Ambiente e Recursos Naturais": "Environment & Natural Resources",
    "Meio Ambiente": "Environment",
    "Acadêmico": "Academia & Teaching",
    "Agricultura e Agronegócio": "Agriculture & Agribusiness",
    "Planejamento Urbano e Cadastro": "Urban Planning & Cadastre",
    "Cartografia e Topografia": "Cartography & Surveying",
    "Engenharia e Infraestrutura": "Engineering & Infrastructure",
    "Geologia e Mineração": "Geology & Mining",
    "Gestão Pública e Território": "Public Management & Territory",
    "Saúde Pública": "Public Health",
    "Recursos Hídricos": "Water Resources",
    "Florestal": "Forestry",
    "Outro": "Other",
}

SENTIMENTOS_EN = {
    "Positivo": "Positive",
    "Construtivo": "Constructive",
    "Crítico": "Critical",
}


def normalizar_idioma(valor: str | None) -> str:
    if not valor:
        return "pt-BR"
    chave = valor.strip().lower()
    if chave in ("pt", "pt-br", "pt_br"):
        return "pt-BR"
    if chave in ("en", "en-us", "en_us"):
        return "en"
    raise ValueError(f"Idioma não suportado: {valor!r}. Use 'pt-BR' ou 'en'.")


def traduzir_categoria(valor: str, mapa: dict[str, str], idioma: str) -> str:
    if idioma != "en":
        return valor
    return mapa.get(valor, valor)


def fmt_decimal(value: float, places: int = 1, idioma: str = "pt-BR") -> str:
    texto = f"{value:,.{places}f}"
    if idioma == "en":
        return texto
    return texto.translate(str.maketrans({",": ".", ".": ","}))


def fmt_int(value: int | float, idioma: str = "pt-BR") -> str:
    return fmt_decimal(value, 0, idioma)


def fmt_pct(n: int | float, total: int | float, idioma: str = "pt-BR") -> str:
    return f"{fmt_decimal(100 * n / total, 1, idioma)}%" if total else "—"


def fmt_variacao(value: float | None, idioma: str = "pt-BR") -> str:
    if value is None:
        return "no comparable baseline" if idioma == "en" else "sem base comparável"
    return f"{fmt_decimal(value, 1, idioma)}%"


def fmt_data_curta(dt, idioma: str = "pt-BR") -> str:
    return dt.strftime("%Y-%m-%d") if idioma == "en" else dt.strftime("%d/%m/%Y")


def fmt_data_extenso(dt, idioma: str = "pt-BR") -> str:
    mes = MESES[idioma][dt.month - 1]
    if idioma == "en":
        return f"{mes} {dt.day}, {dt.year}"
    return f"{dt.day} de {mes} de {dt.year}"


def fmt_data_hora(dt, idioma: str = "pt-BR") -> str:
    if idioma == "en":
        return dt.strftime("%Y-%m-%d at %H:%M")
    return dt.strftime("%d/%m/%Y às %Hh%M")


def fmt_dia_mes(d, idioma: str = "pt-BR") -> str:
    return d.strftime("%m/%d") if idioma == "en" else d.strftime("%d/%m")
