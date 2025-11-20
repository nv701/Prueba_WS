from flask import Flask, render_template, request, jsonify
from SPARQLWrapper import SPARQLWrapper, JSON
import re

app = Flask(__name__)

# --- CONFIGURACIÓN ---
ENDPOINT_URL = "http://localhost:3030/guerra/query"
ONTOLOGY_PREFIX = "http://www.semanticweb.org/rodri/ontologies/2025/8/Guerra02#"

# --- FUNCIONES SPARQL (Misma lógica del código original) ---

def ejecutar_consulta(query):
    """Función genérica para correr cualquier consulta SPARQL."""
    try:
        sparql = SPARQLWrapper(ENDPOINT_URL)
        sparql.setQuery(query)
        sparql.setReturnFormat(JSON)
        results = sparql.query().convert()
        return results["results"]["bindings"]
    except Exception as e:
        print(f"Error de SPARQL: {e}")
        return []

def buscar_instancias_de_clase(nombre_clase):
    """Devuelve todas las instancias de una clase dada."""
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
    return ejecutar_consulta(query)

def buscar_uri_por_nombre(termino_nombre):
    """Busca un individuo por su nombre exacto."""
    query = f"""
        PREFIX ont: <{ONTOLOGY_PREFIX}>
        SELECT ?sujeto
        WHERE {{
            ?sujeto ont:Nombre ?nombre .
            FILTER(LCASE(str(?nombre)) = LCASE("{termino_nombre}"))
        }}
        LIMIT 1
    """
    resultados = ejecutar_consulta(query)
    if resultados:
        return resultados[0]['sujeto']['value']
    return None

def generar_reporte_de_individuo(uri_individuo):
    """Devuelve todo lo que sabemos sobre un individuo."""
    query = f"""
        PREFIX ont: <{ONTOLOGY_PREFIX}>
        SELECT ?propiedad_uri ?valor
        WHERE {{
            <{uri_individuo}> ?propiedad_uri ?valor .
            OPTIONAL {{ ?valor ont:Nombre ?nombre_valor . }}
            FILTER(?propiedad_uri != <http://www.w3.org/1999/02/22-rdf-syntax-ns#type>)
        }}
    """
    resultados = ejecutar_consulta(query)
    resultados_formateados = []
    for res in resultados:
        prop_limpia = res['propiedad_uri']['value'].split('#')[-1]
        if res['valor']['type'] == 'uri':
            val_limpio = res['valor']['value'].split('#')[-1]
        else:
            val_limpio = res['valor']['value']
        if len(val_limpio) > 100:
            val_limpio = val_limpio[:100] + "..."
        resultados_formateados.append({
            'sujeto': {'value': prop_limpia, 'type': 'literal'},
            'nombre': {'value': val_limpio, 'type': 'literal'}
        })
    return resultados_formateados

def buscar_por_palabra_clave(termino):
    """Busca en la propiedad 'Nombre' usando CONTAINS."""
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
    return ejecutar_consulta(query)

def buscar_paises_en_guerra(nombre_guerra_buscado):
    """Busca países involucrados en una guerra."""
    palabras_sucias = nombre_guerra_buscado.split()
    palabras_ignoradas = ["la", "el", "las", "los", "de", "del", "en", "un", "una", "y"]
    filtros_sparql = []
    
    for palabra in palabras_sucias:
        if palabra.lower() not in palabras_ignoradas:
            filtros_sparql.append(f'CONTAINS(LCASE(str(?nombreGuerra)), LCASE("{palabra}"))')
    
    if not filtros_sparql:
        return []
    
    filtro_completo = " && ".join(filtros_sparql)
    
    query = f"""
        PREFIX ont: <{ONTOLOGY_PREFIX}>
        SELECT DISTINCT ?sujeto ?nombre ?nombreGuerra
        WHERE {{
            ?uri_guerra a ont:Guerra .
            ?uri_guerra ont:Nombre ?nombreGuerra .
            FILTER({filtro_completo})
            {{ ?sujeto ont:participoEn ?uri_guerra . }}
            UNION
            {{ ?uri_guerra ont:afectaAPais ?sujeto . }}
            ?sujeto a ont:Pais . 
            {{ ?sujeto ont:Nombre ?nombre . }}
            UNION
            {{ ?sujeto ont:PaisNombre ?nombre . }}
        }}
        ORDER BY ?nombreGuerra
    """
    
    resultados = ejecutar_consulta(query)
    resultados_formateados = []
    for res in resultados:
        resultados_formateados.append({
            'sujeto': {'value': res['nombreGuerra']['value'], 'type': 'literal'}, 
            'nombre': {'value': res['nombre']['value'], 'type': 'literal'}
        })
    return resultados_formateados

