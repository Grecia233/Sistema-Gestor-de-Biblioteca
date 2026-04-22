from flask import Flask, request, jsonify
from flask_cors import CORS
import mysql.connector
import requests
from datetime import datetime

app = Flask(__name__)
CORS(app)

URL_LIBROS = "http://servicio-libros:5000"

def get_db():
    return mysql.connector.connect(
        host='servicio-mysql',
        user='root',
        password='biblioteca123',
        database='db_biblioteca'
    )

@app.route('/historial', methods=['GET'])
def historial():
    db = get_db()
    cursor = db.cursor(dictionary=True)
    query = """
        SELECT p.id, l.titulo, u.nombre, p.fecha_inicio, p.devuelto, p.libro_id, p.usuario_id
        FROM prestamos p
        JOIN libros l ON p.libro_id = l.id
        JOIN usuarios u ON p.usuario_id = u.id
        ORDER BY p.fecha_inicio DESC
    """
    cursor.execute(query)
    res = cursor.fetchall()
    cursor.close()
    db.close()
    # Serializar fechas a string
    for row in res:
        if row.get('fecha_inicio') and hasattr(row['fecha_inicio'], 'isoformat'):
            row['fecha_inicio'] = row['fecha_inicio'].isoformat()
    return jsonify({"datos": res})

@app.route('/nuevo-prestamo', methods=['POST'])
def prestar():
    data = request.json
    if not data or not data.get('libro_id') or not data.get('usuario_id'):
        return jsonify({"error": "Faltan campos obligatorios"}), 400

    db = get_db()
    cursor = db.cursor(dictionary=True)

    # Verificar que el libro existe y está Disponible
    cursor.execute("SELECT estado FROM libros WHERE id = %s", (data['libro_id'],))
    libro = cursor.fetchone()
    if not libro:
        cursor.close()
        db.close()
        return jsonify({"error": "Libro no encontrado"}), 404
    if libro['estado'] != 'Disponible':
        cursor.close()
        db.close()
        return jsonify({"error": f"El libro no está disponible (estado: {libro['estado']})"}), 400

    # Verificar que el usuario existe y está activo
    cursor.execute("SELECT activo FROM usuarios WHERE id = %s", (data['usuario_id'],))
    usuario = cursor.fetchone()
    if not usuario:
        cursor.close()
        db.close()
        return jsonify({"error": "Usuario no encontrado"}), 404
    if not usuario['activo']:
        cursor.close()
        db.close()
        return jsonify({"error": "El usuario está inhabilitado"}), 400

    # Registrar el préstamo con fecha actual
    cursor2 = db.cursor()
    cursor2.execute(
        "INSERT INTO prestamos (libro_id, usuario_id, devuelto, fecha_inicio) VALUES (%s, %s, 0, NOW())",
        (data['libro_id'], data['usuario_id'])
    )
    db.commit()

    # Notificar a Libros para cambiar estado a Prestado
    try:
        requests.post(f"{URL_LIBROS}/actualizar-estado-libro",
                      json={"id": data['libro_id'], "estado": "Prestado"},
                      timeout=5)
    except Exception as e:
        print(f"Error notificando a libros: {e}")

    cursor.close()
    cursor2.close()
    db.close()
    return jsonify({"mensaje": "Préstamo registrado correctamente"})

@app.route('/devolver/<int:id>', methods=['POST'])
def devolver(id):
    data = request.json
    libro_id = data.get('libro_id') if data else None
    if not libro_id:
        return jsonify({"error": "Falta libro_id"}), 400

    db = get_db()
    cursor = db.cursor()

    # Verificar que el préstamo existe y no ha sido devuelto
    cursor.execute("SELECT devuelto FROM prestamos WHERE id = %s", (id,))
    prestamo = cursor.fetchone()
    if not prestamo:
        cursor.close()
        db.close()
        return jsonify({"error": "Préstamo no encontrado"}), 404
    if prestamo[0] == 1:
        cursor.close()
        db.close()
        return jsonify({"error": "Este préstamo ya fue devuelto"}), 400

    # Marcar fin del préstamo
    cursor.execute("UPDATE prestamos SET devuelto = 1 WHERE id = %s", (id,))
    db.commit()

    # Liberar el libro en el catálogo
    try:
        requests.post(f"{URL_LIBROS}/actualizar-estado-libro",
                      json={"id": libro_id, "estado": "Disponible"},
                      timeout=5)
    except Exception as e:
        print(f"Error notificando a libros: {e}")

    cursor.close()
    db.close()
    return jsonify({"mensaje": "Devolución registrada correctamente"})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5002)
