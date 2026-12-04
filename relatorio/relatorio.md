# Codificação de Huffman e Compressão de Dados — Relatório Técnico

Análise de Algoritmos · Seminários N2 · Tema 06 · IFCE Campus Maracanaú · dezembro de 2026

## 1. Introdução

O código de Huffman (1952) gera o código livre de prefixo de menor comprimento médio para uma distribuição de símbolos; nos nossos experimentos, reduziu textos a 52–58% do tamanho original, a menos de 1% da entropia. É um exemplo clássico de algoritmo guloso com otimalidade demonstrável e segue em uso como etapa final de formatos como DEFLATE (ZIP, gzip, PNG) e JPEG. Este relatório apresenta a fundamentação, uma implementação em Python, um exemplo resolvido à mão e experimentos sobre distribuições de símbolos, tamanho original × codificado e **custo dos metadados**.

## 2. Fundamentação teórica

**Códigos livres de prefixo.** Se nenhuma palavra-código é prefixo de outra, a decodificação é única e dispensa separadores. Esses códigos correspondem a árvores binárias: cada símbolo é uma folha, o caminho até ela (esquerda = 0, direita = 1) é o código e seu comprimento é a profundidade d(c). O tamanho codificado é o custo da árvore:

$$B(T) = \sum_{c \in C} f(c)\, d_T(c)$$

**Algoritmo guloso.** (1) Crie uma folha por símbolo, com peso f(c), numa fila de prioridade de mínimo. (2) Enquanto houver mais de um nó, retire os dois de menor peso, x e y, e insira um nó z com filhos x e y e peso f(x) + f(y). (3) O nó restante é a raiz.

**Correção** (Cormen et al., seção 16.3). *Escolha gulosa:* existe uma árvore ótima em que os dois símbolos menos frequentes x e y são irmãos na maior profundidade; se outra folha estivesse ali, trocá-la com x não aumenta o custo. *Subestrutura ótima:* trocando x e y por z com f(z) = f(x) + f(y), vale B(T) = B(T′) + f(x) + f(y); se T′ é ótima para o problema reduzido, T também é ótima. Por indução em k, a árvore de Huffman tem custo mínimo entre **todos** os códigos livres de prefixo; ela é cheia, o que dá Kraft com igualdade: Σ 2^(−ℓᵢ) = 1.

**Entropia.** O comprimento médio L satisfaz o limite abaixo, com L = H só quando as probabilidades são potências de 1/2 (distribuição diádica). A folga de até 1 bit por símbolo é a principal limitação do método.

$$H = -\sum_i p_i \log_2 p_i \;\le\; L \;<\; H + 1$$

**Complexidade** (n = tamanho da entrada, k = símbolos distintos, k ≤ 256 para bytes):

| Etapa | Tempo |
| --- | --- |
| Contar frequências | O(n) |
| Construir a árvore com heap (k − 1 fusões de custo O(log k)) | O(k log k) |
| Gerar os códigos | O(k) |
| Codificar / decodificar (um passo por bit) | O(n · L) |

Com k limitado, compressão e descompressão são **lineares em n**.

## 3. Implementação

Python 3, apenas biblioteca padrão, entrada tratada como bytes. `huffman.py` contém o algoritmo, o formato `.huf` e uma linha de comando; `construcao_alternativas.py` traz as construções ingênua O(k²) e por duas filas; `exemplo_manual.py` reproduz a seção 4 para qualquer frase. Empates são desfeitos por ordem de criação, então as mesmas frequências geram sempre a mesma árvore. Os códigos finais são **canônicos**: têm os comprimentos dados pela árvore, mas são atribuídos em ordem (comprimento, símbolo), e por isso basta transmitir os comprimentos.

**Metadados.** Cada arquivo tem 8 bytes fixos (`HUF`, método, n) e a descrição do código em um de três formatos; o conteúdo codificado é o mesmo nos três.

| Formato | Conteúdo | Bytes | k = 256 |
| --- | --- | --- | --- |
| F — frequências | k × (símbolo 1 B + frequência 4 B) | 10 + 5k | 1.290 |
| C — comprimentos canônicos | k × (símbolo 1 B + comprimento 1 B) | 10 + 2k | 522 |
| A — árvore serializada | pré-ordem: 0 = nó interno; 1 + 8 bits = folha | 8 + ⌈(10k − 1)/8⌉ | 328 |

