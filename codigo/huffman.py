"""
Codificação de Huffman — implementação didática e completa.

Etapas do algoritmo:
  1. contar_frequencias  : histograma dos símbolos (bytes 0..255)          O(n)
  2. construir_arvore    : estratégia gulosa com fila de prioridade (heap)  O(k log k)
  3. comprimentos_codigo : profundidade de cada folha na árvore            O(k)
  4. codigos_canonicos   : códigos canônicos com os mesmos comprimentos    O(k log k)
  5. codificar_bits      : concatena os códigos dos símbolos               O(n + bits)
  6. decodificar_bits    : percorre a árvore bit a bit                     O(bits)

n = tamanho da entrada (bytes), k = número de símbolos distintos (k <= 256).

O arquivo comprimido guarda um cabeçalho de METADADOS para que o decodificador
consiga reconstruir o código. Três formatos são implementados para comparar o
custo dos metadados:

  'F' tabela de frequências  : k pares (símbolo 1 B, frequência 4 B)   -> 2 + 5k bytes
  'A' árvore serializada     : pré-ordem, 0 = nó interno, 1+8 bits = folha
                               -> ceil((10k - 1) / 8) bytes
  'C' comprimentos canônicos : k pares (símbolo 1 B, comprimento 1 B)  -> 2 + 2k bytes

Todos os formatos têm um prefixo comum de 8 bytes: b"HUF" + método (1 B) +
tamanho original n (4 B). O conteúdo codificado (payload) é idêntico nos três:
só o cabeçalho muda.

Uso pela linha de comando:
  python3 huffman.py comprimir   entrada.txt saida.huf [--metodo C|F|A]
  python3 huffman.py descomprimir saida.huf recuperado.txt
  python3 huffman.py info        entrada.txt
"""

from __future__ import annotations

import heapq
import itertools
import math
import struct
import sys
from collections import Counter

MAGICO = b"HUF"
TAM_PREFIXO = 8  # MAGICO (3) + método (1) + n (4)

# ----------------------------------------------------------------------------
# Representação da árvore
#   folha        -> int (o próprio símbolo, 0..255)
#   nó interno   -> tuple (filho_esquerdo, filho_direito)   ; esquerda = bit 0
# ----------------------------------------------------------------------------


def contar_frequencias(dados: bytes) -> dict[int, int]:
    """Histograma dos bytes. O(n)."""
    return dict(Counter(dados))


def construir_arvore(freq: dict, contador_comparacoes: list | None = None):
    """Algoritmo guloso de Huffman com heap binário. O(k log k).

    A cada passo retira as DUAS subárvores de menor peso e as une sob um novo
    nó cujo peso é a soma. Empates são desfeitos por um número de ordem
    (primeiro os símbolos em ordem crescente, depois os nós internos na ordem
    em que foram criados). Isso torna a árvore DETERMINÍSTICA, o que é
    necessário para o formato 'F' (o decodificador reconstrói a mesma árvore a
    partir das frequências).

    Se `contador_comparacoes` for uma lista [0], conta as comparações de
    prioridade feitas pelo heap (medida de operações independente da máquina).
    """
    if not freq:
        return None
    ordem = itertools.count()
    if contador_comparacoes is None:
        heap = [(f, next(ordem), s) for s, f in sorted(freq.items())]
        heapq.heapify(heap)
        while len(heap) > 1:
            f1, _, a = heapq.heappop(heap)
            f2, _, b = heapq.heappop(heap)
            heapq.heappush(heap, (f1 + f2, next(ordem), (a, b)))
        return heap[0][2]

    # versão instrumentada (mesma lógica, conta comparações)
    class Item:
        __slots__ = ("f", "o", "no")

        def __init__(self, f, o, no):
            self.f, self.o, self.no = f, o, no

        def __lt__(self, outro):
            contador_comparacoes[0] += 1
            return (self.f, self.o) < (outro.f, outro.o)

    heap = [Item(f, next(ordem), s) for s, f in sorted(freq.items())]
    heapq.heapify(heap)
    while len(heap) > 1:
        x = heapq.heappop(heap)
        y = heapq.heappop(heap)
        heapq.heappush(heap, Item(x.f + y.f, next(ordem), (x.no, y.no)))
    return heap[0].no


def comprimentos_codigo(raiz) -> dict:
    """Profundidade de cada folha (= comprimento do código). O(k).

    Caso especial: com um único símbolo a raiz é folha; usamos comprimento 1
    (código "0"), pois um código de 0 bits não permitiria contar ocorrências.
    """
    if raiz is None:
        return {}
    if not isinstance(raiz, tuple):
        return {raiz: 1}
    comp = {}
    pilha = [(raiz, 0)]
    while pilha:
        no, d = pilha.pop()
        if isinstance(no, tuple):
            pilha.append((no[0], d + 1))
            pilha.append((no[1], d + 1))
        else:
            comp[no] = d
    return comp


