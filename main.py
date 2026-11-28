"""SudokuVision - reconhecimento e resolução de Sudoku a partir de imagem salva.

Dependências Python: opencv-python, numpy, Pillow e pytesseract.
Também é necessário instalar o programa Tesseract OCR no Windows.

Correspondência entre o código e o relatório final (seção 8, fundamentação
matemática):

    corrigir_perspectiva        8.1 escala de cinza e filtro Gaussiano;
                                8.2 limiarização adaptativa;
                                8.3 contornos e aproximação poligonal;
                                8.4 homografia (matriz H de ordem 3)
    ordenar_pontos              8.3 ordem dos cantos (s = x + y; d = y - x)
    _pontuar_grade_retificada,  8.5 morfologia (abertura), projeções e
    recortar_area_grade         binarização de Otsu
    reconhecer_tabuleiro_detalhado
                                8.5 divisão da grade em 81 células
    encontrar_vazio,            8.6 matriz G 9 x 9; 8.7 backtracking e
    numero_valido,              recorrência; 8.8 corretude por indução
    resolver_sudoku
"""
from __future__ import annotations

import os
import queue
import shutil
import threading

# Limita as threads OpenMP do Tesseract para evitar sobrecarga ao ler 81 células.
os.environ.setdefault("OMP_THREAD_LIMIT", "1")
import tkinter as tk
from tkinter import filedialog, messagebox
from pathlib import Path

import cv2
import numpy as np
import pytesseract
from PIL import Image, ImageTk

# Evita excesso de threads do OpenCV em lotes de OCR célula por célula.
cv2.setNumThreads(1)

TAMANHO_GRADE = 9
TAMANHO_TABULEIRO = 450


def configurar_tesseract() -> bool:
    """Procura o executável Tesseract em locais comuns no Windows."""
    encontrado = shutil.which("tesseract")
    if encontrado:
        pytesseract.pytesseract.tesseract_cmd = encontrado
        return True

    locais_comuns = [
        r"C:\Program Files\Tesseract-OCR\tesseract.exe",
        r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
    ]
    for caminho in locais_comuns:
        if os.path.isfile(caminho):
            pytesseract.pytesseract.tesseract_cmd = caminho
            return True
    return False


def ordenar_pontos(pontos: np.ndarray) -> np.ndarray:
    """Ordena quatro pontos como: superior esquerdo, superior direito,
    inferior direito e inferior esquerdo."""
    ordenados = np.zeros((4, 2), dtype=np.float32)
    soma = pontos.sum(axis=1)
    diferenca = np.diff(pontos, axis=1).reshape(-1)
    ordenados[0] = pontos[np.argmin(soma)]
    ordenados[2] = pontos[np.argmax(soma)]
    ordenados[1] = pontos[np.argmin(diferenca)]
    ordenados[3] = pontos[np.argmax(diferenca)]
    return ordenados


def _pontuar_grade_retificada(imagem: np.ndarray) -> tuple[int, int]:
    """Estima se uma região retificada contém as linhas de um tabuleiro 9x9.

    A pontuação usa aberturas morfológicas horizontais e verticais. Um Sudoku
    retificado apresenta várias linhas longas alinhadas nos dois sentidos;
    uma folha inteira, embora também seja quadrilateral, normalmente não.
    """
    cinza = cv2.cvtColor(imagem, cv2.COLOR_BGR2GRAY)
    suavizada = cv2.GaussianBlur(cinza, (3, 3), 0)
    binaria = cv2.adaptiveThreshold(
        suavizada, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY_INV, 21, 8
    )
    altura, largura = binaria.shape
    comprimento = max(25, int(min(altura, largura) * 0.32))
    # Seção 8.5: a abertura (erosão seguida de dilatação) com segmentos de reta
    # mantém só as linhas longas; as projeções contam os pixels por linha/coluna.
    kernel_h = cv2.getStructuringElement(cv2.MORPH_RECT, (comprimento, 1))
    kernel_v = cv2.getStructuringElement(cv2.MORPH_RECT, (1, comprimento))
    linhas_h = cv2.morphologyEx(binaria, cv2.MORPH_OPEN, kernel_h)
    linhas_v = cv2.morphologyEx(binaria, cv2.MORPH_OPEN, kernel_v)

    proj_h = np.count_nonzero(linhas_h, axis=1)
    proj_v = np.count_nonzero(linhas_v, axis=0)
    limite_h = max(8, int(largura * 0.30))
    limite_v = max(8, int(altura * 0.30))
    faixas_h = int(np.count_nonzero(proj_h >= limite_h))
    faixas_v = int(np.count_nonzero(proj_v >= limite_v))
    pixels = int(np.count_nonzero(linhas_h) + np.count_nonzero(linhas_v))
    return faixas_h + faixas_v, pixels


