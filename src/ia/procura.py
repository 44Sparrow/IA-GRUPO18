import heapq
from collections import deque


def _reconstruir(anteriores, inicio, objetivo):
    caminho = [objetivo]
    atual = objetivo
    while atual != inicio:
        atual = anteriores[atual]
        caminho.append(atual)
    caminho.reverse()
    return caminho


def _validar(grafo, inicio, objetivo):
    if not grafo.tem_local(inicio):
        raise ValueError(f"O local de início '{inicio}' não existe no grafo.")
    if not grafo.tem_local(objetivo):
        raise ValueError(f"O local objetivo '{objetivo}' não existe no grafo.")


def _contar(estatisticas, expandidos):
    if estatisticas is not None:
        estatisticas["expandidos"] = estatisticas.get("expandidos", 0) + expandidos


def _custo_caminho(grafo, caminho):
    return sum(grafo.custo(a, b) for a, b in zip(caminho, caminho[1:]))


# ---------------------------------------------------------------------- #
# Procura não informada
# ---------------------------------------------------------------------- #
def procura_largura(grafo, inicio, objetivo, heuristica=None, estatisticas=None):
    """BFS: minimiza o nº de arestas, ignora os custos (não é ótima em custo)."""
    _validar(grafo, inicio, objetivo)
    fila = deque([inicio])
    anteriores = {inicio: None}
    expandidos = 0
    while fila:
        atual = fila.popleft()
        expandidos += 1
        if atual == objetivo:
            _contar(estatisticas, expandidos)
            caminho = _reconstruir(anteriores, inicio, objetivo)
            return caminho, _custo_caminho(grafo, caminho)
        for ligacao in grafo.vizinhos(atual):
            vizinho = ligacao["destino"]
            if vizinho not in anteriores:
                anteriores[vizinho] = atual
                fila.append(vizinho)
    _contar(estatisticas, expandidos)
    return None, None


def procura_custo_uniforme(grafo, inicio, objetivo, heuristica=None, estatisticas=None):
    """UCS (Dijkstra com paragem no objetivo): ótima em custo."""
    _validar(grafo, inicio, objetivo)
    fronteira = [(0, inicio)]
    custos = {inicio: 0}
    anteriores = {}
    expandidos = 0

    while fronteira:
        custo_atual, atual = heapq.heappop(fronteira)
        if custo_atual != custos[atual]:
            continue
        expandidos += 1
        if atual == objetivo:
            _contar(estatisticas, expandidos)
            return _reconstruir(anteriores, inicio, objetivo), custo_atual
        for ligacao in grafo.vizinhos(atual):
            vizinho = ligacao["destino"]
            novo_custo = custo_atual + ligacao["custo"]
            if novo_custo < custos.get(vizinho, float("inf")):
                custos[vizinho] = novo_custo
                anteriores[vizinho] = atual
                heapq.heappush(fronteira, (novo_custo, vizinho))
    _contar(estatisticas, expandidos)
    return None, None


# ---------------------------------------------------------------------- #
# Procura informada
# ---------------------------------------------------------------------- #
def procura_gulosa(grafo, inicio, objetivo, heuristica=None, estatisticas=None):
    """Greedy best-first: ordena apenas por h(n). Rápida mas não ótima."""
    _validar(grafo, inicio, objetivo)
    h = heuristica or heuristica_manhattan
    fronteira = [(h(grafo, inicio, objetivo), inicio)]
    anteriores = {inicio: None}
    fechados = set()
    expandidos = 0
    while fronteira:
        _, atual = heapq.heappop(fronteira)
        if atual in fechados:
            continue
        fechados.add(atual)
        expandidos += 1
        if atual == objetivo:
            _contar(estatisticas, expandidos)
            caminho = _reconstruir(anteriores, inicio, objetivo)
            return caminho, _custo_caminho(grafo, caminho)
        for ligacao in grafo.vizinhos(atual):
            vizinho = ligacao["destino"]
            if vizinho not in fechados and vizinho not in anteriores:
                anteriores[vizinho] = atual
                heapq.heappush(fronteira, (h(grafo, vizinho, objetivo), vizinho))
    _contar(estatisticas, expandidos)
    return None, None


def procura_a_estrela(grafo, inicio, objetivo, heuristica=None, estatisticas=None):
    """A*: f(n) = g(n) + h(n). Ótima se h for admissível."""
    _validar(grafo, inicio, objetivo)
    h = heuristica or heuristica_manhattan

    fronteira = [(h(grafo, inicio, objetivo), 0, inicio)]
    custos = {inicio: 0}
    anteriores = {}
    expandidos = 0

    while fronteira:
        _, custo_atual, atual = heapq.heappop(fronteira)
        if custo_atual != custos[atual]:
            continue
        expandidos += 1
        if atual == objetivo:
            _contar(estatisticas, expandidos)
            return _reconstruir(anteriores, inicio, objetivo), custo_atual
        for ligacao in grafo.vizinhos(atual):
            vizinho = ligacao["destino"]
            novo_custo = custo_atual + ligacao["custo"]
            if novo_custo < custos.get(vizinho, float("inf")):
                custos[vizinho] = novo_custo
                anteriores[vizinho] = atual
                estimativa_total = novo_custo + h(grafo, vizinho, objetivo)
                heapq.heappush(fronteira, (estimativa_total, novo_custo, vizinho))
    _contar(estatisticas, expandidos)
    return None, None


