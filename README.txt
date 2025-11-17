Proyecto Web Semantica:
⚙️ Configuración del Entorno de Python
Para instalar todas las dependencias del proyecto y asegurar que todos tengamos las mismas versiones, sigue estos pasos:

1. Clonar el Repositorio

Bash

    git clone https://github.com/BalerickDR/Proyecto-Web-Semantica.git
cd Proyecto-Web-Semantica
2. Crear un Entorno Virtual Es una buena práctica crear un entorno virtual para aislar las dependencias de este proyecto.

Bash

    python -m venv venv

3. Activar el Entorno Virtual

En Windows (Git Bash):

Bash

    source venv/Scripts/activate

En Windows (CMD):

Bash

.\venv\Scripts\activate
En macOS/Linux:

Bash

    source venv/bin/activate

Sabrás que está activo porque verás (venv) al inicio de tu terminal.

4. Instalar las Dependencias 📦 Este comando lee el archivo requirements.txt e instala todas las bibliotecas necesarias automáticamente.

Bash

    pip install -r requirements.txt

¡Listo! Con esto, ya tienes sparqlwrapper y rdflib instalados y listos para usar en el proyecto.

🗄️ Configuración del Servidor (Apache Jena Fuseki)
El "motor de búsqueda" de nuestro proyecto es un servidor Fuseki que corre localmente. Cada miembro del equipo debe tener su propia instancia corriendo para poder desarrollar.

1. Prerrequisito: Instalar Java Asegúrate de tener instalado el JDK de Java (versión 8 o superior). Puedes verificarlo con:

Bash

    java -version

2. Descargar Apache Jena Fuseki

Descarga la última distribución binaria (el archivo .zip o .tar.gz) desde el sitio oficial de Apache Jena.

(Estamos usando la versión 5.6.0, asegúrate de descargar apache-jena-fuseki-5.6.0.zip).

3. Descomprimir y Organizar

Descomprime el archivo en una carpeta fuera de este proyecto (C:\semantica\apache-jena-fuseki-5.6.0\apache-jena-fuseki-5.6.0).

Importante: No añadas los archivos del servidor a Git.

4. Ejecutar el Servidor Este es el paso más importante. Debemos crear un dataset persistente llamado guerra (así es como lo llaman nuestros scripts de Python).

Abre una terminal en la carpeta donde descomprimiste Fuseki y ejecuta el siguiente comando.

Bash

    java -jar fuseki-server.jar

5. Crear y cargar la Ontología Tu servidor ahora está corriendo vacío en http://localhost:3030. Debes crear y cargarle el esquema de nuestra ontología:

Abre http://localhost:3030 en tu navegador.

Haz clic en "manage datasets".

Haz clic en el nombre de tu dataset: /guerra.

Ve a la pestaña "upload".

Haz clic en "select files" y busca en la carpeta de nuestro proyecto Git el archivo de la ontología (ej. guerra.rdf o GuerraUltimoV2.owl).

Haz clic en "upload now" (dejando el campo "graph name" vacío).

6. Ejecuta el siguiente comando para verificar que este correctamente conectado

Bash

    python test_conexion.py