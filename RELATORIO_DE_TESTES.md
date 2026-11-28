# Relatório de testes — SudokuVision PC

**Data da revisão:** 18/11/2026  
**Comando recomendado no Windows:** `python -m unittest discover -s tests -v`  
**Ambiente de validação desta revisão:** Python 3.13.5; OpenCV 4.13.0; NumPy 2.3.5; Pillow 12.3.0; pytesseract 0.3.13; Tesseract OCR 5.5.0.

## Atualização desta mesma data: 2 correções de robustez e 1 teste novo

Depois da revisão abaixo, uma segunda checagem (mesmo dia, ambiente Linux com Python 3.12.3, OpenCV 5.0.0, NumPy 2.5.4, Pillow 13.0.0, pytesseract 0.3.13, Tesseract 5.3.4 — **ambiente Linux diferente; a validação Windows da equipe está registrada na seção abaixo**) encontrou e corrigiu:

1. **Risco de travar ao abrir o programa:** `assets/sudokuvision_logo.png` era carregado sem `try/except`. Se esse arquivo não fosse copiado junto no computador da apresentação, a aplicação quebrava antes mesmo de mostrar a janela. Agora, se o logo não carregar, aparece um monograma "SV" em texto no lugar, e o programa continua normalmente.
2. **Regra de recuperação do PSM 6 com dígito fixo no código:** em `reconhecer_digito_com_confianca_legacy`, a recuperação por PSM 6 só era aceita quando o dígito lido era exatamente "9". Isso resolvia o teste `test_ocr_reconhece_nove_grande_com_pouco_contraste`, mas não é uma regra geral — um "6" ou um "8" com pouco contraste no mesmo cenário não seria recuperado. A condição foi generalizada para aceitar qualquer dígito de 1 a 9 nas mesmas circunstâncias (confiança alta e nenhuma leitura prévia, ou confiança bem acima da leitura atual).
3. **Teste novo:** `exemplos/sudoku_exemplo.png` é a primeira imagem que o README manda abrir, mas não tinha teste de regressão conferindo a matriz — só as outras três imagens tinham. Foi adicionado `test_ocr_reconhece_sudoku_exemplo_citado_no_readme`, comparando com a matriz conhecida do Sudoku clássico (`PUZZLE`).

**Resultado depois das correções: 11 testes aprovados, 0 falhas, 0 ignorados**, em 28,8 segundos neste ambiente. A lista completa:

```text
test_backtracking_resolve_tabuleiro_conhecido ... ok
test_numero_valido_verifica_linha_coluna_e_bloco ... ok
test_ocr_da_imagem_enviada_com_nove_na_terceira_linha ... ok
test_ocr_foto_de_pagina_com_sudoku_em_perspectiva ... ok
test_ocr_reconhece_nove_grande_com_pouco_contraste ... ok
test_ocr_reconhece_sudoku_exemplo_citado_no_readme ... ok
test_ocr_reconhece_sudoku_real_enviado_pelo_usuario ... ok
test_ordenacao_dos_quatro_cantos ... ok
test_retificacao_da_imagem_de_exemplo ... ok
test_validacao_aceita_puzzle_original ... ok
test_validacao_detecta_numero_repetido ... ok
```

**Importante sobre `sudoku_exemplo.png`:** essa imagem só fica correta porque aciona o caminho de recuperação (`..._legacy`), que tenta várias configurações de OCR por célula. Isso é proposital — é o que corrige os dígitos que o caminho rápido lê errado nela — mas tem um custo: o reconhecimento completo dessa imagem levou cerca de 17 a 21 segundos neste ambiente, contra 3 a 5 segundos nas outras três imagens de exemplo, que não precisam desse caminho. Não é um travamento (a interface continua respondendo, rodando em segundo plano), mas numa demonstração ao vivo é bom saber disso: **abra `sudoku_real_teste.jpg` ou `sudoku_teste_9.png` primeiro**, que são rápidas, e deixe `sudoku_exemplo.png` por último, ou avise a turma que essa pode demorar um pouco mais. Tentar reduzir esse tempo mexendo nos critérios de pontuação do OCR foi avaliado e descartado nesta rodada: são só 4 imagens de referência disponíveis para testar, e um ajuste de desempenho sem mais fotos reais para validar poderia corrigir a velocidade e quebrar a leitura correta ao mesmo tempo — exatamente o tipo de ajuste "encaixado no teste que eu tenho na mão" que o item 2 acima corrigiu.

## Resultado da revisão anterior (antes das correções acima)

**10 testes aprovados, 0 falhas e 0 ignorados.** A suíte completa foi executada com o comando acima e terminou em 16,135 segundos neste ambiente Linux.

Os testes aprovados foram:

```text
test_backtracking_resolve_tabuleiro_conhecido ... ok
test_numero_valido_verifica_linha_coluna_e_bloco ... ok
test_ocr_da_imagem_enviada_com_nove_na_terceira_linha ... ok
test_ocr_foto_de_pagina_com_sudoku_em_perspectiva ... ok
test_ocr_reconhece_nove_grande_com_pouco_contraste ... ok
test_ocr_reconhece_sudoku_real_enviado_pelo_usuario ... ok
test_ordenacao_dos_quatro_cantos ... ok
test_retificacao_da_imagem_de_exemplo ... ok
test_validacao_aceita_puzzle_original ... ok
test_validacao_detecta_numero_repetido ... ok
```

