import tkinter as tk
from tkinter import ttk  # Necesario para la tabla (Treeview)
from SPARQLWrapper import SPARQLWrapper, JSON
import re


# --- 1. CONFIGURACIÓN ---
# Asegúrate de que este sea el nombre de tu dataset
ENDPOINT_URL = "http://localhost:3030/guerra/query"
ONTOLOGY_PREFIX = "http://www.semanticweb.org/rodri/ontologies/2025/8/Guerra02#"

# --- 2. LÓGICA DE BÚSQUEDA (EL "ROUTER") ---

# Esta función decide QUÉ tipo de búsqueda hacer
# --- 2. LÓGICA DE BÚSQUEDA (EL "ROUTER") ---

# Esta función decide QUÉ tipo de búsqueda hacer
def realizar_busqueda_inteligente(termino):
    """
    Intenta adivinar la intención del usuario.
    """
    termino_lower = termino.lower() # Convertimos a minúsculas una vez

    # ----- INTENCIÓN 4: PREGUNTA RELACIONAL (Hard-coded) -----
    # (Esta parte es la que ya teníamos y sigue igual)
    patron_participacion = re.search(r"paises que participaron en (.*)", termino_lower)
    if patron_participacion:
        nombre_guerra = patron_participacion.group(1).strip()
        print(f"Detectada pregunta: 'países que participaron en...'. Buscando guerra: '{nombre_guerra}'")
        return buscar_paises_en_guerra(nombre_guerra)

    # ----- INTENCIÓN 1: Listar todas las instancias de una clase -----
    
    # ¡MAPA ACTUALIZADO!
    # Mapeo simple de plurales Y SINGULARES a Clases de tu ontología
    mapa_clases = {
        "pais": "Pais",         # <-- Añadido
        "paises": "Pais",
        "guerra": "Guerra",       # <-- Añadido
        "guerras": "Guerra",
        "arma": "Armamento",      # <-- Añadido
        "armas": "Armamento",
        "armamento": "Armamento",
        "actor": "Actor",         # <-- Añadido
        "actores": "Actor",
        "ideologia": "Ideologia", # <-- Añadido
        "ideologias": "Ideologia",
        "tratado": "Tratado",     # <-- Añadido
        "tratados": "Tratado"
    }
    
    # La lógica siguiente no cambia
    if termino.lower() in mapa_clases:
        clase_a_buscar = mapa_clases[termino.lower()]
        print(f"Buscando todas las instancias de la clase: {clase_a_buscar}")
        return buscar_instancias_de_clase(clase_a_buscar)

    # ----- INTENCIÓN 2: Reporte completo de un individuo -----
    # (El resto de la función sigue igual)
    
    print(f"Buscando un individuo llamado: {termino}")
    uri_encontrada = buscar_uri_por_nombre(termino)
    
    if uri_encontrada:
        print(f"Individuo encontrado ({uri_encontrada}). Generando reporte...")
        return generar_reporte_de_individuo(uri_encontrada)

    # ----- INTENCIÓN 3: Búsqueda por palabra clave (Default) -----
    
    print("No se encontró individuo exacto. Buscando por palabra clave...")
    return buscar_por_palabra_clave(termino)

    # ----- INTENCIÓN 1: Listar todas las instancias de una clase -----
    # Si el usuario escribe "paises", "guerras", "actores"
    
    # Mapeo simple de plurales a Clases de tu ontología
    mapa_clases = {
        "paises": "Pais",
        "guerras": "Guerra",
        "armas": "Armamento",
        "armamento": "Armamento",
        "actores": "Actor",
        "ideologias": "Ideologia",
        "tratados": "Tratado"
    }
    
    if termino.lower() in mapa_clases:
        clase_a_buscar = mapa_clases[termino.lower()]
        print(f"Buscando todas las instancias de la clase: {clase_a_buscar}")
        return buscar_instancias_de_clase(clase_a_buscar)

    # ----- INTENCIÓN 2: Reporte completo de un individuo -----
    # Si el usuario escribe "Alemania", "Guerra Fria", etc.
    # Primero, buscamos si el término es un nombre exacto
    
    print(f"Buscando un individuo llamado: {termino}")
    uri_encontrada = buscar_uri_por_nombre(termino)
    
    if uri_encontrada:
        print(f"Individuo encontrado ({uri_encontrada}). Generando reporte...")
        return generar_reporte_de_individuo(uri_encontrada)

    # ----- INTENCIÓN 3: Búsqueda por palabra clave (Default) -----
    # Si no es una clase ni un individuo, busca por palabra clave
    
    print("No se encontró individuo exacto. Buscando por palabra clave...")
    return buscar_por_palabra_clave(termino)


