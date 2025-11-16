from SPARQLWrapper import SPARQLWrapper, JSON

# 1. Apunta a tu endpoint de CONSULTA (query) en Fuseki
#    (Nota: es /mi_ontologia/query o /mi_ontologia/sparql)
endpoint_url = "http://localhost:3030/guerra/query"

# 2. Esta es la consulta SPARQL:
#    "Selecciona todas las ?cosas que son una clase (owl:Class)"
query = """
    PREFIX owl: <http://www.w3.org/2002/07/owl#>
    SELECT ?clase
    WHERE {
      ?clase a owl:Class .
    }
    LIMIT 10
"""

# 3. Configura el SPARQLWrapper
sparql = SPARQLWrapper(endpoint_url)
sparql.setQuery(query)
sparql.setReturnFormat(JSON)

# 4. Ejecuta la consulta y muestra los resultados
try:
    results = sparql.query().convert()
    print("¡Conexión exitosa! Estas son algunas clases de tu ontología:")

    for result in results["results"]["bindings"]:
        print(result["clase"]["value"])

except Exception as e:
    print(f"Error al conectar con Fuseki: {e}")