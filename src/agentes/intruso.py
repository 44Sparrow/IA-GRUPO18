from src.agentes.base import Agente
from src.ia.procura import procura_a_estrela
from src.ia.procura import procura_custo_uniforme

class Intruso(Agente):
    def __init__(self, identificador, local, velocidade, perfil):
        super().__init__(identificador, local, velocidade)
        if perfil not in ("ganancioso", "cauteloso"):
            raise ValueError("Perfil de intruso inválido.")
        self.perfil = perfil
        self.bens_recolhidos = []
        self.valor_recolhido = 0
        self.estado = "ativo"
        self.fase = "a_recolher"

    def escolher_bem(self, grafo, bens):
        bens_acessiveis = []
        for bem in bens:
            if bem["recolhido"]:
                continue
            _, custo = procura_custo_uniforme(grafo, self.local, bem["local"])
            if custo is not None:
                bens_acessiveis.append((bem, custo))
        if not bens_acessiveis:
            return None
        if self.perfil == "ganancioso":
            melhor_bem, _ = max(bens_acessiveis, key=lambda item: (item[0]["valor"], -item[1]))
        else:
            melhor_bem, _ = min(bens_acessiveis, key=lambda item: (item[1], -item[0]["valor"]))
        return melhor_bem["local"]

    def detetar_perigo(self, grafo, drones):
        for drone in drones:
            if drone.bateria <= 0:
                continue
            if drone.destino_em_transito is not None:
                continue
            _, distancia = procura_custo_uniforme(grafo, drone.local, self.local)
            if distancia is not None and distancia <= 2:
                return True
        return False
    
    def escolher_saida(self, grafo):
        melhor_saida = None
        menor_custo = float("inf")
        for saida in grafo.locais_do_tipo("saida"):
            _, custo = procura_custo_uniforme(grafo, self.local, saida)
            if custo is not None and custo < menor_custo:
                menor_custo = custo
                melhor_saida = saida
        return melhor_saida
    
    def decidir(self, grafo, bens, drones, algoritmo=procura_a_estrela):
        if self.estado != "ativo":
            return False
        if self.destino_em_transito is not None:
            return False
        if self.perfil == "cauteloso":
            if self.bens_recolhidos or self.detetar_perigo(grafo, drones):
                self.fase = "a_fugir"
        if self.fase == "a_recolher":
            objetivo = self.escolher_bem(grafo, bens)
            if objetivo is not None:
                return self.planear(grafo, objetivo, algoritmo)
            self.fase = "a_fugir"
        objetivo = self.escolher_saida(grafo)
        if objetivo is not None:
            return self.planear(grafo, objetivo, algoritmo)
        self.objetivo = None
        self.caminho = []
        return False

    def recolher_bens(self, bens):
        if self.estado != "ativo":
            return
        if self.destino_em_transito is not None:
            return
        for bem in bens:
            if bem["local"] == self.local and not bem["recolhido"]:
                bem["recolhido"] = True
                self.bens_recolhidos.append(bem["id"])
                self.valor_recolhido += bem["valor"]

    def verificar_fuga(self, grafo):
        if self.estado != "ativo":
            return False
        if self.destino_em_transito is not None:
            return False
        if self.fase == "a_fugir":
            if self.local in grafo.locais_do_tipo("saida"):
                self.estado = "fugiu"
                return True
        return False

