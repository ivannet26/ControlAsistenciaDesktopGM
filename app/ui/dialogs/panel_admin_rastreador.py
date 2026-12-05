# app/ui/dialogs/panel_admin_rastreador.py
import unicodedata

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTableWidget, QTableWidgetItem, QHeaderView, QAbstractItemView, QWidget,
    QLineEdit,
)
from app.ui.dialogs.rastreador_auto import VentanaRastreadorAuto
from app.ui.custom_title_bar import CustomTitleBar


def _normalizar_texto(texto):
    texto = unicodedata.normalize("NFD", str(texto or "").casefold())
    return "".join(caracter for caracter in texto if unicodedata.category(caracter) != "Mn")


def _formatear_nombre(texto):
    return " ".join(str(texto or "").split()).title()


class _ItemUsuario(QTableWidgetItem):
    def __lt__(self, otro):
        if self.column() == 0:
            try:
                clave_propia = (0, int(self.text()))
            except ValueError:
                clave_propia = (1, _normalizar_texto(self.text()))
            try:
                clave_otra = (0, int(otro.text()))
            except ValueError:
                clave_otra = (1, _normalizar_texto(otro.text()))
            return clave_propia < clave_otra
        return _normalizar_texto(self.text()) < _normalizar_texto(otro.text())


