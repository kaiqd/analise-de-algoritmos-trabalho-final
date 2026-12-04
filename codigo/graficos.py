"""
Gera os gráficos a partir dos CSVs de ../resultados/.  Execute após experimentos.py:
  python3 graficos.py
Saída: ../resultados/graficos/*.png  e  ../resultados/tabelas.md (tabelas prontas).
"""

import csv
import math
import os
from collections import defaultdict

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

RES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "resultados")
OUT = os.path.join(RES, "graficos")

# paleta categórica em ordem fixa (validada para daltonismo em pares adjacentes)
CORES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
TXT, TXT2, GRADE = "#191919", "#666666", "#e6e6e6"
NOMES = {
    "uniforme_256": "Uniforme (256 símb.)",
    "dna_4": "DNA (4 símb.)",
    "pt_sintetico": "Português sintético",
    "geometrica_16": "Geométrica (diádica)",
    "binaria_95_5": "Binária 95/5",
    "codigo_python": "Código Python (real)",
    "executavel": "Executável (real)",
}
ROTULO_N = {1000: "1 KB", 10000: "10 KB", 100000: "100 KB", 1000000: "1 MB"}

plt.rcParams.update({
    "font.size": 9, "axes.edgecolor": TXT2, "axes.labelcolor": TXT, "xtick.color": TXT2,
    "ytick.color": TXT2, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": GRADE, "grid.linewidth": 0.6, "axes.axisbelow": True,
    "legend.frameon": False, "savefig.dpi": 200, "savefig.bbox": "tight",
})


def ler(nome):
    with open(os.path.join(RES, nome), encoding="utf-8") as f:
        return list(csv.DictReader(f))


def nome(c):
    return NOMES.get(c, c.replace("arquivo:", "Arquivo: "))


def salvar(fig, arq):
    fig.savefig(os.path.join(OUT, arq))
    plt.close(fig)
    print("  ->", os.path.join(OUT, arq))


def fig_razao(resumo):
    por = defaultdict(list)
    for r in resumo:
        por[r["conjunto"]].append((int(r["n"]), 100 * float(r["razao_C"]), 100 * float(r["total_C_dp"]) / int(r["n"])))
    fig, ax = plt.subplots(figsize=(6.4, 3.6))
    for i, (c, pts) in enumerate(por.items()):
        pts.sort()
        xs, ys, dp = zip(*pts)
        ax.errorbar(xs, ys, yerr=dp, color=CORES[i % 8], lw=2, marker="o", ms=4, capsize=2, label=nome(c))
    ax.axhline(100, color=TXT2, lw=1, ls="--")
    ax.text(1.15e3, 98, "100% = sem compressão", color=TXT2, fontsize=8, va="top", ha="left")
    ax.set_xscale("log")
    ax.set_xticks(list(ROTULO_N), list(ROTULO_N.values()))
    ax.set_xlabel("tamanho da entrada")
    ax.set_ylabel("arquivo comprimido / original (%)")
    ax.set_title("Taxa de compressão (formato canônico, metadados incluídos)", loc="left", color=TXT)
    ax.legend(loc="upper left", bbox_to_anchor=(1.01, 1), fontsize=8)
    salvar(fig, "fig1_razao_vs_tamanho.png")


def fig_metadados(resumo, conjunto="pt_sintetico"):
    linhas = sorted((r for r in resumo if r["conjunto"] == conjunto), key=lambda r: int(r["n"]))
    fig, ax = plt.subplots(figsize=(6.4, 3.4))
    metodos = [("F", "F: tabela de frequências"), ("C", "C: comprimentos canônicos"), ("A", "A: árvore serializada")]
    for i, (m, rot) in enumerate(metodos):
        xs = [int(r["n"]) for r in linhas]
        ys = [100 * float(r[f"cab_{m}"]) / float(r[f"total_{m}"]) for r in linhas]
        ax.plot(xs, ys, color=CORES[i], lw=2, marker="o", ms=4, label=rot)
        ax.annotate(f"{ys[0]:.0f}%", (xs[0], ys[0]), textcoords="offset points", xytext=(7, -9 if m == "A" else 2), ha="left", fontsize=8, color=TXT)
        ax.annotate(f"{ys[-1]:.2f}%", (xs[-1], ys[-1]), textcoords="offset points", xytext=(6, 0), ha="left", va="center", fontsize=8, color=TXT)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xticks(list(ROTULO_N), list(ROTULO_N.values()))
    ax.set_xlim(600, 2.2e6)
    ax.set_xlabel("tamanho da entrada")
    ax.set_ylabel("metadados / arquivo (%)  [escala log]")
    ax.set_title(f"Peso do cabeçalho no arquivo final — {nome(conjunto)}", loc="left", color=TXT)
    ax.legend(loc="lower left", fontsize=8)
    salvar(fig, "fig2_custo_metadados.png")


