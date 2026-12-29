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
    ):
        self.grafo = grafo
        self.drones = drones
        self.intrusos = intrusos
        self.bens = bens
        self.estacoes = estacoes
        self.ambiente = AmbienteDinamico(grafo, eventos)
        self.coordenador = coordenador
        self.max_passos = max_passos
        self.estatisticas = {"expandidos": 0}
        self.historico = []

    def _verificar_capturas(self):
        capturados = []
        for drone in self.drones:
            if drone.bateria <= 0 or drone.destino_em_transito is not None:
                continue
            for intruso in self.intrusos:
                if intruso.estado != "ativo" or intruso.destino_em_transito is not None:
                    continue
                if drone.local == intruso.local:
                    intruso.estado = "capturado"
                    capturados.append((drone.id, intruso.id, self.ambiente.instante))
        return capturados

    def executar(self):
        while self.ambiente.instante < self.max_passos:
            instante = self.ambiente.avancar()

            # 1. Intrusos decidem e movem-se
            for intruso in self.intrusos:
                if intruso.estado != "ativo":
                    continue
                intruso.decidir(self.grafo, self.bens, self.drones)
                intruso.mover(self.grafo)
                intruso.recolher_bens(self.bens)
                intruso.verificar_fuga(self.grafo)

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
            for drone in self.drones:
                drone.mover(self.grafo, algoritmo=self.coordenador.algoritmo)
                drone.recarregar(self.estacoes)

            # 4. Capturas
            capturas = self._verificar_capturas()
            if capturas:
                self.historico.extend(capturas)

            # 5. Condição de paragem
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
            "capturas": self.historico,
        }
