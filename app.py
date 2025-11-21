from flask import Flask, render_template, request, jsonify
from SPARQLWrapper import SPARQLWrapper, JSON
import re

app = Flask(__name__)

# --- CONFIGURACIÓN ---
ENDPOINT_FUSEKI = "http://localhost:3030/guerra/query"
ENDPOINT_DBPEDIA = "http://dbpedia.org/sparql"
ENDPOINT_WIKIDATA = "https://query.wikidata.org/sparql"
ONTOLOGY_PREFIX = "http://www.semanticweb.org/rodri/ontologies/2025/8/Guerra02#"

# --- FUNCIONES SPARQL ---

def ejecutar_consulta(query, source='offline'):
    """Función genérica para correr cualquier consulta SPARQL, eligiendo la fuente."""
    
    # 1. Determinar URL
    if source in ('dbpedia_online', 'online', 'online_dbpedia'):
        url = ENDPOINT_DBPEDIA
        is_online = True
    elif source in ('wikidata_online', 'online_wikidata'):
        url = ENDPOINT_WIKIDATA
        is_online = True
    else: # 'offline' (Fuseki local)
        url = ENDPOINT_FUSEKI
        is_online = False

    try:
        sparql = SPARQLWrapper(url)
        sparql.setTimeout(60)
        sparql.setQuery(query)
        sparql.setReturnFormat(JSON)

        # 2. Configuración para endpoints online (DBpedia y Wikidata)
        if is_online:
            # Requerido por DBpedia y Wikidata para identificación y formato
            sparql.addCustomParameter("format", "json")
            sparql.addCustomHttpHeader("User-Agent", "MiBuscadorGuerra/1.0 (contacto@example.com)")
            
            if url == ENDPOINT_DBPEDIA:
                # DBpedia puede ser lenta y el timeout ayuda
                sparql.addCustomParameter("timeout", "30000") # 30 segundos
        
        # 3. Ejecución y extracción de bindings
        results = sparql.query().convert()
        return results["results"]["bindings"] # <-- Asegura que siempre devolvemos la lista de resultados
        
    except Exception as e:
        # 4. Manejo de errores
        print(f"Error al ejecutar consulta en {source} ({url}): {e}")
        return [] # Devuelve una lista vacía en caso de fallo


def buscar_instancias_de_clase(nombre_clase):
    """Devuelve todas las instancias de una clase dada (Offline)."""
    query = f"""
        PREFIX ont: <{ONTOLOGY_PREFIX}>
        SELECT ?sujeto ?nombre
        WHERE {{
            ?sujeto a ont:{nombre_clase} .
            OPTIONAL {{
                {{ ?sujeto ont:Nombre ?nombre . }}
                UNION
                {{ ?sujeto ont:PaisNombre ?nombre . }}
            }}
        }}
    """
    return ejecutar_consulta(query, source='offline')

def buscar_uri_por_nombre(termino_nombre):
    """Busca un individuo por su nombre exacto (Offline)."""
    query = f"""
        PREFIX ont: <{ONTOLOGY_PREFIX}>
        SELECT ?sujeto
        WHERE {{
            ?sujeto ont:Nombre ?nombre .
            FILTER(LCASE(str(?nombre)) = LCASE("{termino_nombre}"))
        }}
        LIMIT 1
    """
    return ejecutar_consulta(query, source='offline')

def generar_reporte_de_individuo(uri_individuo):
    """Devuelve todo lo que sabemos sobre un individuo (Offline)."""
    query = f"""
        PREFIX ont: <{ONTOLOGY_PREFIX}>
        SELECT ?propiedad_uri ?valor
        WHERE {{
            <{uri_individuo}> ?propiedad_uri ?valor .
            OPTIONAL {{ ?valor ont:Nombre ?nombre_valor . }}
            FILTER(?propiedad_uri != <http://www.w3.org/1999/02/22-rdf-syntax-ns#type>)
        }}
    """
    resultados = ejecutar_consulta(query, source='offline')
    
    # Formateo de resultados para la tabla
    resultados_formateados = []
    for res in resultados:
        prop_limpia = res['propiedad_uri']['value'].split('#')[-1]
        
        if res['valor']['type'] == 'uri':
            # Si el valor es una URI, mostramos solo la última parte
            val_limpio = res['valor']['value'].split('#')[-1]
        else:
            val_limpio = res['valor']['value']
            
        # Limitar longitud para mejor visualización
        if len(val_limpio) > 100:
            val_limpio = val_limpio[:100] + "..."
            
        resultados_formateados.append({
            'sujeto': {'value': prop_limpia, 'type': 'literal'},
            'nombre': {'value': val_limpio, 'type': 'literal'}
        })
    return resultados_formateados