**Testes** (`testes.py`, todos aprovados): ida e volta nos três formatos para 40 entradas (incluindo vazio, um símbolo, 256 símbolos e frequências de Fibonacci); prefixo-livre e Kraft em igualdade; H ≤ L < H + 1; e otimalidade contra força bruta em 150 instâncias com 2 a 6 símbolos.

## 4. Exemplo resolvido: “ABRACADABRA”

Frequências: A = 5, B = 2, R = 2, C = 1, D = 1. Fusões: C + D → CD:2; B + R → BR:4; CD + BR → CDBR:6; A + CDBR → raiz:11.

| Símbolo | f | Código (árvore) | Código canônico | Bits |
| --- | --- | --- | --- | --- |
| A | 5 | 0 | 0 | 5 |
| B | 2 | 110 | 100 | 6 |
| C | 1 | 100 | 101 | 3 |
| D | 1 | 101 | 110 | 3 |
| R | 2 | 111 | 111 | 6 |

Total: **23 bits** (L = 2,09; H = 2,04), contra 88 com 1 byte por caractere e 33 com código fixo de 3 bits. Codificado: `0 100 111 0 101 0 110 0 100 111 0`; a decodificação desce a árvore bit a bit e volta à raiz a cada folha. No passo 2 havia três nós de peso 2: unir CD com B daria comprimentos 1, 2, 3, 4, 4 e os mesmos 23 bits — a árvore ótima não é única, o custo é. Com só 11 bytes, o arquivo final (18 a 38 B) fica **maior** que o original: o cabeçalho domina entradas pequenas.

## 5. Metodologia experimental

7 conjuntos de dados × 4 tamanhos (1 KB, 10 KB, 100 KB, 1 MB) × 5 repetições, com ida e volta verificada nas 140 execuções. Sintéticos: uma semente fixa por repetição; reais: mesmo dado, só o tempo varia. Ambiente: MacBook Pro Apple Silicon, VM Linux Ubuntu 22.04 (aarch64, 4 núcleos, 3,8 GiB), CPython 3.10.12, `time.perf_counter`.

