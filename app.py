import os
import random
import psycopg2
from psycopg2.extras import RealDictCursor
from flask import Flask, render_template, request, redirect, url_for, flash

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'clave_local_de_prueba')

# Render entrega la URL completa en DATABASE_URL
DATABASE_URL = os.environ.get('DATABASE_URL')

def get_db_connection():
    return psycopg2.connect(DATABASE_URL)

def init_db():
    """Crea la tabla automáticamente en PostgreSQL si aún no existe."""
    if not DATABASE_URL:
        return
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS logros (
                id SERIAL PRIMARY KEY,
                codigo VARCHAR(50) NOT NULL,
                nombre VARCHAR(100) DEFAULT 'Anónimo',
                logro TEXT NOT NULL,
                fecha_registro TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)
        conn.commit()
        cursor.close()
        conn.close()
    except Exception as e:
        print(f"Error al inicializar la base de datos: {e}")

# Inicializamos la tabla al arrancar la app
init_db()

@app.route('/', methods=['GET', 'POST'])
def index():
    if request.method == 'POST':
        codigo = request.form.get('codigo', '').strip()
        nombre = request.form.get('nombre', '').strip()
        logro = request.form.get('logro', '').strip()

        if not codigo or not logro:
            flash('El código de estudiante y el logro son obligatorios.', 'error')
            return redirect(url_for('index'))

        if not nombre:
            nombre = 'Anónimo'

        try:
            conn = get_db_connection()
            cursor = conn.cursor()
            sql = "INSERT INTO logros (codigo, nombre, logro) VALUES (%s, %s, %s)"
            cursor.execute(sql, (codigo, nombre, logro))
            conn.commit()
            cursor.close()
            conn.close()
            flash('¡Logro guardado con éxito!', 'exito')
        except Exception as err:
            flash(f'Error de base de datos: {err}', 'error')

        return redirect(url_for('index'))

    return render_template('index.html')

@app.route('/muro')
def muro():
    logros_aleatorios = []
    tamanos = ['tam-normal', 'tam-ancho', 'tam-alto', 'tam-grande']
    colores = ['color-1', 'color-2', 'color-3', 'color-4', 'color-5']

    try:
        conn = get_db_connection()
        # RealDictCursor permite acceder a las columnas por nombre en Jinja (item.nombre, item.logro)
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        # En PostgreSQL la función aleatoria es RANDOM()
        cursor.execute("SELECT id, codigo, nombre, logro FROM logros ORDER BY RANDOM() LIMIT 20")
        registros = cursor.fetchall()
        cursor.close()
        conn.close()

        for reg in registros:
            item = dict(reg)
            item['clase_tamano'] = random.choice(tamanos)
            item['clase_color'] = random.choice(colores)
            logros_aleatorios.append(item)

    except Exception as err:
        flash(f'No se pudieron cargar los logros: {err}', 'error')

    return render_template('muro.html', logros=logros_aleatorios)

if __name__ == '__main__':
    app.run(debug=True)