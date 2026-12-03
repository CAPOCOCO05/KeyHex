import time
import numpy as np
import random
from dataclasses import dataclass
from backend.app.domain.emotions import EMOTIONS
from backend.app.domain.color_utils import (WCAG_AA_NORMAL, circular_hue_distance, contrast_ratio,
                         hsl_to_hex)

# Parametros del AG -----------------------------------------------------------
PALETTE_SIZE    = 5      # colores por paleta
POPULATION_SIZE = 80     # individuos por generacion
GENERATIONS     = 300    # iteraciones maximas
MUTATION_RATE   = 0.35   # probabilidad de mutar cada gen
ELITE_SIZE      = 2      # cuantos mejores pasan directamente
EARLY_STOP_PATIENCE  = 30     # generaciones sin mejora significativa para parar
EARLY_STOP_MIN_DELTA = 0.001  # mejora minima que cuenta como progreso


@dataclass(frozen=True)
class FitnessWeights:
    """Pesos de la funcion de utilidad del agente (spec 004).

    w_emocion:   similitud coseno entre el vector de la paleta y el objetivo.
    w_variedad:  separacion circular minima entre tonos (evita colores casi iguales).
    w_contraste: contraste WCAG entre el color mas claro y el mas oscuro
                 (1.0 al llegar a 4.5:1).
    w_suciedad:  penalizacion por cada color poco saturado y muy oscuro/claro.
    """
    w_emocion: float = 0.55
    w_variedad: float = 0.15
    w_contraste: float = 0.25
    w_suciedad: float = 0.1


DEFAULT_WEIGHTS = FitnessWeights()

#-------------------------------------------------------------------------------------

# LIMITACION: estas anclas color-emocion fueron definidas a mano, sin fuente
# citada (spec 004 §7). Deben declararse como limitacion en el reporte o
# reemplazarse por asociaciones aprendidas / citadas (p. ej. Jonauskaite et al., 2020).
COLOR_EMOTION_ANCHORS = [
    
    # (hue_center, saturation_range, lightness_range, emotion_vector, nombre)
    (  0,  (60,100), (30, 60), np.array([0.9, 0.2, 0.1, 0.3, 0.1, 0.1, 0.2, 0.0]), "red"),
    ( 20,  (70,100), (40, 65), np.array([0.7, 0.5, 0.0, 0.1, 0.5, 0.0, 0.3, 0.1]), "orange"),
    ( 45,  (70,100), (50, 75), np.array([0.2, 0.8, 0.0, 0.0, 0.8, 0.0, 0.5, 0.3]), "yellow"),
    ( 90,  (40, 80), (50, 75), np.array([0.0, 0.5, 0.1, 0.0, 0.6, 0.1, 0.2, 0.5]), "yellow-green"),
    (130,  (40, 80), (35, 60), np.array([0.0, 0.3, 0.3, 0.1, 0.5, 0.2, 0.1, 0.6]), "green"),
    (175,  (30, 70), (40, 65), np.array([0.0, 0.2, 0.1, 0.2, 0.3, 0.2, 0.3, 0.7]), "teal"),
    (210,  (40, 80), (35, 60), np.array([0.0, 0.2, 0.0, 0.3, 0.2, 0.4, 0.1, 0.8]), "blue"),
    (245,  (50, 90), (25, 50), np.array([0.1, 0.1, 0.1, 0.5, 0.1, 0.5, 0.2, 0.5]), "indigo"),
    (280,  (50, 90), (30, 55), np.array([0.3, 0.4, 0.2, 0.3, 0.3, 0.2, 0.5, 0.2]), "purple"),
    (320,  (50, 90), (40, 65), np.array([0.2, 0.3, 0.1, 0.1, 0.5, 0.1, 0.4, 0.3]), "pink"),
    # Colores neutros / especiales
    (  0,  ( 0,  5), (85,100), np.array([0.0, 0.1, 0.0, 0.0, 0.3, 0.0, 0.1, 0.4]), "white-pastel"),
    (  0,  ( 0,  5), (10, 30), np.array([0.2, 0.1, 0.2, 0.4, 0.0, 0.4, 0.0, 0.2]), "dark"),
    (  0,  ( 0, 15), (40, 65), np.array([0.0, 0.0, 0.0, 0.1, 0.1, 0.2, 0.0, 0.5]), "gray"),
]

COLOR_EMOTION_ANCHORS = [
    (hue, sat, lig, vec / (np.linalg.norm(vec) if np.linalg.norm(vec) > 0 else 1), name)
    for hue, sat, lig, vec, name in COLOR_EMOTION_ANCHORS
]


