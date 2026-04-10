"""
Tarea 3 - Análisis de Asociatividad y Precedencia

Se implementan 4 versiones de una gramática aritmética:

  V1: Asociatividad IZQUIERDA + Precedencia NORMAL   (estándar matemático)
  V2: Asociatividad DERECHA   + Precedencia NORMAL
  V3: Asociatividad IZQUIERDA + Precedencia INVERTIDA
  V4: Asociatividad DERECHA   + Precedencia INVERTIDA

Cada versión analiza las mismas cadenas, genera el AST,
y evalúa el resultado numérico para comparar.

══════════════════════════════════════════════════════════════
Precedencia NORMAL:    * /  se evalúan ANTES que  + -
Precedencia INVERTIDA: + -  se evalúan ANTES que  * /
══════════════════════════════════════════════════════════════
"""


# ══════════════════════════════════════════════════════
# NODO DEL AST
# ══════════════════════════════════════════════════════
class Nodo:
    """Nodo del Árbol de Sintaxis Abstracta."""

    def __init__(self, tipo, valor=None, izq=None, der=None):
        self.tipo = tipo      # "num", "op"
        self.valor = valor    # número o símbolo del operador
        self.izq = izq
        self.der = der

    def evaluar(self):
        """Evalúa el AST recursivamente y retorna el resultado numérico."""
        if self.tipo == "num":
            return float(self.valor)

        izq = self.izq.evaluar()
        der = self.der.evaluar()

        if self.valor == '+': return izq + der
        if self.valor == '-': return izq - der
        if self.valor == '*': return izq * der
        if self.valor == '/': return izq / der if der != 0 else float('inf')

        raise ValueError(f"Operador desconocido: {self.valor}")


def imprimir_ast(nodo, prefijo="", es_ultimo=True):
    """Imprime el AST de forma visual."""
    if nodo is None:
        return

    conector = "└── " if es_ultimo else "├── "

    if nodo.tipo == "num":
        print(f"{prefijo}{conector}{nodo.valor}")
    else:
        print(f"{prefijo}{conector}[{nodo.valor}]")

    nuevo_prefijo = prefijo + ("    " if es_ultimo else "│   ")

    if nodo.izq or nodo.der:
        if nodo.izq and nodo.der:
            imprimir_ast(nodo.izq, nuevo_prefijo, False)
            imprimir_ast(nodo.der, nuevo_prefijo, True)
        elif nodo.izq:
            imprimir_ast(nodo.izq, nuevo_prefijo, True)
        elif nodo.der:
            imprimir_ast(nodo.der, nuevo_prefijo, True)


def expresion_con_parentesis(nodo):
    """Genera la expresión con paréntesis explícitos que muestra el orden."""
    if nodo is None:
        return ""
    if nodo.tipo == "num":
        return str(nodo.valor)

    izq = expresion_con_parentesis(nodo.izq)
    der = expresion_con_parentesis(nodo.der)
    return f"({izq} {nodo.valor} {der})"


# ══════════════════════════════════════════════════════
# TOKENIZADOR COMÚN
# ══════════════════════════════════════════════════════
class Token:
    NUM = "num"
    OPSUMA = "opsuma"    # + -
    OPMUL = "opmul"      # * /
    PARI = "("
    PARD = ")"
    EOF = "$"

    def __init__(self, tipo, valor):
        self.tipo = tipo
        self.valor = valor

    def __repr__(self):
        return f"({self.tipo}:{self.valor})"


def tokenizar(texto):
    """Convierte una expresión en lista de tokens."""
    tokens = []
    i = 0
    texto = texto.replace(" ", "")

    while i < len(texto):
        c = texto[i]

        if c.isdigit():
            inicio = i
            while i < len(texto) and (texto[i].isdigit() or texto[i] == '.'):
                i += 1
            tokens.append(Token(Token.NUM, texto[inicio:i]))
            continue

        if c in ('+', '-'):
            tokens.append(Token(Token.OPSUMA, c))
        elif c in ('*', '/'):
            tokens.append(Token(Token.OPMUL, c))
        elif c == '(':
            tokens.append(Token(Token.PARI, '('))
        elif c == ')':
            tokens.append(Token(Token.PARD, ')'))
        else:
            raise Exception(f"Carácter no reconocido: '{c}'")
        i += 1

    tokens.append(Token(Token.EOF, "$"))
    return tokens


