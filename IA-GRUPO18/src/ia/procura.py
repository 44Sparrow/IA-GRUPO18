import heapq

def procura_custo_uniforme(grafo, inicio, objetivo):
    if not grafo.tem_local(inicio):
        raise ValueError(f"O local de início '{inicio}' não existe no grafo.")

    if not grafo.tem_local(objetivo):
        raise ValueError(f"O local objetivo '{objetivo}' não existe no grafo.")

    fronteira = [(0, inicio)]
    custos = {inicio: 0}
    anteriores = {}

    while fronteira:
        custo_atual, atual = heapq.heappop(fronteira)

        if custo_atual != custos[atual]:
            continue

        if atual == objetivo:
            caminho = [atual]

            while atual != inicio:
                atual = anteriores[atual]
                caminho.append(atual)

            caminho.reverse()
            return caminho, custo_atual

        for ligacao in grafo.vizinhos(atual):
            vizinho = ligacao["destino"]
            novo_custo = custo_atual + ligacao["custo"]

            if novo_custo < custos.get(vizinho, float("inf")):
                custos[vizinho] = novo_custo
                anteriores[vizinho] = atual
                heapq.heappush(fronteira, (novo_custo, vizinho))
    return None, None

def heuristica(grafo, atual, objetivo):
    posicao_atual = grafo.locais[atual]["posicao"]
    posicao_objetivo = grafo.locais[objetivo]["posicao"]

    distancia_x = abs(posicao_atual["x"] - posicao_objetivo["x"])
    distancia_y = abs(posicao_atual["y"] - posicao_objetivo["y"])

    return distancia_x + distancia_y

def procura_a_estrela(grafo, inicio, objetivo):
    if not grafo.tem_local(inicio):
        raise ValueError(f"O local de início '{inicio}' não existe no grafo.")

    if not grafo.tem_local(objetivo):
        raise ValueError(f"O local objetivo '{objetivo}' não existe no grafo.")

    fronteira = [(heuristica(grafo, inicio, objetivo), 0, inicio)]
    custos = {inicio: 0}
    anteriores = {}

    while fronteira:
        _, custo_atual, atual = heapq.heappop(fronteira)

        if custo_atual != custos[atual]:
            continue
        if atual == objetivo:
            caminho = [atual]

            while atual != inicio:
                atual = anteriores[atual]
                caminho.append(atual)

            caminho.reverse()
            return caminho, custo_atual

        for ligacao in grafo.vizinhos(atual):
            vizinho = ligacao["destino"]
            novo_custo = custo_atual + ligacao["custo"]

            if novo_custo < custos.get(vizinho, float("inf")):
                custos[vizinho] = novo_custo
                anteriores[vizinho] = atual

                estimativa_total = (novo_custo + heuristica(grafo, vizinho, objetivo))

                heapq.heappush(fronteira, (estimativa_total, novo_custo, vizinho))
    return None, None

        