class _IconoBusqueda(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(28, 28)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(QPen(QColor("#8ea0af"), 2))
        painter.drawEllipse(5, 5, 12, 12)
        painter.drawLine(15, 15, 21, 21)


class PanelAdminRastreador(QDialog):
    ALTO_FILA = 48
    ANCHO_ACCIONES = 180

    def __init__(self, client, parent=None, tracker_window=None):
        super().__init__(parent)
        self.client = client
        self.tracker_window = tracker_window  
        self._ventanas_vivo = {}
        self._total_usuarios = 0
        self._columna_orden = 0
        self._orden_descendente = True

        self.setWindowTitle("Panel de Administración - Monitoreo en Vivo")
        self.setWindowFlag(Qt.FramelessWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground, False)
        self.resize(900, 600)


        self.setStyleSheet("""
            QDialog {
                background-color: #0f1b26;
                border: 1px solid #22323d;
                border-radius: 8px;
            }
            QWidget#contenido {
                background-color: #0f1b26;
            }
            QLabel {
                color: #e6edf3;
                font-size: 13px;
            }
            QLabel#titulo {
                font-size: 18px;
                font-weight: bold;
                color: #ffffff;
            }
            QTableWidget {
                background-color: #0f1b26;
                alternate-background-color: #12212c;
                color: #e6edf3;
                border: 1px solid #22323d;
                font-size: 13px;
                outline: 0;
            }
            QTableWidget::item {
                padding: 8px 10px;
                border-bottom: 1px solid #1a2933;
            }
            QTableWidget::item:hover {
                background-color: #1a2c39;
            }
            QTableWidget::item:selected {
                background-color: #1b3a4b;
                color: #ffffff;
            }
            QHeaderView::section {
                background-color: #0f1b26;
                color: #8ea0af;
                font-weight: bold;
                font-size: 12px;
                border: none;
                border-bottom: 1px solid #22323d;
                padding: 10px;
            }
            QPushButton#btnVivo {
                background-color: #17364a;
                color: #8bd1f5;
                border: 1px solid #315c75;
                border-radius: 4px;
                padding: 0px 8px;
                font-weight: bold;
                font-size: 11px;
                min-height: 28px;
            }
            QPushButton#btnVivo:hover {
                background-color: #21465d;
                border-color: #4b8caf;
                color: #ffffff;
            }
            QPushButton#btnVivo:pressed {
                background-color: #122c3b;
            }
            QLineEdit#buscadorUsuarios {
                background-color: #0f1b26;
                color: #e6edf3;
                border: none;
                font-size: 13px;
                selection-background-color: #1b3a4b;
            }
            QPushButton#limpiarBusqueda {
                background: transparent;
                color: #8ea0af;
                border: none;
                font-size: 15px;
                font-weight: bold;
            }
            QPushButton#limpiarBusqueda:hover {
                color: #ffffff;
                background-color: #1a2c39;
                border-radius: 4px;
            }
            QWidget#barraBusqueda {
                background-color: #0f1b26;
                border: 1px solid #2a3b47;
                border-radius: 5px;
            }
            QScrollBar:vertical {
                background: #0f1b26;
                width: 7px;
                border: none;
            }
            QScrollBar::handle:vertical {
                background: #2a3a45;
                min-height: 30px;
                border-radius: 5px;
                margin: 2px;
            }
            QScrollBar::handle:vertical:hover { background: #3a4a55; }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                height: 0; background: none;
            }
            QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {
                background: none;
            }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self.title_bar = CustomTitleBar(
            self, "Monitoreo en Vivo - Administrador",
            mostrar_maximizar=True, mostrar_minimizar=True
        )
        self.title_bar.setStyleSheet(
            self.title_bar.styleSheet()
            + "\nQWidget#CustomTitleBar { background-color: #0f1b26; }"
        )
        layout.addWidget(self.title_bar)

        # Contenedor (objectName para que su estilo NO se propague a los hijos)
        contenido_widget = QWidget()
        contenido_widget.setObjectName("contenido")
        contenido = QVBoxLayout(contenido_widget)
        contenido.setContentsMargins(20, 20, 20, 20)
        contenido.setSpacing(12)

        lbl_titulo = QLabel("Usuarios en el sistema")
        lbl_titulo.setObjectName("titulo")
        contenido.addWidget(lbl_titulo)

        barra_busqueda = QWidget()
        barra_busqueda.setObjectName("barraBusqueda")
        layout_busqueda = QHBoxLayout(barra_busqueda)
        layout_busqueda.setContentsMargins(8, 2, 6, 2)
        layout_busqueda.setSpacing(6)
        layout_busqueda.addWidget(_IconoBusqueda())

        self.entrada_busqueda = QLineEdit()
        self.entrada_busqueda.setObjectName("buscadorUsuarios")
        self.entrada_busqueda.setPlaceholderText("Buscar por nombre, email o ID...")
        self.entrada_busqueda.setClearButtonEnabled(False)
        layout_busqueda.addWidget(self.entrada_busqueda, 1)

        self.btn_limpiar_busqueda = QPushButton("X")
        self.btn_limpiar_busqueda.setObjectName("limpiarBusqueda")
        self.btn_limpiar_busqueda.setFixedSize(28, 28)
        self.btn_limpiar_busqueda.setCursor(Qt.PointingHandCursor)
        self.btn_limpiar_busqueda.setToolTip("Limpiar búsqueda")
        layout_busqueda.addWidget(self.btn_limpiar_busqueda)
        contenido.addWidget(barra_busqueda)

        self.lbl_contador = QLabel("Mostrando 0 de 0 usuarios")
        self.lbl_contador.setStyleSheet("color: #8ea0af; font-size: 12px;")
        contenido.addWidget(self.lbl_contador)

        self.tabla = QTableWidget()
        self.tabla.setColumnCount(4)
        self.tabla.setHorizontalHeaderLabels(["ID", "Nombre", "Email", "Acciones"])
        self.tabla.verticalHeader().setVisible(False)
        self.tabla.verticalHeader().setDefaultSectionSize(self.ALTO_FILA)
        self.tabla.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.tabla.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.tabla.setSelectionMode(QAbstractItemView.SingleSelection)
        self.tabla.setFocusPolicy(Qt.NoFocus)          # quita el recuadro punteado
        self.tabla.setShowGrid(False)
        self.tabla.setAlternatingRowColors(True)
        self.tabla.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)

        h = self.tabla.horizontalHeader()
        h.setHighlightSections(False)
        h.setDefaultAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        h.setStretchLastSection(False)
        h.setSectionResizeMode(0, QHeaderView.Fixed)
        h.setSectionResizeMode(1, QHeaderView.Stretch)
        h.setSectionResizeMode(2, QHeaderView.Stretch)
        h.setSectionResizeMode(3, QHeaderView.Fixed)
        h.setSectionsClickable(True)
        h.setSortIndicatorShown(True)
        h.sectionClicked.connect(self._ordenar_por_columna)
        self.tabla.setColumnWidth(0, 64)
        self.tabla.setColumnWidth(3, self.ANCHO_ACCIONES)
        self.tabla.horizontalHeaderItem(0).setTextAlignment(Qt.AlignCenter)
        self.tabla.horizontalHeaderItem(3).setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)

        contenido.addWidget(self.tabla)
        self.lbl_sin_resultados = QLabel("No se encontraron usuarios")
        self.lbl_sin_resultados.setAlignment(Qt.AlignCenter)
        self.lbl_sin_resultados.setStyleSheet(
            "color: #8ea0af; font-size: 13px; padding: 12px;"
        )
        self.lbl_sin_resultados.hide()
        contenido.addWidget(self.lbl_sin_resultados)
        layout.addWidget(contenido_widget)

        self.entrada_busqueda.textChanged.connect(self._filtrar_usuarios)
        self.btn_limpiar_busqueda.clicked.connect(self.entrada_busqueda.clear)
        self._cargar_usuarios()

    def _crear_item(self, texto, centrado=False):
        item = _ItemUsuario(texto)
        alineacion = Qt.AlignCenter if centrado else (Qt.AlignLeft | Qt.AlignVCenter)
        item.setTextAlignment(alineacion)
        return item

    def _cargar_usuarios(self):
        """Hace una petición al backend para obtener la lista de usuarios."""
        try:
            usuarios = self.client.listar_usuarios()
        except AttributeError:
            print("[ADMIN] ⚠️ El ApiClient no tiene el método 'listar_usuarios'")
            usuarios = []
        except Exception as e:
            print(f"[ADMIN] ❌ Error cargando usuarios: {e}")
            usuarios = []

        self._total_usuarios = len(usuarios)
        self.tabla.setRowCount(0)
        for u in usuarios:
            fila = self.tabla.rowCount()
            self.tabla.insertRow(fila)
            self.tabla.setRowHeight(fila, self.ALTO_FILA)

            nombre_completo = _formatear_nombre(
                " ".join(str(u.get(campo) or "") for campo in ("nombre", "apellido"))
            )
            item_id = self._crear_item(str(u.get("id", "")), centrado=True)
            item_nombre = self._crear_item(nombre_completo)
            item_email = self._crear_item(str(u.get("email") or ""))
            item_nombre.setToolTip(nombre_completo)
            item_email.setToolTip(item_email.text())
            self.tabla.setItem(fila, 0, item_id)
            self.tabla.setItem(fila, 1, item_nombre)
            self.tabla.setItem(fila, 2, item_email)

            # Botón dentro de un contenedor con márgenes => centrado y sin cortarse
            btn = QPushButton("Visualizar Rastreador")
            btn.setObjectName("btnVivo")
            btn.setCursor(Qt.PointingHandCursor)
            btn.setFixedSize(148, 28)
            usuario = {
                campo: u.get(campo)
                for campo in ("id", "nombre", "apellido", "email")
            }
            btn.clicked.connect(
                lambda checked=False, uid=u.get("id"), nombre=u.get("nombre"), datos=usuario:
                self._abrir_monitor(uid, nombre, datos)
            )

            contenedor = QWidget()
            lay = QHBoxLayout(contenedor)
            lay.setContentsMargins(4, 4, 8, 4)
            lay.addWidget(btn, alignment=Qt.AlignRight | Qt.AlignVCenter)
            self.tabla.setCellWidget(fila, 3, contenedor)

        self.tabla.sortItems(0, Qt.DescendingOrder)
        self.tabla.horizontalHeader().setSortIndicator(0, Qt.DescendingOrder)
        self._filtrar_usuarios(self.entrada_busqueda.text())

    def _ordenar_por_columna(self, columna):
        if columna not in (0, 1, 2):
            return

        if columna == self._columna_orden:
            self._orden_descendente = not self._orden_descendente
        else:
            self._columna_orden = columna
            self._orden_descendente = False

        orden = Qt.DescendingOrder if self._orden_descendente else Qt.AscendingOrder
        self.tabla.sortItems(columna, orden)
        self.tabla.horizontalHeader().setSortIndicator(columna, orden)

    def _filtrar_usuarios(self, consulta):
        consulta_normalizada = _normalizar_texto(consulta)
        coincidencias = 0

        for fila in range(self.tabla.rowCount()):
            valores = (
                self.tabla.item(fila, columna).text()
                for columna in (0, 1, 2)
            )
            coincide = not consulta_normalizada or any(
                consulta_normalizada in _normalizar_texto(valor)
                for valor in valores
            )
            self.tabla.setRowHidden(fila, not coincide)
            if coincide:
                coincidencias += 1

        self.lbl_contador.setText(
            f"Mostrando {coincidencias} de {self._total_usuarios} usuarios"
        )
        self.lbl_sin_resultados.setVisible(coincidencias == 0)

    def _abrir_monitor(self, usuario_id, nombre, usuario=None):
        """Abre la ventana del rastreador conectada al WebSocket de este usuario."""
        if usuario_id in self._ventanas_vivo and self._ventanas_vivo[usuario_id].isVisible():
            self._ventanas_vivo[usuario_id].raise_()
            self._ventanas_vivo[usuario_id].activateWindow()
            return

        print(f"[ADMIN] Abriendo monitor en vivo para {nombre} (ID: {usuario_id})")
        
        # --- USAMOS LA REFERENCIA QUE GUARDAMOS EN EL __init__ ---
        cb = None
        if self.tracker_window and hasattr(self.tracker_window, "obtener_registros_rastreador"):
            cb = self.tracker_window.obtener_registros_rastreador
            print("[ADMIN] ✓ Callback encontrado")
        else:
            print("[ADMIN] ⚠️ No se encontró el TrackerWindow")

        # Creamos la ventana SIN parent (independiente) pero CON callback
        ventana = VentanaRastreadorAuto(
            parent=None,                  
            cargar_datos_cb=cb,           
            usuario_id=usuario_id,
            registros=[],  
            grupo=[],
            usuario=usuario or {},
        )
        ventana.setWindowTitle(f"Monitoreo en Vivo: {nombre}")
        
        self._ventanas_vivo[usuario_id] = ventana
        ventana.show()