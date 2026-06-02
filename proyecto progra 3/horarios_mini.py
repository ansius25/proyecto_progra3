import json
import random
from collections import defaultdict
from minizinc import Model, Solver, Instance

# ==========================================
# CARGAR JSON
# ==========================================

with open("materias.json", "r", encoding="utf-8") as f:
    materias = json.load(f)

# ==========================================
# MENÚ SEMESTRES
# ==========================================

semestres = sorted({m["semestre"] for m in materias})

print("\nSEMESTRES DISPONIBLES\n")

print("  ".join(f"[{s}]" for s in semestres))

semestre = int(input("\nSeleccione semestre: "))

materias_semestre = [
    m for m in materias
    if m["semestre"] == semestre
]

# ==========================================
# VALIDAR HORAS
# ==========================================

total_creditos = sum(m["creditos"] for m in materias_semestre)

if total_creditos <= 23:
    print(
        f"\nADVERTENCIA: el semestre tiene "
        f"{total_creditos} horas semanales."
    )

# ==========================================
# CREAR SESIONES INTERNAS
# ==========================================

sesiones = []
materia_ids = {}

for idx, materia in enumerate(materias_semestre):

    materia_ids[materia["id"]] = idx + 1

    for _ in range(materia["creditos"]):

        sesiones.append(
            materia_ids[materia["id"]]
        )

N = len(sesiones)

# ==========================================
# MODELO MINIZINC
# ==========================================

modelo = Model()

modelo.add_string("""
int: N;
int: NUM_SALONES;

set of int: SESIONES = 1..N;
set of int: DIAS = 1..5;
set of int: BLOQUES = 1..5;

array[SESIONES] of int: materia;

array[SESIONES] of var DIAS: dia;
array[SESIONES] of var BLOQUES: bloque;

% No pueden existir dos clases
% al mismo tiempo

constraint
forall(i,j in SESIONES where i < j)(
    not(
        dia[i] = dia[j]
        /\\
        bloque[i] = bloque[j]
    )
);

% Una materia no puede repetirse
% el mismo día

constraint
forall(i,j in SESIONES where i < j)(
    materia[i] = materia[j]
    ->
    dia[i] != dia[j]
);

solve satisfy;
""")

solver = Solver.lookup("gecode")

inst = Instance(solver, modelo)

inst["N"] = N
inst["NUM_SALONES"] = 100
inst["materia"] = sesiones

resultado = inst.solve()

# ==========================================
# SALONES ALEATORIOS
# ==========================================

salones = list(range(1, 101))
random.shuffle(salones)

# ==========================================
# MAPEO
# ==========================================

id_a_materia = {}

for m in materias_semestre:
    id_a_materia[materia_ids[m["id"]]] = m

# ==========================================
# HORARIO FINAL
# ==========================================

horario = []

for i in range(N):

    horario.append({
        "dia": resultado["dia"][i],
        "bloque": resultado["bloque"][i],
        "salon": salones[i % 100],
        "materia": id_a_materia[sesiones[i]]
    })

horario.sort(
    key=lambda x: (
        x["dia"],
        x["bloque"]
    )
)

dias = {
    1: "Lunes",
    2: "Martes",
    3: "Miércoles",
    4: "Jueves",
    5: "Viernes"
}

bloques = {
    1: "6:30 PM - 7:20 PM",
    2: "7:20 PM - 8:10 PM",
    3: "8:10 PM - 9:00 PM",
    4: "9:00 PM - 9:50 PM",
    5: "9:50 PM - 10:40 PM"
}

print("\n")
print("=" * 140)
print(f"HORARIO SEMESTRE {semestre}")
print("=" * 140)

for h in horario:

    print(
        f"{dias[h['dia']]:10} | "
        f"{bloques[h['bloque']]:20} | "
        f"Salón {h['salon']:3} | "
        f"{h['materia']['id']:8} | "
        f"{h['materia']['nombre']:40}"
    )