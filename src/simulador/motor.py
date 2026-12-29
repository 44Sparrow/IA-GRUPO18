import functools
import random

from src.ambiente.dinamica import AmbienteDinamico


class Simulador:
    def __init__(
        self,
        grafo,
        drones,
        intrusos,
        bens,
        estacoes,
        eventos,
        coordenador,
        max_passos=50,
        prob_dinamica=0.0,
        seed=0,
    ):
        self.grafo = grafo
        self.drones = drones
        self.intrusos = intrusos
        self.bens = bens
        self.estacoes = estacoes
        # seed fixa -> a mesma sequência de portas aleatórias (experiências reprodutíveis)
        self.ambiente = AmbienteDinamico(grafo, eventos, prob_dinamica=prob_dinamica,
                                         rng=random.Random(seed), estacoes=estacoes)
        self.coordenador = coordenador
        self.max_passos = max_passos
        self.estatisticas = {"expandidos": 0}
        self.historico = []

    @staticmethod
    def _apanhou(drone, intruso, visitados_drone, visitados_intruso, inicio_drone):
        """Regras de captura num instante (os intrusos movem-se antes dos drones):
          1. drone e intruso parados no mesmo nó;
          2. o drone passou pelo nó onde o intruso está parado;
          3. o intruso passou pelo nó onde o drone estava no início do instante;
          4. cruzam-se na mesma aresta, em sentidos opostos."""
        drone_no_no = drone.destino_em_transito is None
        intruso_no_no = intruso.destino_em_transito is None
        if drone_no_no and intruso_no_no and drone.local == intruso.local:
            return True
        if intruso_no_no and intruso.local in visitados_drone:
            return True
        if inicio_drone is not None and inicio_drone in visitados_intruso:
            return True
        return (not drone_no_no and not intruso_no_no
                and drone.destino_em_transito == intruso.local
                and intruso.destino_em_transito == drone.local)

    def _verificar_capturas(self, visitados_drones, visitados_intrusos, inicio_drones):
        capturados = []
        for drone in self.drones:
            if drone.bateria <= 0:
                continue
            for intruso in self.intrusos:
                if intruso.estado != "ativo":
                    continue
                if self._apanhou(drone, intruso, visitados_drones[drone.id],
                                 visitados_intrusos.get(intruso.id, []), inicio_drones[drone.id]):
                    intruso.estado = "capturado"
                    capturados.append((drone.id, intruso.id, self.ambiente.instante))
        return capturados

    def executar(self):
        while self.ambiente.instante < self.max_passos:
            instante = self.ambiente.avancar()

            # 1. Intrusos decidem e movem-se
            visitados_intrusos = {}
            for intruso in self.intrusos:
                if intruso.estado != "ativo":
                    continue
                intruso.decidir(self.grafo, self.bens, self.drones)
                visitados_intrusos[intruso.id] = intruso.mover(self.grafo)
                intruso.recolher_bens(self.bens)

            # 2. Drones detetam intrusos
            intrusos_ativos = [i for i in self.intrusos if i.estado == "ativo"]
            intrusos_visiveis = {}
            for drone in self.drones:
                for intruso in drone.detetar_intrusos(self.grafo, intrusos_ativos):
                    intrusos_visiveis[intruso.id] = intruso

            # 3. Coordenação e movimento dos drones
            self.coordenador.coordenar(
                self.grafo,
                self.drones,
                list(intrusos_visiveis.values()),
                self.bens,
                self.estacoes,
                estatisticas=self.estatisticas,
            )
            # quando um drone replaneia sozinho (porta fechada) usa o mesmo
            # algoritmo e heurística do coordenador, e os nós contam
            algoritmo_drones = functools.partial(
                self.coordenador.algoritmo,
                heuristica=self.coordenador.heuristica,
                estatisticas=self.estatisticas,
            )
            inicio_drones = {
                d.id: d.local if d.destino_em_transito is None else None for d in self.drones
            }
            visitados_drones = {}
            for drone in self.drones:
                visitados_drones[drone.id] = drone.mover(self.grafo, algoritmo=algoritmo_drones)
                drone.recarregar(self.estacoes)

            # 4. Capturas
            capturas = self._verificar_capturas(visitados_drones, visitados_intrusos, inicio_drones)
            if capturas:
                self.historico.extend(capturas)

            # 5. Fugas: só depois das capturas, para que um drone que guarda
            #    uma saída apanhe o intruso que lá chega
            for intruso in self.intrusos:
                intruso.verificar_fuga(self.grafo)

            # 6. Condição de paragem
            if not any(i.estado == "ativo" for i in self.intrusos):
                break

        return self.metricas()

    def metricas(self):
        total_intrusos = len(self.intrusos)
        capturados = sum(1 for i in self.intrusos if i.estado == "capturado")
        fugiram = sum(1 for i in self.intrusos if i.estado == "fugiu")
        custo_total = sum(d.custo_total for d in self.drones)
        valor_roubado = sum(i.valor_recolhido for i in self.intrusos if i.estado == "fugiu")
        return {
            "instantes": self.ambiente.instante,
            "total_intrusos": total_intrusos,
            "capturados": capturados,
            "fugiram": fugiram,
            "taxa_captura": capturados / total_intrusos if total_intrusos else 0.0,
            "custo_operacional_total": custo_total,
            "valor_roubado": valor_roubado,
            "nos_expandidos": self.estatisticas["expandidos"],
            "replaneamentos": sum(d.replaneamentos for d in self.drones),
            "alteracoes_topologia": self.ambiente.alteracoes,
            "capturas": self.historico,
        }
