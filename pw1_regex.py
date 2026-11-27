"""
PW1 - Lexical Analyzer using Regular Expressions
Tokens : KEYWORD, IDENTIFIER, INTEGER, REAL, OPERATOR, ASSIGNMENT, SEPARATOR
Ignorés : WHITESPACE, COMMENT
"""
import re
from collections import Counter

# L'ORDRE COMPTE : Python prend la première alternative qui réussit (pas la plus longue)
TOKEN_SPEC = [
    ("COMMENT",    r"//[^\n]*"),               # avant OPERATOR ('/')
    ("REAL",       r"\d+\.\d+"),               # avant INTEGER
    ("INTEGER",    r"\d+"),
    ("IDENTIFIER", r"[A-Za-z_][A-Za-z0-9_]*"),
    ("OPERATOR",   r"==|!=|<=|>=|[+\-*/<>]"),  # avant ASSIGNMENT ('==' avant '=')
    ("ASSIGNMENT", r"="),
    ("SEPARATOR",  r"[;,(){}]"),
    ("NEWLINE",    r"\n"),
    ("WHITESPACE", r"[ \t\r]+"),
    ("MISMATCH",   r"."),                      # tout le reste = erreur lexicale
]
KEYWORDS = {"if", "else", "while", "int", "float"}
MASTER = re.compile("|".join(f"(?P<{n}>{p})" for n, p in TOKEN_SPEC))


def lexical_analysis(source):
    tokens, errors, stats = [], [], Counter()
    line, line_start = 1, 0

    for m in MASTER.finditer(source):
        kind, lexeme = m.lastgroup, m.group()
        column = m.start() - line_start + 1

        if kind == "NEWLINE":
            line += 1
            line_start = m.end()
        elif kind in ("WHITESPACE", "COMMENT"):
            continue
        elif kind == "MISMATCH":
            errors.append(f"Lexical error: invalid character '{lexeme}' "
                          f"at line {line}, column {column}")
        else:
            if kind == "IDENTIFIER" and lexeme in KEYWORDS:
                kind = "KEYWORD"
            tokens.append((kind, lexeme, line, column))
            stats[kind] += 1
    return tokens, errors, stats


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


def show_regex():
    print("Expressions régulières utilisées :")
    for name, pattern in TOKEN_SPEC:
        print(f"  {name:<11} : {pattern}")
    print()


def demo():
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
        print("\n===== PW1 : Lexical Analyzer (Regular Expressions) =====")
        print("1) Mode interactif (écrire du code)")
        print("2) Démo : tous les tests")
        print("3) Afficher les expressions régulières")
        print("0) Quitter")
        choice = input("Choix : ").strip()
        if choice == "1":
            interactive()
        elif choice == "2":
            demo()
        elif choice == "3":
            show_regex()
        elif choice == "0":
            break
        else:
            print("Choix invalide.")


if __name__ == "__main__":
    main()