"""
Testes de correção. Execute:  python3 testes.py

Verifica:
  1. ida e volta (comprimir -> descomprimir devolve a entrada) nos 3 formatos;
  2. casos extremos: vazio, 1 símbolo, 2 símbolos, todos os 256 bytes,
     frequências de Fibonacci (árvore mais profunda possível);
  3. o código é LIVRE DE PREFIXO;
  4. desigualdade de Kraft com IGUALDADE (árvore cheia): sum 2^-l = 1;
  5. cota de entropia: H <= L < H + 1;
  6. OTIMALIDADE: para alfabetos pequenos, compara o custo de Huffman com o
     ótimo encontrado por força bruta sobre todos os vetores de comprimentos
     que satisfazem Kraft (Kraft garante que existe código de prefixo com
     esses comprimentos);
  7. as três construções (ingênua, heap, duas filas) têm o mesmo custo;
  8. o tamanho real do cabeçalho confere com a fórmula usada nos experimentos.
"""

import itertools
import random
import unittest
from fractions import Fraction

import huffman as H
from construcao_alternativas import CONSTRUTORES, custo


def amostras():
    rnd = random.Random(42)
    yield b""
    yield b"a"
    yield b"aaaaaaaaaa"
    yield b"ab"
    yield b"ABRACADABRA"
    yield bytes(range(256))
    yield bytes(rnd.randrange(256) for _ in range(5000))
    yield bytes(rnd.choice(b"ACGT") for _ in range(3001))
    yield "Análise de Algoritmos — Huffman, ção ã é".encode("utf-8")
    # Fibonacci: árvore degenerada (profundidade k-1)
    fib = [1, 1]
    while len(fib) < 20:
        fib.append(fib[-1] + fib[-2])
    yield b"".join(bytes([i]) * f for i, f in enumerate(fib))
    for _ in range(30):
        k = rnd.randint(1, 40)
        n = rnd.randint(1, 2000)
        alf = rnd.sample(range(256), k)
        pesos = [rnd.random() ** 3 for _ in alf]
        yield bytes(rnd.choices(alf, weights=pesos, k=n))


class TestHuffman(unittest.TestCase):
    def test_ida_e_volta(self):
        for dados in amostras():
            for m in "FAC":
                with self.subTest(n=len(dados), metodo=m):
                    self.assertEqual(H.descomprimir(H.comprimir(dados, m)), dados)

    def test_tamanho_cabecalho_confere(self):
        for dados in amostras():
            e = H.estatisticas(dados)
            for m in "FAC":
                total = len(H.comprimir(dados, m))
                esperado = H.TAM_PREFIXO + H.tamanho_cabecalho(m, e["k"]) + e["bytes_payload"]
                with self.subTest(n=len(dados), metodo=m):
                    self.assertEqual(total, esperado)

    def test_livre_de_prefixo_e_kraft(self):
        for dados in amostras():
            freq = H.contar_frequencias(dados)
            if len(freq) < 2:
                continue
            comp = H.comprimentos_codigo(H.construir_arvore(freq))
            cod = H.codigos_canonicos(comp)
            palavras = sorted(cod.values())
            for a, b in zip(palavras, palavras[1:]):
                self.assertFalse(b.startswith(a), f"{a} é prefixo de {b}")
            self.assertEqual(sum(Fraction(1, 2 ** l) for l in comp.values()), 1)
            # canônico preserva comprimentos
            self.assertEqual({s: len(c) for s, c in cod.items()}, comp)

    def test_cota_de_entropia(self):
        for dados in amostras():
            e = H.estatisticas(dados)
            if e["k"] < 2:
                continue
            self.assertLessEqual(e["entropia"] - 1e-12, e["comp_medio"])
            self.assertLess(e["comp_medio"], e["entropia"] + 1)

    def test_otimalidade_forca_bruta(self):
        rnd = random.Random(7)
        for _ in range(150):
            k = rnd.randint(2, 6)
            freq = {s: rnd.randint(1, 50) for s in range(k)}
            huff = custo(freq, H.construir_arvore(freq))
            melhor = min(
                sum(freq[s] * l for s, l in zip(range(k), ls))
                for ls in itertools.product(range(1, k), repeat=k)
                if sum(Fraction(1, 2 ** l) for l in ls) <= 1
            )
            self.assertEqual(huff, melhor, f"freq={freq}")

    def test_construcoes_equivalentes(self):
        rnd = random.Random(3)
        for _ in range(50):
            k = rnd.randint(1, 300)
            freq = {s: rnd.randint(1, 1000) for s in range(k)}
            custos = {nome: custo(freq, f(freq)) for nome, f in CONSTRUTORES.items()}
            self.assertEqual(len(set(custos.values())), 1, custos)


if __name__ == "__main__":
    unittest.main(verbosity=2)
