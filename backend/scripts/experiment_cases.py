"""30 conjuntos de palabras para los experimentos (spec 008 §Casos): 6 categorias x 5."""

CASES = {
    "emocion_fuerte": [["terror", "oscuridad"], ["alegria", "fiesta"], ["ira", "venganza"],
                       ["tristeza", "soledad"], ["amor", "ternura"]],
    "dominio_software": [["banco", "finanzas"], ["hospital", "citas"], ["escuela", "aprendizaje"],
                         ["tienda", "compras"], ["transporte", "logistica"]],
    "abstractas": [["sistema", "gestion"], ["datos", "analisis"], ["proceso", "modulo"],
                   ["informacion", "registro"], ["reporte", "indicador"]],
    "fuera_del_lexico": [["sostenible", "minimalista"], ["gamer", "streaming"], ["fintech", "startup"],
                         ["ecologico", "vegano"], ["criptomoneda", "blockchain"]],
    "contradictorias": [["calma", "peligro"], ["alegria", "muerte"], ["paz", "guerra"],
                        ["miedo", "diversion"], ["lujo", "economico"]],
    "ruido": [["alegrai", "fiesata"], ["happy", "party"], ["sad", "dark"],
              ["bancoo", "finansas"], ["saludd", "hospitl"]],
}


def all_cases() -> list[tuple]:
    """Lista plana de (id, categoria, palabras)."""
    return [(f"{cat}-{i + 1}", cat, words) for cat, group in CASES.items()
            for i, words in enumerate(group)]
