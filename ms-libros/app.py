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

@app.route('/libros', methods=['GET'])
def listar():
    db = get_db()
    cursor = db.cursor(dictionary=True)
    cursor.execute("SELECT * FROM libros ORDER BY id ASC")
    res = cursor.fetchall()
    cursor.close()
    db.close()
    return jsonify({"datos": res})

@app.route('/libros/buscar', methods=['GET'])
def buscar():
    q = request.args.get('q', '')
    db = get_db()
    cursor = db.cursor(dictionary=True)
    cursor.execute(
        "SELECT * FROM libros WHERE titulo LIKE %s OR autor LIKE %s OR editorial LIKE %s ORDER BY id ASC",
        (f'%{q}%', f'%{q}%', f'%{q}%')
    )
    res = cursor.fetchall()
    cursor.close()
    db.close()
    return jsonify({"datos": res})

@app.route('/nuevo-libro', methods=['POST'])
def guardar():
    data = request.json
    if not data or not data.get('titulo') or not data.get('autor') or not data.get('genero'):
        return jsonify({"error": "Título, autor y género son obligatorios"}), 400
    db = get_db()
    cursor = db.cursor()
    cursor.execute(
        "INSERT INTO libros (titulo, autor, genero, editorial, estado) VALUES (%s, %s, %s, %s, 'Disponible')",
        (data['titulo'], data['autor'], data['genero'], data.get('editorial', ''))
    )
    db.commit()
    cursor.close()
    db.close()
    return jsonify({"mensaje": "Libro registrado correctamente"})

@app.route('/baja-libro/<int:id>', methods=['DELETE'])
def baja(id):
    db = get_db()
    cursor = db.cursor()
    # Verificar que no esté prestado antes de dar de baja
    cursor.execute("SELECT estado FROM libros WHERE id = %s", (id,))
    libro = cursor.fetchone()
    if not libro:
        return jsonify({"error": "Libro no encontrado"}), 404
    if libro[0] == 'Prestado':
        cursor.close()
        db.close()
        return jsonify({"error": "No se puede dar de baja un libro que está prestado"}), 400
    # Borrado lógico: cambia estado a Baja sin borrar de la DB
    cursor.execute("UPDATE libros SET estado = 'Baja' WHERE id = %s", (id,))
    db.commit()
    cursor.close()
    db.close()
    return jsonify({"mensaje": "Baja exitosa"})

@app.route('/actualizar-estado-libro', methods=['POST'])
def actualizar():
    data = request.json
    if not data or not data.get('estado') or not data.get('id'):
        return jsonify({"error": "Faltan campos"}), 400
    db = get_db()
    cursor = db.cursor()
    cursor.execute("UPDATE libros SET estado = %s WHERE id = %s", (data['estado'], data['id']))
    db.commit()
    cursor.close()
    db.close()
    return jsonify({"mensaje": "Estado cambiado"})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
