from SPARQLWrapper import SPARQLWrapper, N3
import rdflib
import sys

# --- CONFIGURACIÓN ---
ENDPOINT_DBPEDIA = "http://dbpedia.org/sparql"
# Define el archivo de salida para los datos de DBpedia
OUTPUT_FILE = "datos_dbpedia_guerra.ttl"

# --- CONSULTA SPARQL CONSTRUCT para extraer datos afines ---
# Busca 20 recursos de tipo 'MilitaryConflict' o relacionados con categorías de guerra, en español.

DBPEDIA_QUERY = """
    PREFIX dbo: <http://dbpedia.org/ontology/>
    PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
    PREFIX dct: <http://purl.org/dc/terms/>
    
    CONSTRUCT {
        ?conflicto a dbo:MilitaryConflict ;
                  rdfs:label ?nombre ;
                  dbo:abstract ?resumen ;
                  dct:subject ?categoria .
    }
    WHERE {
        # Busca conflictos por tipo o categoría
        { ?conflicto a dbo:MilitaryConflict . }
        UNION
        {
            ?conflicto dct:subject ?categoria .
            FILTER regex(str(?categoria), "military_conflicts|wars", "i")
        }
        
        # Obtener información básica y filtrar por idioma español
        ?conflicto rdfs:label ?nombre .
        FILTER (LANG(?nombre) = 'es')
        
        OPTIONAL {
            ?conflicto dbo:abstract ?resumen .
            FILTER (LANG(?resumen) = 'es')
        }
    }
    LIMIT 20
"""

def descargar_y_poblar():
    """Conecta a DBpedia, ejecuta la consulta CONSTRUCT y guarda el RDF."""
    print("🚀 Conectando a DBpedia y preparando consulta...")
    
    try:
        sparql = SPARQLWrapper(ENDPOINT_DBPEDIA)
        sparql.setQuery(DBPEDIA_QUERY)
        sparql.setReturnFormat(N3) # N3 es necesario para el formato CONSTRUCT
        sparql.addCustomParameter("format", "text/n3")
        sparql.addCustomParameter("timeout", "60000")
        
        print("📥 Ejecutando consulta (esto puede tardar varios segundos)...")
        results = sparql.query().convert()
        
        print("💾 Datos recibidos. Guardando en archivo...")
        
        # Usar rdflib para parsear el resultado y guardar en formato Turtle
        g = rdflib.Graph()
        g.parse(data=results.decode('utf-8'), format='n3') 

        g.serialize(destination=OUTPUT_FILE, format='turtle')
        
        print("-" * 50)
        print(f"✅ ¡Población completada!")
        print(f"Se descargaron {len(g)} triples y se guardaron en {OUTPUT_FILE}.")
        print("Recuerda cargar este archivo en Fuseki para usar los datos localmente.")
        print("-" * 50)
        
    except Exception as e:
        print("-" * 50)
        print(f"❌ Error crítico durante la descarga: {e}", file=sys.stderr) 
        print("Asegúrate de que el ENDPOINT de DBpedia esté accesible y tener conexión a Internet.")
        print("-" * 50)

if __name__ == "__main__":
    descargar_y_poblar()