from PyQt5.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
                             QLabel, QPushButton, QTableWidget, QTableWidgetItem,
                             QComboBox, QMessageBox, QTabWidget, QGroupBox,
                             QLineEdit, QDialog, QFormLayout, QDateEdit, QCheckBox,
                             QFileDialog)
from PyQt5.QtCore import Qt, QDate
from PyQt5.QtGui import QFont, QColor
from datetime import datetime, timedelta
from database import Database
import openpyxl
from openpyxl.styles import Font as ExcelFont, Alignment, PatternFill
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT

class AdminWindow(QMainWindow):
    def __init__(self, usuario):
        super().__init__()
        self.usuario = usuario
        self.db = Database()
        self.init_ui()
    
    def init_ui(self):
        self.setWindowTitle(f"Panel de Administración - {self.usuario['nombre_completo']}")
        self.setGeometry(100, 100, 1200, 800)
        self.setStyleSheet("""
            QMainWindow {
                background-color: #f8fafc;
            }
            QTabWidget::pane {
                border: 1px solid #e2e8f0;
                border-radius: 12px;
                background-color: #ffffff;
                margin-top: -1px;
            }
            QTabBar::tab {
                background-color: #f1f5f9;
                color: #64748b;
                padding: 12px 25px;
                margin-right: 4px;
                border: 1px solid #e2e8f0;
                border-bottom: none;
                border-top-left-radius: 8px;
                border-top-right-radius: 8px;
                font-weight: bold;
                font-size: 11px;
            }
            QTabBar::tab:selected {
                background-color: #0284c7;
                color: white;
                border: 1px solid #0284c7;
            }
            QTabBar::tab:hover:!selected {
                background-color: #e2e8f0;
                color: #0f172a;
            }
            QGroupBox {
                font-weight: bold;
                font-size: 15px;
                color: #1e293b;
                border: 1px solid #e2e8f0;
                border-radius: 12px;
                margin-top: 15px;
                padding-top: 20px;
                background-color: #ffffff;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 15px;
                padding: 0 8px;
                color: #0284c7;
            }
            QLabel {
                font-size: 13px;
                color: #475569;
            }
            QPushButton {
                padding: 10px 18px;
                background-color: #0369a1;
                color: white;
                border: none;
                border-radius: 8px;
                font-size: 13px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #0ea5e9;
            }
            QPushButton#btn_salir {
                background-color: #ef4444;
            }
            QPushButton#btn_salir:hover {
                background-color: #f87171;
            }
            QPushButton#btn_exportar {
                background-color: #0d9488;
            }
            QPushButton#btn_exportar:hover {
                background-color: #14b8a6;
            }
            QPushButton#btn_pdf {
                background-color: #be123c;
            }
            QPushButton#btn_pdf:hover {
                background-color: #e11d48;
            }
            QPushButton#btn_editar {
                background-color: #f59e0b;
                color: white;
            }
            QPushButton#btn_editar:hover {
                background-color: #fbbf24;
            }
            QTableWidget {
                border: 1px solid #e2e8f0;
                border-radius: 8px;
                background-color: white;
                gridline-color: #f1f5f9;
                selection-background-color: #e0f2fe;
                selection-color: #0369a1;
                font-size: 13px;
            }
            QHeaderView::section {
                background-color: #f1f5f9;
                padding: 10px;
                border: none;
                border-right: 1px solid #e2e8f0;
                border-bottom: 2px solid #e2e8f0;
                font-weight: bold;
                color: #475569;
            }
            QComboBox, QDateEdit, QLineEdit {
                padding: 10px;
                border: 1px solid #e2e8f0;
                border-radius: 8px;
                background-color: white;
                color: #1e293b;
            }
            QComboBox:focus, QDateEdit:focus, QLineEdit:focus {
                border: 2px solid #38bdf8;
            }
        """)
        
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        main_layout = QVBoxLayout()
        main_layout.setSpacing(15)
        main_layout.setContentsMargins(20, 20, 20, 20)
        
        # Header
        header_layout = QHBoxLayout()
        
        titulo = QLabel("Panel de Administración")
        font = QFont()
        font.setPointSize(18)
        font.setBold(True)
        titulo.setFont(font)
        header_layout.addWidget(titulo)
        
        header_layout.addStretch()
        
        btn_cerrar = QPushButton("Cerrar Sesión")
        btn_cerrar.setObjectName("btn_salir")
        btn_cerrar.clicked.connect(self.close)
        btn_cerrar.setFixedWidth(150)
        header_layout.addWidget(btn_cerrar)
        
        main_layout.addLayout(header_layout)
        
        # Tabs
        self.tabs = QTabWidget()
        
        # Tab 1: Reportes
        self.tab_reportes = self.crear_tab_reportes()
        self.tabs.addTab(self.tab_reportes, "Estadísticas")
        
        # Tab 2: Asistencias
        self.tab_asistencias = self.crear_tab_asistencias()
        self.tabs.addTab(self.tab_asistencias, "Asistencias")
        
        # Tab 3: Usuarios
        self.tab_usuarios = self.crear_tab_usuarios()
        self.tabs.addTab(self.tab_usuarios, "Usuarios")
        
        main_layout.addWidget(self.tabs)
        central_widget.setLayout(main_layout)
        
        # Cargar datos iniciales
        self.cargar_reporte_diario()
    
    def crear_tab_reportes(self):
        tab = QWidget()
        layout = QVBoxLayout()
        
        # Controles de filtro
        filtros_group = QGroupBox("Seleccionar Período")
        filtros_layout = QHBoxLayout()
        
        self.combo_periodo = QComboBox()
        self.combo_periodo.addItems(["Hoy", "Esta Semana", "Este Mes", "Personalizado"])
        self.combo_periodo.currentTextChanged.connect(self.cambiar_periodo)
        filtros_layout.addWidget(QLabel("Período:"))
        filtros_layout.addWidget(self.combo_periodo)
        
        self.fecha_inicio = QDateEdit()
        self.fecha_inicio.setCalendarPopup(True)
        self.fecha_inicio.setDate(QDate.currentDate())
        self.fecha_inicio.setEnabled(False)
        filtros_layout.addWidget(QLabel("Desde:"))
        filtros_layout.addWidget(self.fecha_inicio)
        
        self.fecha_fin = QDateEdit()
        self.fecha_fin.setCalendarPopup(True)
        self.fecha_fin.setDate(QDate.currentDate())
        self.fecha_fin.setEnabled(False)
        filtros_layout.addWidget(QLabel("Hasta:"))
        filtros_layout.addWidget(self.fecha_fin)
        
        btn_actualizar = QPushButton("Actualizar")
        btn_actualizar.clicked.connect(self.actualizar_reporte)
        filtros_layout.addWidget(btn_actualizar)
        
        btn_exportar_excel = QPushButton("Hoja de Cálculo")
        btn_exportar_excel.setObjectName("btn_exportar")
        btn_exportar_excel.clicked.connect(self.exportar_excel)
        filtros_layout.addWidget(btn_exportar_excel)
        
        btn_exportar_pdf = QPushButton("PDF")
        btn_exportar_pdf.setObjectName("btn_pdf")
        btn_exportar_pdf.clicked.connect(self.exportar_pdf)
        filtros_layout.addWidget(btn_exportar_pdf)
        
        filtros_layout.addStretch()
        
        filtros_group.setLayout(filtros_layout)
        layout.addWidget(filtros_group)
        
        # Tabla de reporte
        self.tabla_reporte = QTableWidget()
        self.tabla_reporte.setColumnCount(6)
        self.tabla_reporte.setHorizontalHeaderLabels([
            "Empleado", "Días Trabajados", "Horas Totales", 
            "Tiempo Break", "Promedio Horas/Día", "Puntualidad"
        ])
        self.tabla_reporte.setColumnWidth(0, 200)
        self.tabla_reporte.setColumnWidth(1, 150)
        self.tabla_reporte.setColumnWidth(2, 150)
        self.tabla_reporte.setColumnWidth(3, 150)
        self.tabla_reporte.setColumnWidth(4, 180)
        self.tabla_reporte.setColumnWidth(5, 150)
        self.tabla_reporte.setEditTriggers(QTableWidget.NoEditTriggers)
        
        layout.addWidget(self.tabla_reporte)
        
        tab.setLayout(layout)
        return tab
    
    def crear_tab_asistencias(self):
        tab = QWidget()
        layout = QVBoxLayout()
        
        # Selector de empleado
        filtro_layout = QHBoxLayout()
        filtro_layout.addWidget(QLabel("Empleado:"))
        
        self.combo_empleado_asist = QComboBox()
        self.cargar_empleados_combo(self.combo_empleado_asist)
        self.combo_empleado_asist.currentTextChanged.connect(self.cargar_asistencias)
        filtro_layout.addWidget(self.combo_empleado_asist)
        
        filtro_layout.addStretch()
        layout.addLayout(filtro_layout)
        
        # Tabla de asistencias
        self.tabla_asistencias = QTableWidget()
        self.tabla_asistencias.setColumnCount(6)
        self.tabla_asistencias.setHorizontalHeaderLabels([
            "Fecha", "Hora Entrada", "Hora Salida", "Tiempo Break", "Tiempo Trabajado", "Estado"
        ])
        self.tabla_asistencias.setColumnWidth(0, 120)
        self.tabla_asistencias.setColumnWidth(1, 150)
        self.tabla_asistencias.setColumnWidth(2, 150)
        self.tabla_asistencias.setColumnWidth(3, 150)
        self.tabla_asistencias.setColumnWidth(4, 150)
        self.tabla_asistencias.setColumnWidth(5, 120)
        self.tabla_asistencias.setEditTriggers(QTableWidget.NoEditTriggers)
        
        layout.addWidget(self.tabla_asistencias)
        
        tab.setLayout(layout)
        return tab
    
    def crear_tab_usuarios(self):
        tab = QWidget()
        layout = QVBoxLayout()
        
        # Botones de acción
        botones_layout = QHBoxLayout()
        
        btn_nuevo = QPushButton("➕ Nuevo Usuario")
        btn_nuevo.clicked.connect(self.crear_usuario)
        botones_layout.addWidget(btn_nuevo)
        
        btn_editar = QPushButton("✏️ Editar Usuario")
        btn_editar.setObjectName("btn_editar")
        btn_editar.clicked.connect(self.editar_usuario)
        botones_layout.addWidget(btn_editar)
        
        btn_eliminar = QPushButton("🗑️ Eliminar Usuario")
        btn_eliminar.setObjectName("btn_salir")
        btn_eliminar.clicked.connect(self.eliminar_usuario)
        botones_layout.addWidget(btn_eliminar)
        
        botones_layout.addStretch()
        layout.addLayout(botones_layout)
        
        # Tabla de usuarios con contraseñas visibles
        self.tabla_usuarios = QTableWidget()
        self.tabla_usuarios.setColumnCount(5)
        self.tabla_usuarios.setHorizontalHeaderLabels([
            "ID", "Usuario", "Contraseña", "Nombre Completo", "Rol"
        ])
        self.tabla_usuarios.setColumnWidth(0, 60)
        self.tabla_usuarios.setColumnWidth(1, 150)
        self.tabla_usuarios.setColumnWidth(2, 200)
        self.tabla_usuarios.setColumnWidth(3, 300)
        self.tabla_usuarios.setColumnWidth(4, 120)
        self.tabla_usuarios.setEditTriggers(QTableWidget.NoEditTriggers)
        self.tabla_usuarios.setSelectionBehavior(QTableWidget.SelectRows)
        
        self.cargar_usuarios()
        
        layout.addWidget(self.tabla_usuarios)
        
        tab.setLayout(layout)
        return tab
    
    def cargar_empleados_combo(self, combo):
        usuarios = self.db.obtener_todos_usuarios()
        combo.clear()
        combo.addItem("Todos", -1)
        for usuario in usuarios:
            if usuario[3] == "empleado":
                combo.addItem(f"{usuario[2]} ({usuario[1]})", usuario[0])
    
    def cambiar_periodo(self, texto):
        if texto == "Personalizado":
            self.fecha_inicio.setEnabled(True)
            self.fecha_fin.setEnabled(True)
        else:
            self.fecha_inicio.setEnabled(False)
            self.fecha_fin.setEnabled(False)
            
            hoy = QDate.currentDate()
            
            if texto == "Hoy":
                self.fecha_inicio.setDate(hoy)
                self.fecha_fin.setDate(hoy)
            elif texto == "Esta Semana":
                inicio_semana = hoy.addDays(-(hoy.dayOfWeek() - 1))
                self.fecha_inicio.setDate(inicio_semana)
                self.fecha_fin.setDate(hoy)
            elif texto == "Este Mes":
                inicio_mes = QDate(hoy.year(), hoy.month(), 1)
                self.fecha_inicio.setDate(inicio_mes)
                self.fecha_fin.setDate(hoy)
    
    def cargar_reporte_diario(self):
        self.combo_periodo.setCurrentText("Hoy")
        self.actualizar_reporte()
    
    def actualizar_reporte(self):
        fecha_ini = self.fecha_inicio.date().toString("yyyy-MM-dd")
        fecha_fin = self.fecha_fin.date().toString("yyyy-MM-dd")
        
        reporte = self.db.obtener_reporte_completo(fecha_ini, fecha_fin)
        
        self.tabla_reporte.setRowCount(len(reporte))
        
        for i, fila in enumerate(reporte):
            self.tabla_reporte.setItem(i, 0, QTableWidgetItem(fila[1]))  # Nombre
            self.tabla_reporte.setItem(i, 1, QTableWidgetItem(str(fila[2])))  # Días
            
            # Horas totales
            horas = int(fila[3])
            minutos = int((fila[3] - horas) * 60)
            self.tabla_reporte.setItem(i, 2, QTableWidgetItem(f"{horas}h {minutos}m"))
            
            # Tiempo break
            horas_break = int(fila[4])
            minutos_break = int((fila[4] - horas_break) * 60)
            self.tabla_reporte.setItem(i, 3, QTableWidgetItem(f"{horas_break}h {minutos_break}m"))
            
            # Promedio
            horas_prom = int(fila[5])
            minutos_prom = int((fila[5] - horas_prom) * 60)
            self.tabla_reporte.setItem(i, 4, QTableWidgetItem(f"{horas_prom}h {minutos_prom}m"))
            
            # Puntualidad real
            puntualidad = int(fila[6])
            self.tabla_reporte.setItem(i, 5, QTableWidgetItem(f"{puntualidad}%"))
    
    def cargar_asistencias(self):
        empleado_id = self.combo_empleado_asist.currentData()
        
        if empleado_id == -1:
            return
        
        asistencias = self.db.obtener_asistencias_usuario(empleado_id)
        
        self.tabla_asistencias.setRowCount(len(asistencias))
        
        for i, asist in enumerate(asistencias):
            self.tabla_asistencias.setItem(i, 0, QTableWidgetItem(asist[0]))
            
            # Entrada con color
            item_entrada = QTableWidgetItem(asist[1] or "--")
            if asist[1]:
                clasificacion = self.db.clasificar_entrada(asist[1])
                if clasificacion == "verde":
                    item_entrada.setBackground(QColor("#00b894"))
                    item_entrada.setForeground(QColor("white"))
                elif clasificacion == "amarillo":
                    item_entrada.setBackground(QColor("#fdcb6e"))
                    item_entrada.setForeground(QColor("#2d3436"))
                elif clasificacion == "rojo":
                    item_entrada.setBackground(QColor("#d63031"))
                    item_entrada.setForeground(QColor("white"))
            self.tabla_asistencias.setItem(i, 1, item_entrada)
            
            # Salida con color
            item_salida = QTableWidgetItem(asist[2] or "En curso")
            if asist[2] and asist[2] != "En curso":
                clas_salida = self.db.clasificar_salida(asist[2])
                if clas_salida == "verde":
                    item_salida.setBackground(QColor("#00b894"))
                    item_salida.setForeground(QColor("white"))
                elif clas_salida == "amarillo":
                    item_salida.setBackground(QColor("#fdcb6e"))
                    item_salida.setForeground(QColor("#2d3436"))
                elif clas_salida == "rojo":
                    item_salida.setBackground(QColor("#d63031"))
                    item_salida.setForeground(QColor("white"))
            self.tabla_asistencias.setItem(i, 2, item_salida)
            
            # Tiempo break
            if asist[3]:
                h_b = int(asist[3])
                m_b = int((asist[3] - h_b) * 60)
                self.tabla_asistencias.setItem(i, 3, QTableWidgetItem(f"{h_b}h {m_b}m"))
            else:
                self.tabla_asistencias.setItem(i, 3, QTableWidgetItem("0h 0m"))
            
            # Tiempo trabajado
            if asist[4]:
                h = int(asist[4])
                m = int((asist[4] - h) * 60)
                self.tabla_asistencias.setItem(i, 4, QTableWidgetItem(f"{h}h {m}m"))
            else:
                self.tabla_asistencias.setItem(i, 4, QTableWidgetItem("--"))
            
            estado_texto = "Activo" if asist[5] == "activo" else "Cerrado"
            self.tabla_asistencias.setItem(i, 5, QTableWidgetItem(estado_texto))
    
    def cargar_usuarios(self):
        """Carga usuarios mostrando contraseñas en texto plano"""
        usuarios = self.db.obtener_todos_usuarios()
        
        self.tabla_usuarios.setRowCount(len(usuarios))
        
        for i, usuario in enumerate(usuarios):
            self.tabla_usuarios.setItem(i, 0, QTableWidgetItem(str(usuario[0])))
            self.tabla_usuarios.setItem(i, 1, QTableWidgetItem(usuario[1]))
            
            # Obtener contraseña del usuario (mostrar asteriscos por defecto)
            usuario_completo = self.db.obtener_usuario_completo(usuario[0])
            if usuario_completo:
                # Mostrar hash (primeros 20 caracteres)
                password_display = usuario_completo[2][:20] + "..."
                self.tabla_usuarios.setItem(i, 2, QTableWidgetItem(password_display))
            else:
                self.tabla_usuarios.setItem(i, 2, QTableWidgetItem("••••••••"))
            
            self.tabla_usuarios.setItem(i, 3, QTableWidgetItem(usuario[2]))
            self.tabla_usuarios.setItem(i, 4, QTableWidgetItem(usuario[3]))
    
    def crear_usuario(self):
        dialog = DialogoUsuario(self, modo="crear")
        if dialog.exec_():
            datos = dialog.obtener_datos()
            
            if self.db.crear_usuario(
                datos['username'], 
                datos['password'], 
                datos['nombre'], 
                datos['rol']
            ):
                QMessageBox.information(self, "Éxito", "Usuario creado correctamente")
                self.cargar_usuarios()
                self.cargar_empleados_combo(self.combo_empleado_asist)
            else:
                QMessageBox.critical(self, "Error", "El nombre de usuario ya existe")
    
    def editar_usuario(self):
        fila_seleccionada = self.tabla_usuarios.currentRow()
        
        if fila_seleccionada == -1:
            QMessageBox.warning(self, "Advertencia", "Seleccione un usuario")
            return
        
        usuario_id = int(self.tabla_usuarios.item(fila_seleccionada, 0).text())
        usuario_data = self.db.obtener_usuario_completo(usuario_id)
        
        if not usuario_data:
            QMessageBox.critical(self, "Error", "No se pudo cargar el usuario")
            return
        
        dialog = DialogoUsuario(self, modo="editar", datos_usuario=usuario_data)
        if dialog.exec_():
            datos = dialog.obtener_datos()
            
            if self.db.actualizar_usuario(
                usuario_id,
                datos['username'],
                datos['password'],  # Puede ser vacío si no se cambió
                datos['nombre'],
                datos['rol']
            ):
                QMessageBox.information(self, "Éxito", "Usuario actualizado correctamente")
                self.cargar_usuarios()
                self.cargar_empleados_combo(self.combo_empleado_asist)
            else:
                QMessageBox.critical(self, "Error", "No se pudo actualizar el usuario")
    
    def eliminar_usuario(self):
        fila_seleccionada = self.tabla_usuarios.currentRow()
        
        if fila_seleccionada == -1:
            QMessageBox.warning(self, "Advertencia", "Seleccione un usuario")
            return
        
        usuario_id = int(self.tabla_usuarios.item(fila_seleccionada, 0).text())
        nombre = self.tabla_usuarios.item(fila_seleccionada, 3).text()
        
        respuesta = QMessageBox.question(
            self,
            "Confirmar",
            f"¿Está seguro de eliminar al usuario '{nombre}'?",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if respuesta == QMessageBox.Yes:
            self.db.eliminar_usuario(usuario_id)
            QMessageBox.information(self, "Éxito", "Usuario eliminado correctamente")
            self.cargar_usuarios()
            self.cargar_empleados_combo(self.combo_empleado_asist)
    
    def exportar_excel(self):
        fecha_ini = self.fecha_inicio.date().toString("yyyy-MM-dd")
        fecha_fin = self.fecha_fin.date().toString("yyyy-MM-dd")
        
        filename, _ = QFileDialog.getSaveFileName(
            self,
            "Guardar Reporte Excel",
            f"reporte_asistencias_{fecha_ini}_a_{fecha_fin}.xlsx",
            "Excel Files (*.xlsx)"
        )
        
        if not filename:
            return
        
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Reporte Asistencias"
        
        # Título
        ws['A1'] = f"Reporte de Asistencias - {fecha_ini} a {fecha_fin}"
        ws['A1'].font = ExcelFont(size=14, bold=True)
        ws.merge_cells('A1:G1')
        
        # Encabezados
        headers = ["Empleado", "Fecha", "Entrada", "Salida", "Break", "Trabajado", "Estado"]
        
        for col, header in enumerate(headers, start=1):
            cell = ws.cell(row=3, column=col)
            cell.value = header
            cell.font = ExcelFont(bold=True)
            cell.fill = PatternFill(start_color="0984e3", end_color="0984e3", fill_type="solid")
            cell.alignment = Alignment(horizontal="center")
        
        # Datos
        asistencias = self.db.obtener_asistencias_detalladas(fecha_ini, fecha_fin)
        
        for row_idx, asist in enumerate(asistencias, start=4):
            ws.cell(row=row_idx, column=1, value=asist[0])  # Nombre
            ws.cell(row=row_idx, column=2, value=asist[1])  # Fecha
            ws.cell(row=row_idx, column=3, value=asist[2] or "--")  # Entrada
            ws.cell(row=row_idx, column=4, value=asist[3] or "En curso")  # Salida
            
            # Break
            if asist[4]:
                h = int(asist[4])
                m = int((asist[4] - h) * 60)
                ws.cell(row=row_idx, column=5, value=f"{h}h {m}m")
            else:
                ws.cell(row=row_idx, column=5, value="0h 0m")
            
            # Trabajado
            if asist[5]:
                h = int(asist[5])
                m = int((asist[5] - h) * 60)
                ws.cell(row=row_idx, column=6, value=f"{h}h {m}m")
            else:
                ws.cell(row=row_idx, column=6, value="--")
            
            estado = "Activo" if asist[6] == "activo" else "Cerrado"
            ws.cell(row=row_idx, column=7, value=estado)
        
        # Ajustar ancho
        for col in ws.columns:
            max_length = 0
            column = col[2].column_letter  # Usar fila 3 (headers) que no está combinada
            for cell in col:
                try:
                    cell_len = len(str(cell.value)) if cell.value is not None else 0
                    if cell_len > max_length:
                        max_length = cell_len
                except:
                    pass
            adjusted_width = (max_length + 2)
            ws.column_dimensions[column].width = adjusted_width
        
        wb.save(filename)
        QMessageBox.information(self, "Éxito", f"Reporte exportado como '{filename}'")
    
    def exportar_pdf(self):
        fecha_ini = self.fecha_inicio.date().toString("yyyy-MM-dd")
        fecha_fin = self.fecha_fin.date().toString("yyyy-MM-dd")
        
        filename, _ = QFileDialog.getSaveFileName(
            self,
            "Guardar Reporte PDF",
            f"reporte_asistencias_{fecha_ini}_a_{fecha_fin}.pdf",
            "PDF Files (*.pdf)"
        )
        
        if not filename:
            return
        
        doc = SimpleDocTemplate(filename, pagesize=letter)
        elements = []
        
        # Estilos
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=16,
            textColor=colors.HexColor('#0984e3'),
            spaceAfter=30,
            alignment=TA_CENTER
        )
        
        # Título
        title = Paragraph(f"Reporte de Asistencias<br/>{fecha_ini} a {fecha_fin}", title_style)
        elements.append(title)
        elements.append(Spacer(1, 0.2*inch))
        
        # Datos de la tabla
        data = [["Empleado", "Fecha", "Entrada", "Salida", "Break", "Trabajado", "Estado"]]
        
        asistencias = self.db.obtener_asistencias_detalladas(fecha_ini, fecha_fin)
        
        for asist in asistencias:
            # Break
            if asist[4]:
                h_b = int(asist[4])
                m_b = int((asist[4] - h_b) * 60)
                break_str = f"{h_b}h {m_b}m"
            else:
                break_str = "0h 0m"
            
            # Trabajado
            if asist[5]:
                h_t = int(asist[5])
                m_t = int((asist[5] - h_t) * 60)
                trabajado_str = f"{h_t}h {m_t}m"
            else:
                trabajado_str = "--"
            
            estado = "Activo" if asist[6] == "activo" else "Cerrado"
            
            data.append([
                asist[0][:20],  # Nombre (truncado)
                asist[1],
                asist[2] or "--",
                asist[3] or "En curso",
                break_str,
                trabajado_str,
                estado
            ])
        
        # Crear tabla
        table = Table(data, colWidths=[1.5*inch, 0.9*inch, 0.9*inch, 0.9*inch, 0.8*inch, 0.9*inch, 0.8*inch])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#0984e3')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('FONTSIZE', (0, 1), (-1, -1), 8),
        ]))
        
        elements.append(table)
        
        # Generar PDF
        doc.build(elements)
        QMessageBox.information(self, "Éxito", f"Reporte PDF exportado como '{filename}'")


