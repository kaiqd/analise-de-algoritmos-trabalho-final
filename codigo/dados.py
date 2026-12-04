"""
Geração REPRODUTÍVEL dos dados de entrada (semente fixa por repetição).

Fontes sintéticas (sem memória, símbolos i.i.d.) — a entropia teórica é conhecida:
  uniforme_256   bytes aleatórios uniformes (pior caso: nada a comprimir)
  dna_4          A, C, G, T equiprováveis (k = 4, potência de 2)
  pt_sintetico   letras do português com as frequências da tabela da Wikipedia
                 ("Letter frequency"), mais o espaço com p = 0,17 (hipótese),
                 codificado em Latin-1 (1 byte por caractere)
  geometrica_16  p_i = 2^-(i+1): distribuição DIÁDICA (Huffman atinge a entropia)
  binaria_95_5   dois símbolos, p = 0,95 / 0,05 (limitação: L >= 1 bit/símbolo)

Dados reais (os n PRIMEIROS bytes do arquivo; nas repetições o dado é o mesmo
e só o tempo varia):
  codigo_python  código-fonte da biblioteca padrão do Python (texto real)
  executavel     o binário do interpretador Python (dado binário real)
  arquivo:<nome> qualquer arquivo colocado na pasta ../dados/ (opcional)
"""

import math
import os
import random
import sys
import sysconfig
from functools import lru_cache

PASTA_DADOS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "dados")

# Frequências (%) das letras no português — Wikipedia, "Letter frequency".
FREQ_PT = {
    "a": 14.634, "b": 1.043, "c": 3.882, "d": 4.992, "e": 13.101, "f": 1.023,
    "g": 1.303, "h": 1.281, "i": 6.186, "j": 0.379, "k": 0.015, "l": 2.779,
    "m": 4.738, "n": 4.446, "o": 9.735, "p": 2.523, "q": 1.204, "r": 6.530,
    "s": 6.805, "t": 4.336, "u": 3.639, "v": 1.575, "w": 0.037, "x": 0.453,
    "y": 0.006, "z": 0.470, "à": 0.072, "á": 0.118, "â": 0.562, "ã": 0.733,
    "ç": 0.530, "é": 0.337, "ê": 0.450, "í": 0.132, "ó": 0.296, "ô": 0.635,
    "õ": 0.040, "ú": 0.207, "ü": 0.026,
}
P_ESPACO = 0.17


def _dist_pt():
    total = sum(FREQ_PT.values())
    simb = [c.encode("latin-1")[0] for c in FREQ_PT] + [ord(" ")]
    prob = [(1 - P_ESPACO) * v / total for v in FREQ_PT.values()] + [P_ESPACO]
    return simb, prob


def _dist_geo(k=16):
    prob = [2.0 ** -(i + 1) for i in range(k - 1)] + [2.0 ** -(k - 1)]
    return list(range(65, 65 + k)), prob


DISTRIBUICOES = {
    "uniforme_256": (list(range(256)), [1 / 256] * 256),
    "dna_4": (list(b"ACGT"), [0.25] * 4),
    "pt_sintetico": _dist_pt(),
    "geometrica_16": _dist_geo(),
    "binaria_95_5": (list(b"ab"), [0.95, 0.05]),
}


def entropia_teorica(nome):
    if nome not in DISTRIBUICOES:
        return float("nan")
    _, p = DISTRIBUICOES[nome]
    return -sum(x * math.log2(x) for x in p if x > 0)


@lru_cache(maxsize=None)
def _corpus_python() -> bytes:
    raiz = sysconfig.get_paths()["stdlib"]
    partes = []
    for nome in sorted(os.listdir(raiz)):
        if nome.endswith(".py"):
            with open(os.path.join(raiz, nome), "rb") as f:
                partes.append(f.read())
    return b"".join(partes)


@lru_cache(maxsize=None)
def _corpus_executavel() -> bytes:
    with open(os.path.realpath(sys.executable), "rb") as f:
        return f.read()


@lru_cache(maxsize=None)
def _corpus_arquivo(nome) -> bytes:
    with open(os.path.join(PASTA_DADOS, nome), "rb") as f:
        return f.read()


def conjuntos_disponiveis():
    nomes = list(DISTRIBUICOES) + ["codigo_python", "executavel"]
    if os.path.isdir(PASTA_DADOS):
        nomes += [f"arquivo:{a}" for a in sorted(os.listdir(PASTA_DADOS)) if not a.startswith(".")]
    return nomes


def descricao_corpus():
    return {
        "codigo_python": f"{sysconfig.get_paths()['stdlib']}/*.py ({len(_corpus_python())} bytes)",
        "executavel": f"{os.path.realpath(sys.executable)} ({len(_corpus_executavel())} bytes)",
    }


def gerar(nome: str, n: int, semente: int) -> bytes:
    rnd = random.Random(f"{nome}-{n}-{semente}")
    if nome in DISTRIBUICOES:
        simb, prob = DISTRIBUICOES[nome]
        if nome == "uniforme_256":
            return rnd.randbytes(n)
        return bytes(rnd.choices(simb, weights=prob, k=n))
    if nome == "codigo_python":
        corpus = _corpus_python()
    elif nome == "executavel":
        corpus = _corpus_executavel()
    elif nome.startswith("arquivo:"):
        corpus = _corpus_arquivo(nome.split(":", 1)[1])
    else:
        raise ValueError(nome)
    return corpus[:n]
