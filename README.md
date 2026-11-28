# SudokuVision — Entrega 3 (A3)

**Disciplina:** Estruturas Matemáticas e Computação Gráfica  
**Protótipo:** aplicação desktop em Python para reconhecer e resolver Sudoku a partir de uma imagem.

## 1. O que é esta entrega

Este pacote reúne o código-fonte do protótipo, as dependências Python, uma imagem de exemplo, testes automatizados e instruções de instalação e execução.

A Entrega 3, conforme as diretrizes da A3, solicita uma versão preliminar executável, código organizado e um README com instruções. A validação prevê demonstrar o processamento de imagens ou fluxo de vídeo e a execução dos cálculos matemáticos integrados.

**Escopo real desta versão:** o protótipo processa imagens estáticas selecionadas pelo usuário. Não implementa captura de vídeo ao vivo. O reconhecimento automático depende do programa Tesseract OCR instalado no computador. O programa limita as threads OpenMP do Tesseract para reduzir a sobrecarga durante a leitura das 81 células. A detecção geométrica avalia os quadriláteros encontrados e prioriza aquele cuja retificação revela a estrutura de linhas do tabuleiro 9 × 9, evitando selecionar apenas o contorno externo da página. O processamento de imagem e OCR é executado em segundo plano para manter a interface responsiva.

## 2. Funcionalidades implementadas

- Abrir uma imagem de Sudoku nos formatos PNG, JPG/JPEG, BMP ou WEBP.
- Converter a imagem para tons de cinza.
- Aplicar suavização Gaussiana e limiarização adaptativa para localizar o tabuleiro.
- Detectar e avaliar quadriláteros candidatos, distinguindo a grade do contorno externo da folha por meio da estrutura das linhas horizontais e verticais.
- Estimar os quatro cantos do próprio tabuleiro e corrigir sua perspectiva por transformação projetiva (homografia).
- Dividir a imagem retificada em 81 células (matriz 9 × 9).
- Reconhecer dígitos de 1 a 9 com Tesseract OCR.
- Preparar cada célula com recorte interno, ampliação e limiarização de Otsu antes do OCR.
- Usar o Tesseract PSM 8 como leitura principal; tentar PSM 13 e PSM 6 quando a segmentação principal não retornar um dígito.
- Repetir a leitura com margens diferentes quando as linhas da grade interferirem no caractere.
- Ignorar células praticamente sem tinta na região central, reduzindo falsos números gerados pelas linhas da grade.
- Manter uma estratégia multivariante de compatibilidade para grades com leitura muito esparsa ou com conflitos detectados.
- Exibir uma pontuação heurística de confiança e destacar leituras incertas para revisão manual.
- Recortar e alinhar a área da grade 9 × 9 antes da leitura das células, quando necessário.
- Destacar em amarelo os dígitos reconhecidos com baixa confiança para facilitar a revisão manual.
- Exibir a grade para correção manual de possíveis erros do OCR.
- Verificar conflitos em linhas, colunas e blocos 3 × 3.
- Resolver o Sudoku pelo algoritmo recursivo de backtracking.
- Destacar em verde os números preenchidos pelo solucionador.

## 3. Tecnologias utilizadas

| Tecnologia | Finalidade |
|---|---|
| Python 3.10 ou superior | Linguagem da aplicação |
| Tkinter | Interface gráfica desktop |
| OpenCV | Processamento de imagem, contornos e homografia |
| NumPy | Matrizes e operações numéricas |
| Pillow | Exibição da imagem na interface |
| pytesseract | Integração Python com o Tesseract OCR |
| Tesseract OCR | Reconhecimento óptico dos dígitos |

O Tkinter normalmente acompanha a instalação oficial do Python para Windows. O Tesseract é um programa separado e **não é instalado pelo `pip`**.

## 4. Organização do projeto

```text
SudokuVision_Entrega3/
├── main.py
├── requirements.txt
├── README.md
├── RELATORIO_DE_TESTES.md
├── ENTREGA3_CHECKLIST.md
├── .gitignore
├── assets/
│   └── sudokuvision_logo.png
├── exemplos/
│   ├── sudoku_exemplo.png
│   ├── sudoku_teste_9.png
│   ├── sudoku_foto_perspectiva.jpg
│   └── sudoku_real_teste.jpg
├── tests/
│   └── test_sudoku.py
└── evidencias/
    ├── 01_fotografia_original_sudoku.jpg
    ├── 02_grade_ocr_antes_da_correcao.png
    ├── 03_sudoku_resolvido.png
    ├── resultado_testes.txt
    ├── VALIDACAO_WINDOWS.md
    └── README.md
```

## 5. Instalação no Windows

### 5.1 Instalar o Python

Instale Python 3.10 ou superior. Durante a instalação, marque a opção **Add Python to PATH**.

