import random


class AmbienteDinamico:
    """Aplica as alterações de topologia ao longo do tempo.

    Dois tipos de dinâmica:
      * eventos programados (lidos do JSON), por exemplo
          {"instante": 2, "origem": "a", "destino": "b", "disponivel": false}
          {"instante": 3, "elemento": "porta_1", "disponivel": false}
          {"instante": 5, "recarga": "recarga_1", "disponivel": false}
      * dinâmica aleatória: em cada instante mudam de estado, em média,
        `prob_dinamica` portas/barreiras (ex.: 0.3 -> uma mudança com
        probabilidade 0.3; 2.5 -> duas ou três mudanças).

    Em ambos os casos garante-se que existe sempre rota de evacuação: um
    fecho que deixe algum local sem caminho para uma saída é anulado.
    """

    def __init__(self, grafo, eventos, prob_dinamica=0.0, rng=None, estacoes=None):
        self.grafo = grafo
        self.eventos = sorted(eventos, key=lambda evento: evento["instante"])
        self.instante = 0
        self.indice_evento = 0
        self.prob_dinamica = prob_dinamica
        self.rng = rng or random.Random(0)
        self.saidas = grafo.locais_do_tipo("saida")
        # estações de recarga: lista de dicionários {"id", "local", ...}
        self.estacoes = {e["id"]: e for e in (estacoes or [])}
        self.alteracoes = 0        # nº de alterações de topologia efetivas
        self.fechos_anulados = 0   # fechos recusados por bloquearem a evacuação

    def _aplicar(self, origem, destino, disponivel):
        anterior = self.grafo.esta_disponivel(origem, destino)
        if anterior == disponivel:
            return False
        self.grafo.definir_disponibilidade(origem, destino, disponivel)
        if not disponivel and self.saidas and not self.grafo.todos_chegam_a(self.saidas):
            # violaria a garantia de rota de evacuação -> anula o fecho
            self.grafo.definir_disponibilidade(origem, destino, anterior)
            chave = frozenset((origem, destino))
            self.grafo.fechos[chave] -= 1   # o fecho não chegou a acontecer
            self.fechos_anulados += 1
            return False
        self.alteracoes += 1
        return True

    def _aplicar_evento(self, evento):
        if "recarga" in evento:
            if evento["recarga"] in self.estacoes:
                self.estacoes[evento["recarga"]]["disponivel"] = evento["disponivel"]
            return
        if "elemento" in evento:
            el = self.grafo.elementos_dinamicos[evento["elemento"]]
            origem, destino = el["origem"], el["destino"]
        else:
            origem, destino = evento["origem"], evento["destino"]
        self._aplicar(origem, destino, evento["disponivel"])

    def avancar(self):
        self.instante += 1
        self.grafo.instante = self.instante
        while (
            self.indice_evento < len(self.eventos)
            and self.eventos[self.indice_evento]["instante"] <= self.instante
        ):
            self._aplicar_evento(self.eventos[self.indice_evento])
            self.indice_evento += 1

        # prob_dinamica = nº médio de alterações por instante (pode ser > 1)
        n_alteracoes = int(self.prob_dinamica)
        if self.rng.random() < self.prob_dinamica - n_alteracoes:
            n_alteracoes += 1
        ids = sorted(self.grafo.elementos_dinamicos)
        for _ in range(n_alteracoes if ids else 0):
            el = self.grafo.elementos_dinamicos[self.rng.choice(ids)]
            atual = self.grafo.esta_disponivel(el["origem"], el["destino"])
            self._aplicar(el["origem"], el["destino"], not atual)
        return self.instante