def corrigir_perspectiva(imagem: np.ndarray) -> np.ndarray:
    """Localiza e retifica o próprio tabuleiro, não apenas a folha da foto.

    Em fotografias de revistas ou livros, o contorno externo da página pode
    ser maior que o Sudoku. Por isso, são avaliados vários quadriláteros e
    escolhido aquele cuja retificação apresenta mais linhas longas nos dois
    sentidos, característica estrutural da grade 9x9.
    """
    if imagem is None or imagem.size == 0:
        raise ValueError("A imagem está vazia ou não pôde ser lida.")

    # Seções 8.1 e 8.2: escala de cinza, filtro Gaussiano 5 x 5 e limiarização
    # adaptativa (B = 255 onde a intensidade é menor ou igual ao limite local).
    cinza = cv2.cvtColor(imagem, cv2.COLOR_BGR2GRAY)
    desfocada = cv2.GaussianBlur(cinza, (5, 5), 0)
    binaria = cv2.adaptiveThreshold(
        desfocada, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY_INV, 11, 2
    )

    # RETR_LIST é intencional: RETR_EXTERNAL ocultaria a grade quando ela
    # estivesse dentro do contorno maior da página.
    contornos, _ = cv2.findContours(
        binaria, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE
    )
    if not contornos:
        raise ValueError("Não foram encontrados contornos na imagem.")

    area_imagem = imagem.shape[0] * imagem.shape[1]
    # Pontos de destino da homografia: cantos de um quadrado de 450 x 450.
    destino = np.array([
        [0, 0],
        [TAMANHO_TABULEIRO - 1, 0],
        [TAMANHO_TABULEIRO - 1, TAMANHO_TABULEIRO - 1],
        [0, TAMANHO_TABULEIRO - 1],
    ], dtype=np.float32)

    # Seção 8.3: examina os 100 contornos de maior área (fórmula de Green).
    candidatos = sorted(contornos, key=cv2.contourArea, reverse=True)[:100]
    melhor_imagem = None
    melhor_pontuacao = None
    maior_quadrilatero = None
    maior_area = 0.0

    for contorno in candidatos:
        area = cv2.contourArea(contorno)
        if area < area_imagem * 0.04:
            continue
        # Douglas-Peucker com tolerância de 2% do perímetro; só são aceitos
        # quadriláteros convexos (produtos vetoriais com o mesmo sinal).
        perimetro = cv2.arcLength(contorno, True)
        aproximacao = cv2.approxPolyDP(contorno, 0.02 * perimetro, True)
        if len(aproximacao) != 4 or not cv2.isContourConvex(aproximacao):
            continue

        pontos = ordenar_pontos(
            aproximacao.reshape(4, 2).astype(np.float32)
        )
        # Seção 8.4: a homografia H (3 x 3) leva os quatro cantos ao quadrado
        # de destino; warpPerspective percorre o destino com interpolação
        # bilinear.
        retificada = cv2.warpPerspective(
            imagem, cv2.getPerspectiveTransform(pontos, destino),
            (TAMANHO_TABULEIRO, TAMANHO_TABULEIRO)
        )

        if area > maior_area:
            maior_area = area
            maior_quadrilatero = retificada

        faixas, pixels = _pontuar_grade_retificada(retificada)
        pontuacao = (faixas, pixels, area)
        if melhor_pontuacao is None or pontuacao > melhor_pontuacao:
            melhor_pontuacao = pontuacao
            melhor_imagem = retificada

    if melhor_imagem is not None:
        # Se não houver um padrão de linhas suficientemente forte, conserva
        # o comportamento anterior e usa o maior quadrilátero encontrado.
        if melhor_pontuacao is not None and melhor_pontuacao[0] >= 12:
            return melhor_imagem
        if maior_quadrilatero is not None:
            return maior_quadrilatero

    raise ValueError(
        "Não consegui detectar automaticamente o tabuleiro. "
        "Use uma imagem nítida, com os quatro cantos do Sudoku visíveis."
    )


def preparar_variantes_celula(
    celula: np.ndarray, proporcao_margem: float = 0.18
) -> list[np.ndarray]:
    """Gera versões normalizadas da célula para reduzir variações de iluminação.

    A borda da célula é descartada para evitar que as linhas da grade sejam
    confundidas com os traços do número.
    """
    altura, largura = celula.shape[:2]
    margem_y = max(3, int(altura * proporcao_margem))
    margem_x = max(3, int(largura * proporcao_margem))
    interior = celula[margem_y:altura - margem_y, margem_x:largura - margem_x]

    if interior.size == 0:
        return []

    cinza = cv2.cvtColor(interior, cv2.COLOR_BGR2GRAY)

    # Equaliza o contraste local, útil em fotos com sombras ou iluminação desigual.
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(4, 4))
    normalizada = clahe.apply(cinza)

    # Amplia o caractere antes do OCR para preservar detalhes dos traços.
    ampliada = cv2.resize(
        normalizada, None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC
    )
    ampliada = cv2.GaussianBlur(ampliada, (3, 3), 0)

    # Duas binarizações complementares: global (Otsu) e local (adaptativa).
    _, otsu = cv2.threshold(
        ampliada, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU
    )
    adaptativa = cv2.adaptiveThreshold(
        ampliada, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY, 31, 8
    )

    # A terceira versão em tons de cinza preserva traços finos que a
    # binarização pode apagar em fotografias de baixa qualidade.
    return [otsu, adaptativa, ampliada]


def _ler_candidato_ocr(imagem: np.ndarray, modo_segmentacao: int) -> tuple[int, float] | None:
    """Retorna o dígito e a confiança informada pelo Tesseract, se houver."""
    configuracao = (
        f"--oem 3 --psm {modo_segmentacao} "
        "-c tessedit_char_whitelist=123456789 "
        "-c load_system_dawg=0 -c load_freq_dawg=0"
    )
    try:
        dados = pytesseract.image_to_data(
            imagem, config=configuracao, output_type=pytesseract.Output.DICT,
            timeout=2,
        )
    except RuntimeError:
        # Uma chamada OCR que exceda o limite não deve congelar o aplicativo.
        return None

    candidatos: list[tuple[int, float]] = []
    for texto, confianca in zip(dados.get("text", []), dados.get("conf", [])):
        texto = texto.strip()
        if len(texto) != 1 or texto not in "123456789":
            continue
        try:
            valor_confianca = float(confianca)
        except (TypeError, ValueError):
            continue
        if valor_confianca >= 0:
            candidatos.append((int(texto), valor_confianca))

    return max(candidatos, key=lambda item: item[1]) if candidatos else None


