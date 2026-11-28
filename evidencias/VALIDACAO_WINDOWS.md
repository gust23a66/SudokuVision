# Registro de validação no Windows — SudokuVision PC

**Data informada no terminal:** 21/11/2026  
**Shell:** Windows PowerShell 5.1  
**Pasta do projeto:** `C:\Users\gust2\Downloads\SudokuVision_Entrega3`

## Ambiente confirmado

```text
Python 3.14.8
Tesseract 5.5.3.20260724
opencv-python 5.1.0.95
NumPy 2.5.5
Pillow 13.0.0
pytesseract 0.3.13
pip 26.3
```

## Preparação executada

```powershell
py -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

As dependências foram instaladas sem erro no terminal fornecido.

## Testes automatizados

Comando:

```powershell
python -m unittest discover -s tests -v
```

A equipe informou três execuções concluídas com 11 testes aprovados:

| Execução | Duração | Resultado |
|---|---:|---|
| 1 | 42,236 s | 11/11 — OK |
| 2 | 42,608 s | 11/11 — OK |
| 3 (arquivo preservado) | 42,249 s | 11/11 — OK |

Trecho final preservado em `resultado_testes.txt`:

```text
Ran 11 tests in 42.249s

OK
```

## Demonstração da interface

1. A aplicação foi iniciada com `python main.py`.
2. A interface Tkinter abriu no Windows.
3. Foi carregada uma fotografia de um Sudoku impresso.
4. O OCR reconheceu a maior parte dos números, mas confundiu três dígitos 8 com 3.
5. As três células foram corrigidas manualmente após comparação com a fotografia.
6. O solucionador completou a grade e destacou em verde os números inseridos.

As capturas correspondentes estão nesta pasta:
- `01_fotografia_original_sudoku.jpg`
- `02_grade_ocr_antes_da_correcao.png`
- `03_sudoku_resolvido.png`

## Observação sobre KeyboardInterrupt

O terminal apresentou `KeyboardInterrupt` dentro de `root.mainloop()` quando a execução da interface foi interrompida depois do uso. Essa mensagem não foi produzida pela suíte automatizada e não representa um teste `FAILED`. A suíte terminou separadamente com `OK`.

## Limites

Este registro documenta o ambiente e a demonstração específica da equipe. Os 11 testes não garantem leitura perfeita em qualquer fotografia. A revisão manual do OCR continua sendo parte do fluxo recomendado.