# --- Funciones de Búsqueda (SPARQL) ---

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
    """Devuelve todas las instancias de una clase dada (ej. 'Pais')."""
    query = f"""
        PREFIX ont: <{ONTOLOGY_PREFIX}>
        SELECT ?sujeto ?nombre
        WHERE {{
            ?sujeto a ont:{nombre_clase} .
            
            # --- CORRECCIÓN: Buscar en Nombre O en PaisNombre ---
            OPTIONAL {{
                {{ ?sujeto ont:Nombre ?nombre . }}
                UNION
                {{ ?sujeto ont:PaisNombre ?nombre . }}
            }}
        }}
    """
    return ejecutar_consulta(query)

def buscar_uri_por_nombre(termino_nombre):
    """Busca un individuo por su nombre exacto (case-insensitive) y devuelve su URI."""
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
    """Devuelve todo lo que sabemos sobre un individuo (sus propiedades)."""
    query = f"""
        PREFIX ont: <{ONTOLOGY_PREFIX}>
        SELECT ?propiedad_uri ?valor
        WHERE {{
            <{uri_individuo}> ?propiedad_uri ?valor .
            
            # Opcional: Intentar obtener el nombre del valor si es un URI
            OPTIONAL {{ ?valor ont:Nombre ?nombre_valor . }}
            
            # Excluir propiedades 'aburridas' como el tipo
            FILTER(?propiedad_uri != <http://www.w3.org/1999/02/22-rdf-syntax-ns#type>)
        }}
    """
    resultados = ejecutar_consulta(query)
    # Reformateamos los resultados para que se parezcan a los otros
    # para que la tabla pueda mostrarlos
    resultados_formateados = []
    for res in resultados:
        prop_limpia = res['propiedad_uri']['value'].split('#')[-1]
        
        if res['valor']['type'] == 'uri':
            val_limpio = res['valor']['value'].split('#')[-1]
        else:
            val_limpio = res['valor']['value']
            
        # Acortar valores muy largos para la tabla
        if len(val_limpio) > 100:
            val_limpio = val_limpio[:100] + "..."
            
        resultados_formateados.append({
            'sujeto': {'value': prop_limpia}, # Usamos 'sujeto' para la columna 'Propiedad'
            'nombre': {'value': val_limpio}  # Usamos 'nombre' para la columna 'Valor'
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

# --- 3. FUNCIONES DE LA INTERFAZ (GUI) ---

def al_hacer_clic_buscar():
    """Se ejecuta cuando el usuario presiona el botón 'Buscar'."""
    
    # 1. Limpiar la tabla anterior
    for item in tabla_resultados.get_children():
        tabla_resultados.delete(item)
        
    # 2. Obtener texto del cuadro de búsqueda
    termino = entrada_busqueda.get()
    if not termino:
        return 

    # 3. Realizar la búsqueda
    resultados = realizar_busqueda_inteligente(termino)
    
    # 4. Ajustar columnas (Lógica visual)
    if termino.lower() in ["paises", "guerras", "armas", "actores", "ideologias", "tratados", "pais", "guerra", "arma"]:
        tabla_resultados.heading("Columna1", text="Nombre")
        tabla_resultados.heading("Columna2", text="URI")
    elif resultados and isinstance(resultados[0], dict) and 'propiedad_uri' in resultados[0]: 
        tabla_resultados.heading("Columna1", text="Propiedad")
        tabla_resultados.heading("Columna2", text="Valor")
    else:
        tabla_resultados.heading("Columna1", text="Nombre")
        tabla_resultados.heading("Columna2", text="URI")

    # 5. Llenar la tabla (¡AHORA CON SEGURIDAD ANTI-CRASH!)
    if not resultados:
        tabla_resultados.insert("", "end", values=("No se encontraron resultados", ""))
    else:
        for res in resultados:
            # Limpiamos el URI (siempre existe el sujeto)
            col1_val = res['sujeto']['value'].split('#')[-1]
            
            # --- FIX DE SEGURIDAD ---
            # Verificamos si existe la llave 'nombre' antes de leerla
            if 'nombre' in res:
                if res['nombre']['type'] == 'uri':
                    col2_val = res['nombre']['value'].split('#')[-1]
                else:
                    col2_val = res['nombre']['value']
            else:
                col2_val = "--- Sin Nombre ---" # Texto por defecto si falta el dato
                
            tabla_resultados.insert("", "end", values=(col2_val, col1_val)) # (Nombre, URI)

def buscar_paises_en_guerra(nombre_guerra_buscado):
    """
    Busca países que participaron O se vieron afectados por una guerra específica.
    MEJORA: Ignora palabras vacías como 'la', 'el', 'de' para ser más flexible.
    """
    
    # --- 1. Filtrar palabras clave ---
    palabras_sucias = nombre_guerra_buscado.split()
    
    # Lista de palabras que NO queremos buscar en la base de datos
    palabras_ignoradas = ["la", "el", "las", "los", "de", "del", "en", "un", "una", "y"]
    
    filtros_sparql = []
    palabras_usadas = [] # Solo para mostrar en el print de depuración

    for palabra in palabras_sucias:
        # Solo añadimos el filtro si la palabra NO está en la lista de ignoradas
        if palabra.lower() not in palabras_ignoradas:
            filtros_sparql.append(f'CONTAINS(LCASE(str(?nombre)), LCASE("{palabra}"))')
            palabras_usadas.append(palabra)
    
    # Si después de filtrar no queda nada (ej. usuario buscó solo "la"), abortamos
    if not filtros_sparql:
        print("La búsqueda solo contenía artículos o palabras vacías.")
        return []

    filtro_completo = " && ".join(filtros_sparql)
    
    # --- 2. Buscar la URI de la Guerra ---
    query_find_war = f"""
        PREFIX ont: <{ONTOLOGY_PREFIX}>
        SELECT ?uri_guerra
        WHERE {{
            ?uri_guerra a ont:Guerra .
            ?uri_guerra ont:Nombre ?nombre .
            FILTER({filtro_completo})
        }}
        LIMIT 1
    """
    
    print(f"Buscando guerra usando palabras clave: {palabras_usadas}")
    resultados_guerra = ejecutar_consulta(query_find_war)
    
    if not resultados_guerra:
        print(f"No se pudo encontrar una guerra que coincida.")
        return []
    
    uri_guerra = resultados_guerra[0]['uri_guerra']['value']
    print(f"Guerra encontrada: {uri_guerra}")

    # --- 3. Buscar países (Igual que antes) ---
    query = f"""
        PREFIX ont: <{ONTOLOGY_PREFIX}>
        
        SELECT ?sujeto ?nombre
        WHERE {{
            # Patrón 1: ?sujeto (País) -> participoEn -> ?guerra
            {{ ?sujeto ont:participoEn <{uri_guerra}> . }}
            UNION
            # Patrón 2: ?guerra -> afectaAPais -> ?sujeto (País)
            {{ <{uri_guerra}> ont:afectaAPais ?sujeto . }}
            
            ?sujeto a ont:Pais . 
            
            # Buscar nombre en ont:Nombre O ont:PaisNombre
            {{ ?sujeto ont:Nombre ?nombre . }}
            UNION
            {{ ?sujeto ont:PaisNombre ?nombre . }}
        }}
    """
    resultados = ejecutar_consulta(query)
    
    resultados_formateados = []
    for res in resultados:
        resultados_formateados.append({
            'sujeto': res['sujeto'],
            'nombre': res['nombre']
        })
    return resultados_formateados
# --- 4. CREACIÓN DE LA INTERFAZ GRÁFICA (UI) ---

# Crear la ventana principal
ventana = tk.Tk()
ventana.title("Motor de Búsqueda Semántico (Ontología Guerra)")
ventana.geometry("800x600") # Tamaño inicial

# --- Frame de Búsqueda (arriba) ---
frame_busqueda = tk.Frame(ventana, pady=10)
frame_busqueda.pack(fill="x") # Ocupa todo el ancho

tk.Label(frame_busqueda, text="Buscar:", font=("Arial", 12)).pack(side=tk.LEFT, padx=(10, 5))

# Cuadro de texto
entrada_busqueda = tk.Entry(frame_busqueda, font=("Arial", 12), width=60)
entrada_busqueda.pack(side=tk.LEFT, fill="x", expand=True, padx=5)
# Permite presionar "Enter" para buscar
entrada_busqueda.bind("<Return>", lambda event: al_hacer_clic_buscar())

# Botón de búsqueda
boton_buscar = tk.Button(frame_busqueda, text="Buscar", font=("Arial", 12), command=al_hacer_clic_buscar)
boton_buscar.pack(side=tk.LEFT, padx=(5, 10))

# --- Frame de Resultados (abajo) ---
frame_resultados = tk.Frame(ventana)
# fill="both" y expand=True hacen que la tabla ocupe el resto de la ventana
frame_resultados.pack(fill="both", expand=True, padx=10, pady=10)

# Crear la tabla (Treeview)
columnas = ("Columna1", "Columna2")
tabla_resultados = ttk.Treeview(frame_resultados, columns=columnas, show="headings")

# Definir encabezados (los cambiaremos dinámicamente)
tabla_resultados.heading("Columna1", text="Nombre")
tabla_resultados.heading("Columna2", text="URI")

# Definir tamaño de columnas
tabla_resultados.column("Columna1", width=300)
tabla_resultados.column("Columna2", width=400)

# Scrollbar para la tabla
scrollbar = ttk.Scrollbar(frame_resultados, orient=tk.VERTICAL, command=tabla_resultados.yview)
tabla_resultados.configure(yscroll=scrollbar.set)

scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
tabla_resultados.pack(side=tk.LEFT, fill="both", expand=True)

# --- Iniciar la aplicación ---
print("Iniciando aplicación... (Asegúrate de que Fuseki esté corriendo)")
ventana.mainloop() # Mantiene la ventana abierta