| Conjunto | Característica | k |
| --- | --- | --- |
| Uniforme | bytes aleatórios (pior caso) | 256 |
| DNA | A, C, G, T equiprováveis | 4 |
| Português sintético | letras independentes com as frequências do português ([Wikipedia](https://en.wikipedia.org/wiki/Letter_frequency)) + espaço com p = 0,17 (hipótese) | 40 |
| Geométrica | pᵢ = 2^−(i+1), diádica | 16 |
| Binária 95/5 | dois símbolos, p = 0,95 / 0,05 | 2 |
| Código Python (real) | início dos `.py` da biblioteca padrão | até 96 |
| Executável (real) | início do binário `python3.10` | até 256 |

Comparamos apenas grandezas de mesma unidade: bits por símbolo (H, L, código fixo, zlib -9 como referência), bytes (conteúdo, cabeçalho, total) e tempo.

## 6. Resultados

Com 1 MB, L ficou no máximo 0,06 bit acima de H em todos os conjuntos menos a binária, e o cabeçalho caiu abaixo de 0,1% do arquivo.

| Conjunto | H | L | Total/orig. 1 KB | Total/orig. 1 MB | zlib/orig. 1 MB |
| --- | --- | --- | --- | --- | --- |
| Uniforme | 8,000 | 8,000 | 149,1% | 100,1% | 100,0% |
| DNA | 2,000 | 2,000 | 26,8% | 25,0% | 28,7% |
| Português sintético | 4,151 | 4,186 | 59,7% | 52,3% | 59,2% |
| Geométrica | 2,000 | 2,000 | 28,5% | 25,0% | 30,5% |
| Binária 95/5 | 0,287 | 1,000 | 13,9% | 12,5% | 5,3% |
| Código Python | 4,597 | 4,626 | 71,5% | 57,8% | 22,9% |
| Executável | 5,587 | 5,641 | 75,9% | 70,6% | 43,0% |

H e L em bits/símbolo, entrada de 1 MB; total = cabeçalho canônico + conteúdo; desvio-padrão entre sementes ≤ 0,7 p.p. (1 KB). Tabela completa: `resultados/tabelas.md`.

**Metadados.** O cabeçalho é fixo para um dado k, então pesa ∝ 1/n: no português sintético, 26% (F), 13% (C) e 9% (A) do arquivo em 1 KB, e 0,01–0,04% em 1 MB. Bytes uniformes de 1 KB **crescem 49%** (981 B de conteúdo + 510 B de cabeçalho).

![Peso dos metadados](../resultados/graficos/fig2_custo_metadados.png)

*Figura 1 — Peso dos metadados nos três formatos (português sintético).*

**Tempo.** Em n de 10 mil a 3 milhões, contar (≈20 ns/byte) e codificar (≈19 ns/byte) têm custo por byte constante: são lineares. Árvore e códigos levam ≈0,1 ms, independente de n. Decodificar bit a bit custa mais e cresce com L: em 1 MB, 97 ms (L = 1) a 477 ms (L = 8), contra 34–44 ms de compressão. Na construção da árvore, comparações / (k log₂ k) ficou entre 2,02 e 2,05 de k = 32 a 262.144, confirmando O(k log k); a versão ingênua O(k²) é 15× mais lenta em k = 256 e 114× em k = 2.048.

![Construção da árvore em função de k](../resultados/graficos/fig4_construcao_vs_k.png)

*Figura 2 — Tempo de construção da árvore em função de k (mediana de 5 repetições).*

## 7. Análise crítica

1. **Teoria confirmada.** Nas distribuições diádicas, L = H; nas demais com k ≥ 4, H/L > 99%.
2. **Folga de 1 bit.** Na binária 95/5 (H = 0,287), nenhum código de prefixo gasta menos de 1 bit/símbolo: eficiência de 29%, enquanto o zlib chega a 5,3%. Codificar blocos de símbolos ou usar codificação aritmética/ANS resolve.
3. **Ordem zero.** Huffman ignora contexto: no código Python, cheio de palavras repetidas, o zlib (LZ77 + Huffman) chega a 22,9% contra 57,8%. Nas fontes sem memória ocorre o inverso, mas isso não vale para texto real.
4. **Metadados.** Relevantes abaixo de ~10 KB e capazes de expandir dados sem redundância. A árvore serializada (≈10k bits) foi o formato mais compacto; o DEFLATE ainda comprime os comprimentos e grava blocos sem compressão quando ela não compensa.
5. **Código estático.** No executável a taxa oscila (61% em 100 KB, 71% em 1 MB) porque trechos diferentes têm distribuições diferentes; códigos por bloco ou Huffman adaptativo atenuam isso.
6. **Tempo absoluto.** Ambas as etapas são O(n · L), mas decodificar foi 3 a 11× mais lento por executar um passo do interpretador por bit; os tempos são deste ambiente, as tendências não.

A otimalidade foi **demonstrada** (seção 2); força bruta e medições apenas a confirmam empiricamente.

## 8. Conclusões e limitações

A implementação gera o código de prefixo ótimo, é sem perdas em todos os testes e segue a teoria: H ≤ L < H + 1, árvore em O(k log k), compressão linear em n. O ganho depende da desigualdade da distribuição, do tamanho frente ao cabeçalho e da redundância de contexto. Limitações: o português é sintético (sem acesso a um corpus real; o script aceita arquivos em `dados/`); não há modo "armazenado" nem blocos; os tempos são de Python numa VM.

## Referências

1. HUFFMAN, D. A. A Method for the Construction of Minimum-Redundancy Codes. *Proc. IRE*, v. 40, n. 9, p. 1098–1101, 1952.
2. CORMEN, T. H. et al. *Algoritmos: teoria e prática*. 3. ed. Elsevier, 2012. Seção 16.3.
3. SHANNON, C. E. A Mathematical Theory of Communication. *Bell System Technical Journal*, v. 27, 1948.
4. VAN LEEUWEN, J. On the construction of Huffman trees. *ICALP*, 1976, p. 382–410.
5. DEUTSCH, P. RFC 1951: DEFLATE Compressed Data Format Specification 1.3. IETF, 1996.
6. WIKIPEDIA. Letter frequency. Acesso em 4 dez. 2026.