ALGORITMOS = {
    "bfs": procura_largura,
    "ucs": procura_custo_uniforme,
    "gulosa": procura_gulosa,
    "a_estrela": procura_a_estrela,
}


# ---------------------------------------------------------------------- #
# Distâncias de uma origem para todos (usado pela coordenação/predição)
# ---------------------------------------------------------------------- #
def distancias_desde(grafo, origem, todas_ligacoes=False):
    """Dijkstra completo a partir de origem. Devolve {local: custo}.
    Com todas_ligacoes=True ignora o estado das portas (planta estática)."""
    dist = {origem: 0}
    fronteira = [(0, origem)]
    while fronteira:
        d, atual = heapq.heappop(fronteira)
        if d != dist[atual]:
            continue
        ligacoes = grafo.todos_vizinhos(atual) if todas_ligacoes else grafo.vizinhos(atual)
        for l in ligacoes:
            nd = d + l["custo"]
            if nd < dist.get(l["destino"], float("inf")):
                dist[l["destino"]] = nd
                heapq.heappush(fronteira, (nd, l["destino"]))
    return dist


# ---------------------------------------------------------------------- #
# Heurísticas
# ---------------------------------------------------------------------- #
def heuristica_manhattan(grafo, atual, objetivo):
    """Distância de Manhattan entre as posições na planta.
    Admissível desde que o custo de cada aresta seja >= à distância de
    Manhattan entre os seus extremos (verdade nos cenários fornecidos)."""
    xa, ya = grafo.posicao(atual)
    xo, yo = grafo.posicao(objetivo)
    return abs(xa - xo) + abs(ya - yo)


# manter o nome antigo para compatibilidade
heuristica = heuristica_manhattan

class HeuristicaMarcos:
    """Heurística nº1: Marcos, adaptada da técnica ALT (Goldberg e Harrelson, 2005).

    Escolhem-se alguns locais "marco" (saídas, salas de bens e entrada).
    Pré-calcula-se, na planta estática (todas as portas abertas), a
    distância real d(M, n) de cada marco M a todos os nós. Pela desigualdade
    triangular:  d(n, obj) >= |d(M, obj) - d(M, n)|.

    Como fechar portas só pode aumentar distâncias, o limite inferior calculado
    na planta estática continua admissível no ambiente dinâmico. Ao contrário
    de Manhattan, "sabe" que existem paredes, pelo que costuma ser bem mais
    informada (menos nós expandidos pelo A*). Assume arestas bidirecionais.
    """

    def __init__(self, grafo, marcos=None):
        if marcos is None:
            marcos = (grafo.locais_do_tipo("saida")
                      + grafo.locais_do_tipo("sala")
                      + grafo.locais_do_tipo("entrada"))
        self.tabelas = [distancias_desde(grafo, m, todas_ligacoes=True) for m in marcos]

    def __call__(self, grafo, atual, objetivo):
        melhor = 0
        for tabela in self.tabelas:
            if atual in tabela and objetivo in tabela:
                melhor = max(melhor, abs(tabela[objetivo] - tabela[atual]))
        return max(melhor, heuristica_manhattan(grafo, atual, objetivo))


class HeuristicaEstabilidade:
    """Heurística nº2 – Estabilidade da rota (não admissível).

    h(n) = Manhattan(n, obj) + peso * instabilidade(n)

    instabilidade(n) = soma, para cada ligação dinâmica (porta/barreira)
    adjacente a n, do nº de vezes que essa ligação já fechou durante a
    missão, mais 1 se estiver fechada agora (memória do ambiente).

    Ideia: num edifício muito dinâmico, um caminho ligeiramente mais longo
    mas por zonas estáveis evita replaneamentos e esperas. Por não ser
    admissível o A* deixa de garantir otimalidade – esse compromisso é
    precisamente o que a hipótese H3 avalia experimentalmente.
    """

    def __init__(self, grafo, peso=3.0):
        self.peso = peso
        self.adjacentes = {i: [] for i in grafo.locais}
        for el in grafo.elementos_dinamicos.values():
            self.adjacentes[el["origem"]].append(el)
            self.adjacentes[el["destino"]].append(el)

    def instabilidade(self, grafo, local):
        total = 0.0
        for el in self.adjacentes.get(local, []):
            chave = frozenset((el["origem"], el["destino"]))
            total += grafo.fechos.get(chave, 0)
            if not grafo.esta_disponivel(el["origem"], el["destino"]):
                total += 1
        return total

    def __call__(self, grafo, atual, objetivo):
        return heuristica_manhattan(grafo, atual, objetivo) + self.peso * self.instabilidade(grafo, atual)


def criar_heuristica(nome, grafo):
    if nome == "manhattan":
        return heuristica_manhattan
    if nome == "marcos":
        return HeuristicaMarcos(grafo)
    if nome == "estabilidade":
        return HeuristicaEstabilidade(grafo)
    raise ValueError(f"Heurística desconhecida: {nome}")