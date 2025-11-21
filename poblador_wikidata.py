from SPARQLWrapper import SPARQLWrapper, TURTLE
import os

# Endpoint de Wikidata
ENDPOINT_WIKIDATA = "https://query.wikidata.org/sparql"

# Archivo de salida
ARCHIVO_SALIDA = "datos_wikidata_guerra.ttl"

# Términos clave que quieres traer desde Wikidata
# Puedes ampliar esta lista
terminos = [
    "guerra",
    "batalla",
    "soldado",
    "conflicto",
    "revolución",
    "militar",
    "armamento"
]

def construir_query_construct(termino):
    """
    Construye una consulta CONSTRUCT mínima para traer triples relevantes 
    sobre entidades cuyo label en español contiene <termino>.
    """
    return f"""
    PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
    PREFIX schema: <http://schema.org/>
    PREFIX wd: <http://www.wikidata.org/entity/>
    PREFIX wdt: <http://www.wikidata.org/prop/direct/>

    CONSTRUCT {{
      ?item rdfs:label ?label .
      ?item wdt:P31 ?instanciaDe .
      ?item wdt:P279 ?subclaseDe .
    }} WHERE {{
      ?item rdfs:label ?label .
      FILTER(LANG(?label) = "es") .
      FILTER(regex(str(?label), "{termino}", "i")) .

      OPTIONAL {{ ?item wdt:P31 ?instanciaDe }}
      OPTIONAL {{ ?item wdt:P279 ?subclaseDe }}
    }}
    LIMIT 200
    """

def ejecutar_construct(query):
    """Ejecuta un CONSTRUCT en Wikidata y devuelve datos Turtle."""
    sparql = SPARQLWrapper(ENDPOINT_WIKIDATA)
    sparql.setQuery(query)
    sparql.setReturnFormat(TURTLE)

    # Evita bloqueo por falta de User-Agent
    sparql.addCustomHttpHeader("User-Agent", "MiBuscadorGuerra/1.0 (contacto@example.com)")

    return sparql.query().convert().decode("utf-8")

def main():
    if os.path.exists(ARCHIVO_SALIDA):
        os.remove(ARCHIVO_SALIDA)

    print("Iniciando extracción desde Wikidata...\n")

    with open(ARCHIVO_SALIDA, "a", encoding="utf-8") as f:
        for termino in terminos:
            print(f" - Extrayendo datos para: {termino}")

            query = construir_query_construct(termino)
            resultado = ejecutar_construct(query)

            f.write("\n\n# -----------------------\n")
            f.write(f"# DATOS PARA: {termino}\n")
            f.write("# -----------------------\n\n")
            f.write(resultado)

    print("\n✓ Archivo generado:", ARCHIVO_SALIDA)


if __name__ == "__main__":
    main()