def fig_bits(resumo, n=1000000):
    linhas = [r for r in resumo if int(r["n"]) == n]
    series = [
        ("Entropia H", lambda r: float(r["H_empirica"])),
        ("Huffman L", lambda r: float(r["L_huffman"])),
        ("Código fixo ⌈log₂k⌉", lambda r: float(r["bits_fixo"])),
        ("zlib -9 (referência)", lambda r: 8 * float(r["zlib9"]) / n),
    ]
    fig, ax = plt.subplots(figsize=(7.6, 3.7))
    larg = 0.19
    for j, (rot, f) in enumerate(series):
        xs = [i + (j - 1.5) * (larg + 0.02) for i in range(len(linhas))]
        ax.bar(xs, [f(r) for r in linhas], width=larg, color=CORES[j], label=rot, edgecolor="white", linewidth=0.8)
    for i, r in enumerate(linhas):
        ax.text(i + (1 - 1.5) * (larg + 0.02), float(r["L_huffman"]) + 0.12, f"{float(r['L_huffman']):.2f}",
                ha="center", fontsize=7, color=TXT)
    ax.set_xticks(range(len(linhas)), [nome(r["conjunto"]).replace(" (", "\n(").replace("Português sintético", "Português\nsintético") for r in linhas], fontsize=7.5)
    ax.set_ylabel("bits por símbolo")
    ax.set_title("Bits por símbolo com n = 1 MB (rótulo = L de Huffman)", loc="left", color=TXT)
    ax.legend(ncol=4, loc="upper center", bbox_to_anchor=(0.5, -0.2), fontsize=8)
    ax.grid(axis="x", visible=False)
    salvar(fig, "fig3_bits_por_simbolo.png")


def fig_construcao(linhas):
    por = defaultdict(list)
    for r in linhas:
        if r["t_mediana"]:
            por[r["metodo"]].append((int(r["k"]), float(r["t_mediana"])))
    fig, ax = plt.subplots(figsize=(6.4, 3.6))
    ordem = ["ingenua", "heap", "duas_filas (com ordenação)", "duas_filas (pré-ordenado)"]
    rot = {"ingenua": "Ingênua O(k²)", "heap": "Heap O(k log k)",
           "duas_filas (com ordenação)": "Duas filas + ordenação O(k log k)",
           "duas_filas (pré-ordenado)": "Duas filas, já ordenado O(k)"}
    for i, m in enumerate(ordem):
        pts = sorted(por[m])
        xs, ys = zip(*pts)
        ax.plot(xs, ys, color=CORES[i], lw=2, marker="o", ms=3.5, label=rot[m])
    ax.axvline(256, color=TXT2, lw=1, ls=":")
    ax.text(256 / 1.1, ax.get_ylim()[1] * 0.3, "k = 256\n(alfabeto de bytes)", fontsize=7.5, color=TXT2, ha="right")
    ax.set_xscale("log", base=2)
    ax.set_yscale("log")
    ax.set_xlabel("k (número de símbolos distintos)  [escala log₂]")
    ax.set_ylabel("tempo mediano (s)  [escala log]")
    ax.set_title("Construção da árvore em função de k", loc="left", color=TXT)
    ax.legend(loc="lower right", fontsize=8)
    salvar(fig, "fig4_construcao_vs_k.png")


