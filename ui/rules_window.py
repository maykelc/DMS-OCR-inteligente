# ui/rules_window.py
from PyQt6.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
                             QComboBox, QLabel, QLineEdit, QPushButton, 
                             QTabWidget, QFileDialog, QMessageBox, QTableWidget, 
                             QTableWidgetItem, QHeaderView, QScrollArea)
from PyQt6.QtGui import QFont
from PyQt6.QtCore import Qt

from core.rules_manager import get_available_templates, load_template_data, save_rules_to_template
from utils.logger_config import logger

class RulesWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Configurador de Nomenclatura Dinámica y Reglas")
        self.resize(750, 550)
        self.current_variables = []
        self.init_ui()
        self.reload_templates()

    def init_ui(self):
        main_layout = QVBoxLayout()
        main_layout.setSpacing(15)

        # --- SECCIÓN SUPERIOR: SELECCIÓN DE PLANTILLA ---
        selector_layout = QHBoxLayout()
        lbl_select = QLabel("1. Selecciona la Plantilla Base:")
        lbl_select.setFont(QFont("Arial", 10, QFont.Weight.Bold))
        
        self.combo_templates = QComboBox()
        self.combo_templates.currentIndexChanged.connect(self.on_template_selected)
        
        selector_layout.addWidget(lbl_select)
        selector_layout.addWidget(self.combo_templates, 1)
        main_layout.addLayout(selector_layout)

        # Mostrar variables disponibles (informativo)
        self.lbl_vars_disponibles = QLabel("Variables detectadas: Ninguna (Selecciona una plantilla)")
        self.lbl_vars_disponibles.setStyleSheet("color: #2980b9; font-weight: bold;")
        self.lbl_vars_disponibles.setWordWrap(True)
        main_layout.addWidget(self.lbl_vars_disponibles)

        # --- SECCIÓN CENTRAL: PESTAÑAS (TABS) ---
        self.tabs = QTabWidget()
        self.tabs.setEnabled(False) # Desactivado hasta que se elija un template

        # Pestaña 1: Nombre Dinámico del Archivo
        self.tab_naming = QWidget()
        self.init_tab_naming()
        self.tabs.addTab(self.tab_naming, "🏷️ Nomenclatura Dinámica")

        # Pestaña 2: Reglas de Enrutamiento de Carpetas
        self.tab_routing = QWidget()
        self.init_tab_routing()
        self.tabs.addTab(self.tab_routing, "📂 Reglas de Destino")

        main_layout.addWidget(self.tabs)

        # --- SECCIÓN INFERIOR: GUARDAR TODO ---
        self.btn_save_all = QPushButton("💾 Guardar Configuración de Reglas")
        self.btn_save_all.setFont(QFont("Arial", 11, QFont.Weight.Bold))
        self.btn_save_all.setMinimumHeight(45)
        self.btn_save_all.setEnabled(False)
        self.btn_save_all.clicked.connect(self.save_all_config)
        main_layout.addWidget(self.btn_save_all)

        central_widget = QWidget()
        central_widget.setLayout(main_layout)
        self.setCentralWidget(central_widget)

    def init_tab_naming(self):
        layout = QVBoxLayout()
        layout.setSpacing(10)

        info = QLabel("Instrucciones: Haz clic en los botones de las variables para añadirlas al nombre.\n"
                      "Puedes escribir texto o símbolos adicionales libremente.\n"
                      "Ejemplo: {ot} - de {cliente} - impresora {serie}")
        info.setStyleSheet("color: #7f8c8d;")
        layout.addWidget(info)

        # Contenedor visual para los botones dinámicos de las variables
        self.vars_buttons_layout = QHBoxLayout()
        self.vars_buttons_layout.setAlignment(Qt.AlignmentFlag.AlignLeft)
        
        vars_container = QWidget()
        vars_container.setLayout(self.vars_buttons_layout)
        
        # Añadimos un pequeño Scroll por si hay demasiadas variables
        scroll_vars = QScrollArea()
        scroll_vars.setWidget(vars_container)
        scroll_vars.setWidgetResizable(True)
        scroll_vars.setMaximumHeight(70)
        scroll_vars.setStyleSheet("border: none;")
        layout.addWidget(scroll_vars)

        # Input de texto
        layout_input = QHBoxLayout()
        self.txt_pattern = QLineEdit()
        self.txt_pattern.setPlaceholderText("Haz clic en las variables arriba o escribe aquí...")
        self.txt_pattern.setFont(QFont("Arial", 11))
        self.txt_pattern.setMinimumHeight(35)
        layout_input.addWidget(self.txt_pattern)
        
        layout.addLayout(layout_input)
        layout.addStretch()
        self.tab_naming.setLayout(layout)

    def init_tab_routing(self):
        layout = QVBoxLayout()
        layout.setSpacing(10)

        form_layout = QHBoxLayout()
        
        self.combo_rule_var = QComboBox()
        
        self.combo_operator = QComboBox()
        self.combo_operator.addItems(["Igual a", "Contiene"])
        
        self.txt_rule_value = QLineEdit()
        self.txt_rule_value.setPlaceholderText("Valor a buscar...")
        
        btn_browse_dest = QPushButton("📁 Destino")
        btn_browse_dest.clicked.connect(self.browse_destination_folder)
        self.selected_dest_folder = ""

        btn_add_rule = QPushButton("➕ Añadir Regla")
        btn_add_rule.clicked.connect(self.add_rule_to_table)

        form_layout.addWidget(self.combo_rule_var)
        form_layout.addWidget(self.combo_operator)
        form_layout.addWidget(self.txt_rule_value)
        form_layout.addWidget(btn_browse_dest)
        form_layout.addWidget(btn_add_rule)
        layout.addLayout(form_layout)

        self.table_rules = QTableWidget(0, 4)
        self.table_rules.setHorizontalHeaderLabels(["Variable", "Condición", "Valor Esperado", "Carpeta de Destino"])
        self.table_rules.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self.table_rules)

        self.tab_routing.setLayout(layout)

    # --- LÓGICA DE EVENTOS INTERNOS ---
    
    def reload_templates(self):
        try:
            self.combo_templates.clear()
            templates = get_available_templates()
            if templates:
                self.combo_templates.addItem("-- Selecciona una plantilla --")
                self.combo_templates.addItems(templates)
            else:
                self.combo_templates.addItem("No se encontraron plantillas (.json)")
        except Exception as e:
            logger.error(f"Error al recargar plantillas en la UI: {str(e)}", exc_info=True)

    def on_template_selected(self):
        template_name = self.combo_templates.currentText()
        if not template_name or template_name.startswith("--") or "No se encontraron" in template_name:
            self.tabs.setEnabled(False)
            self.btn_save_all.setEnabled(False)
            self.clear_variable_buttons()
            return

        try:
            data = load_template_data(template_name)
            if data and "zones" in data:
                self.current_variables = [zone["name"] for zone in data["zones"]]
                self.lbl_vars_disponibles.setText(f"Variables detectadas: {', '.join(self.current_variables)}")
                
                # Sincronizamos selectores de la pestaña de enrutamiento
                self.combo_rule_var.clear()
                self.combo_rule_var.addItems(self.current_variables)
                
                # Cargamos el patrón previo
                self.txt_pattern.setText(data.get("naming_pattern", ""))
                self.load_rules_into_table(data.get("routing_rules", []))
                
                # 1. Limpiamos botones antiguos
                self.clear_variable_buttons()
                
                # 2. Creamos los botones nuevos dinámicamente
                for var_name in self.current_variables:
                    btn = QPushButton(f"➕ {{{var_name}}}")
                    btn.setCursor(Qt.CursorShape.PointingHandCursor)
                    btn.setStyleSheet("""
                        QPushButton {
                            background-color: #e8f4f8; 
                            border: 1px solid #3498db; 
                            padding: 5px 10px; 
                            border-radius: 4px;
                            color: #2980b9;
                            font-weight: bold;
                        }
                        QPushButton:hover {
                            background-color: #3498db;
                            color: white;
                        }
                    """)
                    # Capturamos la variable actual en la lambda (v=var_name)
                    btn.clicked.connect(lambda checked, v=var_name: self.insert_variable_to_pattern(v))
                    self.vars_buttons_layout.addWidget(btn)
                
                self.tabs.setEnabled(True)
                self.btn_save_all.setEnabled(True)
            else:
                QMessageBox.warning(self, "Plantilla corrupta", "La plantilla seleccionada no posee un formato válido.")
        except Exception as e:
            logger.error(f"Fallo al procesar selección de plantilla: {str(e)}", exc_info=True)

    def clear_variable_buttons(self):
        """Elimina todos los botones del panel dinámico al cambiar de plantilla."""
        while self.vars_buttons_layout.count():
            item = self.vars_buttons_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()

    def insert_variable_to_pattern(self, var_name: str):
        """Inyecta el nombre de la variable exactamente donde está el cursor en el QLineEdit."""
        self.txt_pattern.insert(f"{{{var_name}}}")
        self.txt_pattern.setFocus() # Devolvemos el foco al input para que siga escribiendo

    def browse_destination_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "Seleccionar Carpeta de Destino para la Regla")
        if folder:
            self.selected_dest_folder = folder

    def add_rule_to_table(self):
        if not self.selected_dest_folder:
            QMessageBox.warning(self, "Falta Carpeta", "Por favor, selecciona una carpeta de destino antes de añadir la regla.")
            return
        
        var = self.combo_rule_var.currentText()
        op = self.combo_operator.currentText()
        val = self.txt_rule_value.text().strip()
        
        if not val:
            QMessageBox.warning(self, "Valor vacío", "Debes escribir un valor de comparación.")
            return

        row = self.table_rules.rowCount()
        self.table_rules.insertRow(row)
        self.table_rules.setItem(row, 0, QTableWidgetItem(var))
        self.table_rules.setItem(row, 1, QTableWidgetItem(op))
        self.table_rules.setItem(row, 2, QTableWidgetItem(val))
        self.table_rules.setItem(row, 3, QTableWidgetItem(self.selected_dest_folder))
        
        self.txt_rule_value.clear()
        self.selected_dest_folder = ""

    def load_rules_into_table(self, rules: list):
        self.table_rules.setRowCount(0)
        for rule in rules:
            row = self.table_rules.rowCount()
            self.table_rules.insertRow(row)
            self.table_rules.setItem(row, 0, QTableWidgetItem(rule.get("variable", "")))
            self.table_rules.setItem(row, 1, QTableWidgetItem(rule.get("operator", "")))
            self.table_rules.setItem(row, 2, QTableWidgetItem(rule.get("value", "")))
            self.table_rules.setItem(row, 3, QTableWidgetItem(rule.get("folder", "")))

    def save_all_config(self):
        template_name = self.combo_templates.currentText()
        pattern = self.txt_pattern.text().strip()
        
        if not pattern:
            QMessageBox.warning(self, "Falta Nomenclatura", "Debes ingresar una estructura de nombre para el PDF.")
            return
            
        routing_rules = []
        for row in range(self.table_rules.rowCount()):
            rule = {
                "variable": self.table_rules.item(row, 0).text(),
                "operator": self.table_rules.item(row, 1).text(),
                "value": self.table_rules.item(row, 2).text(),
                "folder": self.table_rules.item(row, 3).text()
            }
            routing_rules.append(rule)

        exito = save_rules_to_template(template_name, pattern, routing_rules)
        if exito:
            QMessageBox.information(self, "Éxito", "Nomenclatura y reglas guardadas correctamente.")
            self.close()
        else:
            QMessageBox.critical(self, "Error", "No se pudieron guardar las reglas. Revisa el log.")