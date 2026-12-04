"""
Exemplo didático passo a passo (o mesmo resolvido à mão no relatório/slides).

  python3 exemplo_manual.py                 # usa "ABRACADABRA"
  python3 exemplo_manual.py "SUA FRASE"
"""

import heapq
import itertools
import math
import sys

import huffman as H


def rotulo(no):
    """Nome legível de uma subárvore: concatena os símbolos das folhas."""
    if isinstance(no, tuple):
        return rotulo(no[0]) + rotulo(no[1])
    return chr(no)


def desenhar(no, prefixo="", codigo=""):
    linhas = []
    if isinstance(no, tuple):
        linhas.append(f"{prefixo}({rotulo(no)})")
        linhas += desenhar(no[0], prefixo + "  0─ ", codigo + "0")
        linhas += desenhar(no[1], prefixo + "  1─ ", codigo + "1")
    else:
        linhas.append(f"{prefixo}'{chr(no)}'  código {codigo}")
    return [l.replace("  0─   ", "       ").replace("  1─   ", "       ") for l in linhas]


def main():
    texto = sys.argv[1] if len(sys.argv) > 1 else "ABRACADABRA"
    dados = texto.encode("latin-1")
    n = len(dados)
    freq = H.contar_frequencias(dados)

    print(f'Texto: "{texto}"   (n = {n} símbolos)\n')
    print("1) Frequências")
    for s, f in sorted(freq.items(), key=lambda t: (-t[1], t[0])):
        print(f"   {chr(s)!r}: {f}   p = {f}/{n} = {f / n:.3f}")

    print("\n2) Construção gulosa (sempre une os dois menores pesos)")
    ordem = itertools.count()
    heap = [(f, next(ordem), s) for s, f in sorted(freq.items())]
    heapq.heapify(heap)
    passo = 1
    while len(heap) > 1:
        fila = sorted(heap)
        print("   fila:", "  ".join(f"{rotulo(x[2])}:{x[0]}" for x in fila))
        f1, _, a = heapq.heappop(heap)
        f2, _, b = heapq.heappop(heap)
        print(f"   passo {passo}: une {rotulo(a)}({f1}) + {rotulo(b)}({f2}) -> {rotulo((a, b))}({f1 + f2})")
        heapq.heappush(heap, (f1 + f2, next(ordem), (a, b)))
        passo += 1
    raiz = heap[0][2]

    print("\n3) Árvore resultante (esquerda = 0, direita = 1)")
    for linha in desenhar(raiz):
        print("   " + linha)

    cod = H.codigos_da_arvore(raiz)
    comp = H.comprimentos_codigo(raiz)
    can = H.codigos_canonicos(comp)
    print("\n4) Tabela de códigos")
    print("   símb  freq  código(árvore)  código(canônico)  bits")
    total = 0
    for s in sorted(freq, key=lambda t: (comp[t], t)):
        total += freq[s] * comp[s]
        print(f"   {chr(s)!r:5} {freq[s]:4}  {cod[s]:>14}  {can[s]:>16}  {freq[s]}×{comp[s]}={freq[s] * comp[s]}")

    k = len(freq)
    fixo = math.ceil(math.log2(k)) if k > 1 else 1
    print("\n5) Tamanhos")
    print(f"   1 byte/símbolo (8 bits)      : {8 * n} bits")
    print(f"   código fixo ({fixo} bits/símbolo) : {fixo * n} bits")
    print(f"   Huffman                      : {total} bits   (L = {total / n:.3f} bits/símbolo)")
    print(f"   entropia H                   : {H.entropia(freq):.3f} bits/símbolo  -> limite {H.entropia(freq) * n:.1f} bits")

    bits = "".join(can[s] for s in dados)
    print(f"\n6) Texto codificado (canônico): {' '.join(can[s] for s in dados)}")
    print(f"   = {bits}  ({len(bits)} bits -> {math.ceil(len(bits) / 8)} bytes)")

    print("\n7) Custo dos metadados para este texto")
    for m, nome in (("F", "frequências"), ("A", "árvore serializada"), ("C", "comprimentos canônicos")):
        arq = len(H.comprimir(dados, m))
        print(f"   {m} ({nome:22}): cabeçalho {H.TAM_PREFIXO + H.tamanho_cabecalho(m, k):3} B + "
              f"payload {math.ceil(total / 8)} B = {arq} B   (original: {n} B)")

    print("\n8) Decodificação: lendo os bits e descendo na árvore canônica")
    raiz_can = H.arvore_de_codigos(can) if k > 1 else None
    no, lido, saida = raiz_can, "", ""
    for b in bits:
        lido += b
        no = no[int(b)]
        if not isinstance(no, tuple):
            saida += chr(no)
            print(f"   lê {lido:>6} -> folha {chr(no)!r}   saída até agora: {saida}")
            no, lido = raiz_can, ""
    assert saida == texto
    print("   OK: texto recuperado é idêntico ao original.")


if __name__ == "__main__":
    main()
