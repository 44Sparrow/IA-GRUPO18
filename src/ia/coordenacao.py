from src.ia.procura import distancias_desde, procura_a_estrela, procura_custo_uniforme


class CoordenadorBase:
    def __init__(self, algoritmo=procura_a_estrela, heuristica=None, limiar_bateria=0.25):
        self.algoritmo = algoritmo
        self.heuristica = heuristica
        self.limiar_bateria = limiar_bateria

    def _planear(self, drone, grafo, objetivo, estatisticas=None):
        drone.objetivo = objetivo
        if drone.destino_em_transito is not None:
            return False
        caminho, _ = self.algoritmo(
            grafo,
            drone.local,
            objetivo,
            heuristica=self.heuristica,
            estatisticas=estatisticas,
        )
        if caminho is None:
            drone.caminho = []
            return False
        drone.caminho = caminho[1:]
        return True

    def _precisa_recarregar(self, drone):
        return drone.bateria <= drone.autonomia * self.limiar_bateria

    def coordenar(self, grafo, drones, intrusos_visiveis, bens, estacoes, estatisticas=None):
        raise NotImplementedError


class CoordenadorDireto(CoordenadorBase):
    """Baseline: cada drone persegue o intruso detetado mais próximo."""

    def coordenar(self, grafo, drones, intrusos_visiveis, bens, estacoes, estatisticas=None):
        ativos = [i for i in intrusos_visiveis if i.estado == "ativo"]
        for drone in drones:
            if drone.bateria <= 0 or drone.destino_em_transito is not None:
                continue

            if drone.recarregar(estacoes):
                continue

            if self._precisa_recarregar(drone):
                if drone.procurar_recarga(grafo, estacoes):
                    continue

            if not ativos:
                continue

            melhor = None
            menor_dist = float("inf")
            dists = distancias_desde(grafo, drone.local)
            for intruso in ativos:
                d = dists.get(intruso.local, float("inf"))
                if d < menor_dist:
                    menor_dist = d
                    melhor = intruso

            if melhor is not None:
                drone.estado = "a_perseguir"
                self._planear(drone, grafo, melhor.local, estatisticas)


class CoordenadorCooperativo(CoordenadorBase):
    """Estratégia própria: atribuição sem redundância, interceção em saídas e patrulha preventiva."""

    def _saida_mais_proxima(self, grafo, local):
        saidas = grafo.locais_do_tipo("saida")
        if not saidas:
            return None
        dists = distancias_desde(grafo, local)
        return min(saidas, key=lambda s: dists.get(s, float("inf")), default=None)

    def _alvos_preventivos(self, grafo, bens):
        alvos = list(grafo.locais_do_tipo("saida"))
        for bem in bens:
            if not bem["recolhido"] and bem["local"] not in alvos:
                alvos.append(bem["local"])
        return alvos

    def coordenar(self, grafo, drones, intrusos_visiveis, bens, estacoes, estatisticas=None):
        drones_livres = []
        for drone in drones:
            if drone.bateria <= 0 or drone.destino_em_transito is not None:
                continue
            if drone.recarregar(estacoes):
                continue
            if self._precisa_recarregar(drone):
                if drone.procurar_recarga(grafo, estacoes):
                    continue
            drones_livres.append(drone)

        ativos = [i for i in intrusos_visiveis if i.estado == "ativo"]
        intrusos_atribuidos = set()
        drones_usados = set()

        # 1. Atribuir cada intruso visível ao drone livre mais adequado
        for intruso in ativos:
            candidatos = [d for d in drones_livres if d.id not in drones_usados]
            if not candidatos:
                break

            alvo = intruso.local
            if intruso.fase == "a_fugir":
                saida = self._saida_mais_proxima(grafo, intruso.local)
                if saida is not None:
                    alvo = saida

            dists_alvo = distancias_desde(grafo, alvo)
            melhor_drone = min(
                candidatos,
                key=lambda d: dists_alvo.get(d.local, float("inf")),
            )

            if dists_alvo.get(melhor_drone.local, float("inf")) < float("inf"):
                melhor_drone.estado = "a_intercetar" if alvo != intruso.local else "a_perseguir"
                self._planear(melhor_drone, grafo, alvo, estatisticas)
                drones_usados.add(melhor_drone.id)
                intrusos_atribuidos.add(intruso.id)

        # 2. Drones que sobraram fazem posicionamento preventivo em saídas/salas de bens
        alvos_prev = self._alvos_preventivos(grafo, bens)
        if not alvos_prev:
            return

        for idx, drone in enumerate(d for d in drones_livres if d.id not in drones_usados):
            alvo = alvos_prev[idx % len(alvos_prev)]
            if drone.local != alvo:
                drone.estado = "a_patrulhar"
                self._planear(drone, grafo, alvo, estatisticas)
