import json
from collections import deque 

class Grafo:
    def __init__(self):
        self.locais = {}
        self.ligacoes = {}
        self.elementos_dinamicos = {}
        self.fechos = {}
        self.instante = 0

    @classmethod
    def carregar_json(cls, caminho):
        with open(caminho, "r", encoding="utf-8") as arquivo:
            dados = json.load(arquivo)
        return cls.carregar_dados(dados)

    @classmethod
    def carregar_dados(cls, dados):
        grafo = cls()

        for local in dados["locais"]:
            grafo.adicionar_local(local["id"], local["tipo"], local["posicao"])

        for ligacao in dados["ligacoes"]:
            origem = ligacao["origem"]
            destino = ligacao["destino"]
            disponivel = ligacao.get("disponivel", True)

            for porta in dados.get("portas", []):
                if {porta["origem"], porta["destino"]} == {origem, destino}:
                    disponivel = disponivel and porta["aberta"]
            for barreira in dados.get("barreiras", []):
                if {barreira["origem"], barreira["destino"]} == {origem, destino}:
                    disponivel = disponivel and not barreira["ativa"]

            grafo.adicionar_ligacao(
                origem,
                destino,
                ligacao["custo"],
                bidirecional=ligacao.get("bidirecional", True),
                disponivel=disponivel,
            )

        for porta in dados.get("portas", []):
            grafo.elementos_dinamicos[porta["id"]] = {
                "origem": porta["origem"], "destino": porta["destino"], "tipo": "porta"
            }
        for barreira in dados.get("barreiras", []):
            grafo.elementos_dinamicos[barreira["id"]] = {
                "origem": barreira["origem"], "destino": barreira["destino"], "tipo": "barreira"
            }
        return grafo

    def adicionar_local(self, id_local, tipo, posicao):
        if id_local not in self.locais:
            self.locais[id_local] = {'tipo': tipo, 'posicao': posicao}
            self.ligacoes[id_local] = []

    def adicionar_ligacao(self, origem, destino, custo, bidirecional=True, disponivel=True):
        if origem not in self.locais:
            raise ValueError(f"Local de origem '{origem}' não existe.")
        if destino not in self.locais:
            raise ValueError(f"Local de destino '{destino}' não existe.")
        self.ligacoes[origem].append({'destino': destino, 'custo': custo, "disponivel": disponivel})
        if bidirecional:
            self.ligacoes[destino].append({'destino': origem, 'custo': custo, "disponivel": disponivel})

    def vizinhos(self, id_local):
        if id_local not in self.locais:
            raise ValueError(f"Local '{id_local}' não existe.")
        return [
            ligacao
            for ligacao in self.ligacoes[id_local]
            if ligacao["disponivel"]
        ]

    def todos_vizinhos(self, id_local):
        if id_local not in self.locais:
            raise ValueError(f"Local '{id_local}' não existe.")
        return list(self.ligacoes[id_local])

    def tem_local(self, id_local):
        return id_local in self.locais
    
    def posicao(self, id_local):
        p = self.locais[id_local]["posicao"]
        return p["x"], p["y"]
    
    def locais_do_tipo(self, tipo):
        return [id_local for id_local, info in self.locais.items() if info["tipo"] == tipo]

    def custo(self, origem, destino):
        if origem not in self.locais or destino not in self.locais:
            raise ValueError("Um ou ambos os locais não existem.")
    
        for ligacao in self.vizinhos(origem):
            if ligacao["destino"] == destino:
                return ligacao["custo"]
    
        raise ValueError(
            f"Não existe ligação entre {origem} e {destino}."
        )
    
    def ligacao_disponivel(self, origem, destino):
        return any(ligacao["destino"] == destino and ligacao["disponivel"] for ligacao in self.ligacoes[origem])
    
    def definir_disponibilidade(self, origem, destino, disponivel):
        if origem not in self.locais or destino not in self.locais:
            raise ValueError("Um ou ambos os locais não existem.")

        ligacao_encontrada = False
        estava_disponivel = None
        for ligacao in self.ligacoes[origem]:
            if ligacao["destino"] == destino:
                estava_disponivel = ligacao["disponivel"]
                ligacao["disponivel"] = disponivel
                ligacao_encontrada = True
                break

        if not ligacao_encontrada:
            raise ValueError(f"Não existe ligação entre {origem} e {destino}.")

        for ligacao in self.ligacoes[destino]:
            if ligacao["destino"] == origem:
                ligacao["disponivel"] = disponivel

        if estava_disponivel and not disponivel:
            chave = frozenset((origem, destino))
            self.fechos[chave] = self.fechos.get(chave, 0) + 1
            
    
    def esta_disponivel(self, origem, destino):
        for ligacao in self.ligacoes[origem]:
            if ligacao["destino"] == destino:
                return ligacao["disponivel"]
        return False

    def todos_chegam_a(self, objetivos):
        inversas = {i: [] for i in self.locais}
        for origem, ligacoes in self.ligacoes.items():
            for l in ligacoes:
                if l["disponivel"]:
                    inversas[l["destino"]].append(origem)
        visitados = set(objetivos)
        fila = deque(objetivos)
        while fila:
            atual = fila.popleft()
            for anterior in inversas[atual]:
                if anterior not in visitados:
                    visitados.add(anterior)
                    fila.append(anterior)
        return len(visitados) == len(self.locais)
        