import json

from src.ambiente.dinamica import AmbienteDinamico
from src.ambiente.grafo import Grafo

CENARIOS = {
    "1": ("Simples", "config/cenario_simples.json"),
    "2": ("Complexo", "config/cenario_complexo.json"),
}

def escolher_cenario():
    print("Escolhe o cenário:")
    for opcao, (nome, _) in CENARIOS.items():
        print(f"{opcao} - {nome}")
    while True:
        escolha = input("Opção: ").strip()
        if escolha in CENARIOS:
            return CENARIOS[escolha]
        print("Opção inválida. Escolha 1 ou 2.")

def main():
    nome, caminho = escolher_cenario()

    with open(caminho, encoding="utf-8") as arquivo:
        dados = json.load(arquivo)

    grafo = Grafo.carregar_json(caminho)
    eventos = dados.get("eventos", [])
    ambiente = AmbienteDinamico(grafo, eventos)

    print(f"\nA execução do cenário '{nome}'.")

    ultimo_instante = max(
     (evento["instante"] for evento in eventos),
     default=0
)

    for _ in range(ultimo_instante):
        instante = ambiente.avancar()

        for evento in eventos:
            if evento["instante"] == instante:
                destinos = [
                    ligacao["destino"]
                    for ligacao in grafo.vizinhos(evento["origem"])
                ]
                estado = (
                    "disponível"
                    if evento["destino"] in destinos
                    else "bloqueada"
                )
                print(
                    f"Instante {instante}: "
                    f"{evento['origem']} -> {evento['destino']} "
                    f"{estado}"
                )


if __name__ == "__main__":
    main()
                    