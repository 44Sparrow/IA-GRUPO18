import csv
from pathlib import Path    
from statistics import mean, pstdev
from collections import defaultdict

RAIZ = Path(__file__).resolve().parent.parent

FICHEIRO_ENTRADA = RAIZ / "resultados" / "experiencias.csv"
FICHEIRO_SAIDA = RAIZ / "resultados" / "resumo_estatisticas.csv"

METRICAS = [
    "taxa_captura",
    "instantes",
    "capturados",
    "fugiram",
    "custo_operacional_total",
    "valor_roubado",
    "nos_expandidos",
]

def carregar_resultados():
    with open(FICHEIRO_ENTRADA, encoding="utf-8") as ficheiro:
        dados = list(csv.DictReader(ficheiro))
    for linha in dados:
        for metrica in METRICAS:
            linha[metrica] = float(linha[metrica])
    return dados

def calcular_estatisticas(valores):
    return {
        "media": round(mean(valores), 4),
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
        "desvio_padrao",
        "minimo",
        "maximo",
    ]
    with open(FICHEIRO_SAIDA, "w", newline="", encoding="utf-8") as ficheiro:
        writer = csv.DictWriter(ficheiro, fieldnames=campos)
        writer.writeheader()
        writer.writerows(resultados)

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
    ]
    for campos in agrupamentos:
        resultados.extend(analisar_por_grupo(dados, campos))
    guardar_resultados(resultados)
    print(f"Experiencias analisadas: {len(dados)}")
    print("Analise estatistica concluida")
    print(f"Resultados guardados em: {FICHEIRO_SAIDA}")

if __name__ == "__main__":
    main()