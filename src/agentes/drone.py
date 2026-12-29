from src.agentes.base import Agente
from src.ia.procura import procura_a_estrela
from src.ia.procura import procura_custo_uniforme

class Drone(Agente):
    def __init__(self, identificador, local, velocidade, autonomia, custo_operacional, alcance_detecao):
        super().__init__(identificador, local, velocidade)
        self.autonomia = autonomia
        self.bateria = autonomia
        self.custo_operacional = custo_operacional
        self.alcance_detecao = alcance_detecao
        self.custo_total = 0
        self.estado = "disponivel"

    def mover(self, grafo, algoritmo=procura_a_estrela):
        if self.bateria <= 0:
            self.estado = "sem_bateria"
            return []
        distancia_anterior = self.distancia_percorrida
        locais_visitados = super().mover(grafo, algoritmo, limite_movimento=self.bateria)
        distancia = self.distancia_percorrida - distancia_anterior
        self.bateria = max(0, self.bateria - distancia)
        self.custo_total += distancia * self.custo_operacional
        if self.bateria == 0:
            self.estado = "sem_bateria"
        return locais_visitados
    
    def detetar_intrusos(self, grafo, intrusos):
        detetados = []
        if self.bateria <= 0 or self.destino_em_transito is not None:
            return detetados
        for intruso in intrusos:
            if intruso.destino_em_transito is not None:
                continue
            _, distancia = procura_custo_uniforme(grafo, self.local, intruso.local)
            if distancia is not None:
                if distancia <= self.alcance_detecao:
                    detetados.append(intruso)
        return detetados
    
    def procurar_recarga(self, grafo, estacoes):
        if self.destino_em_transito is not None:
            return False
        melhor_estacao = None
        menor_custo = float("inf")
        for estacao in estacoes:
            if not estacao.get("disponivel", True):
                continue
            _, custo = procura_custo_uniforme(grafo, self.local, estacao["local"])
            if custo is not None:
                if custo <= self.bateria and custo < menor_custo:
                    menor_custo = custo
                    melhor_estacao = estacao["local"]
        if melhor_estacao is not None:
            self.estado = "a_recarregar"
            return self.planear(grafo, melhor_estacao, procura_custo_uniforme)
        return False
    
    def recarregar(self, estacoes):
        if self.destino_em_transito is not None:
            return False
        for estacao in estacoes:
            if(estacao["local"] == self.local and estacao.get("disponivel", True) and self.bateria < self.autonomia):
                self.bateria = self.autonomia
                self.estado = "disponivel"
                return True
        return False