Verifique no Prompt de Comando:

```bash
py --version
```

### 5.2 Instalar o Tesseract OCR

Instale o Tesseract OCR para Windows. Uma distribuição de instalação para Windows é disponibilizada pelo projeto UB Mannheim:

https://github.com/UB-Mannheim/tesseract/wiki

Durante a instalação, mantenha o caminho padrão, se possível:

```text
C:\Program Files\Tesseract-OCR\tesseract.exe
```

O programa tenta localizar o Tesseract pelo PATH e também nesse caminho padrão. Para conferir a instalação, abra um novo Prompt de Comando e execute:

```bash
tesseract --version
```

Se o comando não for reconhecido, adicione a pasta de instalação do Tesseract à variável de ambiente PATH ou ajuste os caminhos da função `configurar_tesseract()` em `main.py`.

### 5.3 Criar ambiente virtual e instalar dependências

Abra o Prompt de Comando dentro da pasta `SudokuVision_Entrega3` e execute:

```bash
py -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## 6. Como executar

Com o ambiente virtual ativado, execute:

```bash
python main.py
```

Na janela do SudokuVision:

1. Clique em **1. Abrir imagem**.
2. Selecione `exemplos/sudoku_exemplo.png`, `exemplos/sudoku_teste_9.png` (imagem usada para validar o reconhecimento do 9), `exemplos/sudoku_foto_perspectiva.jpg` (página com a grade em perspectiva) ou `exemplos/sudoku_real_teste.jpg` (imagem limpa enviada para regressão do OCR).
3. Clique em **2. Reconhecer números**.
4. Confira os números identificados na grade 9 × 9. Corrija manualmente qualquer leitura incorreta.
5. Clique em **Resolver Sudoku**.
6. Os números adicionados pelo algoritmo aparecem destacados em verde.

O botão **Limpar tabuleiro** permite começar novamente ou preencher a grade manualmente.

## 7. Arquitetura e pipeline de processamento visual

```mermaid
flowchart TD
    A[Usuário seleciona imagem] --> B[Leitura com OpenCV]
    B --> C[Escala de cinza e suavização]
    C --> D[Limiarização adaptativa]
    D --> E[Detecção de contorno e quatro cantos]
    E --> E2[Avaliação da estrutura das linhas 9x9]
    E2 --> F[Homografia do tabuleiro e retificação]
    F --> G[Recorte e divisão em 81 células]
    G --> H[Tesseract OCR por célula]
    H --> I[Grade 9 x 9 e revisão manual]
    H -. processamento em segundo plano .-> I
    I --> J{Tabuleiro válido?}
    J -- Não --> K[Usuário corrige os dígitos]
    K --> I
    J -- Sim --> L[Backtracking]
    L --> M[Exibição da solução]
