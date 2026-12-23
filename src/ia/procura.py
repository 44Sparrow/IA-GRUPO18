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


def criar_heuristica(nome, grafo):
    if nome == "manhattan":
        return heuristica_manhattan
    raise ValueError(f"Heurística desconhecida: {nome}")
       