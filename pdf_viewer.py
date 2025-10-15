import sys
from PyQt6.QtWidgets import (QApplication, QMainWindow, QFileDialog,
                             QGraphicsView, QGraphicsScene, QPushButton,
                             QLabel, QVBoxLayout, QWidget, QToolBar)
from PyQt6.QtGui import QPixmap, QImage, QAction, QPainter
from PyQt6.QtCore import Qt, QDir, QRect
from PyQt6.QtPrintSupport import QPrinter, QPrintDialog

# Upewnij się, że poppler-qt6 jest zainstalowany i dostępny w PATH lub w systemie
try:
    from PyQt6 import sip
    import fitz  # PyMuPDF jako alternatywa

    USE_PYMUPDF = True
except ImportError:
    USE_PYMUPDF = False
    print("Uwaga: PyMuPDF nie jest zainstalowane. Spróbuj: pip install PyMuPDF")


class PDFViewer(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Prosta Przeglądarka PDF")
        self.resize(800, 600)

        self.graphics_scene = QGraphicsScene(self)
        self.graphics_view = QGraphicsView(self.graphics_scene)
        self.setCentralWidget(self.graphics_view)

        self.pdf_document = None
        self.current_page = 0
        self.total_pages = 0
        # Skala powiększenia (1.0 = 100%). Będzie używana do renderowania strony.
        self.zoom_scale = 1.0
        self.min_zoom = 0.25
        self.max_zoom = 4.0
        self.zoom_step = 0.1

        self._create_menu()
        self._create_toolbar()

        self.update_page_display()
        self._update_navigation_buttons()

    def _create_menu(self):
        menu_bar = self.menuBar()
        file_menu = menu_bar.addMenu("&Plik")

        open_action = QAction("&Otwórz PDF...", self)
        open_action.triggered.connect(self.open_pdf)
        file_menu.addAction(open_action)
        # Dodaj akcję drukowania
        print_action = QAction("&Drukuj...", self)
        print_action.triggered.connect(self.print_pdf)
        file_menu.addAction(print_action)

    def _create_toolbar(self):
        toolbar = QToolBar("Nawigacja", self)
        self.addToolBar(toolbar)

        self.prev_page_button = QPushButton("Poprzednia strona", self)
        self.next_page_button = QPushButton("Następna strona", self)
        self.page_label = QLabel("Strona: -/-", self)
        # Przyciski powiększania/zmniejszania
        self.zoom_out_button = QPushButton("−", self)
        self.zoom_out_button.setToolTip("Pomniejsz")
        self.zoom_in_button = QPushButton("+", self)
        self.zoom_in_button.setToolTip("Powiększ")
        self.zoom_label = QLabel("100%", self)
        # Przycisk drukowania
        self.print_button = QPushButton("Drukuj", self)
        self.print_button.setToolTip("Drukuj dokument")

        toolbar.addWidget(self.prev_page_button)
        toolbar.addWidget(self.next_page_button)
        toolbar.addWidget(self.page_label)
        toolbar.addSeparator()
        toolbar.addWidget(self.zoom_out_button)
        toolbar.addWidget(self.zoom_in_button)
        toolbar.addWidget(self.zoom_label)
        toolbar.addSeparator()
        toolbar.addWidget(self.print_button)

        self.prev_page_button.clicked.connect(self.show_previous_page)
        self.next_page_button.clicked.connect(self.show_next_page)
        self.zoom_in_button.clicked.connect(self.zoom_in)
        self.zoom_out_button.clicked.connect(self.zoom_out)
        self.print_button.clicked.connect(self.print_pdf)

    def open_pdf(self):
        file_path, _ = QFileDialog.getOpenFileName(self,
                                                   "Otwórz plik PDF",
                                                   QDir.homePath(),
                                                   "Pliki PDF (*.pdf)")

        if file_path:
            if not USE_PYMUPDF:
                print("Błąd: Brak biblioteki do obsługi PDF.")
                print("Zainstaluj PyMuPDF: pip install PyMuPDF")
                return

            try:
                self.pdf_document = fitz.open(file_path)
                self.total_pages = len(self.pdf_document)
                self.current_page = 0
                # Reset skali po otwarciu nowego dokumentu
                self.zoom_scale = 1.0
                self.display_page(self.current_page)
                self.update_page_display()
                self._update_navigation_buttons()
                self._update_zoom_ui()
                self.setWindowTitle(f"Prosta Przeglądarka PDF - {file_path.split('/')[-1]}")
            except Exception as e:
                print(f"Błąd: Nie można otworzyć pliku PDF: {e}")
                self.pdf_document = None
                self.total_pages = 0
                self.current_page = 0
                self.update_page_display()
                self._update_navigation_buttons()
                self._update_zoom_ui()
                self.setWindowTitle("Prosta Przeglądarka PDF")

    def display_page(self, page_index):
        if not self.pdf_document or not (0 <= page_index < self.total_pages):
            self.graphics_scene.clear()
            return

        try:
            page = self.pdf_document[page_index]
            # Renderowanie strony z uwzględnieniem bieżącej skali
            base_zoom = 2.0  # podstawowa jakość renderu
            mat = fitz.Matrix(base_zoom * self.zoom_scale, base_zoom * self.zoom_scale)
            pix = page.get_pixmap(matrix=mat)

            # Konwersja do QImage
            img_data = pix.samples
            qimage = QImage(img_data, pix.width, pix.height, pix.stride, QImage.Format.Format_RGB888)

            self.graphics_scene.clear()
            pixmap = QPixmap.fromImage(qimage)
            self.graphics_scene.addPixmap(pixmap)
            # Ustaw tryb przeciągania, aby można było przesuwać widok po powiększeniu
            self.graphics_view.setDragMode(QGraphicsView.DragMode.ScrollHandDrag)
        except Exception as e:
            print(f"Błąd podczas wyświetlania strony: {e}")

    def show_next_page(self):
        if self.pdf_document and self.current_page < self.total_pages - 1:
            self.current_page += 1
            self.display_page(self.current_page)
            self.update_page_display()
            self._update_navigation_buttons()

    def show_previous_page(self):
        if self.pdf_document and self.current_page > 0:
            self.current_page -= 1
            self.display_page(self.current_page)
            self.update_page_display()
            self._update_navigation_buttons()

    def update_page_display(self):
        if self.pdf_document:
            self.page_label.setText(f"Strona: {self.current_page + 1}/{self.total_pages}")
        else:
            self.page_label.setText("Strona: -/-")

    def _update_navigation_buttons(self):
        has_doc = self.pdf_document is not None
        if has_doc:
            self.prev_page_button.setEnabled(self.current_page > 0)
            self.next_page_button.setEnabled(self.current_page < self.total_pages - 1)
        else:
            self.prev_page_button.setEnabled(False)
            self.next_page_button.setEnabled(False)
        # Zaktualizuj też stan przycisków zoomu i drukowania
        self._update_zoom_ui()
        if hasattr(self, "print_button"):
            self.print_button.setEnabled(has_doc)

    def zoom_in(self):
        if not self.pdf_document:
            return
        self.zoom_scale = min(self.max_zoom, round(self.zoom_scale + self.zoom_step, 2))
        self.display_page(self.current_page)
        self._update_zoom_ui()

    def zoom_out(self):
        if not self.pdf_document:
            return
        self.zoom_scale = max(self.min_zoom, round(self.zoom_scale - self.zoom_step, 2))
        self.display_page(self.current_page)
        self._update_zoom_ui()

    def _update_zoom_ui(self):
        # Aktualizacja etykiety i blokada przycisków na granicach
        if hasattr(self, "zoom_label"):
            self.zoom_label.setText(f"{int(self.zoom_scale * 100)}%")
        if hasattr(self, "zoom_in_button"):
            self.zoom_in_button.setEnabled(self.pdf_document is not None and self.zoom_scale < self.max_zoom)
        if hasattr(self, "zoom_out_button"):
            self.zoom_out_button.setEnabled(self.pdf_document is not None and self.zoom_scale > self.min_zoom)

    def print_pdf(self):
        # Drukowanie całego dokumentu lub aktualnej strony
        if not self.pdf_document:
            return

        printer = QPrinter(QPrinter.PrinterMode.HighResolution)
        dialog = QPrintDialog(printer, self)
        dialog.setWindowTitle("Drukuj PDF")
        if dialog.exec():
            painter = QPainter()
            if not painter.begin(printer):
                return

            try:
                # Drukuj wszystkie strony
                for page_index in range(self.total_pages):
                    if page_index > 0:
                        printer.newPage()

                    page = self.pdf_document[page_index]
                    # Renderuj w wysokiej jakości do obrazu
                    # Skala do druku niezależna od zoomu UI, dopasujemy do strony drukarki
                    mat = fitz.Matrix(2.0, 2.0)
                    pix = page.get_pixmap(matrix=mat)
                    img_data = pix.samples
                    qimage = QImage(img_data, pix.width, pix.height, pix.stride, QImage.Format.Format_RGB888)

                    # Obszar drukowania i dopasowanie z zachowaniem proporcji
                    target_rect = printer.pageRect()  # w jednostkach urządzenia
                    img_rect = qimage.rect()

                    # Oblicz dopasowany prostokąt
                    target_aspect = target_rect.width() / target_rect.height()
                    img_aspect = img_rect.width() / img_rect.height()

                    if img_aspect > target_aspect:
                        # obraz szerszy – dopasuj szerokość
                        new_width = target_rect.width()
                        new_height = int(new_width / img_aspect)
                        x = 0
                        y = (target_rect.height() - new_height) // 2
                    else:
                        # obraz wyższy – dopasuj wysokość
                        new_height = target_rect.height()
                        new_width = int(new_height * img_aspect)
                        x = (target_rect.width() - new_width) // 2
                        y = 0

                    painter.drawImage(
                        QRect(x, y, new_width, new_height),
                        qimage
                    )
            finally:
                painter.end()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    viewer = PDFViewer()
    viewer.show()
    sys.exit(app.exec())