```

O fluxo é executado localmente no computador. O Tkinter controla a interface; OpenCV e NumPy tratam a imagem e as matrizes; pytesseract chama o executável Tesseract; o solucionador recebe a matriz 9 × 9 depois da revisão do usuário.

1. **Entrada:** `cv2.imread()` carrega a imagem selecionada.
2. **Escala de cinza:** `cv2.cvtColor()` reduz a representação para intensidade luminosa.
3. **Suavização:** `cv2.GaussianBlur()` reduz ruídos locais.
4. **Limiarização adaptativa:** `cv2.adaptiveThreshold()` destaca regiões escuras, como as linhas do tabuleiro.
5. **Detecção geométrica:** `cv2.findContours()` recupera também contornos internos; `cv2.approxPolyDP()` aproxima os candidatos por quadriláteros convexos. Cada candidato é retificado provisoriamente e pontuado pela presença de linhas longas horizontais e verticais. Isso permite escolher a grade 9 × 9 mesmo quando ela está impressa dentro de uma página maior.
6. **Correção de perspectiva:** `cv2.getPerspectiveTransform()` calcula a homografia a partir dos quatro cantos do quadrilátero escolhido; `cv2.warpPerspective()` retifica o próprio tabuleiro, e não apenas a folha.
7. **Segmentação:** a imagem retificada é dividida em 9 linhas e 9 colunas, totalizando 81 células.
8. **OCR:** cada célula é analisada primeiro pela quantidade de tinta na região central, para distinguir casas vazias. A célula é ampliada, binarizada por Otsu e enviada ao Tesseract no modo PSM 8. Se não houver leitura, o sistema tenta PSM 13, PSM 6 e recortes alternativos. Quando a grade inteira fica inválida ou muito esparsa, uma estratégia multivariante de compatibilidade é aplicada à grade. A pontuação de confiança é heurística; por isso, o usuário deve conferir a leitura antes de resolver.
9. **Resolução:** os dígitos formam uma matriz 9 × 9; zeros representam casas vazias. O backtracking procura uma atribuição que respeite as regras do Sudoku.

## 8. Relação com as estruturas matemáticas

### 8.1 Matriz e homografia — demonstração dos oito graus de liberdade

A imagem é representada como uma matriz de pixels. Para corrigir a perspectiva, o programa calcula uma transformação projetiva entre quatro cantos detectados e os quatro cantos do quadrado de destino. Em coordenadas homogêneas:

\[
\begin{bmatrix}u'\\v'\\w'\end{bmatrix}
=
H\begin{bmatrix}x\\y\\1\end{bmatrix},\qquad
H=\begin{bmatrix}
h_{11}&h_{12}&h_{13}\\
h_{21}&h_{22}&h_{23}\\
h_{31}&h_{32}&h_{33}
\end{bmatrix}.
\]

Como multiplicar todos os elementos de \(H\) pelo mesmo escalar não altera a projeção, podemos normalizar \(h_{33}=1\). Restam oito incógnitas:

\[
\mathbf h=(h_{11},h_{12},h_{13},h_{21},h_{22},h_{23},h_{31},h_{32})^T.
\]

Para cada correspondência \((x_i,y_i)\mapsto(u_i,v_i)\), as relações \(u_i=(h_{11}x_i+h_{12}y_i+h_{13})/(h_{31}x_i+h_{32}y_i+1)\) e \(v_i=(h_{21}x_i+h_{22}y_i+h_{23})/(h_{31}x_i+h_{32}y_i+1)\) podem ser reorganizadas em duas equações lineares:

\[
\begin{aligned}
 x_i h_{11}+y_i h_{12}+h_{13}-u_i x_i h_{31}-u_i y_i h_{32}&=u_i,\\
 x_i h_{21}+y_i h_{22}+h_{23}-v_i x_i h_{31}-v_i y_i h_{32}&=v_i.
\end{aligned}
\]

Quatro pares de pontos produzem oito equações para oito incógnitas, isto é, \(A\mathbf h=\mathbf b\), com as linhas de \(A\) dadas por:

\[
\begin{bmatrix}
x_i&y_i&1&0&0&0&-u_ix_i&-u_iy_i\\
0&0&0&x_i&y_i&1&-v_ix_i&-v_iy_i
\end{bmatrix}.
\]

O sistema tem solução única quando \(A\) tem posto 8 (quatro pontos em posição geral, sem três colineares). O OpenCV calcula a homografia e `warpPerspective` aplica a transformação. As coordenadas cartesianas são obtidas dividindo as duas primeiras coordenadas homogêneas pela terceira.

### 8.2 Matriz do Sudoku

O tabuleiro é armazenado como uma matriz \(S\) de dimensão \(9 \times 9\). O valor zero representa uma célula vazia; os valores de 1 a 9 representam os dígitos reconhecidos ou informados pelo usuário.

### 8.3 Backtracking, recorrência e prova por indução

O algoritmo escolhe uma célula vazia, tenta os números de 1 a 9 e verifica se cada tentativa respeita linha, coluna e bloco 3 × 3. Se uma tentativa levar a um impasse, o algoritmo desfaz a escolha e tenta outra. A pré-condição é que a grade inicial tenha dimensão 9 × 9 e não contenha conflitos; a interface verifica os conflitos antes de chamar o solucionador.

**Corretude por indução no número \(k\) de casas vazias.** Para \(k=0\), não há casa a preencher e, sob a pré-condição de grade válida, a solução está completa. Suponha que o algoritmo resolva corretamente qualquer grade válida com \(k-1\) casas vazias. Para uma grade válida com \(k>0\), ele escolhe uma casa vazia e testa todos os dígitos de 1 a 9 que não violam as regras. Se existir uma solução, o dígito dessa casa na solução também será permitido e será testado; a chamada recursiva terá \(k-1\) casas vazias e, pela hipótese de indução, encontrará a conclusão. Reciprocamente, se o algoritmo retorna sucesso, cada dígito inserido passou pela verificação de linha, coluna e bloco e a recursão terminou sem casas vazias; portanto, a grade final é uma solução válida.

**Custo por recorrência.** Em cada nível, no máximo nove dígitos são testados e a verificação de validade percorre uma quantidade constante de células (81 no máximo). Assim, como limite superior simplificado:

\[
T(0)=O(1),\qquad T(k)\leq 9T(k-1)+O(1).
\]

Por expansão/indução, \(T(k)=O(9^k)\). Esse é um limite superior conservador; a poda por linha, coluna e bloco reduz a quantidade de ramos explorados em instâncias concretas.

## 9. Limitações conhecidas e cuidados na demonstração

- O OCR pode confundir ou deixar de reconhecer dígitos. Sempre confira e corrija a grade antes de resolver.
- O reconhecimento é executado em uma thread de trabalho para que a janela continue responsiva. Cada chamada individual do Tesseract tem limite de 2 segundos; fotos difíceis ainda podem levar alguns segundos para processar.
- A foto deve mostrar o tabuleiro inteiro, com boa iluminação, contraste e pouco reflexo.
- Imagens muito inclinadas, borradas, com sombras ou com o tabuleiro parcialmente oculto podem falhar na detecção dos quatro cantos.
- O protótipo desta entrega trabalha com **imagens estáticas** selecionadas pelo usuário; não captura vídeo ao vivo.
- Sem o Tesseract instalado, a interface ainda permite preencher a grade manualmente, mas o reconhecimento automático não funciona.

## 10. Testes

Com as dependências instaladas, execute:

```bash
python -m unittest discover -s tests -v
```

A suíte contém 11 testes automatizados que verificam backtracking, validação de linhas/colunas/blocos, conflitos, ordenação dos cantos, retificação, OCR de imagens de referência, baixo contraste e perspectiva. Os testes de OCR são executados quando o Tesseract está instalado.

**Validação registrada pela equipe em Windows (21/11/2026):** 11/11 testes aprovados em três execuções (42,236 s; 42,608 s; 42,249 s). O ambiente utilizado foi Python 3.14.8, Tesseract 5.5.3.20260724, OpenCV 5.1.0.95, NumPy 2.5.5, Pillow 13.0.0 e pytesseract 0.3.13. A execução final está em `evidencias/resultado_testes.txt`; os detalhes e a demonstração com fotografia impressa estão em `evidencias/VALIDACAO_WINDOWS.md`.

## Validação no Windows da equipe — 21/11/2026

A equipe confirmou a instalação de Python e Tesseract, instalou as dependências de `requirements.txt`, abriu a interface com `python main.py` e executou a suíte de testes três vezes. Todas as execuções terminaram com 11 testes aprovados e saída `OK`; a última durou 42,249 segundos.

Na demonstração prática, foi carregada uma fotografia de um Sudoku impresso. O OCR confundiu três dígitos 8 com 3. Os três campos foram corrigidos manualmente após comparação com a fotografia, e o solucionador completou a grade. As evidências estão na pasta `evidencias/`.

A mensagem `KeyboardInterrupt` apareceu quando o laço principal do Tkinter foi interrompido após a utilização da janela. Ela não representa uma falha da suíte de testes. O protótipo processa imagens estáticas, não vídeo ao vivo.

## 11. Referências técnicas

- OpenCV — Geometric Image Transformations: https://docs.opencv.org/4.x/da/d54/group__imgproc__transform.html
- OpenCV — Image Thresholding: https://docs.opencv.org/4.x/d7/d4d/tutorial_py_thresholding.html
- Tesseract OCR — Documentation: https://tesseract-ocr.github.io/tessdoc/
- Python — Tkinter: https://docs.python.org/3/library/tkinter.html

---

**Projeto acadêmico — A3: Estruturas Matemáticas e Computação Gráfica.**


## Interface visual

A versão atual utiliza uma interface Tkinter reorganizada, com cabeçalho, barra de ações,
painéis separados para a imagem e para a grade, indicação do estado do Tesseract e legenda
para células que exigem conferência ou que foram preenchidas pelo solucionador.


## Ajustes visuais recentes

- O tabuleiro de reconhecimento na lateral foi ampliado e ganhou células mais quadradas, facilitando a visualização e a correção manual dos dígitos reconhecidos.


## Ajuste do tabuleiro de reconhecimento

O painel lateral foi corrigido para exibir as nove linhas e as nove colunas sem cortes.
Cada casa agora usa dimensões fixas e iguais, mantendo a grade quadrada; os espaçamentos
maiores entre os blocos destacam as regiões 3 × 3.


## Ajuste final do tabuleiro de reconhecimento

A grade 9×9 passou a ser desenhada em um Canvas de dimensões fixas e quadradas.
Os campos de edição ficam posicionados no centro de cada célula, enquanto as
linhas da grade são desenhadas separadamente. Isso evita que a interface do
Windows estique as linhas ou comprima as colunas. As divisões dos blocos 3×3
são desenhadas com traço mais espesso.


## Ajuste da pré-visualização da imagem

A imagem selecionada agora é redimensionada dinamicamente para caber na área
disponível do painel esquerdo, preservando a proporção original e sem cortar
as bordas. O ajuste também acompanha mudanças no tamanho da janela. Nesta
revisão, o OCR também foi atualizado: PSM 8 é a leitura principal, com modos
alternativos e validação da grade para reduzir leituras incorretas.


## Identidade visual

O monograma "SV" do cabeçalho foi substituído pelo símbolo oficial do SudokuVision.
A imagem fica em `assets/sudokuvision_logo.png`, com fundo transparente, e é
carregada automaticamente ao iniciar a aplicação.