# ══════════════════════════════════════════════════════
# PARSER BASE
# ══════════════════════════════════════════════════════
class ParserBase:
    """Clase base con funciones comunes para todos los parsers."""

    def __init__(self, texto):
        self.tokens = tokenizar(texto)
        self.pos = 0
        self.token = self.tokens[0]

    def avanzar(self):
        self.pos += 1
        if self.pos < len(self.tokens):
            self.token = self.tokens[self.pos]

    def emparejar(self, tipo):
        if self.token.tipo == tipo:
            val = self.token.valor
            self.avanzar()
            return val
        raise SyntaxError(
            f"Se esperaba '{tipo}', se encontró '{self.token.tipo}'"
        )

    def factor(self):
        """F → num | ( E )  (común a todas las versiones)"""
        if self.token.tipo == Token.NUM:
            val = self.emparejar(Token.NUM)
            return Nodo("num", val)
        elif self.token.tipo == Token.PARI:
            self.emparejar(Token.PARI)
            nodo = self.expresion()
            self.emparejar(Token.PARD)
            return nodo
        else:
            raise SyntaxError(f"Token inesperado: '{self.token.valor}'")

    def expresion(self):
        raise NotImplementedError

    def analizar(self):
        ast = self.expresion()
        if self.token.tipo != Token.EOF:
            raise SyntaxError("Se esperaba fin de entrada")
        return ast


# ══════════════════════════════════════════════════════
# V1: IZQUIERDA + PRECEDENCIA NORMAL  (estándar)
# ══════════════════════════════════════════════════════
class V1_IzqNormal(ParserBase):
    """
    Gramática:
        E → E opsuma T | T       (izq, menor precedencia)
        T → T opmul F | F        (izq, mayor precedencia)
        F → num | ( E )

    Implementación sin recursividad izquierda (iterativa):
        E: se parsea T, luego se repite  opsuma T  por la izquierda
        T: se parsea F, luego se repite  opmul F  por la izquierda
    """

    def expresion(self):
        nodo = self.termino()
        while self.token.tipo == Token.OPSUMA:
            op = self.emparejar(Token.OPSUMA)
            der = self.termino()
            nodo = Nodo("op", op, nodo, der)  # izq se acumula
        return nodo

    def termino(self):
        nodo = self.factor()
        while self.token.tipo == Token.OPMUL:
            op = self.emparejar(Token.OPMUL)
            der = self.factor()
            nodo = Nodo("op", op, nodo, der)  # izq se acumula
        return nodo


# ══════════════════════════════════════════════════════
# V2: DERECHA + PRECEDENCIA NORMAL
# ══════════════════════════════════════════════════════
class V2_DerNormal(ParserBase):
    """
    Gramática:
        E → T opsuma E | T       (derecha, menor precedencia)
        T → F opmul T | F        (derecha, mayor precedencia)
        F → num | ( E )

    Implementación recursiva por la derecha:
        E: se parsea T, si hay opsuma se llama E recursivamente
        T: se parsea F, si hay opmul se llama T recursivamente
    """

    def expresion(self):
        nodo = self.termino()
        if self.token.tipo == Token.OPSUMA:
            op = self.emparejar(Token.OPSUMA)
            der = self.expresion()            # recursión a la DERECHA
            nodo = Nodo("op", op, nodo, der)
        return nodo

    def termino(self):
        nodo = self.factor()
        if self.token.tipo == Token.OPMUL:
            op = self.emparejar(Token.OPMUL)
            der = self.termino()              # recursión a la DERECHA
            nodo = Nodo("op", op, nodo, der)
        return nodo