def codigos_da_arvore(raiz) -> dict:
    """Códigos lidos diretamente da árvore (esquerda=0, direita=1)."""
    if raiz is None:
        return {}
    if not isinstance(raiz, tuple):
        return {raiz: "0"}
    cod = {}
    pilha = [(raiz, "")]
    while pilha:
        no, c = pilha.pop()
        if isinstance(no, tuple):
            pilha.append((no[0], c + "0"))
            pilha.append((no[1], c + "1"))
        else:
            cod[no] = c
    return cod


def codigos_canonicos(comp: dict) -> dict:
    """Código canônico: mesma lista de comprimentos, códigos atribuídos em
    ordem (comprimento, símbolo). Basta transmitir os comprimentos para que o
    decodificador reconstrua exatamente os mesmos códigos."""
    cod = {}
    codigo = 0
    comp_anterior = 0
    for s, l in sorted(comp.items(), key=lambda t: (t[1], t[0])):
        codigo <<= l - comp_anterior
        cod[s] = format(codigo, f"0{l}b")
        codigo += 1
        comp_anterior = l
    return cod


def arvore_de_codigos(cod: dict):
    """Reconstrói a árvore de decodificação a partir de um código livre de
    prefixo. Lança ValueError se o código não for livre de prefixo."""
    if not cod:
        return None
    raiz = [None, None]
    for s, c in cod.items():
        no = raiz
        for i, b in enumerate(c):
            j = int(b)
            if i == len(c) - 1:
                if no[j] is not None:
                    raise ValueError("código não é livre de prefixo")
                no[j] = s
            else:
                if no[j] is None:
                    no[j] = [None, None]
                elif not isinstance(no[j], list):
                    raise ValueError("código não é livre de prefixo")
                no = no[j]

    def congelar(no):
        if isinstance(no, list):
            return (congelar(no[0]), congelar(no[1]))
        return no

    return congelar(raiz)


# ----------------------------------------------------------------------------
# Codificação / decodificação do conteúdo (payload)
# ----------------------------------------------------------------------------


