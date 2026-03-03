import sqlite3
from datetime import datetime, time
import hashlib
import firebase_admin
from firebase_admin import credentials, firestore
import os

class Database:
    def __init__(self, db_name="callcenter.db"):
        self.db_name = db_name
        self.init_database()
        self.init_firebase()
    
    def init_firebase(self):
        """Inicializa Firebase Firestore"""
        try:
            cred_path = "serviceAccountKey.json"
            if os.path.exists(cred_path):
                if not firebase_admin._apps:
                    cred = credentials.Certificate(cred_path)
                    firebase_admin.initialize_app(cred)
                self.fs = firestore.client()
                self.firebase_enabled = True
            else:
                print("Advertencia: serviceAccountKey.json no encontrado. Firebase desactivado.")
                self.firebase_enabled = False
        except Exception as e:
            print(f"Error al inicializar Firebase: {e}")
            self.firebase_enabled = False
    
    def get_connection(self):
        return sqlite3.connect(self.db_name)
    
    def init_database(self):
        """Inicializa las tablas de la base de datos"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # Tabla de usuarios
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS usuarios (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                nombre_completo TEXT NOT NULL,
                rol TEXT NOT NULL,
                activo INTEGER DEFAULT 1,
                fecha_creacion TEXT DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Tabla de asistencias con breaks
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS asistencias (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                usuario_id INTEGER NOT NULL,
                fecha TEXT NOT NULL,
                hora_entrada TEXT,
                hora_salida TEXT,
                inicio_break TEXT,
                fin_break TEXT,
                tiempo_trabajado REAL DEFAULT 0,
                tiempo_break REAL DEFAULT 0,
                estado TEXT DEFAULT 'activo',
                FOREIGN KEY (usuario_id) REFERENCES usuarios(id)
            )
        ''')
        
        # Crear usuario admin por defecto si no existe
        cursor.execute("SELECT * FROM usuarios WHERE username = 'admin'")
        if not cursor.fetchone():
            password_hash = hashlib.sha256("admin123".encode()).hexdigest()
            cursor.execute('''
                INSERT INTO usuarios (username, password, nombre_completo, rol)
                VALUES (?, ?, ?, ?)
            ''', ("admin", password_hash, "Administrador", "admin"))
            
            # Crear empleados de prueba
            password_hash_emp = hashlib.sha256("emp123".encode()).hexdigest()
            cursor.execute('''
                INSERT INTO usuarios (username, password, nombre_completo, rol)
                VALUES (?, ?, ?, ?)
            ''', ("empleado1", password_hash_emp, "Juan Pérez", "empleado"))
            
            cursor.execute('''
                INSERT INTO usuarios (username, password, nombre_completo, rol)
                VALUES (?, ?, ?, ?)
            ''', ("empleado2", password_hash_emp, "María García", "empleado"))
        
        conn.commit()

        # Migración: agregar columnas faltantes si la BD fue creada con versión antigua
        self._migrar_columnas_asistencias()

        conn.close()

    def _migrar_columnas_asistencias(self):
        """Agrega columnas nuevas a asistencias si no existen (migración)"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("PRAGMA table_info(asistencias)")
        columnas_existentes = {row[1] for row in cursor.fetchall()}

        migraciones = [
            ("inicio_break", "ALTER TABLE asistencias ADD COLUMN inicio_break TEXT"),
            ("fin_break",    "ALTER TABLE asistencias ADD COLUMN fin_break TEXT"),
            ("tiempo_break", "ALTER TABLE asistencias ADD COLUMN tiempo_break REAL DEFAULT 0"),
            ("estado",       "ALTER TABLE asistencias ADD COLUMN estado TEXT DEFAULT 'cerrado'"),
        ]
        for columna, sql in migraciones:
            if columna not in columnas_existentes:
                cursor.execute(sql)

        # Corregir estado de registros existentes si la columna acaba de crearse
        if "estado" not in columnas_existentes:
            cursor.execute("UPDATE asistencias SET estado = 'cerrado' WHERE hora_salida IS NOT NULL")
            cursor.execute("UPDATE asistencias SET estado = 'activo'  WHERE hora_salida IS NULL")

        conn.commit()
        conn.close()
    
    def hash_password(self, password):
        """Encripta una contraseña"""
        return hashlib.sha256(password.encode()).hexdigest()
    
    def verificar_credenciales(self, username, password):
        """Verifica las credenciales de un usuario"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        password_hash = self.hash_password(password)
        cursor.execute('''
            SELECT id, username, nombre_completo, rol 
            FROM usuarios 
            WHERE username = ? AND password = ? AND activo = 1
        ''', (username, password_hash))
        
        usuario = cursor.fetchone()
        conn.close()
        
        if usuario:
            return {
                'id': usuario[0],
                'username': usuario[1],
                'nombre_completo': usuario[2],
                'rol': usuario[3]
            }
        return None
    
    def registrar_entrada(self, usuario_id):
        """Registra la hora de entrada de un usuario"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        fecha_actual = datetime.now().strftime("%Y-%m-%d")
        hora_actual = datetime.now().strftime("%H:%M:%S")
        
        # Verificar si ya hay un registro de entrada para hoy
        cursor.execute('''
            SELECT id FROM asistencias 
            WHERE usuario_id = ? AND fecha = ? AND estado = 'activo'
        ''', (usuario_id, fecha_actual))
        
        if cursor.fetchone():
            conn.close()
            return False  # Ya hay una sesión activa
        
        cursor.execute('''
            INSERT INTO asistencias (usuario_id, fecha, hora_entrada, estado)
            VALUES (?, ?, ?, 'activo')
        ''', (usuario_id, fecha_actual, hora_actual))
        
        conn.commit()
        
        # Sincronizar con Firebase
        if self.firebase_enabled:
            try:
                self.fs.collection('asistencias').document(f"{usuario_id}_{fecha_actual}").set({
                    'usuario_id': usuario_id,
                    'fecha': fecha_actual,
                    'hora_entrada': hora_actual,
                    'estado': 'activo',
                    'tiempo_trabajado': 0,
                    'tiempo_break': 0
                })
            except Exception as e:
                print(f"Error al sincronizar entrada con Firebase: {e}")

        conn.close()
        return True
    
    def iniciar_break(self, usuario_id):
        """Registra el inicio de un break"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        fecha_actual = datetime.now().strftime("%Y-%m-%d")
        hora_actual = datetime.now().strftime("%H:%M:%S")
        
        cursor.execute('''
            SELECT id, inicio_break FROM asistencias 
            WHERE usuario_id = ? AND fecha = ? AND estado = 'activo'
        ''', (usuario_id, fecha_actual))
        
        sesion = cursor.fetchone()
        if not sesion:
            conn.close()
            return False, "No hay sesión activa"
        
        if sesion[1]:  # Ya tiene un break iniciado
            conn.close()
            return False, "Ya hay un break en curso"
        
        cursor.execute('''
            UPDATE asistencias 
            SET inicio_break = ?
            WHERE id = ?
        ''', (hora_actual, sesion[0]))
        
        conn.commit()
        
        # Sincronizar con Firebase
        if self.firebase_enabled:
            try:
                self.fs.collection('asistencias').document(f"{usuario_id}_{fecha_actual}").update({
                    'inicio_break': hora_actual
                })
            except Exception as e:
                print(f"Error al sincronizar inicio break con Firebase: {e}")

        conn.close()
        return True, "Break iniciado"
    
    def finalizar_break(self, usuario_id):
        """Registra el fin de un break y calcula el tiempo"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        fecha_actual = datetime.now().strftime("%Y-%m-%d")
        hora_actual = datetime.now().strftime("%H:%M:%S")
        
        cursor.execute('''
            SELECT id, inicio_break, tiempo_break FROM asistencias 
            WHERE usuario_id = ? AND fecha = ? AND estado = 'activo'
        ''', (usuario_id, fecha_actual))
        
        sesion = cursor.fetchone()
        if not sesion or not sesion[1]:
            conn.close()
            return False, "No hay break activo"
        
        # Calcular tiempo de break
        inicio = datetime.strptime(sesion[1], "%H:%M:%S")
        fin = datetime.strptime(hora_actual, "%H:%M:%S")
        tiempo_break_actual = (fin - inicio).total_seconds() / 3600  # en horas
        tiempo_break_total = sesion[2] + tiempo_break_actual
        
        cursor.execute('''
            UPDATE asistencias 
            SET fin_break = ?, tiempo_break = ?, inicio_break = NULL
            WHERE id = ?
        ''', (hora_actual, tiempo_break_total, sesion[0]))
        
        conn.commit()
        
        # Sincronizar con Firebase
        if self.firebase_enabled:
            try:
                self.fs.collection('asistencias').document(f"{usuario_id}_{fecha_actual}").update({
                    'fin_break': hora_actual,
                    'tiempo_break': tiempo_break_total,
                    'inicio_break': firestore.DELETE_FIELD
                })
            except Exception as e:
                print(f"Error al sincronizar fin break con Firebase: {e}")

        conn.close()
        return True, "Break finalizado"
    
    def registrar_salida(self, usuario_id):
        """Registra la hora de salida y calcula el tiempo trabajado"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        fecha_actual = datetime.now().strftime("%Y-%m-%d")
        hora_actual = datetime.now().strftime("%H:%M:%S")
        
        # Buscar la sesión activa
        cursor.execute('''
            SELECT id, hora_entrada, tiempo_break, inicio_break FROM asistencias 
            WHERE usuario_id = ? AND fecha = ? AND estado = 'activo'
        ''', (usuario_id, fecha_actual))
        
        sesion = cursor.fetchone()
        if not sesion:
            conn.close()
            return False
        
        # Si hay un break en curso, finalizarlo primero
        if sesion[3]:
            self.finalizar_break(usuario_id)
            # Volver a obtener la sesión actualizada
            cursor.execute('''
                SELECT id, hora_entrada, tiempo_break FROM asistencias 
                WHERE usuario_id = ? AND fecha = ? AND estado = 'activo'
            ''', (usuario_id, fecha_actual))
            sesion = cursor.fetchone()
        
        # Calcular tiempo trabajado total
        entrada = datetime.strptime(sesion[1], "%H:%M:%S")
        salida = datetime.strptime(hora_actual, "%H:%M:%S")
        tiempo_total = (salida - entrada).total_seconds() / 3600  # en horas
        tiempo_trabajado = tiempo_total - sesion[2]  # Restar tiempo de breaks
        
        cursor.execute('''
            UPDATE asistencias 
            SET hora_salida = ?, tiempo_trabajado = ?, estado = 'cerrado'
            WHERE id = ?
        ''', (hora_actual, tiempo_trabajado, sesion[0]))
        
        conn.commit()
        
        # Sincronizar con Firebase
        if self.firebase_enabled:
            try:
                self.fs.collection('asistencias').document(f"{usuario_id}_{fecha_actual}").update({
                    'hora_salida': hora_actual,
                    'tiempo_trabajado': tiempo_trabajado,
                    'estado': 'cerrado'
                })
            except Exception as e:
                print(f"Error al sincronizar salida con Firebase: {e}")

        conn.close()
        return True
    
    def obtener_estado_sesion(self, usuario_id):
        """Obtiene el estado actual de la sesión del usuario"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        fecha_actual = datetime.now().strftime("%Y-%m-%d")
        
        cursor.execute('''
            SELECT hora_entrada, hora_salida, inicio_break, fin_break, tiempo_break, tiempo_trabajado
            FROM asistencias 
            WHERE usuario_id = ? AND fecha = ? AND estado = 'activo'
        ''', (usuario_id, fecha_actual))
        
        sesion = cursor.fetchone()
        conn.close()
        
        if sesion:
            return {
                'tiene_sesion': True,
                'hora_entrada': sesion[0],
                'hora_salida': sesion[1],
                'en_break': sesion[2] is not None,
                'inicio_break': sesion[2],
                'tiempo_break': sesion[4] or 0,
                'tiempo_trabajado': sesion[5] or 0
            }
        return {'tiene_sesion': False}
    
    def obtener_asistencias_usuario(self, usuario_id, fecha_inicio=None, fecha_fin=None):
        """Obtiene las asistencias de un usuario"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        if fecha_inicio and fecha_fin:
            cursor.execute('''
                SELECT fecha, hora_entrada, hora_salida, tiempo_break, tiempo_trabajado, estado
                FROM asistencias
                WHERE usuario_id = ? AND fecha BETWEEN ? AND ?
                ORDER BY fecha DESC
            ''', (usuario_id, fecha_inicio, fecha_fin))
        else:
            cursor.execute('''
                SELECT fecha, hora_entrada, hora_salida, tiempo_break, tiempo_trabajado, estado
                FROM asistencias
                WHERE usuario_id = ?
                ORDER BY fecha DESC
            ''', (usuario_id,))
        
        asistencias = cursor.fetchall()
        conn.close()
        return asistencias
    
    def obtener_todos_usuarios(self):
        """Obtiene todos los usuarios activos"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT id, username, nombre_completo, rol
            FROM usuarios
            WHERE activo = 1
            ORDER BY nombre_completo
        ''')
        
        usuarios = cursor.fetchall()
        conn.close()
        return usuarios
    
    def obtener_usuario_completo(self, usuario_id):
        """Obtiene todos los datos de un usuario incluyendo contraseña"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT id, username, password, nombre_completo, rol
            FROM usuarios
            WHERE id = ? AND activo = 1
        ''', (usuario_id,))
        
        usuario = cursor.fetchone()
        conn.close()
        return usuario
    
    def actualizar_usuario(self, usuario_id, username, password, nombre_completo, rol):
        """Actualiza los datos de un usuario"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        try:
            if password:  # Si se proporciona nueva contraseña
                password_hash = self.hash_password(password)
                cursor.execute('''
                    UPDATE usuarios 
                    SET username = ?, password = ?, nombre_completo = ?, rol = ?
                    WHERE id = ?
                ''', (username, password_hash, nombre_completo, rol, usuario_id))
            else:  # Mantener contraseña actual
                cursor.execute('''
                    UPDATE usuarios 
                    SET username = ?, nombre_completo = ?, rol = ?
                    WHERE id = ?
                ''', (username, nombre_completo, rol, usuario_id))
            
            conn.commit()
            
            # Sincronizar con Firebase
            if self.firebase_enabled:
                try:
                    self.fs.collection('usuarios').document(str(usuario_id)).update({
                        'username': username,
                        'nombre_completo': nombre_completo,
                        'rol': rol
                    })
                except Exception as e:
                    print(f"Error al sincronizar actualización de usuario con Firebase: {e}")

            conn.close()
            return True
        except sqlite3.IntegrityError:
            conn.close()
            return False
    
    def obtener_reporte_completo(self, fecha_inicio, fecha_fin):
        """Obtiene un reporte completo de asistencias incluyendo puntuación de puntualidad"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT 
                u.id,
                u.nombre_completo,
                COUNT(DISTINCT a.fecha) as dias_trabajados,
                COALESCE(SUM(a.tiempo_trabajado), 0) as horas_totales,
                COALESCE(SUM(a.tiempo_break), 0) as tiempo_break_total,
                COALESCE(AVG(a.tiempo_trabajado), 0) as promedio_horas,
                COALESCE(AVG(
                    CASE 
                        WHEN a.hora_entrada <= '09:30:00' THEN 100.0
                        WHEN a.hora_entrada <= '10:00:00' THEN 50.0
                        ELSE 0.0
                    END
                ), 0) as puntualidad
            FROM usuarios u
            LEFT JOIN asistencias a ON u.id = a.usuario_id 
                AND a.fecha BETWEEN ? AND ?
                AND a.estado = 'cerrado'
            WHERE u.rol = 'empleado' AND u.activo = 1
            GROUP BY u.id, u.nombre_completo
            ORDER BY horas_totales DESC
        ''', (fecha_inicio, fecha_fin))
        
        reporte = cursor.fetchall()
        conn.close()
        return reporte
    
    def obtener_asistencias_detalladas(self, fecha_inicio, fecha_fin):
        """Obtiene todas las asistencias detalladas para exportar"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT 
                u.nombre_completo,
                a.fecha,
                a.hora_entrada,
                a.hora_salida,
                a.tiempo_break,
                a.tiempo_trabajado,
                a.estado
            FROM asistencias a
            JOIN usuarios u ON a.usuario_id = u.id
            WHERE a.fecha BETWEEN ? AND ?
            ORDER BY a.fecha DESC, u.nombre_completo
        ''', (fecha_inicio, fecha_fin))
        
        asistencias = cursor.fetchall()
        conn.close()
        return asistencias
    
    def crear_usuario(self, username, password, nombre_completo, rol):
        """Crea un nuevo usuario o reactiva uno existente si fue eliminado"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        try:
            password_hash = self.hash_password(password)
            
            # Verificar si el usuario ya existe (incluyendo inactivos)
            cursor.execute("SELECT id, activo FROM usuarios WHERE username = ?", (username,))
            existente = cursor.fetchone()
            
            if existente:
                usuario_id, activo = existente
                if activo == 1:
                    conn.close()
                    return False  # El usuario ya existe y está activo
                else:
                    # Reactivar usuario eliminado
                    cursor.execute('''
                        UPDATE usuarios 
                        SET password = ?, nombre_completo = ?, rol = ?, activo = 1
                        WHERE id = ?
                    ''', (password_hash, nombre_completo, rol, usuario_id))
                    nuevo_id = usuario_id
            else:
                # Crear nuevo usuario
                cursor.execute('''
                    INSERT INTO usuarios (username, password, nombre_completo, rol)
                    VALUES (?, ?, ?, ?)
                ''', (username, password_hash, nombre_completo, rol))
                nuevo_id = cursor.lastrowid
            
            conn.commit()
            
            # Sincronizar con Firebase
            if self.firebase_enabled:
                try:
                    self.fs.collection('usuarios').document(str(nuevo_id)).set({
                        'id': nuevo_id,
                        'username': username,
                        'nombre_completo': nombre_completo,
                        'rol': rol,
                        'activo': 1
                    })
                except Exception as e:
                    print(f"Error al sincronizar usuario con Firebase: {e}")

            conn.close()
            return True
        except sqlite3.IntegrityError:
            conn.close()
            return False
    
    def eliminar_usuario(self, usuario_id):
        """Desactiva un usuario (borrado lógico)"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            UPDATE usuarios SET activo = 0 WHERE id = ?
        ''', (usuario_id,))
        
        conn.commit()
        
        # Sincronizar con Firebase
        if self.firebase_enabled:
            try:
                self.fs.collection('usuarios').document(str(usuario_id)).update({
                    'activo': 0
                })
            except Exception as e:
                print(f"Error al sincronizar eliminación de usuario con Firebase: {e}")

        conn.close()
        return True
    
    def clasificar_entrada(self, hora_entrada_str):
        """
        Clasifica la entrada según la hora:
        - Verde: Llegó a tiempo (antes de 9:30 AM)
        - Amarillo: Llegó con retraso moderado (9:31 - 10:00 AM)
        - Rojo: Llegó muy tarde (después de 10:00 AM)
        """
        try:
            hora_entrada = datetime.strptime(hora_entrada_str, "%H:%M:%S").time()
            hora_limite_verde = time(9, 30, 0)
            hora_limite_amarillo = time(10, 0, 0)
            
            if hora_entrada <= hora_limite_verde:
                return "verde"
            elif hora_entrada <= hora_limite_amarillo:
                return "amarillo"
            else:
                return "rojo"
        except:
            return "rojo"

    def clasificar_salida(self, hora_salida_str):
        """
        Clasifica la salida según la hora:
        - Verde: Salió a tiempo (a las 6:30 PM o después)
        - Amarillo: Salió un poco antes (5:30 PM - 6:29 PM)
        - Rojo: Salió muy antes (antes de 5:30 PM)
        """
        try:
            if not hora_salida_str or hora_salida_str == "En curso":
                return "ninguno"
            
            hora_salida = datetime.strptime(hora_salida_str, "%H:%M:%S").time()
            hora_limite_rojo = time(17, 30, 0)
            hora_limite_verde = time(18, 30, 0)
            
            if hora_salida >= hora_limite_verde:
                return "verde"
            elif hora_salida >= hora_limite_rojo:
                return "amarillo"
            else:
                return "rojo"
        except:
            return "ninguno"