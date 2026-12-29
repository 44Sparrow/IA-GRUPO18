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
    """Estratégia própria: interceção antecipada com proteção de fuga e despacho mínimo.

    1. Memória: guarda a última posição conhecida de cada intruso detetado
       (o intruso continua a ser seguido mesmo quando sai do alcance).
    2. Predição: estima a rota provável de cada intruso conhecido – próximo bem
       (melhor valor/distância) e depois a saída mais próxima; ou fuga direta se
       já tem bens ou tem um drone perto – com o instante previsto (ETA) em cada nó.
    3. Interceção: para cada par (drone, intruso) procura o primeiro nó da rota
       prevista onde o drone chega ANTES do intruso. Atribuição gulosa pelo menor
       tempo de interceção + custo operacional, um drone por intruso.
    4. Proteção de fuga: outro drone vai guardar a saída prevista de cada intruso;
       se ninguém o consegue intercetar, um drone persegue-o; drones que sobram
       bloqueiam as restantes saídas.
    5. Sem intrusos conhecidos: vigiar primeiro as saídas (passagem obrigatória)
       e depois os bens mais valiosos, cada ponto pelo drone que lá chega mais
       barato; os restantes ficam parados (despacho mínimo, custo zero).
    """

    RAIO_ALARME = 3   # distância a que se assume que o intruso já viu um drone

    def __init__(self, algoritmo=procura_a_estrela, heuristica=None, limiar_bateria=0.25):
        super().__init__(algoritmo, heuristica, limiar_bateria)
        self.ultima_posicao = {}   # id do intruso -> (intruso, nó)

    @staticmethod
    def _posicao(agente):
        if agente.destino_em_transito is not None:
            return agente.destino_em_transito
        return agente.local

    # -- 2. predição --------------------------------------------------------- #
    def _prever_rota(self, grafo, intruso, local, bens, dist_drones):
        dist_i = distancias_desde(grafo, local)
        livres = [b for b in bens if not b["recolhido"] and b["local"] in dist_i]
        alarmado = any(d.get(local, float("inf")) <= self.RAIO_ALARME for d in dist_drones.values())

        objetivos = []
        if livres and not intruso.bens_recolhidos and not alarmado:
            melhor = max(livres, key=lambda b: b["valor"] / (1 + dist_i[b["local"]]))
            objetivos.append(melhor["local"])
        ponto = objetivos[-1] if objetivos else local
        dist_p = distancias_desde(grafo, ponto)
        saidas = [s for s in grafo.locais_do_tipo("saida") if s in dist_p]
        if saidas:
            objetivos.append(min(saidas, key=lambda s: dist_p[s]))

        rota, tempo, atual = [(local, 0.0)], 0.0, local
        for objetivo in objetivos:
            caminho, _ = procura_custo_uniforme(grafo, atual, objetivo)
            if not caminho:
                break
            for a, b in zip(caminho, caminho[1:]):
                tempo += grafo.custo(a, b) / intruso.velocidade
                rota.append((b, tempo))
            atual = objetivo
        return rota

    # -- 3. interceção ------------------------------------------------------- #
    @staticmethod
    def _primeira_intercecao(drone, dist, rota):
        for no, eta in rota:
            if no in dist and dist[no] / drone.velocidade <= eta + 0.5:
                return no, eta
        return None

    @staticmethod
    def _mais_proximo(livres, dist_drones, atribuidos, objetivo):
        opcoes = [(dist_drones[d.id][objetivo] / d.velocidade, d.id)
                  for d in livres if d.id not in atribuidos and objetivo in dist_drones[d.id]]
        return min(opcoes)[1] if opcoes else None

    def coordenar(self, grafo, drones, intrusos_visiveis, bens, estacoes, estatisticas=None):
        # 1. memória das posições
        for intruso in intrusos_visiveis:
            self.ultima_posicao[intruso.id] = (intruso, self._posicao(intruso))
        conhecidos = {i_id: (i, local) for i_id, (i, local) in self.ultima_posicao.items()
                      if i.estado == "ativo"}

        livres = []
        for drone in drones:
            if drone.bateria <= 0 or drone.destino_em_transito is not None:
                continue
            if drone.recarregar(estacoes):
                continue
            if self._precisa_recarregar(drone):
                if drone.procurar_recarga(grafo, estacoes):
                    continue
            livres.append(drone)
        if not livres:
            return

        dist_drones = {d.id: distancias_desde(grafo, d.local) for d in drones
                       if d.bateria > 0}
        rotas = {i_id: self._prever_rota(grafo, i, local, bens, dist_drones)
                 for i_id, (i, local) in conhecidos.items()}

        # 3. interceção: atribuição gulosa
        candidatos = []
        for drone in livres:
            for i_id, rota in rotas.items():
                r = self._primeira_intercecao(drone, dist_drones[drone.id], rota)
                if r:
                    no, eta = r
                    custo = dist_drones[drone.id][no] * drone.custo_operacional
                    candidatos.append((eta + 0.1 * custo, drone.id, i_id, no))
        candidatos.sort()
        atribuidos, cobertos = {}, set()
        for _, d_id, i_id, no in candidatos:
            if d_id not in atribuidos and i_id not in cobertos:
                atribuidos[d_id] = ("a_intercetar", no)
                cobertos.add(i_id)

        # 4. proteção de fuga e perseguição
        for i_id, rota in rotas.items():
            tarefas = [("a_guardar_saida", rota[-1][0])]
            if i_id not in cobertos:
                tarefas.append(("a_perseguir", conhecidos[i_id][1]))
            for estado, objetivo in tarefas:
                if any(o == objetivo for _, o in atribuidos.values()):
                    continue
                d_id = self._mais_proximo(livres, dist_drones, atribuidos, objetivo)
                if d_id:
                    atribuidos[d_id] = (estado, objetivo)
        if conhecidos:
            for saida in grafo.locais_do_tipo("saida"):
                if not any(o == saida for _, o in atribuidos.values()):
                    d_id = self._mais_proximo(livres, dist_drones, atribuidos, saida)
                    if d_id:
                        atribuidos[d_id] = ("a_guardar_saida", saida)

        # 5. posicionamento preventivo
        if not conhecidos:
            pontos = list(grafo.locais_do_tipo("saida"))
            pontos += [b["local"] for b in sorted(bens, key=lambda b: -b["valor"])
                       if not b["recolhido"]]
            for ponto in pontos:
                opcoes = [(dist_drones[d.id][ponto] * d.custo_operacional, d.id)
                          for d in livres if d.id not in atribuidos and ponto in dist_drones[d.id]]
                if opcoes:
                    atribuidos[min(opcoes)[1]] = ("a_patrulhar", ponto)

        for drone in livres:
            estado, objetivo = atribuidos.get(drone.id, ("disponivel", drone.local))
            drone.estado = estado
            if objetivo == drone.local:
                drone.objetivo, drone.caminho = objetivo, []
            elif objetivo != drone.objetivo or not drone.caminho:
                self._planear(drone, grafo, objetivo, estatisticas)
