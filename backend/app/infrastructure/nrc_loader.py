import os
import numpy as np
from collections import defaultdict

from backend.app.domain.emotions import (EMOTIONS, EMOTION_INDEX, NEUTRAL_VALUE,
                                         normalize_text)



def load_spanish_lexicon(filepath: str) -> dict:
    if not os.path.exists(filepath):
        raise FileNotFoundError(f"No se encontro el lexicon en: {filepath}")
    
    FILE_COLS = ["anger", "anticipation", "disgust", "fear", "joy", "negative", "positive", "sadness", "surprise", "trust"]

    accumulator = defaultdict(lambda: [np.zeros(len(EMOTIONS)), 0])

    with open(filepath, "r", encoding="utf-8") as f:
        f.readline()  

        for line in f:
            parts = line.rstrip("\n").split("\t")
            if len(parts) < 12:
                continue

            spanish_word = normalize_text(parts[-1])
            if not spanish_word:
                continue

            vec = np.zeros(len(EMOTIONS))
            for i, col_name in enumerate(FILE_COLS):
                if col_name in EMOTION_INDEX:
                    try:
                        vec[EMOTION_INDEX[col_name]] = int(parts[i + 1])
                    except (ValueError, IndexError):
                        pass

            acc = accumulator[spanish_word]
            acc[0] += vec
            acc[1] += 1
    
        

    result = {}
    for word, (vec_sum, count) in accumulator.items():
        avg = vec_sum / count
        if avg.sum() == 0:
            avg = np.full(len(EMOTIONS), NEUTRAL_VALUE)  # ← vector neutro pequeño, no cero
        result[word] = avg
    return result


def load_lexicon(spanish_path=None) -> dict:
    lexicon = {}

    if spanish_path and os.path.exists(spanish_path):
        lexicon.update(load_spanish_lexicon(spanish_path))  

    if not lexicon:
        raise RuntimeError("No se pudo cargar ningun lexicon.")

    return lexicon

def words_to_emotion_vector(words: list, lexicon: dict) -> np.ndarray:
    """
    Convierte una lista de palabras en un vector emocional normalizado
    """
    vectors = []
    found, not_found = [], []

    for word in words:
        w = normalize_text(word)
        if w in lexicon:
            vectors.append(lexicon[w]); found.append(w)
        else:
            not_found.append(w)
            

    if found:      print(f"[NRC] Encontradas ({len(found)}): {found}")
    if not_found:  print(f"[NRC] No encontradas: {not_found}")

    if not vectors:
        print("[NRC] Ninguna palabra encontrada. Usando vector neutro.")
        return np.zeros(len(EMOTIONS))

    combined = np.mean(vectors, axis=0)
    norm = np.linalg.norm(combined)

    return combined / norm if norm > 0 else combined


if __name__ == "__main__":

    lex = load_lexicon(
        spanish_path="Spanish-NRC-EmoLex.txt",
    )