def buscar_por_palabra_clave(termino):
    """Busca por palabra clave en la propiedad 'Nombre' (Offline)."""
    query = f"""
        PREFIX ont: <{ONTOLOGY_PREFIX}>
        PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
        SELECT ?sujeto ?nombre
        WHERE {{
          {{ ?sujeto ont:Nombre ?nombre . }}
          UNION
          {{ ?sujeto rdfs:label ?nombre . }}
          FILTER(CONTAINS(LCASE(str(?nombre)), LCASE("{termino}")))
        }}
        LIMIT 20
    """
    return ejecutar_consulta(query, source='offline')

def buscar_ideologia_de_pais(nombre_pais_buscado):
    """Busca la ideología asociada a un país (Offline)."""
    # Lógica de búsqueda simplificada para el reporte
    query = f"""
        PREFIX ont: <{ONTOLOGY_PREFIX}>
        SELECT DISTINCT ?sujeto ?nombre
        WHERE {{
            ?uri_pais a ont:Pais .
            {{ ?uri_pais ont:Nombre ?nombrePais . }}
            UNION
            {{ ?uri_pais ont:PaisNombre ?nombrePais . }}
            FILTER(CONTAINS(LCASE(str(?nombrePais)), LCASE("{nombre_pais_buscado}")))
            ?uri_pais ont:Tiene ?sujeto .
            ?sujeto ont:Nombre ?nombre .
        }}
    """
    
    resultados = ejecutar_consulta(query, source='offline')
    resultados_formateados = []
    for res in resultados:
        resultados_formateados.append({
            'sujeto': {'value': "Ideología", 'type': 'literal'}, 
            'nombre': {'value': res['nombre']['value'], 'type': 'literal'}
        })
    return resultados_formateados

def buscar_dbpedia(termino):
    """Busca un recurso en DBpedia por el término usando rdfs:label (Online)."""
    print(f"Buscando en DBpedia: {termino}")
    query = f"""
        PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
        PREFIX dbo: <http://dbpedia.org/ontology/>
        SELECT DISTINCT ?sujeto ?nombre ?abstract
        WHERE {{
            ?sujeto rdfs:label ?nombre .
            FILTER (LANG(?nombre) = 'es') .
            FILTER regex(str(?nombre), "{termino}", "i") .
            OPTIONAL {{ ?sujeto dbo:abstract ?abstract . 
                       FILTER (LANG(?abstract) = 'es') }}
        }}
        LIMIT 10
    """
    resultados = ejecutar_consulta(query, source='online')
    
    datos_formateados = []
    for res in resultados:
        # Columna 1: Nombre de la entidad (rdfs:label)
        nombre = res.get('nombre', {}).get('value', 'N/A')
        # Columna 2: Resumen o URI
        resumen = res.get('abstract', {}).get('value', 'URI: ' + res['sujeto']['value'])
        
        # Limitar longitud para la tabla
        resumen = resumen[:100] + "..." if len(resumen) > 100 else resumen

        datos_formateados.append({
            'sujeto': {'value': nombre, 'type': 'literal'}, 
            'nombre': {'value': resumen, 'type': 'literal'}
        })
    return datos_formateados

def buscar_wikidata(termino):
    """Busca un recurso en Wikidata por el término y lo formatea para la tabla."""
    print(f"Buscando en Wikidata: {termino}")
    query = f"""
    PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
    SELECT DISTINCT ?sujeto (?label AS ?nombre) WHERE {{ 
      ?sujeto rdfs:label ?label .
      FILTER(LANG(?label)='es' && regex(str(?label), "{termino}", "i"))
    }}
    LIMIT 10
    """
    
    resultados = ejecutar_consulta(query, source='wikidata_online')
    
    datos_formateados = []
    for res in resultados:
        # Columna 1: Nombre (etiqueta)
        nombre_label = res.get('nombre', {}).get('value', 'N/A')
        # Columna 2: URI/Q-ID de Wikidata
        sujeto_uri = res.get('sujeto', {}).get('value', '--- Sin URI ---')
        
        # Formatear la URI para que solo muestre el Q-ID
        if sujeto_uri.startswith('http'):
            sujeto_uri = sujeto_uri.split('/')[-1]

        datos_formateados.append({
            # Usamos 'sujeto' para el nombre principal y 'nombre' para la URI,
            # manteniendo el formato que espera la función 'buscar'.
            'sujeto': {'value': nombre_label, 'type': 'literal'}, 
            'nombre': {'value': f"ID: {sujeto_uri}", 'type': 'literal'} 
        })
        
    return datos_formateados

