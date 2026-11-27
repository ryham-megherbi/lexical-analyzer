"""
PW2 - Lexical Analyzer using NFA (automates finis non déterministes)
Tokens : KEYWORD, IDENTIFIER, INTEGER, REAL, OPERATOR, ASSIGNMENT, SEPARATOR
Ignorés : WHITESPACE, COMMENT
Règle  : maximal munch (le plus long lexème gagne)
"""
from collections import Counter

EPS = None  # label de l'epsilon-transition


# ---------- classes de caractères ----------
def is_letter(c):     return ("a" <= c <= "z") or ("A" <= c <= "Z")
def is_digit(c):      return "0" <= c <= "9"
def is_letter_or_underscore(c): return is_letter(c) or c == "_"
def is_alnum_or_underscore(c):  return is_letter(c) or is_digit(c) or c == "_"
def is_space(c):      return c in " \t\r\n"
def not_newline(c):   return c != "\n"
def ch(x):            return lambda c: c == x          # un caractère précis


# ---------- NFA ----------
class NFA:
    def __init__(self, name):
        self.name = name
        self.n = 0                  # nombre d'états
        self.start = self.new_state()
        self.trans = {}             # état -> liste de (label, état cible)
        self.accept = {}            # état final -> type de token

    def new_state(self):
        self.n += 1
        return self.n - 1

    def add(self, src, label, dst):
        """label : EPS (None) ou fonction char -> bool"""
        self.trans.setdefault(src, []).append((label, dst))

    def set_accept(self, state, token_type):
        self.accept[state] = token_type

    def eps_closure(self, states):
        stack, closure = list(states), set(states)
        while stack:
            s = stack.pop()
            for label, t in self.trans.get(s, []):
                if label is EPS and t not in closure:
                    closure.add(t)
                    stack.append(t)
        return closure

    def step(self, states, c):
        nxt = set()
        for s in states:
            for label, t in self.trans.get(s, []):
                if label is not EPS and label(c):
                    nxt.add(t)
        return self.eps_closure(nxt)

    def longest_match(self, text, pos):
        """Simule le NFA à partir de pos (ensemble d'états courants).
        Retourne (longueur, type) du plus long préfixe accepté, ou (0, None)."""
        current = self.eps_closure({self.start})
        best_len, best_type = 0, None
        i = pos
        while current and i < len(text):
            current = self.step(current, text[i])
            i += 1
            for s in current:
                if s in self.accept:
                    best_len, best_type = i - pos, self.accept[s]
                    break
        return best_len, best_type

    def accepts(self, word):
        n, t = self.longest_match(word, 0)
        return word != "" and n == len(word), t


# ---------- construction des NFA ----------
def build_identifier():
    # q0 --(lettre|_)--> q1 ; q1 --(lettre|chiffre|_)--> q1 ; final : q1
    a = NFA("IDENTIFIER")
    q1 = a.new_state()
    a.add(a.start, is_letter_or_underscore, q1)
    a.add(q1, is_alnum_or_underscore, q1)
    a.set_accept(q1, "IDENTIFIER")
    return a


def build_number():
    # q0 -d-> q1 ; q1 -d-> q1 ; q1 -'.'-> q2 ; q2 -d-> q3 ; q3 -d-> q3
    # finals : q1 (INTEGER), q3 (REAL)
    a = NFA("NUMBER")
    q1, q2, q3 = a.new_state(), a.new_state(), a.new_state()
    a.add(a.start, is_digit, q1)
    a.add(q1, is_digit, q1)
    a.add(q1, ch("."), q2)
    a.add(q2, is_digit, q3)
    a.add(q3, is_digit, q3)
    a.set_accept(q1, "INTEGER")
    a.set_accept(q3, "REAL")
    return a


def build_operator():
    # Vrai NFA : epsilon-transitions du départ vers une branche par opérateur
    # (==, !=, <=, >=, puis + - * / < >)
    a = NFA("OPERATOR")
    for op in ["==", "!=", "<=", ">=", "+", "-", "*", "/", "<", ">"]:
        prev = a.new_state()
        a.add(a.start, EPS, prev)
        for symbol in op:
            nxt = a.new_state()
            a.add(prev, ch(symbol), nxt)
            prev = nxt
        a.set_accept(prev, "OPERATOR")
    return a


def build_assignment():
    a = NFA("ASSIGNMENT")
    q1 = a.new_state()
    a.add(a.start, ch("="), q1)
    a.set_accept(q1, "ASSIGNMENT")
    return a


def build_separator():
    a = NFA("SEPARATOR")
    q1 = a.new_state()
    for s in ";,(){}":
        a.add(a.start, ch(s), q1)
    a.set_accept(q1, "SEPARATOR")
    return a


def build_whitespace():
    a = NFA("WHITESPACE")
    q1 = a.new_state()
    a.add(a.start, is_space, q1)
    a.add(q1, is_space, q1)
    a.set_accept(q1, "WHITESPACE")
    return a