def buscar_ideologia_de_pais(nombre_pais_buscado):
    """Busca la ideología asociada a un país."""
    palabras_sucias = nombre_pais_buscado.split()
    palabras_ignoradas = ["la", "el", "las", "los", "de", "del", "en", "un", "una"]
    filtros_sparql = []
    
    for palabra in palabras_sucias:
        if palabra.lower() not in palabras_ignoradas:
            filtros_sparql.append(f'CONTAINS(LCASE(str(?nombrePais)), LCASE("{palabra}"))')
    
    if not filtros_sparql:
        return []
    
    filtro_completo = " && ".join(filtros_sparql)
    
    query = f"""
        PREFIX ont: <{ONTOLOGY_PREFIX}>
        SELECT DISTINCT ?sujeto ?nombre
        WHERE {{
            ?uri_pais a ont:Pais .
            {{ ?uri_pais ont:Nombre ?nombrePais . }}
            UNION
            {{ ?uri_pais ont:PaisNombre ?nombrePais . }}
            FILTER({filtro_completo})
            ?uri_pais ont:Tiene ?sujeto .
            ?sujeto ont:Nombre ?nombre .
        }}
    """
    
    resultados = ejecutar_consulta(query)
    resultados_formateados = []
    for res in resultados:
        resultados_formateados.append({
            'sujeto': {'value': "Ideología", 'type': 'literal'}, 
            'nombre': {'value': res['nombre']['value'], 'type': 'literal'}
        })
    return resultados_formateados

def realizar_busqueda_inteligente(termino):
    """Router de búsquedas - decide qué tipo de búsqueda hacer."""
    termino_lower = termino.lower()
    
    # Ideología de un país
    patron_ideologia = re.search(r"ideologia de.? (.*)", termino_lower)
    if patron_ideologia:
        nombre_pais = patron_ideologia.group(1).strip()
        return buscar_ideologia_de_pais(nombre_pais), "ideologia"
    
    # Países en guerra
    patron_participacion = re.search(r"pais.* que particip.* en (.*)", termino_lower)
    if patron_participacion:
        nombre_guerra = patron_participacion.group(1).strip()
        return buscar_paises_en_guerra(nombre_guerra), "paises_guerra"
    
    # Listar clases
    mapa_clases = {
        "pais": "Pais", "paises": "Pais",
        "guerra": "Guerra", "guerras": "Guerra",
        "arma": "Armamento", "armas": "Armamento", "armamento": "Armamento",
        "actor": "Actor", "actores": "Actor",
        "ideologia": "Ideologia", "ideologias": "Ideologia",
        "tratado": "Tratado", "tratados": "Tratado"
    }
    
    if termino_lower in mapa_clases:
        return buscar_instancias_de_clase(mapa_clases[termino_lower]), "clase"
    
    # Reporte de individuo
    uri_encontrada = buscar_uri_por_nombre(termino)
    if uri_encontrada:
        return generar_reporte_de_individuo(uri_encontrada), "individuo"
    
    # Búsqueda por palabra clave
    return buscar_por_palabra_clave(termino), "keyword"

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
    
    # Formatear resultados
    datos_formateados = []
    for res in resultados:
        col1 = res.get('sujeto', {}).get('value', 'N/A')
        col2 = res.get('nombre', {}).get('value', '--- Sin Nombre ---')
        
        if col1.startswith('http'):
            col1 = col1.split('#')[-1]
        if isinstance(col2, str) and col2.startswith('http'):
            col2 = col2.split('#')[-1]
            
        datos_formateados.append({'col1': col1, 'col2': col2})
    
    return jsonify({'resultados': datos_formateados, 'tipo': tipo})

if __name__ == '__main__':
    print("🚀 Servidor iniciado en http://localhost:5000")
    print("📊 Asegúrate de que Apache Fuseki esté corriendo en el puerto 3030")
    app.run(debug=True, port=5000)