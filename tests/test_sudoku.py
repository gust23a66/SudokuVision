import sys
import unittest
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import main


PUZZLE = [
    [5, 3, 0, 0, 7, 0, 0, 0, 0],
    [6, 0, 0, 1, 9, 5, 0, 0, 0],
    [0, 9, 8, 0, 0, 0, 0, 6, 0],
    [8, 0, 0, 0, 6, 0, 0, 0, 3],
    [4, 0, 0, 8, 0, 3, 0, 0, 1],
    [7, 0, 0, 0, 2, 0, 0, 0, 6],
    [0, 6, 0, 0, 0, 0, 2, 8, 0],
    [0, 0, 0, 4, 1, 9, 0, 0, 5],
    [0, 0, 0, 0, 8, 0, 0, 7, 9],
]

PUZZLE_FOTO_PERSPECTIVA = [
    [0, 9, 0, 0, 0, 1, 0, 0, 6],
    [0, 0, 7, 0, 6, 0, 0, 3, 0],
    [4, 0, 0, 9, 0, 0, 7, 0, 0],
    [0, 1, 0, 0, 0, 6, 0, 0, 0],
    [0, 0, 9, 0, 0, 0, 5, 0, 0],
    [0, 0, 0, 3, 0, 0, 0, 9, 0],
    [0, 0, 4, 0, 0, 5, 0, 0, 1],
    [0, 8, 0, 0, 7, 0, 2, 0, 0],
    [1, 0, 0, 6, 0, 0, 0, 4, 0],
]


PUZZLE_REAL_TESTE = [
    [0, 0, 6, 0, 4, 0, 0, 9, 7],
    [0, 4, 0, 7, 3, 0, 0, 1, 0],
    [0, 1, 7, 0, 9, 2, 0, 3, 0],
    [6, 0, 0, 0, 7, 0, 0, 8, 0],
    [1, 0, 5, 0, 6, 0, 9, 0, 3],
    [0, 2, 0, 0, 1, 0, 0, 0, 6],
    [0, 5, 0, 9, 8, 0, 1, 6, 0],
    [0, 9, 0, 0, 5, 6, 0, 7, 0],
    [8, 6, 0, 0, 2, 0, 3, 0, 0],
]


SOLUTION = [
    [5, 3, 4, 6, 7, 8, 9, 1, 2],
    [6, 7, 2, 1, 9, 5, 3, 4, 8],
    [1, 9, 8, 3, 4, 2, 5, 6, 7],
    [8, 5, 9, 7, 6, 1, 4, 2, 3],
    [4, 2, 6, 8, 5, 3, 7, 9, 1],
    [7, 1, 3, 9, 2, 4, 8, 5, 6],
    [9, 6, 1, 5, 3, 7, 2, 8, 4],
    [2, 8, 7, 4, 1, 9, 6, 3, 5],
    [3, 4, 5, 2, 8, 6, 1, 7, 9],
]


