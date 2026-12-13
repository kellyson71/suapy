"""Execute com suapy[excel] para gerar uma planilha local sem usar credenciais."""

from suapy import para_excel

disciplinas = [
    ("Algoritmos", 90, 4, 9.2),
    ("Banco de Dados", 60, 2, 8.7),
    ("Redes de Computadores", 60, 0, 9.5),
    ("Engenharia de Software", 90, 6, 8.4),
    ("Programação Web", 60, 2, 9.1),
]
boletim = [
    {"Disciplina": nome, "Horas": horas, "Faltas": faltas, "Média": media}
    for nome, horas, faltas, media in disciplinas
]

if __name__ == "__main__":
    para_excel(boletim, "boletim-demo.xlsx")