# Arreglos precalculados de las anclas (evita recorrerlas en Python en cada evaluacion)
_ANCHOR_HUES = np.array([a[0] for a in COLOR_EMOTION_ANCHORS], dtype=float)
_ANCHOR_S_MID = np.array([(a[1][0] + a[1][1]) / 2 for a in COLOR_EMOTION_ANCHORS])
_ANCHOR_L_MID = np.array([(a[2][0] + a[2][1]) / 2 for a in COLOR_EMOTION_ANCHORS])
_ANCHOR_VECS = np.array([a[3] for a in COLOR_EMOTION_ANCHORS])


def hsl_to_emotion_vector(h: float, s: float, l: float) -> np.ndarray:
    raw = np.abs(h - _ANCHOR_HUES)
    hue_dist = np.minimum(raw, 360 - raw)
    s_dist = np.abs(s - _ANCHOR_S_MID) / 50.0
    l_dist = np.abs(l - _ANCHOR_L_MID) / 50.0

    dist = hue_dist / 180.0 + 0.3 * s_dist + 0.3 * l_dist
    weights = 1.0 / (dist + 1e-6)
    weights /= weights.sum()

    result = weights @ _ANCHOR_VECS
    norm = np.linalg.norm(result)
    return result / norm if norm > 0 else result


def palette_to_emotion_vector(palette: list[tuple]) -> np.ndarray:
    # Vectorizado: todos los colores contra todas las anclas en una sola operacion
    hsl = np.asarray(palette, dtype=float)
    raw = np.abs(hsl[:, :1] - _ANCHOR_HUES)
    hue_dist = np.minimum(raw, 360 - raw)
    dist = (hue_dist / 180.0 + 0.3 * np.abs(hsl[:, 1:2] - _ANCHOR_S_MID) / 50.0
            + 0.3 * np.abs(hsl[:, 2:3] - _ANCHOR_L_MID) / 50.0)
    weights = 1.0 / (dist + 1e-6)
    weights /= weights.sum(axis=1, keepdims=True)
    vecs = weights @ _ANCHOR_VECS
    norms = np.linalg.norm(vecs, axis=1, keepdims=True)
    vecs = np.divide(vecs, norms, out=vecs, where=norms > 0)
    avg = vecs.mean(axis=0)
    norm = np.linalg.norm(avg)
    return avg / norm if norm > 0 else avg


def cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
    return float(np.dot(a, b))


# Algoritmo Genetico -----------------------------------------------------------------------

def random_color(rng=random) -> tuple:
    #Genera un color HSL aleatorio.
    return (rng.uniform(0, 360),
            rng.uniform(20, 100),
            rng.uniform(20, 85))


# def create_individual(palette_size: int = PALETTE_SIZE) -> list[tuple]:
#     return [random_color() for _ in range(palette_size)]
def create_individual(palette_size: int = PALETTE_SIZE, rng=random) -> list[tuple]:
    # Distribuir los tonos de forma más uniforme
    hues = [rng.uniform(i * (360 / palette_size), 
            (i + 1) * (360 / palette_size)) 
            for i in range(palette_size)]
    rng.shuffle(hues)
    return [(h, rng.uniform(40, 90), rng.uniform(25, 75)) 
            for h in hues]


def hue_variety(individual: list[tuple]) -> float:
    """Variedad de tono en [0, 1] con distancia circular.

    Es la distancia angular minima entre pares de colores, dividida entre la
    separacion ideal (360 / n). 350 y 10 grados cuentan como 20 grados de
    diferencia, no como 340.
    """
    n = len(individual)
    if n < 2:
        return 1.0
    min_dist = min(circular_hue_distance(individual[i][0], individual[j][0])
                   for i in range(n) for j in range(i + 1, n))
    return min(min_dist / (360.0 / n), 1.0)


def contrast_score(individual: list[tuple]) -> float:
    """Accesibilidad en [0, 1]: contraste WCAG entre el color mas claro y el mas
    oscuro, relativo al minimo AA (4.5:1). Es continuo para guiar al AG."""
    hexes = [hsl_to_hex(h, s, l) for h, s, l in individual]
    ratios = [contrast_ratio(a, b) for i, a in enumerate(hexes) for b in hexes[i + 1:]]
    if not ratios:
        return 0.0
    return min(max(ratios) / WCAG_AA_NORMAL, 1.0)


def fitness(individual: list[tuple], target: np.ndarray,
            weights: FitnessWeights = DEFAULT_WEIGHTS) -> float:
    palette_vec = palette_to_emotion_vector(individual)
    emotional_score = cosine_similarity(palette_vec, target)

    muddy_penalty = 0
    for h, s, l in individual:
        if s < 30 and (l < 25 or l > 78):
            muddy_penalty += weights.w_suciedad

    total_fitness = (emotional_score * weights.w_emocion
                     + hue_variety(individual) * weights.w_variedad
                     + contrast_score(individual) * weights.w_contraste
                     - muddy_penalty)
    return max(0, total_fitness)