class SudokuVisionTests(unittest.TestCase):
    def test_backtracking_resolve_tabuleiro_conhecido(self):
        board = [row[:] for row in PUZZLE]
        self.assertTrue(main.resolver_sudoku(board))
        self.assertEqual(board, SOLUTION)

    def test_validacao_detecta_numero_repetido(self):
        board = [row[:] for row in PUZZLE]
        board[0][2] = 5  # já existe um 5 na primeira linha
        self.assertIsNotNone(main.validar_tabuleiro(board))

    def test_validacao_aceita_puzzle_original(self):
        self.assertIsNone(main.validar_tabuleiro(PUZZLE))

    def test_numero_valido_verifica_linha_coluna_e_bloco(self):
        # Linha: o 5 está na mesma linha, mas fora do bloco da casa testada.
        board = [[0] * 9 for _ in range(9)]
        board[0][0] = 5
        self.assertFalse(main.numero_valido(board, 0, 4, 5))

        # Coluna: o 5 está na mesma coluna, mas fora da linha/bloco testados.
        board = [[0] * 9 for _ in range(9)]
        board[0][0] = 5
        self.assertFalse(main.numero_valido(board, 4, 0, 5))

        # Bloco 3x3: o 5 está no mesmo bloco, mas em outra linha e coluna.
        board = [[0] * 9 for _ in range(9)]
        board[0][0] = 5
        self.assertFalse(main.numero_valido(board, 1, 1, 5))

    def test_ordenacao_dos_quatro_cantos(self):
        points = np.array([[90, 90], [10, 10], [90, 10], [10, 90]], dtype=np.float32)
        ordered = main.ordenar_pontos(points)
        expected = np.array([[10, 10], [90, 10], [90, 90], [10, 90]], dtype=np.float32)
        np.testing.assert_array_equal(ordered, expected)

    def test_retificacao_da_imagem_de_exemplo(self):
        sample = ROOT / "exemplos" / "sudoku_exemplo.png"
        image = cv2.imread(str(sample))
        self.assertIsNotNone(image, "A imagem de exemplo não foi carregada.")
        corrected = main.corrigir_perspectiva(image)
        self.assertEqual(corrected.shape[:2], (main.TAMANHO_TABULEIRO, main.TAMANHO_TABULEIRO))

    @unittest.skipUnless(main.configurar_tesseract(), "Tesseract OCR não está instalado.")
    def test_ocr_da_imagem_enviada_com_nove_na_terceira_linha(self):
        if not main.configurar_tesseract():
            self.skipTest("Não foi possível localizar o executável Tesseract.")
        sample = ROOT / "exemplos" / "sudoku_teste_9.png"
        image = cv2.imread(str(sample))
        self.assertIsNotNone(image, "A imagem de teste do 9 não foi carregada.")
        corrected = main.corrigir_perspectiva(image)
        recognized = main.reconhecer_tabuleiro(corrected)
        self.assertEqual(recognized, PUZZLE)
        self.assertEqual(recognized[2][1], 9)

    def test_ocr_reconhece_sudoku_exemplo_citado_no_readme(self):
        """Regressão: sudoku_exemplo.png é a primeira imagem sugerida no
        README/checklist para a demonstração, então ela também precisa estar
        coberta por um teste com a matriz correta, e não só pelas outras
        três imagens de exemplo."""
        if not main.configurar_tesseract():
            self.skipTest("Não foi possível localizar o executável Tesseract.")
        sample = ROOT / "exemplos" / "sudoku_exemplo.png"
        image = cv2.imread(str(sample))
        self.assertIsNotNone(image, "A imagem de exemplo não foi carregada.")
        corrected = main.corrigir_perspectiva(image)
        recognized = main.reconhecer_tabuleiro(corrected)
        self.assertEqual(recognized, PUZZLE)

    def test_ocr_foto_de_pagina_com_sudoku_em_perspectiva(self):
        if not main.configurar_tesseract():
            self.skipTest("Não foi possível localizar o executável Tesseract.")
        sample = ROOT / "exemplos" / "sudoku_foto_perspectiva.jpg"
        image = cv2.imread(str(sample))
        self.assertIsNotNone(image, "A foto de teste não foi carregada.")
        corrected = main.corrigir_perspectiva(image)
        self.assertEqual(
            corrected.shape[:2],
            (main.TAMANHO_TABULEIRO, main.TAMANHO_TABULEIRO),
        )
        recognized = main.reconhecer_tabuleiro(corrected)
        self.assertEqual(recognized, PUZZLE_FOTO_PERSPECTIVA)

    def test_ocr_reconhece_sudoku_real_enviado_pelo_usuario(self):
        """Regressão: confere todas as pistas da imagem limpa enviada pelo usuário."""
        if not main.configurar_tesseract():
            self.skipTest("Não foi possível localizar o executável Tesseract.")
        sample = ROOT / "exemplos" / "sudoku_real_teste.jpg"
        image = cv2.imread(str(sample))
        self.assertIsNotNone(image, "A imagem real de teste não foi carregada.")
        corrected = main.corrigir_perspectiva(image)
        recognized = main.reconhecer_tabuleiro(corrected)
        self.assertEqual(recognized, PUZZLE_REAL_TESTE)

    def test_ocr_reconhece_nove_grande_com_pouco_contraste(self):
        if not main.configurar_tesseract():
            self.skipTest("Não foi possível localizar o executável Tesseract.")
        cell = np.full((50, 50, 3), 255, dtype=np.uint8)
        (text_width, text_height), baseline = cv2.getTextSize(
            "9", cv2.FONT_HERSHEY_SIMPLEX, 1.1, 4
        )
        origin = (
            (50 - text_width) // 2,
            (50 + text_height) // 2 - baseline,
        )
        cv2.putText(
            cell, "9", origin, cv2.FONT_HERSHEY_SIMPLEX, 1.1,
            (0, 0, 0), 4, cv2.LINE_AA
        )
        # Simula tinta mais clara/contraste reduzido.
        cell = np.clip(cell.astype(np.float32) * 0.75 + 45, 0, 255).astype(np.uint8)
        digit, confidence = main.reconhecer_digito_com_confianca(cell)
        self.assertEqual(digit, 9)
        self.assertGreaterEqual(confidence, 15)



if __name__ == "__main__":
    unittest.main(verbosity=2)