def fig_tempo_n(linhas):
    por = defaultdict(list)
    for r in linhas:
        por[r["etapa"]].append((int(r["n"]), float(r["ns_por_byte"])))
    rot = {"frequencias": "Contar frequências", "arvore+codigos": "Árvore + códigos",
           "codificar": "Codificar", "decodificar": "Decodificar"}
    fig, ax = plt.subplots(figsize=(6.4, 3.4))
    for i, (e, pts) in enumerate(por.items()):
        pts.sort()
        xs, ys = zip(*pts)
        ax.plot(xs, ys, color=CORES[i], lw=2, marker="o", ms=4, label=rot[e])
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("n (bytes)  [escala log]")
    ax.set_ylabel("tempo por byte (ns)  [escala log]")
    ax.set_title("Custo por byte de cada etapa (texto português sintético)", loc="left", color=TXT)
    ax.legend(loc="upper left", bbox_to_anchor=(1.01, 1), fontsize=8)
    salvar(fig, "fig5_tempo_por_byte_vs_n.png")


def tabelas_md(resumo, construcao, tempo_n):
    L = []
    L.append("## Tabela 1 — Compressão por conjunto e tamanho (médias de R repetições)\n")
    L.append("| Conjunto | n | k | H (bits) | L (bits) | H/L | Payload (B) | Cab. F | Cab. A | Cab. C | Total C (B) | C/orig. | zlib/orig. |")
    L.append("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for r in resumo:
        L.append(f"| {nome(r['conjunto'])} | {ROTULO_N.get(int(r['n']), r['n'])} | {float(r['k']):.0f} | "
                 f"{float(r['H_empirica']):.3f} | {float(r['L_huffman']):.3f} | {float(r['eficiencia_H_sobre_L']):.3f} | "
                 f"{float(r['bytes_payload']):.0f} | {float(r['cab_F']):.0f} | {float(r['cab_A']):.0f} | {float(r['cab_C']):.0f} | "
                 f"{float(r['total_C']):.0f} | {100 * float(r['razao_C']):.1f}% | {100 * float(r['razao_zlib9']):.1f}% |")
    L.append("\n## Tabela 2 — Tempo (média ± desvio-padrão de R repetições), conjunto × tamanho\n")
    L.append("| Conjunto | n | comprimir (ms) | ± dp | descomprimir (ms) | ± dp |")
    L.append("|---|---:|---:|---:|---:|---:|")
    for r in resumo:
        L.append(f"| {nome(r['conjunto'])} | {ROTULO_N.get(int(r['n']), r['n'])} | {1e3 * float(r['t_comprimir']):.2f} | "
                 f"{1e3 * float(r['t_comprimir_dp']):.2f} | {1e3 * float(r['t_descomprimir']):.2f} | {1e3 * float(r['t_descomprimir_dp']):.2f} |")
    L.append("\n## Tabela 3 — Construção da árvore (heap): comparações vs k log₂ k\n")
    L.append("| k | comparações | k·log₂k | razão |")
    L.append("|---:|---:|---:|---:|")
    for r in construcao:
        if r["comparacoes"]:
            k = int(r["k"]); c = int(r["comparacoes"])
            L.append(f"| {k} | {c} | {k * math.log2(k):.0f} | {c / (k * math.log2(k)):.3f} |")
    L.append("\n## Tabela 4 — Tempo por byte de cada etapa (ns/byte)\n")
    ns = sorted({int(r["n"]) for r in tempo_n})
    etapas = list(dict.fromkeys(r["etapa"] for r in tempo_n))
    L.append("| etapa | " + " | ".join(str(n) for n in ns) + " |")
    L.append("|---|" + "---:|" * len(ns))
    for e in etapas:
        vals = {int(r["n"]): float(r["ns_por_byte"]) for r in tempo_n if r["etapa"] == e}
        L.append(f"| {e} | " + " | ".join(f"{vals[n]:.1f}" for n in ns) + " |")
    with open(os.path.join(RES, "tabelas.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    print("  ->", os.path.join(RES, "tabelas.md"))


def main():
    os.makedirs(OUT, exist_ok=True)
    resumo = ler("compressao_resumo.csv")
    construcao = ler("construcao_k.csv")
    tempo_n = ler("tempo_n.csv")
    fig_razao(resumo)
    fig_metadados(resumo)
    if any(int(r["n"]) == 1000000 for r in resumo):
        fig_bits(resumo)
    fig_construcao(construcao)
    fig_tempo_n(tempo_n)
    tabelas_md(resumo, construcao, tempo_n)


if __name__ == "__main__":
    main()