def build_comment():
    # '/' '/' puis (tout sauf \n)*
    a = NFA("COMMENT")
    q1, q2 = a.new_state(), a.new_state()
    a.add(a.start, ch("/"), q1)
    a.add(q1, ch("/"), q2)
    a.add(q2, not_newline, q2)
    a.set_accept(q2, "COMMENT")
    return a


KEYWORDS = {"if", "else", "while", "int", "float"}

# L'ordre sert uniquement à départager deux NFA qui reconnaissent la même longueur
NFAS = [
    build_comment(), build_number(), build_identifier(), build_operator(),
    build_assignment(), build_separator(), build_whitespace(),
]


# ---------- analyseur lexical ----------
def lexical_analysis(source):
    tokens, errors, stats = [], [], Counter()
    pos, line, line_start = 0, 1, 0

    while pos < len(source):
        # maximal munch : on garde le NFA qui reconnaît le plus long lexème
        best_len, best_type = 0, None
        for nfa in NFAS:
            length, ttype = nfa.longest_match(source, pos)
            if length > best_len:
                best_len, best_type = length, ttype

        column = pos - line_start + 1

        if best_len == 0:                       # aucun NFA n'accepte -> erreur
            errors.append(f"Lexical error: invalid character '{source[pos]}' "
                          f"at line {line}, column {column}")
            lexeme = source[pos]
            best_len = 1
        else:
            lexeme = source[pos:pos + best_len]
            if best_type == "IDENTIFIER" and lexeme in KEYWORDS:
                best_type = "KEYWORD"
            if best_type not in ("WHITESPACE", "COMMENT"):
                tokens.append((best_type, lexeme, line, column))
                stats[best_type] += 1

        newlines = lexeme.count("\n")
        if newlines:
            line += newlines
            line_start = pos + lexeme.rfind("\n") + 1
        pos += best_len

    return tokens, errors, stats


# ---------- affichage ----------
def analyze_and_print(source):
    print("=" * 50)
    print("Source:")
    print(source)
    print("-" * 50)
    tokens, errors, stats = lexical_analysis(source)
    print("TOKENS:")
    for t, lexeme, line, col in tokens:
        print(f"  ({t:<10}, {lexeme!r:<9}) line {line}, col {col}")
    print("ERRORS:")
    if errors:
        for e in errors:
            print("  " + e)
    else:
        print("  none")
    print("STATISTICS:")
    print(f"  Total tokens: {len(tokens)}")
    for k in sorted(stats):
        print(f"  {k}: {stats[k]}")
    print()


def show_nfas():
    for a in NFAS:
        print(f"--- NFA {a.name} : {a.n} états, q0 initial ---")
        for s in range(a.n):
            mark = f"  [final : {a.accept[s]}]" if s in a.accept else ""
            print(f"q{s}{mark}")
            for label, dst in a.trans.get(s, []):
                print(f"    --{'epsilon' if label is EPS else 'car'}--> q{dst}")
        print()


def demo():
    ident, number = NFAS[2], NFAS[1]
    print("== NFA IDENTIFIER ==")
    for w in ["total", "_value", "x2", "2value", "total!", ""]:
        print(repr(w), "->", ident.accepts(w)[0])
    print("\n== NFA NUMBER ==")
    for w in ["25", "100", "3.14", "0.5", "12.", ".5", "12a"]:
        ok, t = number.accepts(w)
        print(repr(w), "->", t if ok else None)
    print()
    tests = [
        ("Part A example", "int total = 10 + value;"),
        ("Test 1", "int x = 12;"),
        ("Test 2", "float result = 3.14 + value;"),
        ("Test 3", "if (x >= 10) {\n    x = x - 1;\n}"),
        ("Test 4", "int 2x = 10;"),
        ("Test 5", "intx = 10 @ 2;"),
        ("Exercise 4", "int x = 10; // initialize x\nfloat y = 2.5;"),
        ("Exercise 5", "a = b >= 10;\nc == d;"),
    ]
    for title, src in tests:
        print(title)
        analyze_and_print(src)


def interactive():
    print("Écrivez votre code ligne par ligne.")
    print("Ligne vide = lancer l'analyse | 'q' = retour au menu\n")
    while True:
        lines = []
        while True:
            line = input(">>> ")
            if line.strip() == "q":
                return
            if line == "":
                break
            lines.append(line)
        if lines:
            analyze_and_print("\n".join(lines))


def main():
    while True:
        print("\n===== PW2 : Lexical Analyzer (NFA) =====")
        print("1) Mode interactif (écrire du code)")
        print("2) Démo : tous les tests")
        print("3) Afficher les NFA (états et transitions)")
        print("0) Quitter")
        choice = input("Choix : ").strip()
        if choice == "1":
            interactive()
        elif choice == "2":
            demo()
        elif choice == "3":
            show_nfas()
        elif choice == "0":
            break
        else:
            print("Choix invalide.")


if __name__ == "__main__":
    main()