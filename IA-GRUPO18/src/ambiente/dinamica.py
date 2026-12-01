class AmbienteDinamico:
    def __init__(self, grafo, eventos):
        self.grafo = grafo
        self.eventos = sorted(
            eventos,
            key=lambda evento: evento["instante"]
        )
        self.instante = 0
        self.indice_evento = 0
    
    def avancar(self):
        self.instante +=1
        while (
            self.indice_evento < len(self.eventos) and self.eventos[self.indice_evento]["instante"] <= self.instante
        ):
            evento = self.eventos[self.indice_evento]
            self.grafo.definir_disponibilidade(
                evento["origem"],
                evento["destino"],
                evento["disponivel"],
            )
            self.indice_evento += 1
        return self.instante

