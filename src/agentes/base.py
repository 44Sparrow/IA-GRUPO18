from src.ia.procura import procura_a_estrela

class Agente:
    def __init__(self, identificador, local, velocidade):
        if velocidade <= 0:
            raise ValueError("A velocidade tem de ser positiva.")
        self.id = identificador
        self.local = local
        self.velocidade = velocidade    
        self.objetivo = None
        self.caminho = []
        self.distancia_percorrida = 0
        self.destino_em_transito = None
        self.distancia_restante = 0
        self.replaneamentos = 0
    
    def planear(self, grafo, objetivo, algoritmo=procura_a_estrela):
        self.objetivo = objetivo
        if self.destino_em_transito is not None:
            return False
        caminho, custo = algoritmo(grafo, self.local, objetivo)
        if caminho is None:
            self.caminho = []
            return False
        self.caminho = caminho[1:]
        return True

    def mover(self, grafo, algoritmo=procura_a_estrela, limite_movimento=None):
        movimento_disponivel = self.velocidade
        if limite_movimento is not None:
            movimento_disponivel = min(self.velocidade, limite_movimento)
        locais_visitados = []
        while movimento_disponivel > 0:
            if self.destino_em_transito is None:
                if self.objetivo is None or self.local == self.objetivo:
                    break
                if not self.caminho or not grafo.ligacao_disponivel(self.local, self.caminho[0]):
                    if self.caminho:
                        self.replaneamentos += 1
                    if not self.planear(grafo, self.objetivo, algoritmo):
                        break
                destino = self.caminho.pop(0)
                self.distancia_restante = grafo.custo(self.local, destino)
                self.destino_em_transito = destino
            movimento = min(movimento_disponivel, self.distancia_restante)
            movimento_disponivel -= movimento
            self.distancia_restante -= movimento
            self.distancia_percorrida += movimento
            if self.distancia_restante == 0:
                self.local = self.destino_em_transito
                self.destino_em_transito = None
                locais_visitados.append(self.local)
        return locais_visitados