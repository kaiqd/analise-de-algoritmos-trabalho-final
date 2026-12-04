"""
Experimentos reprodutíveis. Execute:   python3 experimentos.py
(versão rápida para conferir se tudo roda:  python3 experimentos.py --rapido)

Gera em ../resultados/:
  ambiente.txt               máquina, sistema, versão do Python, parâmetros
  compressao_bruto.csv       uma linha por (conjunto, tamanho, repetição)
  compressao_resumo.csv      média e desvio-padrão das R repetições
  construcao_k.csv           tempo e nº de comparações para montar a árvore vs k
  tempo_n.csv                tempo de cada etapa vs n (escalabilidade linear)

Experimento 1 — Compressão: para cada conjunto de dados e tamanho n, mede
  k, entropia H, comprimento médio L, payload, cabeçalho nos 3 formatos,
  tamanho total, código de tamanho fixo e zlib nível 9 (referência), além do
  tempo de compressão/descompressão. Cada ponto é repetido R vezes (fontes
  sintéticas: uma semente diferente por repetição; dados reais: mesmo dado, só
  o tempo varia); a ida e volta é verificada em todas.
Experimento 2 — Construção da árvore em função de k (ingênua, heap, duas filas).
Experimento 3 — Tempo de cada etapa em função de n (texto pt_sintetico).
"""

import argparse
import csv
import math
import os
import platform
import random
import statistics as st
import sys
import time
import zlib

import huffman as H
from construcao_alternativas import construir_duas_filas, construir_ingenua
from dados import conjuntos_disponiveis, descricao_corpus, entropia_teorica, gerar

PASTA_RES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "resultados")


def cronometrar(f, *args):
    t0 = time.perf_counter()
    r = f(*args)
    return r, time.perf_counter() - t0


def salvar_csv(nome, linhas):
    caminho = os.path.join(PASTA_RES, nome)
    with open(caminho, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(linhas[0].keys()))
        w.writeheader()
        w.writerows(linhas)
    print(f"  -> {caminho}")


def registrar_ambiente(args):
    info = [
        f"data: {time.strftime('%Y-%m-%d %H:%M:%S')}",
        f"sistema: {platform.platform()}",
        f"máquina: {platform.machine()}  processador: {platform.processor() or 'n/d'}",
        f"núcleos lógicos: {os.cpu_count()}",
        f"python: {sys.version.split()[0]} ({platform.python_implementation()})",
    ]
    try:
        with open("/proc/meminfo") as f:
            info.append("memória: " + f.readline().split(":", 1)[1].strip())
    except OSError:
        pass
    for k, v in descricao_corpus().items():
        info.append(f"corpus {k}: {v}")
    info.append(f"parâmetros: tamanhos={args.tamanhos} repeticoes={args.repeticoes}")
    texto = "\n".join(info)
    with open(os.path.join(PASTA_RES, "ambiente.txt"), "w", encoding="utf-8") as f:
        f.write(texto + "\n")
    print(texto)


# ---------------------------------------------------------------------------


def experimento_compressao(tamanhos, R):
    brutos = []
    for nome in conjuntos_disponiveis():
        for n in tamanhos:
            for r in range(R):
                dados = gerar(nome, n, r)
                nreal = len(dados)

                # etapas separadas (mesma sequência de H.comprimir)
                freq, t_freq = cronometrar(H.contar_frequencias, dados)
                raiz, t_arv = cronometrar(H.construir_arvore, freq)
                comp = H.comprimentos_codigo(raiz)
                cod = H.codigos_canonicos(comp)
                (payload, nbits), t_cod = cronometrar(H.codificar_bits, dados, cod)

                arq, t_comp = cronometrar(H.comprimir, dados, "C")
                rec, t_desc = cronometrar(H.descomprimir, arq)
                assert rec == dados, f"falha de ida e volta em {nome} n={n} r={r}"

                k = len(freq)
                fixo_bits = math.ceil(math.log2(k)) if k > 1 else 1
                cab = {m: H.TAM_PREFIXO + H.tamanho_cabecalho(m, k) for m in "FAC"}
                brutos.append({
                    "conjunto": nome, "n": nreal, "rep": r, "k": k,
                    "H_teorica": round(entropia_teorica(nome), 6),
                    "H_empirica": round(H.entropia(freq), 6),
                    "L_huffman": round(nbits / nreal, 6),
                    "bits_fixo": fixo_bits,
                    "bytes_payload": len(payload),
                    "cab_F": cab["F"], "cab_A": cab["A"], "cab_C": cab["C"],
                    "total_F": cab["F"] + len(payload),
                    "total_A": cab["A"] + len(payload),
                    "total_C": len(arq),
                    "total_fixo": math.ceil(nreal * fixo_bits / 8),
                    "limite_entropia": math.ceil(nreal * H.entropia(freq) / 8),
                    "zlib9": len(zlib.compress(dados, 9)),
                    "t_freq": t_freq, "t_arvore": t_arv, "t_codificar": t_cod,
                    "t_comprimir": t_comp, "t_descomprimir": t_desc,
                })
            ult = brutos[-1]
            print(f"  {nome:22} n={ult['n']:>8}  k={ult['k']:>3}  L={ult['L_huffman']:.3f}  "
                  f"total_C={ult['total_C']:>8}  ({100 * ult['total_C'] / ult['n']:.1f}%)  "
                  f"t_c={ult['t_comprimir']:.3f}s t_d={ult['t_descomprimir']:.3f}s")
    salvar_csv("compressao_bruto.csv", brutos)

    # resumo: média e desvio-padrão por (conjunto, n)
    resumo = []
    chaves = sorted({(b["conjunto"], b["n"]) for b in brutos},
                    key=lambda t: (conjuntos_disponiveis().index(t[0]), t[1]))
    campos_num = [c for c in brutos[0] if c not in ("conjunto", "n", "rep")]
    for nome, n in chaves:
        grupo = [b for b in brutos if b["conjunto"] == nome and b["n"] == n]
        linha = {"conjunto": nome, "n": n, "repeticoes": len(grupo)}
        for c in campos_num:
            vals = [g[c] for g in grupo]
            linha[c] = round(st.mean(vals), 6)
            ok = len(vals) > 1 and all(v == v for v in vals)  # v == v é falso para NaN
            linha[c + "_dp"] = round(st.stdev(vals), 6) if ok else 0.0
        for m in ("F", "A", "C"):
            linha[f"razao_{m}"] = round(linha[f"total_{m}"] / n, 6)
        linha["razao_zlib9"] = round(linha["zlib9"] / n, 6)
        linha["razao_fixo"] = round(linha["total_fixo"] / n, 6)
        linha["eficiencia_H_sobre_L"] = round(linha["H_empirica"] / linha["L_huffman"], 6) if linha["L_huffman"] else 0
        linha["frac_metadados_C"] = round(linha["cab_C"] / linha["total_C"], 6)
        resumo.append(linha)
    salvar_csv("compressao_resumo.csv", resumo)


