"""Main window for the PDF Reader application."""

import os
from pathlib import Path

from PySide6.QtCore import QEvent
from PySide6.QtCore import Qt
from PySide6.QtGui import QAction
from PySide6.QtGui import QKeySequence
from PySide6.QtWidgets import QFileDialog
from PySide6.QtWidgets import QInputDialog
from PySide6.QtWidgets import QMainWindow
from PySide6.QtWidgets import QStatusBar
from PySide6.QtWidgets import QVBoxLayout
from PySide6.QtWidgets import QWidget

from pdf_reader.pdf_position_cache import PDFPositionCache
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

        # Set up the status bar to display page information
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.page_info = "No document loaded"
        self.zoom_info = ""
        self.status_bar.showMessage(self.page_info)

        # Connect to signals from PDF viewer
        self.pdf_viewer.page_changed.connect(self.update_page_info)
        self.pdf_viewer.zoom_changed.connect(self.update_zoom_info)

        # Install event filter to handle key events in PDF viewer
        self.pdf_viewer.installEventFilter(self)

        # Set up actions
        self.setup_actions()

        # Initialize position cache
        self.position_cache = PDFPositionCache()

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

        # Go to page action
        go_to_page_action = QAction("&Go to Page...", self)
        go_to_page_action.setShortcut(QKeySequence("Ctrl+G"))
        go_to_page_action.triggered.connect(self.go_to_page)
        view_menu.addAction(go_to_page_action)

        # "Zoom" submenu
        zoom_menu = view_menu.addMenu("&Zoom")

        # "Zoom in" action
        zoom_in_action = QAction("Zoom &In", self)
        zoom_in_action.setShortcut(QKeySequence("+"))
        zoom_in_action.triggered.connect(self.pdf_viewer.zoom_in)
        zoom_menu.addAction(zoom_in_action)

        # Zoom out action
        zoom_out_action = QAction("Zoom &Out", self)
        zoom_out_action.setShortcut(QKeySequence("-"))
        zoom_out_action.triggered.connect(self.pdf_viewer.zoom_out)
        zoom_menu.addAction(zoom_out_action)

        # Zoom reset action
        zoom_reset_action = QAction("&Reset Zoom", self)
        zoom_reset_action.setShortcut(QKeySequence("="))
        zoom_reset_action.triggered.connect(self.pdf_viewer.zoom_reset)
        zoom_menu.addAction(zoom_reset_action)

    def keyPressEvent(self, event):  # noqa: N802
        """Handle key press events."""
        # Toggle fullscreen with 'f' key
        if event.key() == Qt.Key.Key_F:
            self.toggle_fullscreen()
        # Toggle zoom mode with 'z' key
        elif event.key() == Qt.Key.Key_Z:
            self.pdf_viewer.toggle_zoom_mode()
        # Exit application with 'q' key
        elif event.key() in [Qt.Key.Key_Q, Qt.Key.Key_Escape]:
            self.close()
        # Zoom in by 10% with '+' key
        elif event.key() == Qt.Key.Key_Plus:
            self.pdf_viewer.zoom_in_by_10_percent()
        # Zoom out by 10% with '-' key
        elif event.key() == Qt.Key.Key_Minus:
            self.pdf_viewer.zoom_out_by_10_percent()
        # Jump to the first page with the Home key
        elif event.key() == Qt.Key.Key_Home:
            if self.pdf_viewer.document:
                self.pdf_viewer.jump_to_page(0)
        # Jump to the last page with the End key
        elif event.key() == Qt.Key.Key_End:
            if self.pdf_viewer.document:
                self.pdf_viewer.jump_to_page(self.pdf_viewer.total_pages - 1)
        # Set zoom to 100% with the '=' key
        elif event.key() == Qt.Key.Key_Equal:
            self.pdf_viewer.zoom_reset()
        # Note: Left/Right keys are handled by the eventFilter
        else:
            super().keyPressEvent(event)

    def eventFilter(self, obj, event):  # noqa: N802
        """Filter events for the PDF viewer to handle key presses."""
        if obj is self.pdf_viewer and event.type() == QEvent.KeyPress:
            if event.key() == Qt.Key.Key_Left:
                # If the zoom factor is NOT larger than "fit to width", go to the previous page
                if not self.pdf_viewer.is_horizontal_scrollbar_visible():
                    self.pdf_viewer.previous_page()
                    return True  # Event handled
                # Otherwise, let QGraphicsView handle it (scroll left)
            elif event.key() == Qt.Key.Key_Right:
                # If the zoom factor is NOT larger than "fit to width", go to the next page
                if not self.pdf_viewer.is_horizontal_scrollbar_visible():
                    self.pdf_viewer.next_page()
                    return True  # Event handled
                # Otherwise, let QGraphicsView handle it (scroll right)

        # For all other events, let the default handler take care of it
        return super().eventFilter(obj, event)

    def toggle_fullscreen(self):
        """Toggle fullscreen mode."""
        if self.isFullScreen():
            self.showMaximized()
            self.fullscreen_action.setChecked(False)
            self.menuBar().show()
            self.status_bar.show()
        else:
            self.menuBar().hide()
            self.status_bar.hide()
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

    def update_page_info(self, current_page, total_pages):
        """Update the status bar with current page information."""
        self.page_info = f"Page {current_page + 1} of {total_pages}"
        self.update_status_bar()

    def update_zoom_info(self, zoom_factor):
        """Update the status bar with current zoom information."""
        zoom_percentage = int(zoom_factor * 100)
        self.zoom_info = f"Zoom: {zoom_percentage}%"
        self.update_status_bar()

    def update_status_bar(self):
        """Update the status bar with combined page and zoom information."""
        if self.zoom_info:
            status_message = f"{self.page_info} | {self.zoom_info}"
        else:
            status_message = self.page_info
        self.status_bar.showMessage(status_message)

    def go_to_page(self):
        """Open a dialog to jump to a specific page."""
        if not self.pdf_viewer.document:
            return

        current_page = self.pdf_viewer.current_page + 1  # Convert to 1-based for display
        total_pages = self.pdf_viewer.total_pages

        page_num, ok = QInputDialog.getInt(
            self,
            "Go to Page",
            f"Enter page number (1-{total_pages}):",
            current_page,  # Default value
            1,  # Minimum value
            total_pages,  # Maximum value
            1,  # Step
        )

        if ok:
            self.pdf_viewer.jump_to_page(page_num - 1)

    def open_pdf(self, file_path):
        """Open a PDF file."""
        if file_path.exists() and file_path.suffix.lower() == ".pdf":
            self.current_file = file_path
            self.setWindowTitle(f"PDF Reader - {file_path.name}")
            success = self.pdf_viewer.load_pdf(file_path)

            if success:
                # Initialize zoom info in status bar
                self.update_zoom_info(self.pdf_viewer.zoom_factor)

                # Restore last position if available
                saved_position = self.position_cache.get_position(file_path)
                if saved_position:
                    # Jump to the saved page (convert from 0-based to 1-based for jump_to_page)
                    self.pdf_viewer.jump_to_page(saved_position["page"] + 1)

                    # Set the scroll position
                    scroll_pos = saved_position["scroll"]
                    self.pdf_viewer.verticalScrollBar().setValue(scroll_pos * self.pdf_viewer.zoom_factor)

            return success
        return False

    def closeEvent(self, event):  # noqa: N802, DC04
        """Handle the window close event."""
        # Save current position if a file is open
        if self.current_file and self.pdf_viewer.document:
            # Get the current scroll position
            scroll_pos = self.pdf_viewer.verticalScrollBar().value() / self.pdf_viewer.zoom_factor

            # Save the position (using 0-based page number internally)
            self.position_cache.save_position(self.current_file, self.pdf_viewer.current_page, scroll_pos)

        # Accept the event to close the window
        event.accept()
