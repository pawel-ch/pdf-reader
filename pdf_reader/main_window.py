"""Main window for the PDF Reader application."""

import os
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QAction
from PySide6.QtGui import QKeySequence
from PySide6.QtWidgets import QFileDialog
from PySide6.QtWidgets import QMainWindow
from PySide6.QtWidgets import QVBoxLayout
from PySide6.QtWidgets import QWidget

from pdf_reader.pdf_viewer import PDFViewer


class MainWindow(QMainWindow):
    """Main window for the PDF Reader application."""

    def __init__(self):
        """Initialize the main window and set up the UI components."""
        super().__init__()
        self.setWindowTitle("PDF Reader")
        self.resize(1024, 768)

        # Create a central widget and layout
        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        self.layout = QVBoxLayout(self.central_widget)
        self.layout.setContentsMargins(0, 0, 0, 0)

        # Create PDF viewer widget
        self.pdf_viewer = PDFViewer()
        self.layout.addWidget(self.pdf_viewer)

        # Set up actions
        self.setup_actions()

        # Current file path
        self.current_file = None

    def setup_actions(self):
        """Set up menu actions and keyboard shortcuts."""
        # File menu
        file_menu = self.menuBar().addMenu("&File")

        # Open action
        open_action = QAction("&Open", self)
        open_action.setShortcut(QKeySequence.Open)  # Ctrl+O
        open_action.triggered.connect(self.open_file_dialog)
        file_menu.addAction(open_action)

        # Exit action
        exit_action = QAction("E&xit", self)
        exit_action.setShortcut(QKeySequence.Quit)
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)

        # "View" menu
        view_menu = self.menuBar().addMenu("&View")

        # Fullscreen action
        self.fullscreen_action = QAction("&Fullscreen", self)
        self.fullscreen_action.setShortcut("F")
        self.fullscreen_action.setCheckable(True)
        self.fullscreen_action.triggered.connect(self.toggle_fullscreen)
        view_menu.addAction(self.fullscreen_action)

        # "Zoom" submenu
        zoom_menu = view_menu.addMenu("&Zoom")

        # "Zoom in" action
        zoom_in_action = QAction("Zoom &In", self)
        zoom_in_action.setShortcut(QKeySequence.ZoomIn)
        zoom_in_action.triggered.connect(self.pdf_viewer.zoom_in)
        zoom_menu.addAction(zoom_in_action)

        # Zoom out action
        zoom_out_action = QAction("Zoom &Out", self)
        zoom_out_action.setShortcut(QKeySequence.ZoomOut)
        zoom_out_action.triggered.connect(self.pdf_viewer.zoom_out)
        zoom_menu.addAction(zoom_out_action)

        # Zoom reset action
        zoom_reset_action = QAction("&Reset Zoom", self)
        zoom_reset_action.triggered.connect(self.pdf_viewer.zoom_reset)
        zoom_menu.addAction(zoom_reset_action)

    def keyPressEvent(self, event):  # noqa: N802
        """Handle key press events."""
        # Toggle fullscreen with 'f' key
        if event.key() == Qt.Key_F:
            self.toggle_fullscreen()
        # Toggle zoom mode with 'z' key
        elif event.key() == Qt.Key_Z:
            self.pdf_viewer.toggle_zoom_mode()
        else:
            super().keyPressEvent(event)

    def toggle_fullscreen(self):
        """Toggle fullscreen mode."""
        if self.isFullScreen():
            self.showMaximized()
            self.fullscreen_action.setChecked(False)
        else:
            self.showFullScreen()
            self.fullscreen_action.setChecked(True)

    def open_file_dialog(self):
        """Open a file dialog to select a PDF file."""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Open PDF File",
            os.path.expanduser("~"),
            "PDF Files (*.pdf)",
        )

        if file_path:
            self.open_pdf(Path(file_path))

    def open_pdf(self, file_path):
        """Open a PDF file."""
        if file_path.exists() and file_path.suffix.lower() == ".pdf":
            self.current_file = file_path
            self.setWindowTitle(f"PDF Reader - {file_path.name}")
            self.pdf_viewer.load_pdf(file_path)
            return True
        return False