def experimento_construcao(R):
    linhas = []
    ks = [2 ** e for e in range(4, 19)]
    for k in ks:
        rnd = random.Random(k)
        freq = {s: rnd.randint(1, 10 ** 6) for s in range(k)}
        ordenadas = dict(sorted(freq.items(), key=lambda t: (t[1], t[0])))
        metodos = [("heap", H.construir_arvore, (freq,)),
                   ("duas_filas (pré-ordenado)", construir_duas_filas, (ordenadas, True)),
                   ("duas_filas (com ordenação)", construir_duas_filas, (freq,))]
        if k <= 2 ** 11:
            metodos.append(("ingenua", construir_ingenua, (freq,)))
        for nome, f, args in metodos:
            tempos = [cronometrar(f, *args)[1] for _ in range(R)]
            linhas.append({"metodo": nome, "k": k, "t_mediana": st.median(tempos),
                           "t_min": min(tempos), "t_max": max(tempos),
                           "t_dp": st.stdev(tempos) if R > 1 else 0.0,
                           "comparacoes": ""})
        cont = [0]
        H.construir_arvore(freq, cont)
        linhas.append({"metodo": "heap (comparações)", "k": k, "t_mediana": "", "t_min": "",
                       "t_max": "", "t_dp": "", "comparacoes": cont[0]})
        print(f"  k={k:>7}  heap={linhas[-5 if k <= 2**11 else -4]['t_mediana']:.5f}s  comparações={cont[0]}"
              f"  comp/(k log2 k)={cont[0] / (k * math.log2(k)):.3f}")
    salvar_csv("construcao_k.csv", linhas)


def experimento_tempo_n(R, tamanhos):
    linhas = []
    for n in tamanhos:
        dados = gerar("pt_sintetico", n, 0)
        etapas = {"frequencias": [], "arvore+codigos": [], "codificar": [], "decodificar": []}
        for _ in range(R):
            freq, t1 = cronometrar(H.contar_frequencias, dados)
            t0 = time.perf_counter()
            cod = H.codigos_canonicos(H.comprimentos_codigo(H.construir_arvore(freq)))
            raiz = H.arvore_de_codigos(cod)
            t2 = time.perf_counter() - t0
            (payload, _), t3 = cronometrar(H.codificar_bits, dados, cod)
            rec, t4 = cronometrar(H.decodificar_bits, payload, raiz, n)
            assert rec == dados
            for e, t in zip(etapas, (t1, t2, t3, t4)):
                etapas[e].append(t)
        for e, ts in etapas.items():
            linhas.append({"etapa": e, "n": n, "t_mediana": st.median(ts),
                           "t_dp": st.stdev(ts) if R > 1 else 0.0,
                           "ns_por_byte": 1e9 * st.median(ts) / n})
        print(f"  n={n:>8}  " + "  ".join(f"{e}={st.median(ts):.4f}s" for e, ts in etapas.items()))
    salvar_csv("tempo_n.csv", linhas)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rapido", action="store_true", help="tamanhos e repetições reduzidos")
    args = ap.parse_args()
    if args.rapido:
        args.tamanhos, args.repeticoes = [1_000, 10_000], 2
        tam_n = [10_000, 30_000]
    else:
        args.tamanhos, args.repeticoes = [1_000, 10_000, 100_000, 1_000_000], 5
        tam_n = [10_000, 30_000, 100_000, 300_000, 1_000_000, 3_000_000]
    os.makedirs(PASTA_RES, exist_ok=True)
    print("== Ambiente ==")
    registrar_ambiente(args)
    print("\n== Experimento 1: compressão por distribuição e tamanho ==")
    experimento_compressao(args.tamanhos, args.repeticoes)
    print("\n== Experimento 2: construção da árvore vs k ==")
    experimento_construcao(args.repeticoes)
    print("\n== Experimento 3: tempo das etapas vs n ==")
    experimento_tempo_n(args.repeticoes, tam_n)


if __name__ == "__main__":
    main()
