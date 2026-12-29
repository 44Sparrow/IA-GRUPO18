import csv
import math
from pathlib import Path
from statistics import mean, pstdev, stdev
from collections import defaultdict

RAIZ = Path(__file__).resolve().parent.parent

FICHEIRO_ENTRADA = RAIZ / "resultados" / "experiencias.csv"
FICHEIRO_SAIDA = RAIZ / "resultados" / "resumo_estatisticas.csv"
FICHEIRO_HIPOTESES = RAIZ / "resultados" / "hipoteses.csv"

METRICAS = [
    "taxa_captura",
    "instantes",
    "capturados",
    "fugiram",
    "custo_operacional_total",
    "valor_roubado",
    "nos_expandidos",
    "replaneamentos",
]

def carregar_resultados():
    with open(FICHEIRO_ENTRADA, encoding="utf-8") as ficheiro:
        dados = list(csv.DictReader(ficheiro))
    for linha in dados:
        for metrica in METRICAS:
            linha[metrica] = float(linha[metrica])
    return dados

def calcular_estatisticas(valores):
    # intervalo de confiança a 95% para a média (aproximação normal)
    ic95 = 1.96 * stdev(valores) / math.sqrt(len(valores)) if len(valores) > 1 else 0.0
    return {
        "media": round(mean(valores), 4),
        "ic95": round(ic95, 4),
        "desvio_padrao": round(pstdev(valores), 4),
        "minimo": min(valores),
        "maximo": max(valores),
    }

def analisar_por_grupo(dados, campos):
    grupos = defaultdict(list)
    for linha in dados:
        chave = tuple(linha[campo] for campo in campos)
        grupos[chave].append(linha)
    resultados = []
    for chave, experiencias in grupos.items():
        for metrica in METRICAS:
            valores = [
                experiencia[metrica]
                for experiencia in experiencias
            ]
            estatisticas = calcular_estatisticas(valores)
            resultados.append({
                "agrupamento": "+".join(campos),
                "grupo": "+".join(chave),
                "metrica": metrica,
                "n_experiencias": len(experiencias),
                **estatisticas,
            })
    return resultados

def guardar_resultados(resultados):
    campos = [
        "agrupamento",
        "grupo",
        "metrica",
        "n_experiencias",
        "media",
        "ic95",
        "desvio_padrao",
        "minimo",
        "maximo",
    ]
    with open(FICHEIRO_SAIDA, "w", newline="", encoding="utf-8") as ficheiro:
        writer = csv.DictWriter(ficheiro, fieldnames=campos)
        writer.writeheader()
        writer.writerows(resultados)

# (hipótese, descrição, filtro das linhas, campo comparado, grupo A, grupo B, métrica)
HIPOTESES = [
    ("H1", "Mais drones aumentam a taxa de captura",
     {}, "n_drones", "1", "3", "taxa_captura"),
    ("H2a", "A estratégia cooperativa reduz o custo operacional",
     {}, "coordenador", "direto", "cooperativo", "custo_operacional_total"),
    ("H2b", "A estratégia cooperativa não perde capturas",
     {}, "coordenador", "direto", "cooperativo", "taxa_captura"),
    ("H3", "Com dinâmica alta, a heurística de estabilidade replaneia menos que Manhattan (A*)",
     {"algoritmo": "a_estrela", "dinamica": "alta"}, "heuristica", "manhattan", "estabilidade", "replaneamentos"),
    ("H3b", "A heurística de Marcos expande menos nós que Manhattan (A*)",
     {"algoritmo": "a_estrela"}, "heuristica", "manhattan", "marcos", "nos_expandidos"),
    ("H4", "Intrusos cautelosos são mais difíceis de capturar que gananciosos",
     {}, "perfil_intrusos", "ganancioso", "cauteloso", "taxa_captura"),
]


def media_e_ic(valores):
    estatisticas = calcular_estatisticas(valores)
    return estatisticas["media"], estatisticas["ic95"]


def testar_hipoteses(dados):
    """Para cada hipótese compara dois grupos pela média e pelo intervalo de
    confiança a 95%. Se os intervalos NÃO se sobrepõem, a diferença entre os
    grupos é significativa (não se explica pelo acaso das repetições)."""
    resultados = []
    for codigo, descricao, filtro, campo, grupo_a, grupo_b, metrica in HIPOTESES:
        linhas = [l for l in dados if all(l[k] == v for k, v in filtro.items())]
        media_a, ic_a = media_e_ic([l[metrica] for l in linhas if l[campo] == grupo_a])
        media_b, ic_b = media_e_ic([l[metrica] for l in linhas if l[campo] == grupo_b])
        sobrepostos = (media_a - ic_a <= media_b + ic_b) and (media_b - ic_b <= media_a + ic_a)
        resultados.append({
            "hipotese": codigo,
            "descricao": descricao,
            "metrica": metrica,
            "grupo_a": f"{campo}={grupo_a}",
            "media_a": media_a,
            "ic95_a": ic_a,
            "grupo_b": f"{campo}={grupo_b}",
            "media_b": media_b,
            "ic95_b": ic_b,
            "intervalos_sobrepostos": "sim" if sobrepostos else "não",
            "diferenca_significativa": "não" if sobrepostos else "sim",
        })
    with open(FICHEIRO_HIPOTESES, "w", newline="", encoding="utf-8") as ficheiro:
        writer = csv.DictWriter(ficheiro, fieldnames=list(resultados[0].keys()))
        writer.writeheader()
        writer.writerows(resultados)
    return resultados


def main():
    dados = carregar_resultados()
    if not dados:
        print("Não existem experiências para analisar.")
        return
    resultados = []
    agrupamentos = [
        ["cenario"],
        ["n_drones"],
        ["coordenador"],
        ["algoritmo"],
        ["heuristica"],
        ["perfil_intrusos"],
        ["algoritmo", "heuristica"],
        ["cenario", "n_drones"],
        ["cenario", "coordenador"],
        ["cenario", "algoritmo", "heuristica"],
        ["dinamica"],
        ["dinamica", "heuristica"],
    ]
    for campos in agrupamentos:
        resultados.extend(analisar_por_grupo(dados, campos))
    guardar_resultados(resultados)
    for h in testar_hipoteses(dados):
        print(f"{h['hipotese']}: {h['grupo_a']} {h['media_a']} ± {h['ic95_a']} vs "
              f"{h['grupo_b']} {h['media_b']} ± {h['ic95_b']} ({h['metrica']}) -> "
              f"diferença significativa: {h['diferenca_significativa']}")
    print(f"Experiencias analisadas: {len(dados)}")
    print("Analise estatistica concluida")
    print(f"Resultados guardados em: {FICHEIRO_SAIDA}")

if __name__ == "__main__":
    main()