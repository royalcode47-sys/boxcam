import sqlite3
import firebase_admin
from firebase_admin import credentials, firestore
import os
from database import Database

def migrate():
    # Inicializar Base de Datos local
    db_local = Database()
    
    if not db_local.firebase_enabled:
        print("Error: Firebase no está habilitado. Verifique serviceAccountKey.json.")
        return

    fs = db_local.fs
    
    # 1. Migrar Usuarios
    print("Migrando usuarios...")
    conn = db_local.get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, username, nombre_completo, rol, activo FROM usuarios")
    usuarios = cursor.fetchall()
    
    for u in usuarios:
        user_id, username, nombre, rol, activo = u
        print(f"  -> {username}")
        fs.collection('usuarios').document(str(user_id)).set({
            'id': user_id,
            'username': username,
            'nombre_completo': nombre,
            'rol': rol,
            'activo': activo
        })
    
    # 2. Migrar Asistencias
    print("\nMigrando asistencias...")
    cursor.execute("SELECT usuario_id, fecha, hora_entrada, hora_salida, inicio_break, fin_break, tiempo_trabajado, tiempo_break, estado FROM asistencias")
    asistencias = cursor.fetchall()
    
    for a in asistencias:
        u_id, fecha, entrada, salida, i_break, f_break, t_trab, t_break, estado = a
        doc_id = f"{u_id}_{fecha}"
        print(f"  -> Asistencia {doc_id}")
        
        data = {
            'usuario_id': u_id,
            'fecha': fecha,
            'hora_entrada': entrada,
            'estado': estado,
            'tiempo_trabajado': t_trab or 0,
            'tiempo_break': t_break or 0
        }
        
        if salida: data['hora_salida'] = salida
        if i_break: data['inicio_break'] = i_break
        if f_break: data['fin_break'] = f_break
        
        fs.collection('asistencias').document(doc_id).set(data)
        
    conn.close()
    print("\n¡Migración completada con éxito!")

if __name__ == "__main__":
    migrate()