def realizar_busqueda_inteligente(termino):
    """Router de búsquedas - decide qué tipo de búsqueda hacer (Offline/Online)."""
    termino_lower = termino.lower().strip()

    # --- REGLA 1: BÚSQUEDA ONLINE ---
    patron_dbpedia = re.search(r"^online\s+dbpedia\s+(.*)", termino_lower)
    patron_wikidata = re.search(r"^online\s+wikidata\s+(.*)", termino_lower)
    patron_online_defecto = re.search(r"^online\s+(.*)", termino_lower) # Para 'online [término]'

    if patron_dbpedia:
        termino_busqueda = patron_dbpedia.group(1).strip()
        return buscar_dbpedia(termino_busqueda), "dbpedia_online"

    if patron_wikidata:
        termino_busqueda = patron_wikidata.group(1).strip()
        return buscar_wikidata(termino_busqueda), "wikidata_online"

    if patron_online_defecto:
        # Por defecto, si dice solo 'online', va a DBpedia (o donde tú decidas)
        termino_busqueda = patron_online_defecto.group(1).strip()
        return buscar_dbpedia(termino_busqueda), "dbpedia_online"
    
    # --- REGLA 2: BÚSQUEDA OFFLINE (Fuseki) ---

    # Ideología de un país
    patron_ideologia = re.search(r"ideologia de.? (.*)", termino_lower)
    if patron_ideologia:
        nombre_pais = patron_ideologia.group(1).strip()
        return buscar_ideologia_de_pais(nombre_pais), "ideologia"
    
    # Listar clases
    mapa_clases = {
        "pais": "Pais", "paises": "Pais",
        "guerra": "Guerra", "guerras": "Guerra",
        "actor": "Actor", "actores": "Actor",
        "ideologia": "Ideologia", "ideologias": "Ideologia",
    }
    
    if termino_lower in mapa_clases:
        return buscar_instancias_de_clase(mapa_clases[termino_lower]), "clase"
    
    # Reporte de individuo
    uri_encontrada = buscar_uri_por_nombre(termino)
    if uri_encontrada:
        return generar_reporte_de_individuo(uri_encontrada), "individuo"
    
    # Búsqueda por palabra clave (Offline por defecto)
    return buscar_por_palabra_clave(termino), "keyword_offline"

# --- RUTAS WEB ---

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/buscar', methods=['POST'])
def buscar():
    termino = request.json.get('termino', '')
    if not termino:
        return jsonify({'resultados': [], 'tipo': 'empty'})
    
    resultados, tipo = realizar_busqueda_inteligente(termino)
    
    # Formatear resultados para la interfaz
    datos_formateados = []
    for res in resultados:
        col1 = res.get('sujeto', {}).get('value', 'N/A')
        col2 = res.get('nombre', {}).get('value', '--- Sin Valor ---')
        
        # Limpieza de URI si no es una búsqueda DBpedia (que ya limpia el abstract)
        if tipo != "dbpedia_online":
            if col1.startswith('http'):
                col1 = col1.split('#')[-1]
            if isinstance(col2, str) and col2.startswith('http'):
                col2 = col2.split('#')[-1]
            
        datos_formateados.append({'col2': col1, 'col1': col2})
    
    return jsonify({'resultados': datos_formateados, 'tipo': tipo})

if __name__ == '__main__':
    print("🚀 Servidor iniciado en http://localhost:5000")
    print("📊 Asegúrate de que Apache Fuseki esté corriendo en el puerto 3030")
    print("\n🌐 Búsqueda Online con DBpedia se activa usando el prefijo 'online [término]'")
    app.run(debug=True, port=5000)