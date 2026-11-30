# consultar.py
# Muestra los históricos guardados en SQLite.
# Uso:  python consultar.py [lecturas|horas|excursiones|eventos|comandos]
import sys

import db

REPORTES = {
    "lecturas": ("Últimas lecturas", db.ultimas_lecturas),
    "horas": ("Resumen de temperatura por hora", db.resumen_por_hora),
    "excursiones": ("Lecturas fuera de 2-8 °C", db.excursiones),
    "eventos": ("Últimos eventos", db.ultimos_eventos),
    "comandos": ("Últimos comandos enviados", db.ultimos_comandos),
}


def imprimir_tabla(titulo, filas):
    print("\n=== {} ===".format(titulo))
    if not filas:
        print("(sin datos)")
        return
    columnas = filas[0].keys()
    print(" | ".join(columnas))
    for fila in filas:
        print(" | ".join(str(fila[c]) for c in columnas))


if __name__ == "__main__":
    elegidos = sys.argv[1:] or list(REPORTES)
    conexion = db.conectar()
    db.inicializar(conexion)
    for nombre in elegidos:
        if nombre not in REPORTES:
            print("Reporte desconocido:", nombre, "| opciones:", ", ".join(REPORTES))
            continue
        titulo, funcion = REPORTES[nombre]
        imprimir_tabla(titulo, funcion(conexion))
    conexion.close()
