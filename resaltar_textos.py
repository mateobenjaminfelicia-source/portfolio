"""resaltar_textos.py — agrega las marcas del resaltador a los textos del portfolio (una sola vez).

Qué hace:
  1. Lee los textos actuales de la base (Clever Cloud) y los GUARDA en respaldo_textos.json.
  2. Los reemplaza por las versiones con marcas [color]...[/color] y [nota]...[/nota].
Para deshacer:  python resaltar_textos.py --deshacer   (vuelve a poner lo del respaldo)

Usa las mismas variables del .env que la app. Se corre desde la carpeta del portfolio.
"""
import json, os, sys
import pymysql
from dotenv import load_dotenv

# (tabla, columna, columna_id, id) -> texto nuevo.  id_idioma = 1 es español.
TEXTOS = {
    ("perfil_traduccion", "sobre_mi", "id_perfil", 1):
        "Soy [dorado]cristiano[/dorado], y [dorado]mi fe da forma a todo lo que hago[/dorado].[nota]Col 3:23[/nota] "
        "Me apasionan la [verde]matemática y la tecnología[/verde] porque en ambas encuentro orden, belleza y problemas que vale la pena resolver."
        "\n\n"
        "Disfruto convertir ideas en proyectos que sirvan a otros, como el sitio de [dorado]mi iglesia, Redime[/dorado]. "
        "Trabajo con [naranja]Python, JavaScript, HTML y CSS[/naranja], y tengo experiencia en estructuras de datos, programación orientada a objetos y manejo de JSON. "
        "Desarrollé [naranja]Atlas Bíblico[/naranja], un proyecto educativo para organizar información histórica y geográfica."
        "\n\n"
        "En equipo obtuve el [amarillo]primer puesto en Odisea Matemática 2023[/amarillo].[nota]ver Reconocimientos[/nota] "
        "[celeste]Busco seguir desarrollando mis habilidades[/celeste] y aportar [verde]compromiso, curiosidad y capacidad analítica[/verde] a nuevos proyectos.",
    ("formacion_traduccion", "descripcion", "id_formacion", 2):
        "Instituto Técnico Renault · 2020–actualidad. Formación en programación con Python y JavaScript, estructuras de datos, "
        "desarrollo web, bases de datos y resolución de problemas. Título previsto al egresar: [celeste]Técnico en Programación[/celeste].",
    ("experiencia_traduccion", "descripcion", "id_experiencia", 1):
        "Soy profesor de niños y preadolescentes para [dorado]organizaciones cristianas e iglesias[/dorado].[nota]Mt 19:14[/nota] "
        "Los cuido, los escucho activamente y les comunico efectivamente de Dios. "
        "Amo [verde]condensar ideas complejas en palabras simples[/verde] y escuchar los problemas de mis alumnos.",
    ("proyecto_traduccion", "descripcion", "id_proyecto", 1):
        "Proyecto educativo para organizar información histórica y geográfica de textos bíblicos. "
        "Implementé [verde]estructuras de datos en Python[/verde] y diseñé una interfaz básica para visualizar el contenido.",
    ("proyecto_traduccion", "descripcion", "id_proyecto", 2):
        "[amarillo]Mi primer sitio publicado[/amarillo]: la página de [dorado]mi iglesia, REDIME – Comunidad de la Gracia[/dorado].",
    ("reconocimiento_traduccion", "resultado", "id_reconocimiento", 1):
        "[amarillo]Primer puesto[/amarillo] por desempeño en equipo",
}
RESPALDO = "respaldo_textos.json"


def conectar():
    load_dotenv()
    return pymysql.connect(host=os.environ["DB_HOST"], port=int(os.environ.get("DB_PORT", 3306)),
                           user=os.environ["DB_USER"], password=os.environ["DB_PASSWORD"],
                           database=os.environ["DB_NAME"], charset="utf8mb4")


def main():
    con = conectar()
    cur = con.cursor()
    if "--deshacer" in sys.argv:
        datos = json.load(open(RESPALDO, encoding="utf-8"))
        for d in datos:
            cur.execute(f"UPDATE {d['tabla']} SET {d['col']} = %s WHERE {d['id_col']} = %s AND id_idioma = 1",
                        (d["antes"], d["id"]))
        con.commit()
        print("Textos restaurados desde", RESPALDO)
        return
    if os.path.exists(RESPALDO):
        sys.exit(f"Ya existe {RESPALDO}: el script ya se corrió. Para volver atrás usá --deshacer.")
    respaldo = []
    for (tabla, col, id_col, ident), nuevo in TEXTOS.items():
        # tabla/columna salen de NUESTRO diccionario (no del usuario); los valores van con %s (sin inyección SQL)
        cur.execute(f"SELECT {col} FROM {tabla} WHERE {id_col} = %s AND id_idioma = 1", (ident,))
        fila = cur.fetchone()
        if not fila:
            print("No encontré", tabla, ident, "— lo salteo")
            continue
        respaldo.append({"tabla": tabla, "col": col, "id_col": id_col, "id": ident, "antes": fila[0]})
        cur.execute(f"UPDATE {tabla} SET {col} = %s WHERE {id_col} = %s AND id_idioma = 1", (nuevo, ident))
    json.dump(respaldo, open(RESPALDO, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    con.commit()
    print(f"Listo: {len(respaldo)} textos resaltados. Respaldo en {RESPALDO}")


if __name__ == "__main__":
    main()