def _preparar_celula_para_ocr(celula: np.ndarray, margem: int) -> np.ndarray:
    """Amplia uma célula isolada e acrescenta borda branca para o Tesseract.

    O PSM 8 funciona melhor com um único caractere grande e separado das
    linhas da grade. A margem pequena preserva o desenho; a margem ampla é
    usada apenas como segunda tentativa quando as linhas interferem.
    """
    if celula.ndim == 3:
        cinza = cv2.cvtColor(celula, cv2.COLOR_BGR2GRAY)
    else:
        cinza = celula.copy()

    altura, largura = cinza.shape[:2]
    margem = max(0, min(margem, (min(altura, largura) - 2) // 2))
    interior = cinza[margem:altura - margem, margem:largura - margem]
    if interior.size == 0:
        return np.full((290, 290), 255, dtype=np.uint8)

    ampliada = cv2.resize(
        interior, None, fx=5, fy=5, interpolation=cv2.INTER_CUBIC
    )
    _, binaria = cv2.threshold(
        ampliada, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU
    )
    return cv2.copyMakeBorder(
        binaria, 40, 40, 40, 40, cv2.BORDER_CONSTANT, value=255
    )


def reconhecer_digito_com_confianca(celula: np.ndarray) -> tuple[int, float]:
    """Reconhece um dígito isolado com PSM 8 e tentativas de recuperação.

    Primeiro verifica a tinta na região central para não transformar linhas da
    grade em números de células vazias. Depois amplia a célula e tenta PSM 8;
    PSM 13, PSM 6 e recortes alternativos são usados apenas quando necessário.

    A confiança retornada é uma pontuação heurística de leitura e contraste,
    não uma probabilidade calibrada nem uma garantia de acerto.
    """
    if celula is None or celula.size == 0:
        return 0, 0.0

    if celula.ndim == 3:
        cinza = cv2.cvtColor(celula, cv2.COLOR_BGR2GRAY)
    else:
        cinza = celula.copy()

    altura, largura = cinza.shape[:2]
    margem_central = max(2, int(min(altura, largura) * 0.10))
    centro = cinza[
        margem_central:altura - margem_central,
        margem_central:largura - margem_central,
    ]
    if centro.size == 0:
        return 0, 0.0

    # As linhas da grade ficam nas bordas. Uma célula vazia tem quase nenhum
    # pixel escuro no centro; dígitos impressos ocupam uma fração bem maior.
    proporcao_tinta = float(np.count_nonzero(centro < 180) / centro.size)
    if proporcao_tinta < 0.025:
        return 0, 100.0

    def ler_com_consenso(margem: int):
        """Lê a célula com uma margem: PSM 8 primeiro e PSM 13 como alternativa.

        Devolve (dígito, pontuação, leitura_principal) ou None se nenhum modo
        reconhecer um dígito de 1 a 9. A pontuação é heurística, não uma
        probabilidade calibrada.
        """
        preparada = _preparar_celula_para_ocr(cinza, margem)
        leitura_8 = _ler_candidato_ocr(preparada, 8)
        if leitura_8:
            # PSM 8 é a leitura principal; o contraste ajuda a priorizar
            # caracteres bem impressos. A pontuação continua sendo heurística.
            pontuacao = min(92.0, 72.0 + proporcao_tinta * 50.0)
            return leitura_8[0], pontuacao, True

        leitura_13 = _ler_candidato_ocr(preparada, 13)
        if leitura_13:
            # PSM 13 é uma alternativa quando PSM 8 não segmenta o caractere.
            pontuacao = min(64.0, 42.0 + leitura_13[1] * 0.20)
            return leitura_13[0], pontuacao, False
        return None

    margem_base = max(1, int(round(min(altura, largura) * 0.02)))
    margem_ampla = max(3, int(round(min(altura, largura) * 0.08)))

    principal = ler_com_consenso(margem_base)
    if principal and principal[2]:
        return principal[0], principal[1]

    # Uma margem intermediária evita cortar dígitos grandes e remove parte das
    # linhas de borda. Ela também recupera caracteres como o 8 em fotos de livro.
    margem_intermediaria = max(2, int(round(min(altura, largura) * 0.06)))
    intermediaria = ler_com_consenso(margem_intermediaria)
    if intermediaria and intermediaria[2]:
        return intermediaria[0], intermediaria[1]

    # Segunda tentativa mais ampla, útil para células encostadas no contorno.
    reforco = ler_com_consenso(margem_ampla)
    if reforco and reforco[2]:
        return reforco[0], reforco[1]

    # PSM 6 é uma tentativa curta para caracteres pequenos ou com pouco contraste.
    if principal is None and intermediaria is None and reforco is None:
        preparada_base = _preparar_celula_para_ocr(cinza, margem_base)
        candidato_psm6 = _ler_candidato_ocr(preparada_base, 6)
        if candidato_psm6 is not None:
            return candidato_psm6[0], min(64.0, 45.0 + candidato_psm6[1] * 0.20)

    for leitura in (principal, intermediaria, reforco):
        if leitura:
            return leitura[0], leitura[1]

    return 0, 0.0


def reconhecer_digito_com_confianca_legacy(
    celula: np.ndarray,
) -> tuple[int, float]:
    """Leitura de compatibilidade para fontes, sombras e imagens difíceis.

    Mantém a estratégia multivariante da versão anterior. É acionada apenas
    quando os dois modos de caractere único não conseguem concordar ou quando
    a validação global encontra conflitos na grade nova.
    """
    variantes = preparar_variantes_celula(celula)
    if not variantes:
        return 0, 0.0

    pontuacoes: dict[int, list[float]] = {}
    tinta_adaptativa = np.count_nonzero(variantes[1] < 180) / variantes[1].size
    if tinta_adaptativa >= 0.045:
        tentativas = [
            (variantes[0], 10),
            (variantes[1], 10),
            (variantes[0], 13),
            (variantes[2], 10),
        ]
        for imagem, psm in tentativas:
            candidato = _ler_candidato_ocr(imagem, psm)
            if candidato is None:
                continue
            digito, confianca = candidato
            pontuacoes.setdefault(digito, []).append(confianca)

    def melhor_leitura(
        resultados: dict[int, list[float]]
    ) -> tuple[int, float]:
        """Escolhe o dígito com a maior pontuação entre as leituras do Tesseract.

        Cada leitura repetida do mesmo dígito soma 4 pontos à melhor confiança
        (limite de 100). Sem leituras, devolve (0, 0.0).
        """
        if not resultados:
            return 0, 0.0
        digito, confiancas = max(
            resultados.items(),
            key=lambda item: max(item[1]) + 4.0 * (len(item[1]) - 1),
        )
        nota = min(100.0, max(confiancas) + 4.0 * (len(confiancas) - 1))
        return digito, nota

    principal, confianca_principal = melhor_leitura(pontuacoes)
    if confianca_principal >= 65:
        return principal, confianca_principal

    # Recuperação por PSM 6: aceita a leitura quando é confiável e (a) ainda
    # não havia nenhuma leitura ou (b) ela supera claramente a leitura atual.
    # Regra geral, válida para qualquer dígito de 1 a 9 — não apenas para um
    # caso específico encontrado durante os testes.
    candidato_psm6 = _ler_candidato_ocr(variantes[0], 6)
    if candidato_psm6 is not None:
        digito_psm6, confianca_psm6 = candidato_psm6
        if confianca_psm6 >= 60 and (
            principal == 0 or confianca_psm6 >= confianca_principal + 25
        ):
            return digito_psm6, confianca_psm6

    variantes_amplas = preparar_variantes_celula(celula, proporcao_margem=0.10)
    if variantes_amplas:
        tinta_ampla = np.count_nonzero(variantes_amplas[1] < 180) / variantes_amplas[1].size
        if tinta_ampla >= 0.045:
            tentativas_reforco = [
                (variantes_amplas[0], 13),
                (variantes_amplas[0], 10),
                (variantes_amplas[1], 13),
                (variantes_amplas[2], 13),
                (variantes_amplas[1], 10),
            ]
            reforco: dict[int, list[float]] = {}
            for imagem, psm in tentativas_reforco:
                candidato = _ler_candidato_ocr(imagem, psm)
                if candidato is None:
                    continue
                numero, confianca = candidato
                reforco.setdefault(numero, []).append(confianca)

            numero_reforco, confianca_reforco = melhor_leitura(reforco)
            if (
                numero_reforco != 0
                and confianca_reforco >= 15
                and confianca_reforco > confianca_principal + 5
            ):
                return numero_reforco, confianca_reforco

    if confianca_principal >= 20:
        return principal, confianca_principal
    return 0, confianca_principal


def reconhecer_digito(celula: np.ndarray) -> int:
    """Mantém a interface simples: devolve somente o dígito reconhecido."""
    return reconhecer_digito_com_confianca(celula)[0]


def recortar_area_grade(imagem: np.ndarray) -> np.ndarray:
    """Remove margens externas após a homografia usando as linhas do tabuleiro.

    A foto pode conter uma folha inteira; a homografia às vezes retifica a folha,
    não apenas o quadrado do Sudoku. As projeções morfológicas localizam as
    linhas horizontais e verticais longas para recortar a grade antes da divisão.
    """
    if imagem is None or imagem.size == 0:
        return imagem

    cinza = cv2.cvtColor(imagem, cv2.COLOR_BGR2GRAY)
    _, binaria = cv2.threshold(
        cinza, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU
    )
    altura, largura = cinza.shape
    kernel_horizontal = cv2.getStructuringElement(
        cv2.MORPH_RECT, (max(15, largura // 5), 1)
    )
    kernel_vertical = cv2.getStructuringElement(
        cv2.MORPH_RECT, (1, max(15, altura // 5))
    )
    linhas_h = cv2.morphologyEx(binaria, cv2.MORPH_OPEN, kernel_horizontal)
    linhas_v = cv2.morphologyEx(binaria, cv2.MORPH_OPEN, kernel_vertical)

    projecao_h = np.count_nonzero(linhas_h, axis=1)
    projecao_v = np.count_nonzero(linhas_v, axis=0)
    linhas = np.where(projecao_h > max(20, largura * 0.20))[0]
    colunas = np.where(projecao_v > max(20, altura * 0.20))[0]

    if len(linhas) < 2 or len(colunas) < 2:
        return imagem

    y0, y1 = int(linhas.min()), int(linhas.max()) + 1
    x0, x1 = int(colunas.min()), int(colunas.max()) + 1
    if (x1 - x0) < largura * 0.50 or (y1 - y0) < altura * 0.50:
        return imagem

    recorte = imagem[y0:y1, x0:x1]
    if recorte.size == 0:
        return imagem
    return cv2.resize(
        recorte, (TAMANHO_TABULEIRO, TAMANHO_TABULEIRO),
        interpolation=cv2.INTER_CUBIC
    )


def reconhecer_tabuleiro_detalhado(
    imagem_retificada: np.ndarray,
) -> tuple[list[list[int]], list[list[float]]]:
    """Reconhece a grade e devolve também a confiança estimada para cada célula."""
    grade: list[list[int]] = []
    confiancas: list[list[float]] = []
    imagem_grade = recortar_area_grade(imagem_retificada)
    h, w = imagem_grade.shape[:2]

    # Seção 8.5: a célula (i, j) é a submatriz de linhas round(i*h/9) a
    # round((i+1)*h/9) e colunas round(j*w/9) a round((j+1)*w/9).
    for linha in range(9):
        linha_atual: list[int] = []
        confiancas_linha: list[float] = []
        for coluna in range(9):
            y0 = round(linha * h / 9)
            y1 = round((linha + 1) * h / 9)
            x0 = round(coluna * w / 9)
            x1 = round((coluna + 1) * w / 9)
            celula = imagem_grade[y0:y1, x0:x1]
            digito, confianca = reconhecer_digito_com_confianca(celula)
            linha_atual.append(digito)
            confiancas_linha.append(confianca)
        grade.append(linha_atual)
        confiancas.append(confiancas_linha)

    # Uma leitura isolada pode parecer plausível, mas criar repetição na linha,
    # coluna ou bloco. Uma leitura muito esparsa também indica que a fonte pode
    # ser pequena para PSM 8. Nesses casos, reprocessa a grade inteira uma vez
    # com a estratégia multivariante de compatibilidade.
    quantidade_lida = sum(valor != 0 for linha in grade for valor in linha)
    if validar_tabuleiro(grade) is not None or quantidade_lida < 17:
        grade_legacy: list[list[int]] = []
        confiancas_legacy: list[list[float]] = []
        for linha in range(9):
            linha_valores: list[int] = []
            linha_confiancas: list[float] = []
            for coluna in range(9):
                y0 = round(linha * h / 9)
                y1 = round((linha + 1) * h / 9)
                x0 = round(coluna * w / 9)
                x1 = round((coluna + 1) * w / 9)
                celula = imagem_grade[y0:y1, x0:x1]
                digito, confianca = reconhecer_digito_com_confianca_legacy(celula)
                linha_valores.append(digito)
                linha_confiancas.append(confianca)
            grade_legacy.append(linha_valores)
            confiancas_legacy.append(linha_confiancas)
        if validar_tabuleiro(grade_legacy) is None:
            return grade_legacy, confiancas_legacy

    return grade, confiancas


def reconhecer_tabuleiro(imagem_retificada: np.ndarray) -> list[list[int]]:
    """Compatibilidade: reconhece a grade e devolve apenas a matriz 9 × 9."""
    grade, _ = reconhecer_tabuleiro_detalhado(imagem_retificada)
    return grade


def encontrar_vazio(tabuleiro: list[list[int]]) -> tuple[int, int] | None:
    """Devolve (linha, coluna) da primeira casa vazia (valor 0) ou None.

    A busca vai das linhas de cima para as de baixo e, em cada linha, da
    esquerda para a direita. Se não há casa vazia, a grade está completa: é o
    caso base da recorrência do backtracking (relatório final, seção 8.7).
    """
    for linha in range(9):
        for coluna in range(9):
            if tabuleiro[linha][coluna] == 0:
                return linha, coluna
    return None


def numero_valido(tabuleiro: list[list[int]], linha: int, coluna: int, numero: int) -> bool:
    """Indica se `numero` pode ocupar (linha, coluna) sem repetição.

    Verifica a linha, a coluna e o bloco 3 x 3 da casa, sem alterar o
    tabuleiro. É a restrição testada a cada inserção do backtracking
    (relatório final, seções 8.6 e 8.7).
    """
    if any(tabuleiro[linha][c] == numero for c in range(9)):
        return False
    if any(tabuleiro[r][coluna] == numero for r in range(9)):
        return False
    inicio_linha = (linha // 3) * 3
    inicio_coluna = (coluna // 3) * 3
    for r in range(inicio_linha, inicio_linha + 3):
        for c in range(inicio_coluna, inicio_coluna + 3):
            if tabuleiro[r][c] == numero:
                return False
    return True


def resolver_sudoku(tabuleiro: list[list[int]]) -> bool:
    """Resolve por backtracking; altera a matriz recebida se encontrar solução."""
    # Caso base: sem casas vazias, a grade está completa (seção 8.8).
    vazio = encontrar_vazio(tabuleiro)
    if vazio is None:
        return True
    linha, coluna = vazio

    # Passo: testa cada candidato válido e desfaz a escolha se a chamada
    # recursiva falhar (recorrência T(k) <= 9 T(k-1) + c, seção 8.7).
    for numero in range(1, 10):
        if numero_valido(tabuleiro, linha, coluna, numero):
            tabuleiro[linha][coluna] = numero
            if resolver_sudoku(tabuleiro):
                return True
            tabuleiro[linha][coluna] = 0
    return False


def validar_tabuleiro(tabuleiro: list[list[int]]) -> str | None:
    """Retorna uma mensagem se houver conflito entre números já preenchidos."""
    for linha in range(9):
        vistos: dict[int, int] = {}
        for coluna, valor in enumerate(tabuleiro[linha]):
            if valor == 0:
                continue
            if valor in vistos:
                return f"Número repetido na linha {linha + 1}: {valor}."
            vistos[valor] = coluna

    for coluna in range(9):
        vistos: dict[int, int] = {}
        for linha in range(9):
            valor = tabuleiro[linha][coluna]
            if valor == 0:
                continue
            if valor in vistos:
                return f"Número repetido na coluna {coluna + 1}: {valor}."
            vistos[valor] = linha

    for inicio_linha in range(0, 9, 3):
        for inicio_coluna in range(0, 9, 3):
            vistos: set[int] = set()
            for linha in range(inicio_linha, inicio_linha + 3):
                for coluna in range(inicio_coluna, inicio_coluna + 3):
                    valor = tabuleiro[linha][coluna]
                    if valor == 0:
                        continue
                    if valor in vistos:
                        return "Há números repetidos em um dos blocos 3×3."
                    vistos.add(valor)
    return None


class SudokuVisionApp:
    """Janela Tkinter: abrir imagem, reconhecer, revisar a grade 9 x 9 e resolver.

    O OpenCV e o OCR rodam em uma thread de trabalho; o resultado volta à
    thread da interface por uma fila (queue.Queue) consultada com after().
    """

    def __init__(self, root: tk.Tk) -> None:
        """Monta a janela, a paleta, os 81 campos da grade e o estado interno.

        Também verifica se o Tesseract está disponível; sem ele, a grade ainda
        pode ser preenchida manualmente.
        """
        self.root = root
        self.root.title("SudokuVision | Leitor e resolvedor de Sudoku")
        self.root.geometry("1280x820")
        self.root.minsize(1080, 720)

        self.palette = {
            "background": "#F3F6FC",
            "surface": "#FFFFFF",
            "navy": "#172554",
            "blue": "#2563EB",
            "blue_hover": "#1D4ED8",
            "green": "#15803D",
            "green_hover": "#166534",
            "text": "#172033",
            "muted": "#64748B",
            "border": "#E2E8F0",
            "soft": "#F8FAFC",
            "yellow": "#FEF3C7",
            "solved": "#DCFCE7",
        }
        root.configure(bg=self.palette["background"])
        root.option_add("*Font", ("Segoe UI", 10))

        self.caminho_imagem: str | None = None
        self.imagem_original: np.ndarray | None = None
        self.imagem_retificada: np.ndarray | None = None
        self.foto_tk = None
        self.imagem_preview_pil: Image.Image | None = None
        self.celulas: list[list[tk.Entry]] = []
        self.valores_iniciais = [[0] * 9 for _ in range(9)]
        self.tesseract_ok = configurar_tesseract()
        self._geracao_imagem = 0
        self._processamento_em_andamento = False
        self._fila_processamento: queue.Queue = queue.Queue()
        self.status = tk.StringVar(
            value="Pronto. Abra uma imagem para começar ou preencha o tabuleiro."
        )

        # Cabeçalho principal
        header = tk.Frame(root, bg=self.palette["navy"], padx=24, pady=18)
        header.pack(fill="x")

        # Logo oficial do SudokuVision no lugar do monograma "SV". Se o arquivo
        # não estiver disponível no computador da apresentação (pasta
        # incompleta, cópia falhou etc.), usa um monograma de texto em vez de
        # travar a aplicação inteira antes mesmo de abrir a janela.
        self.logo_tk = None
        caminho_logo = Path(__file__).resolve().parent / "assets" / "sudokuvision_logo.png"
        try:
            imagem_logo = Image.open(caminho_logo).convert("RGBA")
            imagem_logo = imagem_logo.resize((64, 64), Image.Resampling.LANCZOS)
            self.logo_tk = ImageTk.PhotoImage(imagem_logo)
        except (OSError, FileNotFoundError):
            self.logo_tk = None

        if self.logo_tk is not None:
            tk.Label(
                header, image=self.logo_tk, bg=self.palette["navy"], bd=0
            ).pack(side="left", padx=(0, 14))
        else:
            tk.Label(
                header, text="SV", bg=self.palette["navy"], fg="white",
                font=("Segoe UI", 22, "bold"), width=2,
            ).pack(side="left", padx=(0, 14))

        titulo_area = tk.Frame(header, bg=self.palette["navy"])
        titulo_area.pack(side="left", fill="y")
        tk.Label(
            titulo_area, text="SudokuVision", bg=self.palette["navy"],
            fg="white", font=("Segoe UI", 23, "bold")
        ).pack(anchor="w")
        tk.Label(
            titulo_area,
            text="RECONHECIMENTO DE IMAGEM  •  RESOLUÇÃO INTELIGENTE",
            bg=self.palette["navy"], fg="#BFDBFE",
            font=("Segoe UI", 9, "bold")
        ).pack(anchor="w", pady=(2, 0))

        tk.Label(
            header, text="COMPUTAÇÃO GRÁFICA + ESTRUTURAS MATEMÁTICAS",
            bg="#263B70", fg="#DBEAFE", padx=12, pady=8,
            font=("Segoe UI", 8, "bold")
        ).pack(side="right", pady=7)

        # Barra de ações
        actions = tk.Frame(root, bg=self.palette["surface"], padx=22, pady=14,
                           highlightbackground=self.palette["border"], highlightthickness=1)
        actions.pack(fill="x", padx=20, pady=(16, 10))

        self.criar_botao(actions, "01  Abrir imagem", self.abrir_imagem, "primary").pack(
            side="left", padx=(0, 9)
        )
        self.criar_botao(
            actions, "02  Reconhecer números", self.processar_imagem, "secondary"
        ).pack(side="left", padx=9)
        self.criar_botao(actions, "Resolver Sudoku", self.resolver, "success").pack(
            side="left", padx=9
        )
        self.criar_botao(actions, "Limpar", self.limpar, "light").pack(
            side="left", padx=9
        )

        # Área de trabalho com dois cartões
        corpo = tk.Frame(root, bg=self.palette["background"], padx=20, pady=8)
        corpo.pack(fill="both", expand=True)

        painel_imagem = tk.Frame(
            corpo, bg=self.palette["surface"], padx=16, pady=14,
            highlightbackground=self.palette["border"], highlightthickness=1
        )
        painel_imagem.pack(side="left", fill="both", expand=True, padx=(0, 12))

        cabecalho_imagem = tk.Frame(painel_imagem, bg=self.palette["surface"])
        cabecalho_imagem.pack(fill="x", pady=(0, 10))
        tk.Label(
            cabecalho_imagem, text="Imagem do Sudoku", bg=self.palette["surface"],
            fg=self.palette["text"], font=("Segoe UI", 13, "bold")
        ).pack(anchor="w")
        tk.Label(
            cabecalho_imagem, text="Visualize a foto ou a grade corrigida antes da leitura.",
            bg=self.palette["surface"], fg=self.palette["muted"],
            font=("Segoe UI", 9)
        ).pack(anchor="w", pady=(2, 0))

        area_preview = tk.Frame(
            painel_imagem, bg=self.palette["soft"],
            highlightbackground=self.palette["border"], highlightthickness=1
        )
        area_preview.pack(fill="both", expand=True)
        self.rotulo_imagem = tk.Label(
            area_preview,
            text="Abra uma imagem PNG ou JPG\n\nO tabuleiro aparecerá aqui",
            compound="center", anchor="center",
            bg=self.palette["soft"], fg=self.palette["muted"],
            font=("Segoe UI", 12), justify="center"
        )
        self.rotulo_imagem.pack(fill="both", expand=True, padx=12, pady=12)
        self.rotulo_imagem.bind("<Configure>", self._redimensionar_preview)

        painel_grade = tk.Frame(
            corpo, bg=self.palette["surface"], padx=18, pady=16, width=450,
            highlightbackground=self.palette["border"], highlightthickness=1
        )
        painel_grade.pack(side="right", fill="y")
        painel_grade.pack_propagate(False)

        tk.Label(
            painel_grade, text="Tabuleiro reconhecido", bg=self.palette["surface"],
            fg=self.palette["text"], font=("Segoe UI", 13, "bold")
        ).pack(anchor="w")
        tk.Label(
            painel_grade, text="Edite as casas manualmente se necessário.",
            bg=self.palette["surface"], fg=self.palette["muted"],
            font=("Segoe UI", 9)
        ).pack(anchor="w", pady=(2, 8))

        # Canvas com dimensões fixas: garante uma grade realmente quadrada
        # independentemente do DPI, do tamanho da fonte ou do gerenciador grid.
        tamanho_casa = 34
        margem_grade = 4
        tamanho_tabuleiro = tamanho_casa * 9
        tamanho_canvas = tamanho_tabuleiro + margem_grade * 2

        grade_canvas = tk.Canvas(
            painel_grade,
            width=tamanho_canvas,
            height=tamanho_canvas,
            bg="white",
            highlightthickness=0,
            bd=0
        )
        grade_canvas.pack(anchor="center", pady=(4, 8))

        for linha in range(9):
            linha_celulas = []
            for coluna in range(9):
                entrada = tk.Entry(
                    grade_canvas, width=1, justify="center",
                    font=("Segoe UI", 15, "bold"), relief="flat",
                    bd=0, bg="white", fg=self.palette["text"],
                    insertbackground=self.palette["blue"],
                    highlightthickness=0
                )
                entrada.bind(
                    "<KeyRelease>",
                    lambda evento, campo=entrada: self.limitar_campo(campo)
                )
                centro_x = margem_grade + coluna * tamanho_casa + tamanho_casa / 2
                centro_y = margem_grade + linha * tamanho_casa + tamanho_casa / 2
                grade_canvas.create_window(
                    centro_x, centro_y,
                    window=entrada,
                    width=tamanho_casa - 5,
                    height=tamanho_casa - 5
                )
                linha_celulas.append(entrada)
            self.celulas.append(linha_celulas)

        # Desenha a malha por cima dos campos: linhas 3x3 mais espessas.
        for indice in range(10):
            posicao = margem_grade + indice * tamanho_casa
            espessura = 3 if indice % 3 == 0 else 1
            grade_canvas.create_line(
                posicao, margem_grade,
                posicao, margem_grade + tamanho_tabuleiro,
                fill=self.palette["navy"], width=espessura
            )
            grade_canvas.create_line(
                margem_grade, posicao,
                margem_grade + tamanho_tabuleiro, posicao,
                fill=self.palette["navy"], width=espessura
            )

        legenda = tk.Frame(painel_grade, bg=self.palette["surface"])
        legenda.pack(fill="x", pady=(0, 10))
        tk.Label(
            legenda, text="  ", bg=self.palette["yellow"], width=2
        ).pack(side="left")
        tk.Label(
            legenda, text="Conferir leitura", bg=self.palette["surface"],
            fg=self.palette["muted"], font=("Segoe UI", 8)
        ).pack(side="left", padx=(5, 12))
        tk.Label(
            legenda, text="  ", bg=self.palette["solved"], width=2
        ).pack(side="left")
        tk.Label(
            legenda, text="Número resolvido", bg=self.palette["surface"],
            fg=self.palette["muted"], font=("Segoe UI", 8)
        ).pack(side="left", padx=5)

        tk.Label(
            painel_grade, text="Casas vazias ficam em branco.",
            bg=self.palette["surface"], fg=self.palette["muted"],
            font=("Segoe UI", 8)
        ).pack(anchor="w", pady=(0, 0))

        # Rodapé de status
        footer = tk.Frame(
            root, bg=self.palette["surface"], padx=20, pady=11,
            highlightbackground=self.palette["border"], highlightthickness=1
        )
        footer.pack(fill="x", side="bottom")
        self.status_label = tk.Label(
            footer, textvariable=self.status, anchor="w",
            bg=self.palette["surface"], fg=self.palette["muted"],
            font=("Segoe UI", 9), wraplength=900
        )
        self.status_label.pack(side="left", fill="x", expand=True)

        ocr_text = "OCR DISPONÍVEL" if self.tesseract_ok else "OCR NÃO ENCONTRADO"
        ocr_color = "#166534" if self.tesseract_ok else "#B91C1C"
        ocr_bg = "#DCFCE7" if self.tesseract_ok else "#FEE2E2"
        tk.Label(
            footer, text=ocr_text, bg=ocr_bg, fg=ocr_color,
            padx=10, pady=5, font=("Segoe UI", 8, "bold")
        ).pack(side="right", padx=(12, 0))

        if not self.tesseract_ok:
            self.status.set(
                "Tesseract OCR não encontrado. Instale-o conforme o README; "
                "a grade ainda pode ser preenchida manualmente."
            )

    def criar_botao(
        self, parent: tk.Widget, texto: str, comando, estilo: str = "secondary"
    ) -> tk.Button:
        """Cria um botão plano que muda de cor ao passar o mouse.

        O parâmetro `estilo` escolhe a combinação de cores: primary, success,
        secondary ou light.
        """
        estilos = {
            "primary": ("#2563EB", "white", "#1D4ED8"),
            "success": ("#15803D", "white", "#166534"),
            "secondary": ("#E8EEFF", "#1E3A8A", "#DCE6FF"),
            "light": ("#F1F5F9", "#475569", "#E2E8F0"),
        }
        fundo, texto_cor, hover = estilos[estilo]
        botao = tk.Button(
            parent, text=texto, command=comando,
            bg=fundo, fg=texto_cor, activebackground=hover,
            activeforeground=texto_cor, relief="flat", bd=0,
            padx=15, pady=10, cursor="hand2",
            font=("Segoe UI", 9, "bold"), highlightthickness=0
        )
        botao.bind("<Enter>", lambda _evento: botao.configure(bg=hover))
        botao.bind("<Leave>", lambda _evento: botao.configure(bg=fundo))
        return botao

    @staticmethod
    def limitar_campo(campo: tk.Entry) -> None:
        """Restringe o campo a um único dígito de 1 a 9, descartando o resto."""
        valor = campo.get()
        limpo = "".join(c for c in valor if c in "123456789")
        if limpo != valor:
            campo.delete(0, tk.END)
            campo.insert(0, limpo[:1])
        elif len(valor) > 1:
            campo.delete(1, tk.END)

    def abrir_imagem(self) -> None:
        """Pede um arquivo de imagem, carrega-o com cv2.imread e limpa a grade.

        Cada nova imagem incrementa o contador de geração, o que faz a interface
        ignorar resultados de um processamento antigo.
        """
        caminho = filedialog.askopenfilename(
            title="Escolha uma imagem do Sudoku",
            filetypes=[("Imagens", "*.png *.jpg *.jpeg *.bmp *.webp"), ("Todos os arquivos", "*.*")]
        )
        if not caminho:
            return
        imagem = cv2.imread(caminho)
        if imagem is None:
            messagebox.showerror("Erro", "Não consegui abrir essa imagem. Tente PNG ou JPG.")
            return
        self._geracao_imagem += 1
        self._processamento_em_andamento = False
        self.caminho_imagem = caminho
        self.imagem_original = imagem
        self.imagem_retificada = None
        # Uma nova imagem não deve manter os dígitos reconhecidos da anterior.
        self.valores_iniciais = [[0] * 9 for _ in range(9)]
        for linha in self.celulas:
            for campo in linha:
                campo.delete(0, tk.END)
                campo.configure(fg=self.palette["text"], bg="white")
        self.mostrar_imagem(imagem)
        self.status.set(f"Imagem carregada: {Path(caminho).name}. Clique em 'Reconhecer números'.")

    def mostrar_imagem(self, imagem: np.ndarray) -> None:
        """Mostra a imagem inteira, ajustada ao espaço real do painel."""
        rgb = cv2.cvtColor(imagem, cv2.COLOR_BGR2RGB)
        self.imagem_preview_pil = Image.fromarray(rgb)
        self.root.update_idletasks()
        self._redimensionar_preview()

    def _redimensionar_preview(self, evento=None) -> None:
        """Redimensiona sem cortar nem distorcer quando o painel muda de tamanho."""
        if self.imagem_preview_pil is None:
            return

        largura = evento.width if evento is not None else self.rotulo_imagem.winfo_width()
        altura = evento.height if evento is not None else self.rotulo_imagem.winfo_height()
        # Pequena margem interna para que a imagem nunca encoste nas bordas.
        largura = max(1, largura - 16)
        altura = max(1, altura - 16)
        if largura < 40 or altura < 40:
            return

        visualizacao = self.imagem_preview_pil.copy()
        visualizacao.thumbnail((largura, altura), Image.Resampling.LANCZOS)
        self.foto_tk = ImageTk.PhotoImage(visualizacao)
        self.rotulo_imagem.configure(image=self.foto_tk, text="")

    def processar_imagem(self) -> None:
        """Inicia o reconhecimento em uma thread de trabalho.

        Exige uma imagem aberta e o Tesseract instalado. A interface continua
        responsiva e o resultado chega por _verificar_fila_processamento, que
        consulta a fila a cada 100 ms.
        """
        if self.imagem_original is None:
            messagebox.showinfo("Imagem não selecionada", "Primeiro, clique em 'Abrir imagem'.")
            return
        if not self.tesseract_ok:
            messagebox.showerror(
                "Tesseract não instalado",
                "Para reconhecer os números automaticamente, instale o Tesseract OCR.\\n\\n"
                "O link e os passos estão no arquivo README.md. Você ainda pode preencher a grade manualmente."
            )
            return
        if self._processamento_em_andamento:
            self.status.set("Já existe um reconhecimento em andamento. Aguarde a conclusão.")
            return

        self._processamento_em_andamento = True
        self.status.set(
            "Processando em segundo plano: detectando o tabuleiro e reconhecendo os dígitos. "
            "A interface continuará disponível."
        )
        imagem = self.imagem_original.copy()
        geracao = self._geracao_imagem
        trabalhador = threading.Thread(
            target=self._processar_imagem_em_segundo_plano,
            args=(imagem, geracao),
            daemon=True,
        )
        trabalhador.start()
        self.root.after(100, self._verificar_fila_processamento)

    def _processar_imagem_em_segundo_plano(
        self, imagem: np.ndarray, geracao: int
    ) -> None:
        """Executa OpenCV e OCR fora da thread da interface.

        A thread de trabalho só coloca o resultado em uma fila. A thread do
        Tkinter consulta essa fila com after(), sem chamadas Tkinter externas.
        """
        try:
            retificada = corrigir_perspectiva(imagem)
            grade, confiancas = reconhecer_tabuleiro_detalhado(retificada)
            resultado = (geracao, retificada, grade, confiancas, None)
        except Exception as erro:
            resultado = (geracao, None, None, None, str(erro))
        self._fila_processamento.put(resultado)

    def _verificar_fila_processamento(self) -> None:
        """Consome resultados na thread principal do Tkinter."""
        try:
            resultado = self._fila_processamento.get_nowait()
        except queue.Empty:
            if self._processamento_em_andamento:
                self.root.after(100, self._verificar_fila_processamento)
            return

        self._finalizar_processamento(*resultado)
        if self._processamento_em_andamento:
            self.root.after(100, self._verificar_fila_processamento)

    def _finalizar_processamento(
        self,
        geracao: int,
        retificada: np.ndarray | None,
        grade: list[list[int]] | None,
        confiancas: list[list[float]] | None,
        erro: str | None,
    ) -> None:
        """Atualiza a interface na thread principal após o processamento."""
        if geracao != self._geracao_imagem:
            return
        self._processamento_em_andamento = False

        if erro is not None or retificada is None or grade is None or confiancas is None:
            messagebox.showerror(
                "Não foi possível reconhecer",
                erro or "O processamento não retornou uma grade válida.",
            )
            self.status.set(
                "Não foi possível reconhecer automaticamente. "
                "Tente outra imagem ou digite os números manualmente."
            )
            return

        self.imagem_retificada = retificada
        self.preencher_grade(grade, confiancas)
        self.mostrar_imagem(self.imagem_retificada)
        incertas = sum(
            1 for r in range(9) for c in range(9)
            if grade[r][c] != 0 and confiancas[r][c] < 65
        )
        if incertas:
            self.status.set(
                f"Reconhecimento concluído. {incertas} leitura(s) com baixa confiança "
                "estão destacadas em amarelo; confira antes de resolver."
            )
        else:
            self.status.set(
                "Reconhecimento concluído. Confira a grade antes de resolver."
            )

    def preencher_grade(
        self, grade: list[list[int]], confiancas: list[list[float]] | None = None
    ) -> None:
        """Mostra a matriz reconhecida nos campos da grade.

        Dígitos com confiança menor que 65 recebem fundo amarelo ("conferir
        leitura"); as células vazias (valor 0) ficam em branco.
        """
        self.valores_iniciais = [linha[:] for linha in grade]
        for linha in range(9):
            for coluna in range(9):
                campo = self.celulas[linha][coluna]
                campo.delete(0, tk.END)
                if grade[linha][coluna] != 0:
                    campo.insert(0, str(grade[linha][coluna]))
                baixa_confianca = (
                    confiancas is not None
                    and grade[linha][coluna] != 0
                    and confiancas[linha][coluna] < 65
                )
                campo.configure(
                    fg=self.palette["text"], bg=self.palette["yellow"] if baixa_confianca else "white"
                )

    def ler_grade(self) -> list[list[int]]:
        """Lê os 81 campos e devolve a matriz 9 x 9 (0 para vazio ou inválido)."""
        resultado = []
        for linha in self.celulas:
            valores = []
            for campo in linha:
                texto = campo.get().strip()
                valores.append(int(texto) if len(texto) == 1 and texto in "123456789" else 0)
            resultado.append(valores)
        return resultado

    def resolver(self) -> None:
        """Valida a grade da interface e a resolve por backtracking.

        Avisa se houver conflito, grade vazia ou ausência de solução. As pistas
        iniciais são preservadas e os números inseridos aparecem em verde.
        """
        tabuleiro = self.ler_grade()
        erro = validar_tabuleiro(tabuleiro)
        if erro:
            messagebox.showwarning("Tabuleiro inválido", erro)
            return
        if all(valor == 0 for linha in tabuleiro for valor in linha):
            messagebox.showwarning("Tabuleiro vazio", "Reconheça uma imagem ou preencha alguns números antes de resolver.")
            return

        iniciais = [linha[:] for linha in tabuleiro]
        copia = [linha[:] for linha in tabuleiro]
        if not resolver_sudoku(copia):
            messagebox.showerror("Sem solução", "Não encontrei solução para esse tabuleiro. Confira os números reconhecidos.")
            return

        self.valores_iniciais = iniciais
        for linha in range(9):
            for coluna in range(9):
                campo = self.celulas[linha][coluna]
                campo.delete(0, tk.END)
                campo.insert(0, str(copia[linha][coluna]))
                if iniciais[linha][coluna] == 0:
                    campo.configure(fg="#148038", bg="#edf7ed")
                else:
                    campo.configure(fg=self.palette["text"], bg="white")
        self.status.set("Sudoku resolvido. Os números adicionados pelo algoritmo aparecem em verde.")

    def limpar(self) -> None:
        """Apaga a grade e invalida qualquer processamento em andamento."""
        self._geracao_imagem += 1
        self._processamento_em_andamento = False
        for linha in self.celulas:
            for campo in linha:
                campo.delete(0, tk.END)
                campo.configure(fg=self.palette["text"], bg="white")
        self.valores_iniciais = [[0] * 9 for _ in range(9)]
        self.status.set("Tabuleiro limpo. Você pode preencher manualmente ou abrir uma imagem.")


def main() -> None:
    """Abre a janela principal do SudokuVision."""
    root = tk.Tk()
    SudokuVisionApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