def tournament_selection(population, fitnesses, k=7, rng=random):
    #Seleccion por torneo: toma k individuos al azar y devuelve el mejor
    contestants = rng.sample(range(len(population)), k)
    winner = max(contestants, key=lambda i: fitnesses[i])
    return population[winner]


def crossover(parent1, parent2, rng=random) -> list[tuple]:
    #Cruce: cada color de la paleta hija viene de uno u otro padre con igual probabilidad
    child = []
    for c1, c2 in zip(parent1, parent2):
        if rng.random() < 0.5:
            child.append(c1)
        else:
            child.append(c2)
    return child


def mutate(individual: list[tuple], mutation_rate: float, rng=random) -> list[tuple]:
    mutated = []
    for (h, s, l) in individual:
        if rng.random() < mutation_rate:
            shift_h = rng.gauss(0, 30)
            shift_s = rng.gauss(0, 10)
            shift_l = rng.gauss(0, 10)
            h = (h + shift_h) % 360
            s = max(20, min(100, s + shift_s))
            l = max(20, min(85,  l + shift_l))
        mutated.append((h, s, l))
    return mutated


def run_genetic_algorithm(target_vector: np.ndarray,
                           palette_size: int = PALETTE_SIZE,
                           population_size: int = POPULATION_SIZE,
                           generations: int = GENERATIONS,
                           mutation_rate: float = MUTATION_RATE,
                           elite_size: int = ELITE_SIZE,
                           verbose: bool = True,
                           seed: int | None = None,
                           weights: FitnessWeights = DEFAULT_WEIGHTS,
                           patience: int = EARLY_STOP_PATIENCE,
                           min_delta: float = EARLY_STOP_MIN_DELTA,
                           fitness_fn=None) -> dict:
    # fitness_fn(individuo, objetivo) permite experimentos con otra utilidad (p. ej. el AG original)
    # Generador propio: misma semilla y misma entrada -> misma paleta
    rng = random.Random(seed)
    t_start = time.perf_counter()

    # Manejo de vector objetivo vacio (palabras no encontradas)
    if np.all(target_vector == 0):
        target_vector = np.ones(len(EMOTIONS)) / np.sqrt(len(EMOTIONS))
        if verbose:
            print("[GA] Vector objetivo vacio: usando distribucion uniforme")

    population = [create_individual(palette_size, rng) for _ in range(population_size)]
    fitness_history = []
    best_individual = None
    best_fit = -np.inf
    last_improvement_fit = -np.inf  # referencia para la parada temprana
    stale_generations = 0
    generations_run = 0

    for gen in range(generations):
        generations_run = gen + 1
        # Evaluar fitness
        evaluate = fitness_fn or (lambda ind, tgt: fitness(ind, tgt, weights))
        fitnesses = [evaluate(ind, target_vector) for ind in population]

        # Guardar mejor
        gen_best_idx = np.argmax(fitnesses)
        gen_best_fit = fitnesses[gen_best_idx]
        fitness_history.append(gen_best_fit)

        if gen_best_fit > best_fit:
            best_fit = gen_best_fit
            best_individual = population[gen_best_idx][:]

        # Parada temprana: sin mejora mayor a min_delta durante `patience` generaciones
        if best_fit - last_improvement_fit > min_delta:
            last_improvement_fit = best_fit
            stale_generations = 0
        else:
            stale_generations += 1
            if stale_generations >= patience:
                if verbose:
                    print(f"  Parada temprana en la generacion {gen}")
                break

        if verbose and (gen % 50 == 0 or gen == generations - 1):
            print(f"  Gen {gen:3d} | Mejor fitness: {gen_best_fit:.4f} | "f"Promedio: {np.mean(fitnesses):.4f}")

        # Elitismo: los mejores pasan directamente
        sorted_pop = sorted(range(population_size), key=lambda i: -fitnesses[i])
        new_population = [population[i][:] for i in sorted_pop[:elite_size]]

        # Completar la nueva poblacion con cruce y mutacion
        while len(new_population) < population_size:
            p1 = tournament_selection(population, fitnesses, rng=rng)
            p2 = tournament_selection(population, fitnesses, rng=rng)
            child = crossover(p1, p2, rng)
            child = mutate(child, mutation_rate, rng)
            new_population.append(child)

        population = new_population

    # Convertir la mejor paleta a HEX
    palette_hex = [hsl_to_hex(h, s, l) for h, s, l in best_individual]

    return {
        "palette_hsl": best_individual,
        "palette_hex": palette_hex,
        "best_fitness": best_fit,
        "fitness_history": fitness_history,
        "generations_run": generations_run,
        "time_ms": int((time.perf_counter() - t_start) * 1000),
    }


if __name__ == "__main__":
    from nrc_loader import load_lexicon

    lex = load_lexicon("Spanish-NRC-EmoLex.txt")
