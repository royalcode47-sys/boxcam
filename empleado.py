from PyQt5.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
                             QLabel, QPushButton, QTableWidget, QTableWidgetItem,
                             QMessageBox, QGroupBox, QFileDialog)
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QFont, QColor
from datetime import datetime
from database import Database
import openpyxl
from openpyxl.styles import Font as ExcelFont, Alignment, PatternFill
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER

class EmpleadoWindow(QMainWindow):
    def __init__(self, usuario):
        super().__init__()
        self.usuario = usuario
        self.db = Database()
        self.init_ui()
        self.actualizar_estado()
        
        # Timer para actualizar el reloj y estado
        self.timer = QTimer()
        self.timer.timeout.connect(self.actualizar_reloj)
        self.timer.timeout.connect(self.actualizar_tiempo_trabajado)
        self.timer.start(1000)  # Actualizar cada segundo
    
    def init_ui(self):
        self.setWindowTitle(f"Sistema Call Center - {self.usuario['nombre_completo']}")
        self.setGeometry(100, 100, 900, 650)
        self.setStyleSheet("""
            QMainWindow {
                background-color: #f8fafc;
            }
            QGroupBox {
                font-weight: bold;
                font-size: 15px;
                color: #1e293b;
                border: 1px solid #e2e8f0;
                border-radius: 12px;
                margin-top: 20px;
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
                font-size: 14px;
                color: #475569;
            }
            QPushButton {
                padding: 10px 18px;
                background-color: #0369a1;
                color: white;
                border: none;
                border-radius: 8px;
                font-size: 14px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #0ea5e9;
            }
            QPushButton:disabled {
                background-color: #cbd5e1;
                color: #94a3b8;
            }
            QPushButton#btn_salir {
                background-color: #ef4444;
            }
            QPushButton#btn_salir:hover {
                background-color: #f87171;
            }
            QPushButton#btn_break {
                background-color: #f59e0b;
                color: white;
            }
            QPushButton#btn_break:hover {
                background-color: #fbbf24;
            }
            QPushButton#btn_finalizar_break {
                background-color: #10b981;
            }
            QPushButton#btn_finalizar_break:hover {
                background-color: #34d399;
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
            QTableWidget {
                border: 1px solid #e2e8f0;
                border-radius: 10px;
                background-color: white;
                gridline-color: #f1f5f9;
                selection-background-color: #e0f2fe;
                selection-color: #0369a1;
                font-size: 13px;
                padding: 5px;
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
        """)
        
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        main_layout = QVBoxLayout()
        main_layout.setSpacing(15)
        main_layout.setContentsMargins(20, 20, 20, 20)
        
        # Header
        header_layout = QHBoxLayout()
        
        info_layout = QVBoxLayout()
        self.label_bienvenida = QLabel(f"Bienvenido, {self.usuario['nombre_completo']}")
        font = QFont()
        font.setPointSize(16)
        font.setBold(True)
        self.label_bienvenida.setFont(font)
        info_layout.addWidget(self.label_bienvenida)
        
        self.label_fecha = QLabel()
        self.actualizar_reloj()
        info_layout.addWidget(self.label_fecha)
        
        header_layout.addLayout(info_layout)
        header_layout.addStretch()
        
        btn_cerrar = QPushButton("Cerrar Sesión")
        btn_cerrar.setObjectName("btn_salir")
        btn_cerrar.clicked.connect(self.cerrar_sesion)
        btn_cerrar.setFixedWidth(150)
        header_layout.addWidget(btn_cerrar)
        
        main_layout.addLayout(header_layout)
        
        # Panel de control de asistencia
        grupo_control = QGroupBox("Control de Asistencia")
        control_layout = QVBoxLayout()
        
        # Estado actual
        estado_layout = QHBoxLayout()
        
        self.label_estado = QLabel("Estado: Sin sesión")
        font_estado = QFont()
        font_estado.setPointSize(14)
        font_estado.setBold(True)
        self.label_estado.setFont(font_estado)
        estado_layout.addWidget(self.label_estado)
        
        estado_layout.addStretch()
        control_layout.addLayout(estado_layout)
        
        # Información de tiempo
        info_tiempo_layout = QHBoxLayout()
        
        self.label_entrada = QLabel("Hora de entrada: --:--:--")
        info_tiempo_layout.addWidget(self.label_entrada)
        
        self.label_tiempo_trabajado = QLabel("Tiempo trabajado: 0h 0m 0s")
        info_tiempo_layout.addWidget(self.label_tiempo_trabajado)
        
        self.label_tiempo_break = QLabel("Tiempo en break: 0h 0m")
        info_tiempo_layout.addWidget(self.label_tiempo_break)
        
        control_layout.addLayout(info_tiempo_layout)
        
        # Botones de control
        botones_layout = QHBoxLayout()
        
        self.btn_break = QPushButton("Iniciar Break")
        self.btn_break.setObjectName("btn_break")
        self.btn_break.clicked.connect(self.iniciar_break)
        self.btn_break.setEnabled(False)
        botones_layout.addWidget(self.btn_break)
        
        self.btn_finalizar_break = QPushButton("Finalizar Break")
        self.btn_finalizar_break.setObjectName("btn_finalizar_break")
        self.btn_finalizar_break.clicked.connect(self.finalizar_break)
        self.btn_finalizar_break.setEnabled(False)
        self.btn_finalizar_break.setVisible(False)
        botones_layout.addWidget(self.btn_finalizar_break)
        
        botones_layout.addStretch()
        control_layout.addLayout(botones_layout)
        
        grupo_control.setLayout(control_layout)
        main_layout.addWidget(grupo_control)
        
        # Historial de asistencias
        grupo_historial = QGroupBox("Mi Historial de Asistencias")
        historial_layout = QVBoxLayout()
        
        # Botones de exportación
        export_layout = QHBoxLayout()
        export_layout.addStretch()
        
        btn_export_excel = QPushButton("Exportar Hoja de Cálculo")
        btn_export_excel.setObjectName("btn_exportar")
        btn_export_excel.clicked.connect(self.exportar_excel)
        export_layout.addWidget(btn_export_excel)
        
        btn_export_pdf = QPushButton("Exportar PDF")
        btn_export_pdf.setObjectName("btn_pdf")
        btn_export_pdf.clicked.connect(self.exportar_pdf)
        export_layout.addWidget(btn_export_pdf)
        
        historial_layout.addLayout(export_layout)
        
        self.tabla_asistencias = QTableWidget()
        self.tabla_asistencias.setColumnCount(6)
        self.tabla_asistencias.setHorizontalHeaderLabels([
            "Fecha", "Entrada", "Salida", "Tiempo Break", "Tiempo Trabajado", "Estado"
        ])
        self.tabla_asistencias.setColumnWidth(0, 120)
        self.tabla_asistencias.setColumnWidth(1, 120)
        self.tabla_asistencias.setColumnWidth(2, 120)
        self.tabla_asistencias.setColumnWidth(3, 150)
        self.tabla_asistencias.setColumnWidth(4, 150)
        self.tabla_asistencias.setColumnWidth(5, 100)
        self.tabla_asistencias.setEditTriggers(QTableWidget.NoEditTriggers)
        
        self.cargar_historial()
        
        historial_layout.addWidget(self.tabla_asistencias)
        grupo_historial.setLayout(historial_layout)
        main_layout.addWidget(grupo_historial)
        
        central_widget.setLayout(main_layout)
    
    def actualizar_reloj(self):
        ahora = datetime.now()
        fecha_hora = ahora.strftime("%A, %d de %B de %Y - %H:%M:%S")
        self.label_fecha.setText(fecha_hora)
    
    def actualizar_estado(self):
        """Actualiza el estado de la sesión actual"""
        estado = self.db.obtener_estado_sesion(self.usuario['id'])
        
        if estado['tiene_sesion']:
            self.label_estado.setText("Estado: Sesión Activa ✓")
            self.label_estado.setStyleSheet("color: #00b894;")
            self.label_entrada.setText(f"Hora de entrada: {estado['hora_entrada']}")
            
            # Configurar botones según estado
            if estado['en_break']:
                self.btn_break.setVisible(False)
                self.btn_finalizar_break.setVisible(True)
                self.btn_finalizar_break.setEnabled(True)
                self.label_estado.setText("Estado: En Break ☕")
                self.label_estado.setStyleSheet("color: #fdcb6e;")
            else:
                self.btn_break.setVisible(True)
                self.btn_break.setEnabled(True)
                self.btn_finalizar_break.setVisible(False)
            
            # Mostrar tiempo de break acumulado
            if estado['tiempo_break'] > 0:
                horas_break = int(estado['tiempo_break'])
                minutos_break = int((estado['tiempo_break'] - horas_break) * 60)
                self.label_tiempo_break.setText(f"Tiempo en break: {horas_break}h {minutos_break}m")
        else:
            self.label_estado.setText("Estado: Sin sesión")
            self.label_estado.setStyleSheet("color: #636e72;")
            self.label_entrada.setText("Hora de entrada: --:--:--")
            self.btn_break.setEnabled(False)
            self.btn_finalizar_break.setEnabled(False)
    
    def actualizar_tiempo_trabajado(self):
        """Actualiza el contador de tiempo trabajado en tiempo real"""
        estado = self.db.obtener_estado_sesion(self.usuario['id'])
        
        if estado['tiene_sesion'] and estado['hora_entrada']:
            try:
                entrada = datetime.strptime(estado['hora_entrada'], "%H:%M:%S")
                ahora = datetime.now()
                entrada_hoy = datetime.combine(ahora.date(), entrada.time())
                
                if estado['en_break']:
                    # Si está en break, calcular desde el inicio del break
                    inicio_break = datetime.strptime(estado['inicio_break'], "%H:%M:%S")
                    inicio_break_hoy = datetime.combine(ahora.date(), inicio_break.time())
                    tiempo_break_actual = (ahora - inicio_break_hoy).total_seconds()
                    
                    horas = int(tiempo_break_actual // 3600)
                    minutos = int((tiempo_break_actual % 3600) // 60)
                    segundos = int(tiempo_break_actual % 60)
                    
                    self.label_tiempo_trabajado.setText(f"Break actual: {horas}h {minutos}m {segundos}s")
                else:
                    # Calcular tiempo total trabajado
                    tiempo_total = (ahora - entrada_hoy).total_seconds()
                    tiempo_trabajado = tiempo_total - (estado['tiempo_break'] * 3600)
                    
                    horas = int(tiempo_trabajado // 3600)
                    minutos = int((tiempo_trabajado % 3600) // 60)
                    segundos = int(tiempo_trabajado % 60)
                    
                    self.label_tiempo_trabajado.setText(f"Tiempo trabajado: {horas}h {minutos}m {segundos}s")
            except:
                pass
    
    def iniciar_break(self):
        exito, mensaje = self.db.iniciar_break(self.usuario['id'])
        
        if exito:
            QMessageBox.information(self, "Break Iniciado", "Su break ha sido registrado")
            self.actualizar_estado()
            self.cargar_historial()
        else:
            QMessageBox.warning(self, "Error", mensaje)
    
    def finalizar_break(self):
        exito, mensaje = self.db.finalizar_break(self.usuario['id'])
        
        if exito:
            QMessageBox.information(self, "Break Finalizado", "Ha regresado de su break")
            self.actualizar_estado()
            self.cargar_historial()
        else:
            QMessageBox.warning(self, "Error", mensaje)
    
    def cargar_historial(self):
        """Carga el historial de asistencias del usuario"""
        asistencias = self.db.obtener_asistencias_usuario(self.usuario['id'])
        
        self.tabla_asistencias.setRowCount(len(asistencias))
        
        for i, asist in enumerate(asistencias):
            # Fecha
            self.tabla_asistencias.setItem(i, 0, QTableWidgetItem(asist[0]))
            
            # Hora entrada con color
            item_entrada = QTableWidgetItem(asist[1] or "--:--:--")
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
            
            # Hora salida con color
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
                horas_break = int(asist[3])
                minutos_break = int((asist[3] - horas_break) * 60)
                self.tabla_asistencias.setItem(i, 3, QTableWidgetItem(f"{horas_break}h {minutos_break}m"))
            else:
                self.tabla_asistencias.setItem(i, 3, QTableWidgetItem("0h 0m"))
            
            # Tiempo trabajado
            if asist[4]:
                horas = int(asist[4])
                minutos = int((asist[4] - horas) * 60)
                self.tabla_asistencias.setItem(i, 4, QTableWidgetItem(f"{horas}h {minutos}m"))
            else:
                self.tabla_asistencias.setItem(i, 4, QTableWidgetItem("--"))
            
            # Estado
            estado_texto = "Activo" if asist[5] == "activo" else "Cerrado"
            self.tabla_asistencias.setItem(i, 5, QTableWidgetItem(estado_texto))
    
    def exportar_excel(self):
        filename, _ = QFileDialog.getSaveFileName(
            self,
            "Guardar Mi Reporte Excel",
            f"mi_reporte_{self.usuario['username']}_{datetime.now().strftime('%Y%m%d')}.xlsx",
            "Excel Files (*.xlsx)"
        )
        
        if not filename:
            return
        
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Mi Historial"
        
        # Título
        ws['A1'] = f"Historial de Asistencias - {self.usuario['nombre_completo']}"
        ws['A1'].font = ExcelFont(size=14, bold=True)
        ws.merge_cells('A1:F1')
        
        # Encabezados
        headers = ["Fecha", "Entrada", "Salida", "Break", "Trabajado", "Estado"]
        for col, header in enumerate(headers, start=1):
            cell = ws.cell(row=3, column=col)
            cell.value = header
            cell.font = ExcelFont(bold=True, color="FFFFFF")
            cell.fill = PatternFill(start_color="0369a1", end_color="0369a1", fill_type="solid")
            cell.alignment = Alignment(horizontal="center")
        
        # Datos
        asistencias = self.db.obtener_asistencias_usuario(self.usuario['id'])
        for row_idx, asist in enumerate(asistencias, start=4):
            ws.cell(row=row_idx, column=1, value=asist[0])
            ws.cell(row=row_idx, column=2, value=asist[1] or "--")
            ws.cell(row=row_idx, column=3, value=asist[2] or "En curso")
            
            # Break
            if asist[3]:
                h = int(asist[3])
                m = int((asist[3] - h) * 60)
                ws.cell(row=row_idx, column=4, value=f"{h}h {m}m")
            else:
                ws.cell(row=row_idx, column=4, value="0h 0m")
            
            # Trabajado
            if asist[4]:
                h = int(asist[4])
                m = int((asist[4] - h) * 60)
                ws.cell(row=row_idx, column=5, value=f"{h}h {m}m")
            else:
                ws.cell(row=row_idx, column=5, value="--")
            
            ws.cell(row=row_idx, column=6, value="Activo" if asist[5] == "activo" else "Cerrado")
        
        # Ajustar ancho
        for col in ws.columns:
            max_length = 0
            column = col[2].column_letter  # Usar fila 3 (headers) que no está combinada
            for cell in col:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except: pass
            ws.column_dimensions[column].width = max_length + 2
            
        wb.save(filename)
        QMessageBox.information(self, "Éxito", f"Reporte Excel guardado como '{filename}'")

    def exportar_pdf(self):
        filename, _ = QFileDialog.getSaveFileName(
            self,
            "Guardar Mi Reporte PDF",
            f"mi_reporte_{self.usuario['username']}_{datetime.now().strftime('%Y%m%d')}.pdf",
            "PDF Files (*.pdf)"
        )
        
        if not filename:
            return
        
        doc = SimpleDocTemplate(filename, pagesize=letter)
        elements = []
        styles = getSampleStyleSheet()
        
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=16,
            textColor=colors.HexColor('#0369a1'),
            spaceAfter=30,
            alignment=TA_CENTER
        )
        
        title = Paragraph(f"Historial de Asistencias - {self.usuario['nombre_completo']}", title_style)
        elements.append(title)
        
        data = [["Fecha", "Entrada", "Salida", "Break", "Trabajado", "Estado"]]
        asistencias = self.db.obtener_asistencias_usuario(self.usuario['id'])
        
        for asist in asistencias:
            h_b, m_b = int(asist[3] or 0), int(((asist[3] or 0) % 1) * 60)
            h_t, m_t = int(asist[4] or 0), int(((asist[4] or 0) % 1) * 60)
            
            data.append([
                asist[0],
                asist[1] or "--",
                asist[2] or "En curso",
                f"{h_b}h {m_b}m",
                f"{h_t}h {m_t}m" if asist[4] else "--",
                "Activo" if asist[5] == "activo" else "Cerrado"
            ])
            
        table = Table(data, colWidths=[1.2*inch, 1.2*inch, 1.2*inch, 1.2*inch, 1.2*inch, 1.0*inch])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#0369a1')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('GRID', (0, 0), (-1, -1), 1, colors.grey),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.whitesmoke, colors.white])
        ]))
        
        elements.append(table)
        doc.build(elements)
        QMessageBox.information(self, "Éxito", f"Reporte PDF guardado como '{filename}'")

    def cerrar_sesion(self):
        respuesta = QMessageBox.question(
            self,
            "Cerrar Sesión",
            "¿Está seguro que desea cerrar sesión?\nSe registrará su hora de salida.",
            QMessageBox.Yes | QMessageBox.No
        )
        
        if respuesta == QMessageBox.Yes:
            self.db.registrar_salida(self.usuario['id'])
            self.close()
    
    def closeEvent(self, event):
        """No registrar salida automáticamente al cerrar la ventana"""
        event.accept()