import re
import unicodedata

# Lista de raíces y palabras prohibidas (en minúsculas y sin acentos)
PALABRAS_PROHIBIDAS = [
    'pene', 'verga', 'vergas', 'puto', 'puta', 'putos', 'putas',
    'pendejo', 'pendeja', 'pendejos', 'pendejas',
    'cabron', 'cabrona', 'chinga', 'chingar', 'chingada', 'chingado',
    'culero', 'culera', 'culo', 'mamar', 'mamada', 'mamadas',
    'vergaso', 'vergazo', 'joto', 'jotos', 'marica', 'maricon',
    'panocha', 'vagina', 'pitote', 'pito', 'mierda', 'caca',
    'zorra', 'perra', 'bastardo', 'imbecil', 'idiota', 'estupido',
    'naco', 'naca', 'ano', 'nalgas', 'cojer', 'coger', 'follar','ctm','alv','hdtpm'
]

# Mapa de números y símbolos que la gente usa para disfrazar letras
MAPA_LEET = {
    '0': 'o',
    '1': 'i',
    '!': 'i',
    '|': 'i',
    '3': 'e',
    '4': 'a',
    '@': 'a',
    '5': 's',
    '$': 's',
    '7': 't',
    '8': 'b',
    '9': 'g'
}

def normalizar_texto(texto):
    """Convierte 'P3.n.3!!' o 'V4rg4' en 'pene' y 'varga' para analizarlo."""
    # 1. Pasar a minúsculas
    texto = texto.lower()

    # 2. Quitar acentos (á -> a, ü -> u, ñ -> n)
    texto = ''.join(
        c for c in unicodedata.normalize('NFD', texto)
        if unicodedata.category(c) != 'Mn'
    )

    # 3. Reemplazar números y símbolos por sus letras equivalentes
    texto_sin_leet = ''.join(MAPA_LEET.get(c, c) for c in texto)

    # 4. Dejar solo letras y espacios (elimina puntos, guiones, asteriscos: p.u.t.o -> puto)
    solo_letras = re.sub(r'[^a-z\s]', '', texto_sin_leet)

    # 5. Colapsar letras repetidas en exceso (ej. 'puuuuto' -> 'puto', 'peeeene' -> 'pene')
    sin_repetidas = re.sub(r'(.)\1{2,}', r'\1', solo_letras)

    return sin_repetidas

def contiene_groserias(texto):
    """Devuelve True si detecta alguna palabra prohibida o disfrazada."""
    if not texto:
        return False

    texto_limpio = normalizar_texto(texto)

    # Versión sin espacios por si escriben "p e n e" o "v e r g a"
    texto_junto = texto_limpio.replace(' ', '')

    for palabra in PALABRAS_PROHIBIDAS:
        # Busca la palabra completa respetando límites (\b) en el texto normalizado
        if re.search(rf'\b{re.escape(palabra)}\b', texto_limpio):
            return True

        # Para palabras de 4+ letras, revisa también si la escribieron separada con espacios ("v e r g a")
        if len(palabra) >= 4 and palabra in texto_junto:
            # Evitamos falsos positivos comunes en español
            falsos_positivos = ['computadora', 'computacion', 'disputar', 'reputacion', 'diputado', 'amputar', 'ano', 'panoche']
            if not any(fp in texto_limpio for fp in falsos_positivos):
                return True

    return False