def codificar_bits(dados: bytes, cod: dict) -> tuple[bytes, int]:
    """Concatena os códigos de cada símbolo. Devolve (bytes, nº de bits)."""
    tabela = [""] * 256
    for s, c in cod.items():
        tabela[s] = c
    bits = "".join(map(tabela.__getitem__, dados))
    nbits = len(bits)
    if nbits == 0:
        return b"", 0
    resto = (-nbits) % 8
    bits += "0" * resto  # preenchimento (padding) do último byte
    return int(bits, 2).to_bytes(len(bits) // 8, "big"), nbits


def decodificar_bits(payload: bytes, raiz, n: int) -> bytes:
    """Percorre a árvore: bit 0 -> esquerda, bit 1 -> direita; ao chegar numa
    folha emite o símbolo e volta à raiz. Para após n símbolos (ignora o
    preenchimento). O(total de bits)."""
    if n == 0:
        return b""
    if not isinstance(raiz, tuple):  # um único símbolo
        return bytes([raiz]) * n
    bits = bin(int.from_bytes(payload, "big"))[2:].zfill(len(payload) * 8)
    saida = bytearray()
    no = raiz
    for b in bits.encode():  # 48 = '0', 49 = '1'
        no = no[b - 48]
        if not isinstance(no, tuple):
            saida.append(no)
            if len(saida) == n:
                break
            no = raiz
    return bytes(saida)


# ----------------------------------------------------------------------------
# Metadados (cabeçalho) — três formatos
# ----------------------------------------------------------------------------


def _serializar_arvore(raiz) -> bytes:
    """Pré-ordem: '0' para nó interno, '1' + 8 bits do símbolo para folha.
    Total: (k-1) + 9k = 10k - 1 bits."""
    partes = []
    pilha = [raiz]
    while pilha:
        no = pilha.pop()
        if isinstance(no, tuple):
            partes.append("0")
            pilha.append(no[1])
            pilha.append(no[0])
        else:
            partes.append("1" + format(no, "08b"))
    bits = "".join(partes)
    bits += "0" * ((-len(bits)) % 8)
    return int(bits, 2).to_bytes(len(bits) // 8, "big")


def _desserializar_arvore(buf: bytes, pos: int):
    """Lê a árvore em pré-ordem; devolve (raiz, nova_posição_em_bytes)."""
    bits = bin(int.from_bytes(buf[pos:], "big"))[2:].zfill((len(buf) - pos) * 8)
    i = 0

    def ler():
        nonlocal i
        if bits[i] == "1":
            s = int(bits[i + 1 : i + 9], 2)
            i += 9
            return s
        i += 1
        esq = ler()
        dir_ = ler()
        return (esq, dir_)

    raiz = ler()
    return raiz, pos + math.ceil(i / 8)


def montar_cabecalho(metodo: str, freq: dict, comp: dict, arvore_canonica) -> bytes:
    k = len(freq)
    if metodo == "F":
        corpo = struct.pack(">H", k) + b"".join(
            struct.pack(">BI", s, f) for s, f in sorted(freq.items())
        )
    elif metodo == "C":
        corpo = struct.pack(">H", k) + b"".join(
            struct.pack(">BB", s, l) for s, l in sorted(comp.items())
        )
    elif metodo == "A":
        corpo = _serializar_arvore(arvore_canonica) if k > 0 else b""
    else:
        raise ValueError(f"método desconhecido: {metodo}")
    return corpo


def tamanho_cabecalho(metodo: str, k: int) -> int:
    """Tamanho (bytes) dos metadados SEM o prefixo comum de 8 bytes."""
    if k == 0:
        return 0 if metodo == "A" else 2
    if metodo == "F":
        return 2 + 5 * k
    if metodo == "C":
        return 2 + 2 * k
    if metodo == "A":
        return math.ceil((10 * k - 1) / 8)
    raise ValueError(metodo)


# ----------------------------------------------------------------------------
# API de alto nível
# ----------------------------------------------------------------------------


def comprimir(dados: bytes, metodo: str = "C") -> bytes:
    freq = contar_frequencias(dados)
    raiz = construir_arvore(freq)
    comp = comprimentos_codigo(raiz)
    cod = codigos_canonicos(comp)
    arv_can = arvore_de_codigos(cod) if len(cod) > 1 else (next(iter(cod)) if cod else None)
    cab = montar_cabecalho(metodo, freq, comp, arv_can)
    payload, _ = codificar_bits(dados, cod)
    return MAGICO + metodo.encode() + struct.pack(">I", len(dados)) + cab + payload


def descomprimir(buf: bytes) -> bytes:
    if buf[:3] != MAGICO:
        raise ValueError("arquivo não está no formato HUF")
    metodo = chr(buf[3])
    (n,) = struct.unpack(">I", buf[4:8])
    pos = TAM_PREFIXO
    if metodo == "F":
        (k,) = struct.unpack(">H", buf[pos : pos + 2]); pos += 2
        freq = {}
        for _ in range(k):
            s, f = struct.unpack(">BI", buf[pos : pos + 5]); pos += 5
            freq[s] = f
        comp = comprimentos_codigo(construir_arvore(freq))
        cod = codigos_canonicos(comp)
    elif metodo == "C":
        (k,) = struct.unpack(">H", buf[pos : pos + 2]); pos += 2
        comp = {}
        for _ in range(k):
            s, l = struct.unpack(">BB", buf[pos : pos + 2]); pos += 2
            comp[s] = l
        cod = codigos_canonicos(comp)
    elif metodo == "A":
        if n == 0:
            return b""
        raiz, pos = _desserializar_arvore(buf, pos)
        return decodificar_bits(buf[pos:], raiz, n)
    else:
        raise ValueError(f"método desconhecido: {metodo}")
    if n == 0:
        return b""
    raiz = arvore_de_codigos(cod) if len(cod) > 1 else next(iter(cod))
    return decodificar_bits(buf[pos:], raiz, n)


def entropia(freq: dict) -> float:
    """Entropia de Shannon empírica, em bits por símbolo."""
    n = sum(freq.values())
    return -sum(f / n * math.log2(f / n) for f in freq.values()) if n else 0.0


def estatisticas(dados: bytes) -> dict:
    """Resumo usado no comando `info` e nos experimentos."""
    freq = contar_frequencias(dados)
    comp = comprimentos_codigo(construir_arvore(freq))
    n = len(dados)
    k = len(freq)
    bits = sum(freq[s] * comp[s] for s in freq)
    return {
        "n": n,
        "k": k,
        "entropia": entropia(freq),
        "comp_medio": bits / n if n else 0.0,
        "bits_payload": bits,
        "bytes_payload": math.ceil(bits / 8),
        "bits_fixo": math.ceil(math.log2(k)) if k > 1 else 1,
    }


def _cli(argv):
    if len(argv) < 2 or argv[0] not in {"comprimir", "descomprimir", "info"}:
        print(__doc__)
        return 1
    cmd = argv[0]
    if cmd == "info":
        dados = open(argv[1], "rb").read()
        e = estatisticas(dados)
        print(f"n = {e['n']} bytes, k = {e['k']} símbolos distintos")
        print(f"entropia H = {e['entropia']:.4f} bits/símbolo")
        print(f"comprimento médio Huffman L = {e['comp_medio']:.4f} bits/símbolo")
        print(f"código de tamanho fixo = {e['bits_fixo']} bits/símbolo")
        for m in "FAC":
            total = TAM_PREFIXO + tamanho_cabecalho(m, e["k"]) + e["bytes_payload"]
            print(f"método {m}: {total} bytes ({100 * total / max(1, e['n']):.2f}% do original)")
        return 0
    metodo = "C"
    if "--metodo" in argv:
        metodo = argv[argv.index("--metodo") + 1].upper()
    entrada, saida = argv[1], argv[2]
    dados = open(entrada, "rb").read()
    if cmd == "comprimir":
        out = comprimir(dados, metodo)
        print(f"{len(dados)} -> {len(out)} bytes ({100 * len(out) / max(1, len(dados)):.2f}%)")
    else:
        out = descomprimir(dados)
        print(f"{len(dados)} -> {len(out)} bytes")
    open(saida, "wb").write(out)
    return 0


if __name__ == "__main__":
    sys.exit(_cli(sys.argv[1:]))
