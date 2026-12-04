# Tema 06 — Codificação de Huffman e compressão de dados

Implementação da codificação de Huffman (construção da árvore, codificação e
decodificação), com testes de correção, exemplo manual e experimentos
reprodutíveis sobre distribuições de símbolos, tamanho original × codificado e
**custo dos metadados**.

## Requisitos

- Python 3.10 ou superior (só a biblioteca padrão para o algoritmo e os experimentos)
- `matplotlib` apenas para gerar os gráficos (`pip install matplotlib`)

## Estrutura

```
relatorio/relatorio.md        relatório técnico (versão em Markdown)
codigo/
  huffman.py                  algoritmo + formato de arquivo + linha de comando
  construcao_alternativas.py  construção ingênua O(k²) e por duas filas O(k)
  exemplo_manual.py           exemplo passo a passo (ABRACADABRA)
  testes.py                   testes de correção e otimalidade
  dados.py                    geração reprodutível dos conjuntos de entrada
  experimentos.py             experimentos 1, 2 e 3 -> resultados/*.csv
  graficos.py                 gráficos e tabelas -> resultados/graficos, resultados/tabelas.md
dados/                        (opcional) coloque aqui textos extras para testar
resultados/                   saídas dos experimentos
```

## Como executar (a partir da pasta `codigo/`)

```bash
cd codigo

# 1. testes de correção (ida e volta, prefixo-livre, Kraft, entropia, otimalidade)
python3 testes.py

# 2. exemplo didático passo a passo (aceita outra frase como argumento)
python3 exemplo_manual.py
python3 exemplo_manual.py "BANANA"

# 3. usar como compressor de arquivos
python3 huffman.py info         ../README.md
python3 huffman.py comprimir    ../README.md /tmp/readme.huf --metodo C   # C, F ou A
python3 huffman.py descomprimir /tmp/readme.huf /tmp/readme.txt
cmp ../README.md /tmp/readme.txt && echo "idêntico"

# 4. experimentos completos (~1 min num notebook atual) e gráficos
python3 experimentos.py          # ou: python3 experimentos.py --rapido
python3 graficos.py
```

Todos os dados sintéticos são gerados com sementes fixas, então os tamanhos
obtidos se repetem exatamente; só os tempos variam de máquina para máquina.
O arquivo `resultados/ambiente.txt` registra a máquina usada.

## Resultados já gerados

- `resultados/compressao_resumo.csv` e `compressao_bruto.csv` — experimento 1 (compressão)
- `resultados/construcao_k.csv` — experimento 2 (construção da árvore vs k)
- `resultados/tempo_n.csv` — experimento 3 (tempo de cada etapa vs n)
- `resultados/tabelas.md` — tabelas prontas para o relatório e os slides
- `resultados/graficos/*.png` — 5 gráficos
- `resultados/log_experimentos.txt` — saída da última execução

## Formato do arquivo `.huf`

| campo | tamanho |
|---|---|
| `HUF` + método (`F`, `A` ou `C`) | 4 bytes |
| n (tamanho original) | 4 bytes |
| metadados | `F`: 2 + 5k · `A`: ⌈(10k − 1)/8⌉ · `C`: 2 + 2k bytes |
| conteúdo codificado | ⌈Σ fᵢ·ℓᵢ / 8⌉ bytes |

O conteúdo usa sempre o **código canônico** (mesmos comprimentos que a árvore de
Huffman); por isso os três formatos diferem apenas no cabeçalho.

## Conjuntos de dados

| nome | descrição |
|---|---|
| `uniforme_256` | bytes aleatórios uniformes (pior caso) |
| `dna_4` | A/C/G/T equiprováveis |
| `pt_sintetico` | letras do português com frequências da Wikipedia + espaço (p = 0,17) |
| `geometrica_16` | pᵢ = 2^−(i+1) — distribuição diádica |
| `binaria_95_5` | dois símbolos, 95% / 5% |
| `codigo_python` | primeiros n bytes do código-fonte da biblioteca padrão do Python |
| `executavel` | primeiros n bytes do binário do interpretador Python |
| `arquivo:<nome>` | qualquer arquivo colocado em `dados/` |
