# SudokuVision — Entrega 3 (Protótipo Funcional)

**UNIFACS — Estruturas Matemáticas e Computação Gráfica — A3 2026.2**  
**Integrantes:** Gustavo do Carmo Silva e Patrick Ryan Magalhães dos Santos

Aplicação desktop em Python que recebe a **imagem de um Sudoku**, localiza o tabuleiro, corrige a perspectiva, reconhece os dígitos com OCR e **resolve o jogo** por backtracking.

![SudokuVision resolvendo um Sudoku](evidencias/03_sudoku_resolvido.png)

## Sumário

1. [Atendimento à Entrega 3](#1-atendimento-à-entrega-3)
2. [Funcionalidades](#2-funcionalidades)
3. [Tecnologias](#3-tecnologias)
4. [Organização do repositório](#4-organização-do-repositório)
5. [Instalação no Windows](#5-instalação-no-windows)
6. [Como executar](#6-como-executar)
7. [Demonstração](#7-demonstração)
8. [Pipeline de processamento](#8-pipeline-de-processamento)
9. [Fundamentação matemática](#9-fundamentação-matemática)
10. [Testes automatizados](#10-testes-automatizados)
11. [Limitações conhecidas](#11-limitações-conhecidas)
12. [Referências](#12-referências)

## 1. Atendimento à Entrega 3

| Exigência | Onde está |
|---|---|
| Versão preliminar executável | `main.py` (interface gráfica) + `requirements.txt` |
| Repositório de código organizado | Estrutura descrita na [seção 4](#4-organização-do-repositório) |
| README com instalação e execução | [Seções 5](#5-instalação-no-windows) e [6](#6-como-executar) |
| Demonstração processando imagens | [Seção 7](#7-demonstração) e pasta `evidencias/` |
| Cálculos matemáticos integrados | Homografia, limiarização, matriz 9 × 9 e backtracking — [seção 9](#9-fundamentação-matemática) |

> **Escopo desta versão:** o protótipo processa **imagens estáticas** (PNG, JPG, BMP, WEBP) selecionadas pelo usuário. Não há captura de vídeo ao vivo.

## 2. Funcionalidades

- Abrir uma imagem de Sudoku (PNG, JPG/JPEG, BMP ou WEBP).
- Pré-processar a imagem: escala de cinza, filtro Gaussiano e limiarização adaptativa.
- Detectar quadriláteros candidatos e escolher o tabuleiro pela estrutura de linhas 9 × 9 (evita confundir a grade com o contorno da página).
- Corrigir a perspectiva por **homografia** e dividir a grade em 81 células.
- Reconhecer os dígitos de 1 a 9 com Tesseract OCR (PSM 8 como leitura principal; PSM 13 e PSM 6 como alternativas).
- Ignorar células sem tinta na região central, evitando falsos dígitos gerados pelas linhas da grade.
- Destacar em **amarelo** leituras de baixa confiança e permitir correção manual.
- Validar conflitos em linhas, colunas e blocos 3 × 3.
- Resolver por **backtracking** e destacar em **verde** os números preenchidos pelo algoritmo.
- Processamento em segundo plano: a janela continua responsiva durante o OCR.

## 3. Tecnologias

| Tecnologia | Finalidade |
|---|---|
| Python 3.10+ | Linguagem da aplicação |
| Tkinter | Interface gráfica desktop |
| OpenCV | Processamento de imagem, contornos e homografia |
| NumPy | Matrizes e operações numéricas |
| Pillow | Exibição das imagens na interface |
| pytesseract | Integração Python ↔ Tesseract |
| Tesseract OCR | Reconhecimento óptico dos dígitos |

O Tkinter acompanha o instalador oficial do Python para Windows. O Tesseract é um programa separado e **não é instalado pelo `pip`**.

## 4. Organização do repositório

```text
SudokuVision/
├── main.py                  # Aplicação: processamento de imagem, OCR, solucionador e interface
├── requirements.txt         # Dependências Python
├── README.md                # Este arquivo
├── RELATORIO_DE_TESTES.md   # Descrição detalhada dos testes
├── ENTREGA3_CHECKLIST.md    # Checklist da entrega
├── .gitignore
├── assets/
│   └── sudokuvision_logo.png
├── exemplos/                # Imagens para testar a aplicação
│   ├── sudoku_exemplo.png
│   ├── sudoku_teste_9.png
│   ├── sudoku_foto_perspectiva.jpg
│   └── sudoku_real_teste.jpg
├── tests/
│   └── test_sudoku.py       # 11 testes automatizados (unittest)
└── evidencias/              # Capturas e registros da demonstração
    ├── 01_fotografia_original_sudoku.jpg
    ├── 02_grade_ocr_antes_da_correcao.png
    ├── 03_sudoku_resolvido.png
    ├── resultado_testes.txt
    ├── VALIDACAO_WINDOWS.md
    └── README.md
```

## 5. Instalação no Windows

### 5.1 Python

Instale o Python 3.10 ou superior em https://www.python.org/downloads/ e marque **Add Python to PATH** durante a instalação. Confira:

```powershell
py --version
```

### 5.2 Tesseract OCR

Baixe o instalador para Windows mantido pela UB Mannheim: https://github.com/UB-Mannheim/tesseract/wiki

Mantenha o caminho padrão de instalação:

```text
C:\Program Files\Tesseract-OCR\tesseract.exe
```

O programa procura o Tesseract no PATH e nesse caminho padrão. Confira em um novo terminal:

```powershell
tesseract --version
```

Se o comando não for reconhecido, adicione a pasta do Tesseract ao PATH ou ajuste a função `configurar_tesseract()` em `main.py`.

### 5.3 Código e dependências

```powershell
git clone https://github.com/gust23a66/SudokuVision.git
cd SudokuVision
py -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

> Se o PowerShell bloquear a ativação do ambiente virtual ("execução de scripts foi desabilitada"), execute uma vez:
> `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`

## 6. Como executar

Com o ambiente virtual ativado:

```powershell
python main.py
```

Na janela do SudokuVision:

1. Clique em **01 Abrir imagem** e escolha uma imagem da pasta `exemplos/` (ou uma foto própria).
2. Clique em **02 Reconhecer números**.
3. Confira a grade reconhecida. Casas em amarelo têm baixa confiança; corrija manualmente o que estiver errado.
4. Clique em **Resolver Sudoku**. Os números adicionados pelo algoritmo aparecem em verde.

O botão **Limpar** apaga a grade, permitindo recomeçar ou preencher o tabuleiro manualmente.

Imagens de exemplo disponíveis:

| Arquivo | Descrição |
|---|---|
| `exemplos/sudoku_exemplo.png` | Sudoku digital limpo |
| `exemplos/sudoku_teste_9.png` | Validação do reconhecimento do dígito 9 |
| `exemplos/sudoku_foto_perspectiva.jpg` | Foto de página com a grade em perspectiva |
| `exemplos/sudoku_real_teste.jpg` | Imagem real usada como teste de regressão do OCR |

## 7. Demonstração

Demonstração executada no Windows em 21/11/2026 com a fotografia de um Sudoku impresso.

**1. Imagem de entrada**

![Fotografia original](evidencias/01_fotografia_original_sudoku.jpg)

**2. Tabuleiro retificado e dígitos reconhecidos pelo OCR**

À esquerda, a grade após a correção de perspectiva; à direita, a matriz 9 × 9 lida pelo OCR. Nesta execução, três dígitos 8 foram lidos como 3 e corrigidos manualmente antes da resolução.

![Grade reconhecida pelo OCR](evidencias/02_grade_ocr_antes_da_correcao.png)

**3. Sudoku resolvido pelo backtracking**

Os números em verde foram calculados pelo algoritmo.

![Sudoku resolvido](evidencias/03_sudoku_resolvido.png)

Detalhes do ambiente e dos comandos executados: [`evidencias/VALIDACAO_WINDOWS.md`](evidencias/VALIDACAO_WINDOWS.md).

## 8. Pipeline de processamento

```mermaid
flowchart TD
    A[Usuário seleciona imagem] --> B[Leitura com OpenCV]
    B --> C[Escala de cinza e filtro Gaussiano]
    C --> D[Limiarização adaptativa]
    D --> E[Contornos e quadriláteros candidatos]
    E --> E2[Avaliação da estrutura de linhas 9x9]
    E2 --> F[Homografia e retificação do tabuleiro]
    F --> G[Recorte e divisão em 81 células]
    G --> H[Tesseract OCR por célula]
    H --> I[Grade 9x9 e revisão manual]
    I --> J{Tabuleiro válido?}
    J -- Não --> K[Usuário corrige os dígitos]
    K --> I
    J -- Sim --> L[Backtracking]
    L --> M[Exibição da solução]
```

| Etapa | Função OpenCV / código |
|---|---|
| Entrada | `cv2.imread()` |
| Escala de cinza | `cv2.cvtColor()` |
| Suavização | `cv2.GaussianBlur()` |
| Limiarização adaptativa | `cv2.adaptiveThreshold()` |
| Contornos e aproximação poligonal | `cv2.findContours()`, `cv2.approxPolyDP()` |
| Homografia | `cv2.getPerspectiveTransform()`, `cv2.warpPerspective()` |
| Segmentação em 81 células | `reconhecer_tabuleiro_detalhado()` |
| OCR | `reconhecer_digito_com_confianca()` (Otsu + Tesseract) |
| Resolução | `resolver_sudoku()` |

## 9. Fundamentação matemática

### 9.1 Homografia — oito graus de liberdade

A correção de perspectiva usa uma transformação projetiva entre os quatro cantos detectados e os cantos de um quadrado de 450 × 450 pixels. Em coordenadas homogêneas:

```math
\begin{bmatrix}u'\\ v'\\ w'\end{bmatrix}
= H\begin{bmatrix}x\\ y\\ 1\end{bmatrix},
\qquad
H=\begin{bmatrix}
h_{11} & h_{12} & h_{13}\\
h_{21} & h_{22} & h_{23}\\
h_{31} & h_{32} & h_{33}
\end{bmatrix}
```

Como multiplicar $H$ por um escalar não altera a projeção, normaliza-se $h_{33}=1$, restando oito incógnitas. Para cada correspondência $(x_i, y_i) \mapsto (u_i, v_i)$:

```math
u_i=\frac{h_{11}x_i+h_{12}y_i+h_{13}}{h_{31}x_i+h_{32}y_i+1},
\qquad
v_i=\frac{h_{21}x_i+h_{22}y_i+h_{23}}{h_{31}x_i+h_{32}y_i+1}
```

Reorganizando, cada par de pontos gera duas equações lineares:

```math
\begin{aligned}
x_i h_{11}+y_i h_{12}+h_{13}-u_i x_i h_{31}-u_i y_i h_{32} &= u_i\\
x_i h_{21}+y_i h_{22}+h_{23}-v_i x_i h_{31}-v_i y_i h_{32} &= v_i
\end{aligned}
```

Quatro pares de pontos produzem o sistema $A\mathbf{h}=\mathbf{b}$ com oito equações e oito incógnitas, que tem solução única quando $A$ tem posto 8 (nenhum trio de pontos colinear). O OpenCV resolve esse sistema em `getPerspectiveTransform` e aplica $H$ com `warpPerspective`, dividindo as duas primeiras coordenadas homogêneas pela terceira.

### 9.2 Limiarização

Na limiarização adaptativa, cada pixel é comparado com um limite calculado na sua vizinhança (média Gaussiana menos uma constante $C$), o que tolera sombras e iluminação desigual. Nas células, a binarização de **Otsu** escolhe o limiar global $t$ que maximiza a variância entre as classes "fundo" e "tinta":

```math
t^* = \arg\max_t \; \omega_0(t)\,\omega_1(t)\,\big[\mu_0(t)-\mu_1(t)\big]^2
```

### 9.3 Matriz do Sudoku

O tabuleiro é uma matriz $S$ de dimensão $9 \times 9$: o valor 0 representa uma casa vazia e os valores de 1 a 9 representam dígitos reconhecidos ou digitados. A célula $(i, j)$, com $i, j \in \{0, \dots, 8\}$, corresponde à submatriz da imagem retificada (altura $h$, largura $w$) entre as linhas $\mathrm{round}(i h/9)$ e $\mathrm{round}((i+1) h/9)$ e entre as colunas $\mathrm{round}(j w/9)$ e $\mathrm{round}((j+1) w/9)$.

### 9.4 Backtracking, recorrência e corretude

O algoritmo escolhe a primeira casa vazia, testa os dígitos de 1 a 9 que não violam linha, coluna e bloco 3 × 3 e chama a si mesmo recursivamente; em caso de impasse, desfaz a escolha.

**Corretude por indução no número $k$ de casas vazias.** Para $k=0$, a grade válida já está completa. Suponha que o algoritmo resolva qualquer grade válida com $k-1$ casas vazias. Para $k>0$, ele testa todos os dígitos permitidos na casa escolhida; se existir solução, o dígito correspondente será testado, e a chamada recursiva (com $k-1$ vazias) a encontrará pela hipótese de indução. Reciprocamente, todo dígito inserido passou pela verificação das regras, logo uma resposta de sucesso é uma solução válida.

**Custo.** Em cada nível são testados no máximo nove dígitos, com verificação de custo constante:

```math
T(0)=O(1), \qquad T(k)\le 9\,T(k-1)+O(1) \;\Rightarrow\; T(k)=O(9^k)
```

É um limite superior conservador; a poda por linha, coluna e bloco reduz muito os ramos explorados na prática.

## 10. Testes automatizados

```powershell
python -m unittest discover -s tests -v
```

A suíte tem **11 testes**: backtracking, validação de linhas/colunas/blocos, detecção de conflitos, ordenação dos cantos, retificação e OCR de imagens de referência (baixo contraste, perspectiva e fotos reais). Os testes de OCR exigem o Tesseract instalado.

**Validação no Windows (21/11/2026):** 11/11 testes aprovados em três execuções (42,236 s; 42,608 s; 42,249 s), com Python 3.14.8, Tesseract 5.5.3, OpenCV 5.1.0.95, NumPy 2.5.5, Pillow 13.0.0 e pytesseract 0.3.13. Saída completa em [`evidencias/resultado_testes.txt`](evidencias/resultado_testes.txt) e detalhes em [`RELATORIO_DE_TESTES.md`](RELATORIO_DE_TESTES.md).

## 11. Limitações conhecidas

- O OCR pode confundir dígitos (ex.: 8 lido como 3). Sempre confira a grade antes de resolver.
- A foto deve mostrar o tabuleiro inteiro, com boa iluminação, contraste e pouco reflexo. Imagens muito inclinadas, borradas ou parcialmente ocultas podem falhar.
- Cada chamada do Tesseract tem limite de 2 segundos; fotos difíceis podem levar alguns segundos no total.
- Sem o Tesseract, a interface ainda permite preencher e resolver a grade manualmente.
- Esta versão trabalha com imagens estáticas; não há captura de vídeo ao vivo.

## 12. Referências

- OpenCV — Geometric Image Transformations: https://docs.opencv.org/4.x/da/d54/group__imgproc__transform.html
- OpenCV — Image Thresholding: https://docs.opencv.org/4.x/d7/d4d/tutorial_py_thresholding.html
- Tesseract OCR — Documentation: https://tesseract-ocr.github.io/tessdoc/
- Python — Tkinter: https://docs.python.org/3/library/tkinter.html

---

**Projeto acadêmico — A3: Estruturas Matemáticas e Computação Gráfica — UNIFACS.**
