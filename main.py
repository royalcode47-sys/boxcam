import sys
from PyQt5.QtWidgets import QApplication
from auth import LoginWindow
from empleado import EmpleadoWindow
from admin import AdminWindow

def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Sistema Call Center")
    
    # Mostrar ventana de login
    login = LoginWindow()
    
    if login.exec_():
        usuario = login.usuario_actual
        
        # Abrir ventana según el rol
        if usuario['rol'] == 'admin':
            ventana = AdminWindow(usuario)
        else:
            ventana = EmpleadoWindow(usuario)
        
        ventana.show()
        sys.exit(app.exec_())

if __name__ == "__main__":
    main()