class DialogoUsuario(QDialog):
    def __init__(self, parent=None, modo="crear", datos_usuario=None):
        super().__init__(parent)
        self.modo = modo
        self.datos_usuario = datos_usuario
        
        if modo == "crear":
            self.setWindowTitle("Crear Nuevo Usuario")
        else:
            self.setWindowTitle("Editar Usuario")
        
        self.setFixedSize(450, 350)
        self.init_ui()
    
    def init_ui(self):
        layout = QFormLayout()
        
        self.input_username = QLineEdit()
        layout.addRow("Usuario:", self.input_username)
        
        self.input_password = QLineEdit()
        self.input_password.setPlaceholderText("Dejar vacío para mantener actual" if self.modo == "editar" else "")
        layout.addRow("Contraseña:", self.input_password)
        
        # Checkbox para mostrar contraseña
        self.check_mostrar_pass = QCheckBox("Mostrar contraseña")
        self.check_mostrar_pass.stateChanged.connect(self.toggle_password_visibility)
        layout.addRow("", self.check_mostrar_pass)
        
        self.input_nombre = QLineEdit()
        layout.addRow("Nombre Completo:", self.input_nombre)
        
        self.combo_rol = QComboBox()
        self.combo_rol.addItems(["empleado", "admin"])
        layout.addRow("Rol:", self.combo_rol)
        
        # Si es edición, cargar datos
        if self.modo == "editar" and self.datos_usuario:
            self.input_username.setText(self.datos_usuario[1])
            self.input_nombre.setText(self.datos_usuario[3])
            self.combo_rol.setCurrentText(self.datos_usuario[4])
        
        botones_layout = QHBoxLayout()
        
        btn_guardar = QPushButton("Guardar")
        btn_guardar.clicked.connect(self.validar_y_aceptar)
        botones_layout.addWidget(btn_guardar)
        
        btn_cancelar = QPushButton("Cancelar")
        btn_cancelar.clicked.connect(self.reject)
        botones_layout.addWidget(btn_cancelar)
        
        layout.addRow(botones_layout)
        
        self.setLayout(layout)
    
    def toggle_password_visibility(self, state):
        if state == Qt.Checked:
            self.input_password.setEchoMode(QLineEdit.Normal)
        else:
            self.input_password.setEchoMode(QLineEdit.Password)
    
    def validar_y_aceptar(self):
        username = self.input_username.text().strip()
        password = self.input_password.text()
        nombre = self.input_nombre.text().strip()
        
        if not username or not nombre:
            QMessageBox.warning(self, "Error", "Usuario y nombre son obligatorios")
            return
        
        if self.modo == "crear" and not password:
            QMessageBox.warning(self, "Error", "La contraseña es obligatoria para crear usuario")
            return
        
        self.accept()
    
    def obtener_datos(self):
        return {
            'username': self.input_username.text().strip(),
            'password': self.input_password.text(),
            'nombre': self.input_nombre.text().strip(),
            'rol': self.combo_rol.currentText()
        }