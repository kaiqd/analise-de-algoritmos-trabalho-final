"""
Três formas de implementar a MESMA escolha gulosa de Huffman
("una as duas subárvores de menor peso"), com custos assintóticos diferentes.

  ingenua      : procura os dois mínimos numa lista a cada passo     O(k^2)
  heap         : fila de prioridade (heapq) — ver huffman.py          O(k log k)
  duas_filas   : frequências ORDENADAS + duas filas FIFO              O(k) após ordenar
                 (van Leeuwen, 1976). Os nós internos são criados em ordem
                 não decrescente de peso, então a fila de internos já sai ordenada.

Todas produzem árvores de MESMO custo total  sum(f_i * profundidade_i),
embora a forma da árvore possa diferir quando há empates.
"""

from collections import deque

from huffman import construir_arvore, comprimentos_codigo


def construir_ingenua(freq: dict):
    nos = [(f, s) for s, f in sorted(freq.items())]
    if not nos:
        return None
    while len(nos) > 1:
        # dois mínimos por varredura linear
        i = min(range(len(nos)), key=lambda j: nos[j][0])
        a = nos.pop(i)
        j = min(range(len(nos)), key=lambda t: nos[t][0])
        b = nos.pop(j)
        nos.append((a[0] + b[0], (a[1], b[1])))
    return nos[0][1]


def construir_duas_filas(freq: dict, ja_ordenado: bool = False):
    itens = list(freq.items())
    if not itens:
        return None
    if not ja_ordenado:
        itens.sort(key=lambda t: (t[1], t[0]))
    folhas = deque((f, s) for s, f in itens)
    internos = deque()

    def retira_menor():
        if not internos or (folhas and folhas[0][0] <= internos[0][0]):
            return folhas.popleft()
        return internos.popleft()

    while len(folhas) + len(internos) > 1:
        a = retira_menor()
        b = retira_menor()
        internos.append((a[0] + b[0], (a[1], b[1])))
    return (folhas or internos)[0][1]


def custo(freq: dict, raiz) -> int:
    comp = comprimentos_codigo(raiz)
    return sum(freq[s] * comp[s] for s in freq)


CONSTRUTORES = {
    "ingenua": construir_ingenua,
    "heap": construir_arvore,
    "duas_filas": construir_duas_filas,
}