## Teste de regressão da imagem limpa enviada pelo usuário

Foi adicionada a imagem `exemplos/sudoku_real_teste.jpg`, correspondente à imagem quadrada enviada para diagnosticar as leituras incorretas. O teste compara a matriz completa 9 × 9, incluindo as casas vazias, com a matriz de referência transcrita dos números impressos.

**Resultado neste ambiente:** correspondência exata de todas as pistas e das casas vazias. Isso confirma a correção para esta imagem específica; não significa que qualquer fotografia será reconhecida sem revisão.

## Teste de regressão da fotografia em perspectiva

A imagem `exemplos/sudoku_foto_perspectiva.jpg` simula uma página impressa com o Sudoku dentro da folha, perspectiva e fundo ao redor. O teste confirma que:

- o programa seleciona o quadrilátero do tabuleiro, e não apenas o contorno externo da página;
- a homografia retifica a grade 9 × 9;
- o Tesseract reconhece a matriz de pistas esperada;
- a grade reconhecida pode ser enviada ao solucionador.

**Resultado:** OCR da fotografia de teste aprovado, com correspondência exata da matriz de referência.

## Correções incluídas nesta revisão

1. **Pré-processamento do OCR:** a célula é ampliada e binarizada por Otsu; a região central é usada para evitar interpretar linhas da grade como números em casas vazias.
2. **Segmentação Tesseract:** PSM 8 é a leitura principal; PSM 13 e PSM 6 são alternativas quando a primeira segmentação não retorna um dígito. Margens diferentes são testadas quando as linhas da grade interferem.
3. **Validação global:** se a grade ficar inválida por repetições ou muito esparsa, uma estratégia multivariante de compatibilidade é aplicada como recuperação.
4. **Seleção do tabuleiro:** a busca examina contornos internos (`RETR_LIST`) e avalia quadriláteros após retificação provisória, usando linhas horizontais e verticais para distinguir a grade do contorno da página.
5. **Interface responsiva:** OpenCV e Tesseract são executados em segundo plano; a thread principal atualiza os componentes Tkinter.
6. **Proteção contra resultados antigos:** se uma nova imagem for aberta ou o tabuleiro for limpo durante o processamento, um resultado atrasado não substitui a grade atual.
7. **Limite por chamada OCR:** cada chamada ao Tesseract possui timeout de 2 segundos.

## Validação adicional no Windows da equipe — 21/11/2026

A equipe executou os comandos no Windows PowerShell 5.1. O ambiente informado no terminal foi:

| Componente | Versão |
|---|---|
| Python | 3.14.8 |
| Tesseract OCR | 5.5.3.20260724 |
| opencv-python | 5.1.0.95 |
| NumPy | 2.5.5 |
| Pillow | 13.0.0 |
| pytesseract | 0.3.13 |
| pip | 26.3 |

Comando utilizado:

```powershell
python -m unittest discover -s tests -v
```

A suíte foi executada três vezes no Windows. As durações registradas foram 42,236 s, 42,608 s e 42,249 s. Todas as execuções terminaram com:

```text
Ran 11 tests in 42.249s

OK
```

A saída da última execução está preservada em `evidencias/resultado_testes.txt`. O arquivo `evidencias/VALIDACAO_WINDOWS.md` registra o ambiente, os comandos e a demonstração.

## Demonstração da interface no Windows

A equipe abriu a aplicação com `python main.py`, carregou uma fotografia de um Sudoku impresso e executou o reconhecimento. O OCR confundiu três dígitos 8 com 3. Após comparar a grade com a fotografia, os três valores foram corrigidos manualmente e o botão de resolução completou o Sudoku. As evidências da fotografia, da grade reconhecida e do resultado resolvido estão na pasta `evidencias/`.

O terminal mostrou `KeyboardInterrupt` ao interromper o `mainloop()` do Tkinter depois do uso da interface. Essa interrupção não ocorreu durante a suíte de testes e não altera o resultado 11/11.

## Limites desta validação

- Os testes automatizados cobrem cenários específicos e não estabelecem uma taxa geral de acerto do OCR para qualquer fotografia.
- Na demonstração com a fotografia impressa, três leituras precisaram de correção manual; isso deve ser explicado na apresentação como parte do fluxo de revisão.
- Sombras, reflexos, baixa iluminação, desfoque, perspectiva extrema ou tabuleiro parcialmente cortado ainda podem prejudicar a detecção e a leitura.
- A pontuação de confiança exibida pela interface é heurística, não uma probabilidade calibrada.
- O programa desktop processa imagens estáticas selecionadas pelo usuário; não implementa captura de vídeo ao vivo.
- A versão Android permanece como bônus em desenvolvimento: o pacote inclui código-fonte e APK de depuração versão 1.2, mas ainda faltam a instalação e os testes de câmera, galeria e OCR em aparelho ou emulador. O projeto-fonte não inclui Gradle Wrapper; a compilação reproduzível a partir do código ainda deve ser verificada no Android Studio.
