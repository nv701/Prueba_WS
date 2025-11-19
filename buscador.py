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

    # ----- NUEVA INTENCIÓN: IDEOLOGÍA DE UN PAÍS -----
    # Patrón: "ideologia de [Pais]" o "ideologia del [Pais]"
    patron_ideologia = re.search(r"ideologia de.? (.*)", termino_lower)
    
    if patron_ideologia:
        nombre_pais = patron_ideologia.group(1).strip()
        print(f"Detectada pregunta de ideología. Buscando país: '{nombre_pais}'")
        return buscar_ideologia_de_pais(nombre_pais)

    # ----- INTENCIÓN 4: PREGUNTA RELACIONAL (Hard-coded) -----
    # (Esta parte es la que ya teníamos y sigue igual)
    patron_participacion = re.search(r"pais.* que particip.* en (.*)", termino_lower)
    
    if patron_participacion:
        nombre_guerra = patron_participacion.group(1).strip()
        print(f"Detectada pregunta relacional. Buscando guerra: '{nombre_guerra}'")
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
    Busca países involucrados en CUALQUIER guerra que coincida con las palabras clave.
    CORRECCIÓN: Añade la clave 'type' para evitar el crash en la interfaz gráfica.
    """
    
    # --- 1. Filtrar palabras clave ---
    palabras_sucias = nombre_guerra_buscado.split()
    palabras_ignoradas = ["la", "el", "las", "los", "de", "del", "en", "un", "una", "y"]
    
    filtros_sparql = []
    palabras_usadas = []

    for palabra in palabras_sucias:
        if palabra.lower() not in palabras_ignoradas:
            filtros_sparql.append(f'CONTAINS(LCASE(str(?nombreGuerra)), LCASE("{palabra}"))')
            palabras_usadas.append(palabra)
    
    if not filtros_sparql:
        print("Búsqueda vacía.")
        return []

    filtro_completo = " && ".join(filtros_sparql)
    print(f"Buscando en TODAS las guerras que coincidan con: {palabras_usadas}")

    # --- 2. CONSULTA MAESTRA ---
    query = f"""
        PREFIX ont: <{ONTOLOGY_PREFIX}>
        
        SELECT DISTINCT ?sujeto ?nombre ?nombreGuerra
        WHERE {{
            # A. Encontrar las guerras
            ?uri_guerra a ont:Guerra .
            ?uri_guerra ont:Nombre ?nombreGuerra .
            FILTER({filtro_completo})
            
            # B. Buscar países conectados
            {{ ?sujeto ont:participoEn ?uri_guerra . }}
            UNION
            {{ ?uri_guerra ont:afectaAPais ?sujeto . }}
            
            # C. Datos del país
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
        pais_nombre = res['nombre']['value']
        guerra_nombre = res['nombreGuerra']['value']
        
        resultados_formateados.append({
            # --- FIX: AÑADIMOS 'type': 'literal' ---
            # Esto engaña a la GUI para que crea que vino de SPARQLWrapper tal cual
            'sujeto': {'value': guerra_nombre, 'type': 'literal'}, 
            'nombre': {'value': pais_nombre, 'type': 'literal'}
        })
    return resultados_formateados

def buscar_ideologia_de_pais(nombre_pais_buscado):
    """
    Busca la ideología asociada a un país usando la propiedad 'ont:Tiene'.
    """
    # 1. Filtrar palabras clave del país (ignorar artículos)
    palabras_sucias = nombre_pais_buscado.split()
    palabras_ignoradas = ["la", "el", "las", "los", "de", "del", "en", "un", "una"]
    
    filtros_sparql = []
    palabras_usadas = []

    for palabra in palabras_sucias:
        if palabra.lower() not in palabras_ignoradas:
            # Buscamos en el nombre del PAIS
            filtros_sparql.append(f'CONTAINS(LCASE(str(?nombrePais)), LCASE("{palabra}"))')
            palabras_usadas.append(palabra)
    
    if not filtros_sparql:
        return []

    filtro_completo = " && ".join(filtros_sparql)
    print(f"Buscando ideología del país que coincida con: {palabras_usadas}")

    # 2. CONSULTA SPARQL
    query = f"""
        PREFIX ont: <{ONTOLOGY_PREFIX}>
        
        SELECT DISTINCT ?sujeto ?nombre
        WHERE {{
            # A. Encontrar el País
            ?uri_pais a ont:Pais .
            
            # Buscar nombre en ont:Nombre O ont:PaisNombre
            {{ ?uri_pais ont:Nombre ?nombrePais . }}
            UNION
            {{ ?uri_pais ont:PaisNombre ?nombrePais . }}
            
            FILTER({filtro_completo})
            
            # B. Buscar la Ideología que el país TIENE
            ?uri_pais ont:Tiene ?sujeto .
            
            # C. Obtener el nombre de la Ideología
            ?sujeto ont:Nombre ?nombre .
        }}
    """
    
    resultados = ejecutar_consulta(query)
    
    resultados_formateados = []
    for res in resultados:
        nombre_ideologia = res['nombre']['value']
        # En la columna URI mostramos el País para dar contexto
        # (Aunque técnicamente el ?sujeto es la ideología)
        
        resultados_formateados.append({
            'sujeto': {'value': "Ideología", 'type': 'literal'}, 
            'nombre': {'value': nombre_ideologia, 'type': 'literal'}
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