# ══════════════════════════════════════════════════════
# V3: IZQUIERDA + PRECEDENCIA INVERTIDA
# ══════════════════════════════════════════════════════
class V3_IzqInvertida(ParserBase):
    """
    Gramática (precedencia invertida: + - se evalúan ANTES):
        E → E opmul T | T       (izq, menor precedencia → * /)
        T → T opsuma F | F       (izq, mayor precedencia → + -)
        F → num | ( E )

    Ahora + y - tienen MAYOR precedencia que * y /
    """

    def expresion(self):
        nodo = self.termino()
        while self.token.tipo == Token.OPMUL:   # * / ahora es nivel bajo
            op = self.emparejar(Token.OPMUL)
            der = self.termino()
            nodo = Nodo("op", op, nodo, der)
        return nodo

    def termino(self):
        nodo = self.factor()
        while self.token.tipo == Token.OPSUMA:  # + - ahora es nivel alto
            op = self.emparejar(Token.OPSUMA)
            der = self.factor()
            nodo = Nodo("op", op, nodo, der)
        return nodo


# ══════════════════════════════════════════════════════
# V4: DERECHA + PRECEDENCIA INVERTIDA
# ══════════════════════════════════════════════════════
class V4_DerInvertida(ParserBase):
    """
    Gramática (derecha + precedencia invertida):
        E → T opmul E | T       (derecha, menor precedencia → * /)
        T → F opsuma T | F       (derecha, mayor precedencia → + -)
        F → num | ( E )
    """

    def expresion(self):
        nodo = self.termino()
        if self.token.tipo == Token.OPMUL:
            op = self.emparejar(Token.OPMUL)
            der = self.expresion()
            nodo = Nodo("op", op, nodo, der)
        return nodo

    def termino(self):
        nodo = self.factor()
        if self.token.tipo == Token.OPSUMA:
            op = self.emparejar(Token.OPSUMA)
            der = self.termino()
            nodo = Nodo("op", op, nodo, der)
        return nodo


# ══════════════════════════════════════════════════════
# FUNCIÓN DE ANÁLISIS Y COMPARACIÓN
# ══════════════════════════════════════════════════════
def analizar_con_version(nombre, clase_parser, expresion):
    """Analiza una expresión con una versión específica del parser."""
    try:
        parser = clase_parser(expresion)
        ast = parser.analizar()
        resultado = ast.evaluar()
        parentizada = expresion_con_parentesis(ast)
        return ast, resultado, parentizada
    except Exception as e:
        return None, None, f"Error: {e}"


def comparar_expresion(expresion):
    """Compara las 4 versiones con la misma expresión."""

    versiones = [
        ("V1: Izq + Prec. Normal",    V1_IzqNormal,    "Estándar matemático"),
        ("V2: Der + Prec. Normal",     V2_DerNormal,    "Operadores agrupan a la derecha"),
        ("V3: Izq + Prec. Invertida",  V3_IzqInvertida, "+- se evalúan antes que */"),
        ("V4: Der + Prec. Invertida",  V4_DerInvertida, "Ambos cambios combinados"),
    ]

    sep = "═" * 65
    print(f"\n{sep}")
    print(f"  EXPRESIÓN: {expresion}")
    print(sep)

    resultados = []

    for nombre, clase, desc in versiones:
        ast, resultado, parentizada = analizar_con_version(nombre, clase, expresion)

        print(f"\n  ┌─ {nombre}")
        print(f"  │  {desc}")
        print(f"  │")

        if ast:
            # Gramática
            if "Izq" in nombre and "Normal" in nombre:
                print(f"  │  Gramática:")
                print(f"  │    E → E opsuma T | T    (izq, baja prec.)")
                print(f"  │    T → T opmul F | F     (izq, alta prec.)")
                print(f"  │    F → num | ( E )")
            elif "Der" in nombre and "Normal" in nombre:
                print(f"  │  Gramática:")
                print(f"  │    E → T opsuma E | T    (der, baja prec.)")
                print(f"  │    T → F opmul T | F     (der, alta prec.)")
                print(f"  │    F → num | ( E )")
            elif "Izq" in nombre and "Invertida" in nombre:
                print(f"  │  Gramática:")
                print(f"  │    E → E opmul T | T     (izq, baja prec. → */)")
                print(f"  │    T → T opsuma F | F    (izq, alta prec. → +-)")
                print(f"  │    F → num | ( E )")
            elif "Der" in nombre and "Invertida" in nombre:
                print(f"  │  Gramática:")
                print(f"  │    E → T opmul E | T     (der, baja prec. → */)")
                print(f"  │    T → F opsuma T | F    (der, alta prec. → +-)")
                print(f"  │    F → num | ( E )")

            print(f"  │")
            print(f"  │  Interpretación: {parentizada}")
            print(f"  │")
            print(f"  │  AST:")
            lineas_ast = []
            _capturar_ast(ast, lineas_ast)
            for linea in lineas_ast:
                print(f"  │    {linea}")

            r = int(resultado) if resultado == int(resultado) else resultado
            print(f"  │")
            print(f"  │  Resultado: {expresion} = {r}")
        else:
            print(f"  │  {parentizada}")

        print(f"  └{'─' * 50}")
        resultados.append((nombre, resultado, parentizada))

    # Tabla comparativa
    print(f"\n  RESUMEN COMPARATIVO:")
    print(f"  {'─' * 60}")
    print(f"  {'Versión':<30} {'Interpretación':<20} {'Resultado':>8}")
    print(f"  {'─' * 60}")

    for nombre, resultado, parentizada in resultados:
        r = int(resultado) if resultado and resultado == int(resultado) else resultado
        print(f"  {nombre:<30} {parentizada:<20} {str(r):>8}")

    # ¿Todos iguales?
    valores = [r[1] for r in resultados if r[1] is not None]
    if len(set(valores)) == 1:
        print(f"\n  → Todas las versiones dan el MISMO resultado: {int(valores[0])}")
    else:
        print(f"\n  → Las versiones dan resultados DIFERENTES")
        print(f"    Esto demuestra cómo asociatividad y precedencia")
        print(f"    afectan la interpretación de la misma cadena.")


