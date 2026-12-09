import os
import re
import random
import psycopg2
from psycopg2.extras import RealDictCursor
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, make_response, session
from filtro import contiene_groserias

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'clave_local_de_prueba')

DATABASE_URL = os.environ.get('DATABASE_URL')

def get_db_connection():
    return psycopg2.connect(DATABASE_URL)

def init_db():
    if not DATABASE_URL:
        return
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS logros (
                id SERIAL PRIMARY KEY,
                codigo VARCHAR(9) NOT NULL,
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

init_db()

def obtener_logros_aleatorios(limite=20):
    """Consulta la base de datos y asigna estilos aleatorios a cada registro."""
    logros_aleatorios = []
    tamanos = ['tam-normal', 'tam-ancho', 'tam-alto', 'tam-grande']
    colores = ['color-1', 'color-2', 'color-3', 'color-4', 'color-5']

    conn = get_db_connection()
    cursor = conn.cursor(cursor_factory=RealDictCursor)
    cursor.execute("SELECT id, codigo, nombre, logro FROM logros ORDER BY RANDOM() LIMIT %s", (limite,))
    registros = cursor.fetchall()
    cursor.close()
    conn.close()

    for reg in registros:
        item = dict(reg)
        item['clase_tamano'] = random.choice(tamanos)
        item['clase_color'] = random.choice(colores)
        logros_aleatorios.append(item)

    return logros_aleatorios

@app.route('/', methods=['GET', 'POST'])
def index():
    # Verificamos si este dispositivo ya tiene la cookie o sesión de registro
    dispositivo_registrado = request.cookies.get('logro_enviado') == '1' or session.get('logro_enviado') is True

    if request.method == 'POST':
        # 1. Bloqueo por dispositivo (Cookie / Sesión)
        if dispositivo_registrado:
            flash('Ya se registró un logro desde este dispositivo. Solo se permite un envío por dispositivo.', 'error')
            return redirect(url_for('index'))

        codigo = request.form.get('codigo', '').strip()
        nombre = request.form.get('nombre', '').strip()
        logro = request.form.get('logro', '').strip()

        if not codigo or not logro:
            flash('El código de estudiante y el logro son obligatorios.', 'error')
            return redirect(url_for('index'))

        if not re.fullmatch(r'\d{9}', codigo):
            flash('El código de estudiante debe tener exactamente 9 dígitos numéricos.', 'error')
            return redirect(url_for('index'))
        
        if contiene_groserias(nombre) or contiene_groserias(logro):
            flash('Tu mensaje o nombre contiene lenguaje inapropiado. Por favor, modifícalo.', 'error')
            return redirect(url_for('index'))

        if not nombre:
            nombre = 'Anónimo'

        try:
            conn = get_db_connection()
            cursor = conn.cursor()

            # 2. Bloqueo por código de estudiante en la base de datos
            cursor.execute("SELECT id FROM logros WHERE codigo = %s LIMIT 1", (codigo,))
            if cursor.fetchone():
                cursor.close()
                conn.close()
                flash('Este código de estudiante ya registró un logro anteriormente.', 'error')
                return redirect(url_for('index'))

            sql = "INSERT INTO logros (codigo, nombre, logro) VALUES (%s, %s, %s)"
            cursor.execute(sql, (codigo, nombre, logro))
            conn.commit()
            cursor.close()
            conn.close()

            # Guardamos la marca en sesión y en una cookie persistente (30 días)
            session['logro_enviado'] = True
            flash('¡Asistencia guardada con éxito!', 'exito')
            respuesta = make_response(redirect(url_for('index')))
            respuesta.set_cookie(
                'logro_enviado',
                '1',
                max_age=60 * 60 * 24 * 30,  # 30 días
                httponly=True,
                samesite='Lax'
            )
            return respuesta

        except Exception as err:
            flash(f'Error de base de datos: {err}', 'error')
            return redirect(url_for('index'))

    return render_template('index.html', ya_participo=dispositivo_registrado)

@app.route('/muro')
def muro():
    logros = []
    try:
        logros = obtener_logros_aleatorios(20)
    except Exception as err:
        flash(f'No se pudieron cargar los logros: {err}', 'error')

    return render_template('muro.html', logros=logros)

@app.route('/api/logros')
def api_logros():
    """Endpoint JSON para actualizar el muro cada minuto sin recargar la página."""
    try:
        logros = obtener_logros_aleatorios(20)
        return jsonify({'ok': True, 'logros': logros})
    except Exception as err:
        return jsonify({'ok': False, 'error': str(err)}), 500

if __name__ == '__main__':
    app.run(debug=True)