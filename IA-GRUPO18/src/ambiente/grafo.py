import json

class Grafo:
    def __init__(self):
        self.locais = {}
        self.ligacoes = {}

    @classmethod
    def carregar_json(cls, caminho):
        with open(caminho, "r", encoding="utf-8") as arquivo:
            dados = json.load(arquivo)
        grafo = cls()

        for local in dados["locais"]:
            grafo.adicionar_local(
                local["id"], local["tipo"], local["posicao"]
            )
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

    def tem_local(self, id_local):
        return id_local in self.locais

    def custo(self, origem, destino):
        if origem not in self.locais or destino not in self.locais:
            raise ValueError("Um ou ambos os locais não existem.")
    
        for ligacao in self.vizinhos(origem):
            if ligacao["destino"] == destino:
                return ligacao["custo"]
    
        raise ValueError(
            f"Não existe ligação entre {origem} e {destino}."
        )
    
    def definir_disponibilidade(self, origem, destino, disponivel):
        if origem not in self.locais or destino not in self.locais:
            raise ValueError("Um ou ambos os locais não existem.")

        ligacao_encontrada = False

        for ligacao in self.ligacoes[origem]:
            if ligacao["destino"] == destino:
                ligacao["disponivel"] = disponivel
                ligacao_encontrada = True
                break

        if not ligacao_encontrada:
            raise ValueError(f"Não existe ligação entre {origem} e {destino}.")

        for ligacao in self.ligacoes[destino]:
            if ligacao["destino"] == origem:
                ligacao["disponivel"] = disponivel
        