def _capturar_ast(nodo, lineas, prefijo="", es_ultimo=True):
    """Captura las líneas del AST en una lista."""
    if nodo is None:
        return

    conector = "└── " if es_ultimo else "├── "
    texto = f"[{nodo.valor}]" if nodo.tipo == "op" else str(nodo.valor)
    lineas.append(f"{prefijo}{conector}{texto}")

    nuevo_prefijo = prefijo + ("    " if es_ultimo else "│   ")
    hijos = [n for n in [nodo.izq, nodo.der] if n]
    for i, hijo in enumerate(hijos):
        _capturar_ast(hijo, lineas, nuevo_prefijo, i == len(hijos) - 1)


# ══════════════════════════════════════════════════════
# PROGRAMA PRINCIPAL
# ══════════════════════════════════════════════════════
if __name__ == "__main__":

    print("\n" + "█" * 65)
    print("  TAREA 3: ANÁLISIS DE ASOCIATIVIDAD Y PRECEDENCIA")
    print("█" * 65)

    # ── Explicación de las 4 versiones ────────────────
    print("""
  Se implementan 4 versiones de la gramática aritmética:

  ┌────────────────────────────────────────────────────────────┐
  │  V1: Asociatividad IZQUIERDA + Precedencia NORMAL          │
  │      → Estándar matemático: 10-3-2 = (10-3)-2 = 5         │
  │                              2+3*4 = 2+(3*4) = 14         │
  │                                                            │
  │  V2: Asociatividad DERECHA + Precedencia NORMAL            │
  │      → Cambia agrupación: 10-3-2 = 10-(3-2) = 9           │
  │                            2+3*4 = 2+(3*4) = 14           │
  │                                                            │
  │  V3: Asociatividad IZQUIERDA + Precedencia INVERTIDA       │
  │      → +- antes que */: 10-3-2 = (10-3)-2 = 5             │
  │                          2+3*4 = (2+3)*4 = 20             │
  │                                                            │
  │  V4: Asociatividad DERECHA + Precedencia INVERTIDA         │
  │      → Ambos cambios:   10-3-2 = 10-(3-2) = 9             │
  │                          2+3*4 = (2+3)*4 = 20             │
  └────────────────────────────────────────────────────────────┘
    """)

    # ── PRUEBA 1: Demuestra efecto de ASOCIATIVIDAD ──
    print("\n" + "▓" * 65)
    print("  PRUEBA 1: Efecto de la ASOCIATIVIDAD")
    print("  Expresión con operadores del mismo nivel de precedencia")
    print("▓" * 65)

    comparar_expresion("10-3-2")

    print("""
  ANÁLISIS PRUEBA 1:
  ─────────────────
  La expresión "10-3-2" solo tiene restas (mismo nivel de precedencia),
  así que la PRECEDENCIA no afecta. Solo importa la ASOCIATIVIDAD:

  • Izquierda: (10-3)-2 = 7-2 = 5    ← correcto matemáticamente
  • Derecha:   10-(3-2) = 10-1 = 9    ← incorrecto, agrupa al revés

  V1 y V3 dan 5 (ambas son izquierda).
  V2 y V4 dan 9 (ambas son derecha).
  La precedencia no importa aquí porque solo hay un tipo de operador.
    """)

    # ── PRUEBA 2: Demuestra efecto de PRECEDENCIA ────
    print("\n" + "▓" * 65)
    print("  PRUEBA 2: Efecto de la PRECEDENCIA")
    print("  Expresión con operadores de distinto nivel")
    print("▓" * 65)

    comparar_expresion("2+3*4")

    print("""
  ANÁLISIS PRUEBA 2:
  ─────────────────
  La expresión "2+3*4" mezcla + y *, así que la PRECEDENCIA es clave:

  • Prec. normal:    2+(3*4) = 2+12 = 14   ← correcto: * antes que +
  • Prec. invertida: (2+3)*4 = 5*4  = 20   ← incorrecto: + antes que *

  V1 y V2 dan 14 (ambas tienen precedencia normal).
  V3 y V4 dan 20 (ambas tienen precedencia invertida).
  La asociatividad no importa aquí porque no hay operadores repetidos
  del mismo nivel.
    """)

    # ── PRUEBA EXTRA: Ambos efectos combinados ───────
    print("\n" + "▓" * 65)
    print("  PRUEBA EXTRA: Ambos efectos COMBINADOS")
    print("  Expresión donde asociatividad Y precedencia importan")
    print("▓" * 65)

    comparar_expresion("12-4-2*3+1")

    print("""
  ANÁLISIS PRUEBA EXTRA:
  ─────────────────────
  "12-4-2*3+1" combina operadores de ambos niveles y repetidos,
  por lo que las 4 versiones dan resultados DIFERENTES.
  Esto demuestra que asociatividad y precedencia son propiedades
  INDEPENDIENTES de la gramática que afectan la evaluación.
    """)

    # ── TABLA FINAL ──────────────────────────────────
    print("\n" + "═" * 65)
    print("  TABLA FINAL: Todos los resultados")
    print("═" * 65)

    expresiones = ["10-3-2", "2+3*4", "12-4-2*3+1"]
    versiones = [
        ("V1: Izq+Normal",  V1_IzqNormal),
        ("V2: Der+Normal",  V2_DerNormal),
        ("V3: Izq+Invert",  V3_IzqInvertida),
        ("V4: Der+Invert",  V4_DerInvertida),
    ]

    print(f"\n  {'Expresión':<16}", end="")
    for nombre, _ in versiones:
        print(f" {nombre:<16}", end="")
    print()
    print(f"  {'─'*16}", end="")
    for _ in versiones:
        print(f" {'─'*16}", end="")
    print()

    for expr in expresiones:
        print(f"  {expr:<16}", end="")
        for _, clase in versiones:
            _, resultado, _ = analizar_con_version("", clase, expr)
            r = int(resultado) if resultado == int(resultado) else resultado
            print(f" {str(r):<16}", end="")
        print()

    print(f"""
  ═══════════════════════════════════════════════════════════════
  CONCLUSIÓN:
  ═══════════════════════════════════════════════════════════════

  • La ASOCIATIVIDAD define cómo se agrupan operadores del MISMO
    nivel de precedencia: izquierda agrupa de izq. a der.,
    derecha agrupa de der. a izq.

  • La PRECEDENCIA define qué operadores se evalúan PRIMERO
    cuando hay operadores de distintos niveles.

  • En la gramática, la ASOCIATIVIDAD se refleja con recursividad:
    - Izquierda: E → E op T  (recursión a la izquierda)
    - Derecha:   E → T op E  (recursión a la derecha)

  • La PRECEDENCIA se refleja con niveles de no terminales:
    - Mayor precedencia = nivel más profundo en la gramática
    - Menor precedencia = nivel más alto (cerca del símbolo inicial)

  • V1 (izquierda + normal) es el estándar matemático y el que
    usan la mayoría de lenguajes de programación.
  ═══════════════════════════════════════════════════════════════
    """)