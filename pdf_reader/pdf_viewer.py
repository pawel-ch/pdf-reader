"""PDF Viewer widget for rendering and interacting with PDF documents."""

from enum import Enum
from pathlib import Path

import fitz  # PyMuPDF
from PySide6.QtCore import Qt
from PySide6.QtCore import Signal
from PySide6.QtGui import QImage
from PySide6.QtGui import QPainter
from PySide6.QtGui import QPixmap
from PySide6.QtGui import QWheelEvent
from PySide6.QtWidgets import QGraphicsPixmapItem
from PySide6.QtWidgets import QGraphicsScene
from PySide6.QtWidgets import QGraphicsView


class ZoomMode(Enum):
    """Zoom modes for the PDF viewer."""

    ACTUAL_SIZE = 0  # 100% zoom
    FIT_WIDTH = 1  # Fit width to window
    FIT_PAGE = 2  # Fit the entire page to window


class PDFViewer(QGraphicsView):
    """Widget for displaying and interacting with PDF documents."""

    # Signals
    page_changed = Signal(int, int)  # Current page, total pages

    def __init__(self):
        """Initialize the PDF viewer widget and set up the graphics scene."""
        super().__init__()

        # Set up the graphics scene
        self.scene = QGraphicsScene(self)
        self.setScene(self.scene)

        # PDF document and current page
        self.document = None
        self.current_page = 0
        self.total_pages = 0

        # Zoom settings
        self.zoom_factor = 1.0  # 100% zoom
        self.zoom_mode = ZoomMode.ACTUAL_SIZE
        self.min_zoom = 0.1
        self.max_zoom = 5.0
        self.zoom_step = 0.1

        # Page rendering
        self.page_pixmaps = []
        self.page_items = []

        # View settings
        self.setRenderHint(QPainter.Antialiasing)
        self.setRenderHint(QPainter.SmoothPixmapTransform)
        self.setRenderHint(QPainter.TextAntialiasing)
        self.setViewportUpdateMode(QGraphicsView.FullViewportUpdate)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.setAlignment(Qt.AlignCenter)
        self.setDragMode(QGraphicsView.ScrollHandDrag)

        # Enable mouse tracking for wheel events
        self.setMouseTracking(True)

    def load_pdf(self, file_path: Path):
        """Load a PDF document from the given file path."""
        if not file_path.exists():
            return False

        try:
            # Open the PDF document
            self.document = fitz.open(str(file_path))
            self.total_pages = len(self.document)
            self.current_page = 0

            # Clear existing scene
            self.scene.clear()
            self.page_pixmaps = []
            self.page_items = []

            # Render all pages
            self.render_pages()

            # Emit signal with page information
            self.page_changed.emit(self.current_page + 1, self.total_pages)

            # Apply current zoom mode
            self.apply_zoom_mode()
        except Exception as e:
            print(f"Error loading PDF: {e}")
            return False
        else:
            # If we got here, everything was successful
            return True

    def render_pages(self):
        """Render all pages of the PDF document."""
        if not self.document:
            return

        # Clear existing items
        self.scene.clear()
        self.page_pixmaps = []
        self.page_items = []

        # Calculate total height for continuous view
        total_height = 0
        page_positions = []

        # First pass: calculate positions
        for page_num in range(self.total_pages):
            page = self.document.load_page(page_num)
            page_positions.append(total_height)
            total_height += page.rect.height

            # Add a small gap between pages (optional)
            if page_num < self.total_pages - 1:
                total_height += 10

        # Second pass: render pages
        for page_num in range(self.total_pages):
            page = self.document.load_page(page_num)

            # Render page to pixmap
            pix = page.get_pixmap(matrix=fitz.Matrix(2, 2))  # Higher resolution

            # Convert to QImage and then to QPixmap
            img = QImage(pix.samples, pix.width, pix.height, pix.stride, QImage.Format_RGB888)
            pixmap = QPixmap.fromImage(img)

            # Create pixmap item and add to scene
            pixmap_item = QGraphicsPixmapItem(pixmap)
            pixmap_item.setPos(0, page_positions[page_num])

            # Add to scene and store references
            self.scene.addItem(pixmap_item)
            self.page_pixmaps.append(pixmap)
            self.page_items.append(pixmap_item)

        # Set scene rect to contain all pages
        self.scene.setSceneRect(0, 0, self.page_pixmaps[0].width(), total_height)

    def apply_zoom_mode(self):
        """Apply the current zoom mode."""
        if not self.document or not self.page_pixmaps:
            return

        if self.zoom_mode == ZoomMode.ACTUAL_SIZE:
            self.zoom_factor = 1.0
            self.resetTransform()
            self.scale(self.zoom_factor, self.zoom_factor)

        elif self.zoom_mode == ZoomMode.FIT_WIDTH:
            # Calculate a zoom factor to fit width
            viewport_width = self.viewport().width()
            page_width = self.page_pixmaps[0].width()
            self.zoom_factor = viewport_width / page_width

            self.resetTransform()
            self.scale(self.zoom_factor, self.zoom_factor)

        elif self.zoom_mode == ZoomMode.FIT_PAGE:
            # Calculate a zoom factor to fit first page
            viewport_size = self.viewport().size()
            page_size = self.page_pixmaps[0].size()

            width_ratio = viewport_size.width() / page_size.width()
            height_ratio = viewport_size.height() / page_size.height()

            # Use the smaller ratio to ensure the entire page fits
            self.zoom_factor = min(width_ratio, height_ratio)

            self.resetTransform()
            self.scale(self.zoom_factor, self.zoom_factor)

    def toggle_zoom_mode(self):
        """Toggle between zoom modes."""
        # Cycle through zoom modes
        if self.zoom_mode == ZoomMode.ACTUAL_SIZE:
            self.zoom_mode = ZoomMode.FIT_WIDTH
        elif self.zoom_mode == ZoomMode.FIT_WIDTH:
            self.zoom_mode = ZoomMode.FIT_PAGE
        else:
            self.zoom_mode = ZoomMode.ACTUAL_SIZE

        # Apply the new zoom mode
        self.apply_zoom_mode()

    def zoom_in(self):
        """Zoom in by one step."""
        if self.zoom_factor < self.max_zoom:
            self.zoom_mode = ZoomMode.ACTUAL_SIZE  # Switch to actual size mode
            self.zoom_factor += self.zoom_step
            self.resetTransform()
            self.scale(self.zoom_factor, self.zoom_factor)

    def zoom_out(self):
        """Zoom out by one step."""
        if self.zoom_factor > self.min_zoom:
            self.zoom_mode = ZoomMode.ACTUAL_SIZE  # Switch to actual size mode
            self.zoom_factor -= self.zoom_step
            self.resetTransform()
            self.scale(self.zoom_factor, self.zoom_factor)

    def zoom_reset(self):
        """Reset zoom to 100%."""
        self.zoom_mode = ZoomMode.ACTUAL_SIZE
        self.zoom_factor = 1.0
        self.resetTransform()
        self.scale(self.zoom_factor, self.zoom_factor)

    def wheelEvent(self, event: QWheelEvent):  # noqa: N802
        """Handle mouse wheel events for zooming."""
        # Check if the Ctrl key is pressed for zooming
        if event.modifiers() & Qt.ControlModifier:
            # Calculate zoom delta based on wheel movement
            delta = event.angleDelta().y()

            if delta > 0:
                self.zoom_in()
            else:
                self.zoom_out()

            event.accept()
        else:
            # Normal scrolling behavior
            super().wheelEvent(event)

    def resizeEvent(self, event):  # noqa: N802
        """Handle resize events to maintain zoom mode."""
        super().resizeEvent(event)

        # Reapply zoom mode if fit width or fit page is active
        if self.zoom_mode in [ZoomMode.FIT_WIDTH, ZoomMode.FIT_PAGE]:
            self.apply_zoom_mode()
