from flask import Flask, request, jsonify
from flask_cors import CORS
import mysql.connector

app = Flask(__name__)
CORS(app)

def get_db():
    return mysql.connector.connect(
        host='servicio-mysql',
        user='root',
        password='biblioteca123',
        database='db_biblioteca'
    )

@app.route('/usuarios', methods=['GET'])
def listar():
    db = get_db()
    cursor = db.cursor(dictionary=True)
    cursor.execute("SELECT id, nombre, telefono, direccion, activo FROM usuarios ORDER BY id ASC")
    res = cursor.fetchall()
    cursor.close()
    db.close()
    return jsonify({"datos": res})

@app.route('/usuario/<int:id>/libros', methods=['GET'])
def libros_del_usuario(id):
    """Devuelve los libros que el usuario tiene actualmente en préstamo."""
    db = get_db()
    cursor = db.cursor(dictionary=True)
    cursor.execute("""
        SELECT p.id AS prestamo_id, l.titulo, l.autor, l.genero, p.fecha_inicio
        FROM prestamos p
        JOIN libros l ON p.libro_id = l.id
        WHERE p.usuario_id = %s AND p.devuelto = 0
        ORDER BY p.fecha_inicio DESC
    """, (id,))
    res = cursor.fetchall()
    cursor.close()
    db.close()
    return jsonify({"datos": res})

@app.route('/nuevo-usuario', methods=['POST'])
def guardar():
    data = request.json
    if not data or not data.get('nombre') or not data.get('password'):
        return jsonify({"error": "Nombre y contraseña son obligatorios"}), 400
    db = get_db()
    cursor = db.cursor()
    cursor.execute(
        "INSERT INTO usuarios (nombre, password, telefono, direccion, activo) VALUES (%s, %s, %s, %s, 1)",
        (data['nombre'], data['password'], data.get('telefono', ''), data.get('direccion', ''))
    )
    db.commit()
    cursor.close()
    db.close()
    return jsonify({"mensaje": "Usuario creado"})

@app.route('/baja-usuario/<int:id>', methods=['DELETE'])
def baja(id):
    db = get_db()
    cursor = db.cursor()
    cursor.execute("SELECT COUNT(*) FROM prestamos WHERE usuario_id = %s AND devuelto = 0", (id,))
    count = cursor.fetchone()[0]
    if count > 0:
        cursor.close()
        db.close()
        return jsonify({"error": "El usuario tiene libros prestados sin devolver"}), 400
    cursor.execute("UPDATE usuarios SET activo = 0 WHERE id = %s", (id,))
    db.commit()
    cursor.close()
    db.close()
    return jsonify({"mensaje": "Usuario inhabilitado"})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5001)
