import copy
import csv
import json
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if RAIZ not in sys.path:
    sys.path.insert(0, RAIZ)

from src.ambiente.grafo import Grafo
from src.simulador.motor import Simulador
from src.agentes.drone import Drone
from src.agentes.intruso import Intruso
from src.ia.coordenacao import CoordenadorDireto, CoordenadorCooperativo
from src.ia.procura import ALGORITMOS, criar_heuristica


def carregar_dados(caminho):
    with open(caminho, "r", encoding="utf-8") as f:
        return json.load(f)


def criar_drones(cenario_nome, n_drones):
    if cenario_nome == "simples":
        drones = [
            Drone("D1", "corredor_4", velocidade=1, autonomia=20, custo_operacional=1.0, alcance_detecao=4),
            Drone("D2", "saida", velocidade=2, autonomia=15, custo_operacional=2.0, alcance_detecao=5),
            Drone("D3", "corredor_2", velocidade=1.5, autonomia=25, custo_operacional=1.5, alcance_detecao=4),
        ]
    elif cenario_nome == "complexo":
        drones = [
            Drone("D1", "corredor_norte_3", velocidade=1, autonomia=20, custo_operacional=1.0, alcance_detecao=5),
            Drone("D2", "corredor_saida", velocidade=2, autonomia=15, custo_operacional=2.0, alcance_detecao=5),
            Drone("D3", "corredor_sul_3", velocidade=1.5, autonomia=25, custo_operacional=1.5, alcance_detecao=5),
        ]
    elif cenario_nome == "medio":
        drones = [
            Drone("D1", "n3", velocidade=1, autonomia=25, custo_operacional=1.0, alcance_detecao=6),
            Drone("D2", "s3", velocidade=2, autonomia=20, custo_operacional=2.0, alcance_detecao=6),
            Drone("D3", "c4", velocidade=1.5, autonomia=30, custo_operacional=1.5, alcance_detecao=6),
        ]
    else:  # grande
        drones = [
            Drone("D1", "n4", velocidade=1, autonomia=30, custo_operacional=1.0, alcance_detecao=8),
            Drone("D2", "s4", velocidade=2, autonomia=25, custo_operacional=2.0, alcance_detecao=8),
            Drone("D3", "c4", velocidade=1.5, autonomia=35, custo_operacional=1.5, alcance_detecao=8),
        ]
    return drones[:n_drones]


def criar_intrusos(perfil_config):
    if perfil_config == "ganancioso":
        return [Intruso("I1", "entrada", velocidade=1, perfil="ganancioso")]
    if perfil_config == "cauteloso":
        return [Intruso("I1", "entrada", velocidade=1, perfil="cauteloso")]
    return [
        Intruso("I1", "entrada", velocidade=1, perfil="ganancioso"),
        Intruso("I2", "entrada", velocidade=1, perfil="cauteloso"),
    ]


def criar_coordenador(nome_coord, algoritmo_fn, heuristica_fn):
    if nome_coord == "direto":
        return CoordenadorDireto(algoritmo=algoritmo_fn, heuristica=heuristica_fn)
    return CoordenadorCooperativo(algoritmo=algoritmo_fn, heuristica=heuristica_fn)


def correr_uma(cenario_nome, dados_base, nome_alg, nome_h, nome_coord,
               n_drones, perfil, nome_din, prob, seed):
    """Corre uma simulação e devolve a linha de resultados."""
    dados = copy.deepcopy(dados_base)
    grafo = Grafo.carregar_dados(dados)
    heuristica_fn = criar_heuristica(nome_h, grafo) if nome_h else None

    drones = criar_drones(cenario_nome, n_drones)
    intrusos = criar_intrusos(perfil)
    coord = criar_coordenador(nome_coord, ALGORITMOS[nome_alg], heuristica_fn)

    sim = Simulador(
        grafo=grafo,
        drones=drones,
        intrusos=intrusos,
        bens=dados["bens"],
        estacoes=dados["estacoes_recarga"],
        eventos=dados["eventos"],
        coordenador=coord,
        max_passos=50,
        prob_dinamica=prob,
        seed=seed,
    )
    m = sim.executar()
    return {
        "cenario": cenario_nome,
        "algoritmo": nome_alg,
        "heuristica": nome_h or "nenhuma",
        "coordenador": nome_coord,
        "n_drones": n_drones,
        "perfil_intrusos": perfil,
        "dinamica": nome_din,
        "seed": seed,
        "instantes": m["instantes"],
        "total_intrusos": m["total_intrusos"],
        "capturados": m["capturados"],
        "fugiram": m["fugiram"],
        "taxa_captura": round(m["taxa_captura"], 4),
        "custo_operacional_total": round(m["custo_operacional_total"], 2),
        "valor_roubado": m["valor_roubado"],
        "nos_expandidos": m["nos_expandidos"],
        "replaneamentos": m["replaneamentos"],
        "alteracoes_topologia": m["alteracoes_topologia"],
    }


def executar_bateria():
    cenarios = {
        "simples": "config/cenario_simples.json",
        "complexo": "config/cenario_complexo.json",
        "medio": "config/cenario_medio_dinamico.json",
        "grande": "config/cenario_grande_altamente_dinamico.json",
    }
    coordenadores = ["direto", "cooperativo"]
    num_drones_opcoes = [1, 2, 3]
    # nº médio de portas que mudam de estado por instante (além dos eventos do cenário)
    niveis_dinamica = {"moderada": 0.3, "alta": 1.0}
    repeticoes = 20   # seeds 0..19: cada configuração corre 20 vezes
    perfis_intrusos = ["ganancioso", "cauteloso", "misto"]
    algoritmos_info = [
        ("bfs", None),
        ("ucs", None),
        ("gulosa", "manhattan"),
        ("gulosa", "marcos"),
        ("gulosa", "estabilidade"),
        ("a_estrela", "manhattan"),
        ("a_estrela", "marcos"),
        ("a_estrela", "estabilidade"),
    ]

    os.makedirs("resultados", exist_ok=True)
    caminho_csv = "resultados/experiencias.csv"

    linhas = []
    for cenario_nome, caminho_json in cenarios.items():
        dados_base = carregar_dados(caminho_json)
        for nome_alg, nome_h in algoritmos_info:
            for nome_coord in coordenadores:
                for n_drones in num_drones_opcoes:
                    for perfil in perfis_intrusos:
                        for nome_din, prob in niveis_dinamica.items():
                            for seed in range(repeticoes):
                                linhas.append(correr_uma(
                                    cenario_nome, dados_base, nome_alg, nome_h, nome_coord,
                                    n_drones, perfil, nome_din, prob, seed,
                                ))

    campos = list(linhas[0].keys())
    with open(caminho_csv, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=campos)
        writer.writeheader()
        writer.writerows(linhas)

    print(f"Concluído: {len(linhas)} experiências guardadas em {caminho_csv}")


if __name__ == "__main__":
    executar_bateria()
