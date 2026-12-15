# Genera tablero.tex: el nivel 14 como TikZ (dos colores) y como ASCII.
import sys
B = ["..*..#**", "#|#G##**", "...#.#|#", "*..*#...", ".#|#.#Ob",
     "#.Rb#*..", "...#*...", "#D#.##R#", "b..b.|..", "#..R.##k", "###@####"]
out = ["% Generado a partir de Level.render del nivel 14 (no editar a mano).",
       "\\newcommand{\\tablero}{%"]
H = len(B)
for r, row in enumerate(B):
    for c, ch in enumerate(row):
        x, y = c + .5, H - r - .5
        if ch == "#":
            out.append(f"\\fill[wallc] ({c+.04},{H-r-.96}) rectangle ({c+.96},{H-r-.04});")
            continue
        out.append(f"\\draw[floorc,fill=paper] ({c+.04},{H-r-.96}) rectangle ({c+.96},{H-r-.04});")
        if ch == "*":
            out.append(f"\\fill[ink,rotate around={{45:({x},{y})}}] ({x-.2},{y-.2}) rectangle ({x+.2},{y+.2});")
        elif ch == "R":
            out.append(f"\\fill[inksoft] ({x},{y}) circle (.31);")
        elif ch == "O":
            out.append(f"\\fill[ink] ({x-.32},{y-.32}) rectangle ({x+.32},{y+.32});")
        elif ch == "b":
            out.append(f"\\fill[ink] ({x-.27},{y+.18}) -- ({x+.27},{y+.18}) -- ({x},{y-.25}) -- cycle;")
        elif ch == "|":
            out.append(f"\\fill[ink] ({x-.38},{y-.08}) rectangle ({x+.38},{y+.08});")
        elif ch == "D":
            out.append(f"\\draw[ink,line width=1.1pt] ({x-.3},{y-.3}) rectangle ({x+.3},{y+.3});"
                       f"\\fill[ink] ({x},{y+.06}) circle (.07);")
        elif ch in "kG":
            out.append(f"\\node[ink,font=\\mono\\bfseries] at ({x},{y}) {{{ch}}};")
        elif ch == "@":
            out.append(f"\\draw[ink,line width=1.3pt,fill=paper] ({x},{y}) circle (.27);"
                       f"\\fill[ink] ({x},{y}) circle (.09);")
out.append("}")
esc = lambda s: s.replace("#", "\\#")
out.append("\\newcommand{\\asciiboard}{" + "\\\\\n".join(esc(r) for r in B) + "}")
open(sys.argv[1], "w").write("\n".join(out) + "\n")
