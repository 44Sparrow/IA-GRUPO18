import json
from src.ambiente.grafo import Grafo
from src.simulador.motor import Simulador
from src.agentes.drone import Drone
from src.agentes.intruso import Intruso
from src.ia.coordenacao import CoordenadorCooperativo
from src.ia.procura import procura_a_estrela, criar_heuristica

with open("config/cenario_complexo.json", "r", encoding="utf-8") as f:
    dados = json.load(f)

grafo = Grafo.carregar_dados(dados)
h = criar_heuristica("marcos", grafo)

drones = [
    Drone("D1", "corredor_norte_3", velocidade=1, autonomia=20, custo_operacional=1.0, alcance_detecao=5),
    Drone("D2", "corredor_saida", velocidade=2, autonomia=15, custo_operacional=2.0, alcance_detecao=5),
]
intrusos = [
    Intruso("I1", "entrada", velocidade=1, perfil="ganancioso"),
    Intruso("I2", "entrada", velocidade=1, perfil="cauteloso"),
]

coord = CoordenadorCooperativo(algoritmo=procura_a_estrela, heuristica=h)
sim = Simulador(
    grafo=grafo,
    drones=drones,
    intrusos=intrusos,
    bens=dados["bens"],
    estacoes=dados["estacoes_recarga"],
    eventos=dados["eventos"],
    coordenador=coord,
)

resultado = sim.executar()
print(resultado)
