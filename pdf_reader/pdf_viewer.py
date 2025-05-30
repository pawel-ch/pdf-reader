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
    zoom_changed = Signal(float)  # Current zoom factor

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

        # Lazy loading
        self.page_positions = []  # Y-position of each page
        self.page_sizes = []  # Size of each page
        self.rendered_pages = set()  # Set of page numbers that have been rendered
        self.buffer_size = 2  # Number of pages to buffer above and below visible area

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
        """Calculate page positions and set up scene for lazy loading."""
        if not self.document:
            return

        # Clear existing items
        self.scene.clear()
        self.page_pixmaps = [None] * self.total_pages
        self.page_items = [None] * self.total_pages
        self.rendered_pages.clear()

        # Reset page positions and sizes
        self.page_positions = []
        self.page_sizes = []

        # Calculate total height for continuous view
        total_height = 0

        # Calculate positions and sizes for all pages
        for page_num in range(self.total_pages):
            page = self.document.load_page(page_num)
            self.page_positions.append(total_height)

            # Store page size
            page_width = page.rect.width
            page_height = page.rect.height
            # Account for the 2x scaling in render_page
            scaled_width = page_width * 2
            scaled_height = page_height * 2
            self.page_sizes.append((scaled_width, scaled_height))

            total_height += scaled_height

        # Set scene rect to contain all pages
        # Use the width of the first page as reference
        first_page_width = self.page_sizes[0][0] if self.page_sizes else 0
        self.scene.setSceneRect(0, 0, first_page_width, total_height)

        # Render visible pages
        self.render_visible_pages()

    def render_visible_pages(self):
        """Render only the pages that are currently visible in the viewport."""
        if not self.document:
            return

        # Get the current visible area in scene coordinates
        visible_rect = self.mapToScene(self.viewport().rect()).boundingRect()

        # Determine which pages are visible or within buffer
        visible_pages = set()
        for page_num in range(self.total_pages):
            page_top = self.page_positions[page_num]
            page_height = self.page_sizes[page_num][1]
            page_bottom = page_top + page_height

            # Check if page is visible or within buffer range
            if (
                page_bottom >= visible_rect.top() - self.buffer_size * page_height
                and page_top <= visible_rect.bottom() + self.buffer_size * page_height
            ):
                visible_pages.add(page_num)

        # Render pages that are visible but not yet rendered
        for page_num in visible_pages:
            if page_num not in self.rendered_pages:
                self.render_page(page_num)

        # Optionally, unload pages that are far from visible area to save memory
        pages_to_unload = self.rendered_pages - visible_pages
        for page_num in pages_to_unload:
            self.unload_page(page_num)

    def render_page(self, page_num):
        """Render a single page and add it to the scene."""
        if page_num in self.rendered_pages or page_num >= self.total_pages:
            return

        # Load and render the page
        page = self.document.load_page(page_num)
        pix = page.get_pixmap(matrix=fitz.Matrix(2, 2))  # Higher resolution

        # Convert to QImage and then to QPixmap
        img = QImage(pix.samples, pix.width, pix.height, pix.stride, QImage.Format_RGB888)
        pixmap = QPixmap.fromImage(img)

        # Create pixmap item and add to scene
        pixmap_item = QGraphicsPixmapItem(pixmap)
        pixmap_item.setPos(0, self.page_positions[page_num])

        # Add to scene and store references
        self.scene.addItem(pixmap_item)
        self.page_pixmaps[page_num] = pixmap
        self.page_items[page_num] = pixmap_item

        # Mark as rendered
        self.rendered_pages.add(page_num)

    def unload_page(self, page_num):
        """Unload a page to free memory."""
        if page_num not in self.rendered_pages:
            return

        # Remove from scene and clear references
        if self.page_items[page_num]:
            self.scene.removeItem(self.page_items[page_num])
            self.page_items[page_num] = None
            self.page_pixmaps[page_num] = None
            self.rendered_pages.remove(page_num)

    def apply_zoom_mode(self):
        """Apply the current zoom mode."""
        if not self.document:
            return

        # Ensure first page is rendered for zoom calculations
        if 0 not in self.rendered_pages:
            self.render_page(0)

        if not self.page_pixmaps[0]:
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

        # After changing zoom, render visible pages again
        self.render_visible_pages()

        # Emit signal with updated zoom factor
        self.zoom_changed.emit(self.zoom_factor)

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
            # Emit signal with updated zoom factor
            self.zoom_changed.emit(self.zoom_factor)

    def zoom_out(self):
        """Zoom out by one step."""
        if self.zoom_factor > self.min_zoom:
            self.zoom_mode = ZoomMode.ACTUAL_SIZE  # Switch to actual size mode
            self.zoom_factor -= self.zoom_step
            self.resetTransform()
            self.scale(self.zoom_factor, self.zoom_factor)
            # Emit signal with updated zoom factor
            self.zoom_changed.emit(self.zoom_factor)

    def zoom_in_by_10_percent(self):
        """Zoom in by 10% increments, rounding to the nearest of 10% if needed."""
        if self.zoom_factor < self.max_zoom:
            self.zoom_mode = ZoomMode.ACTUAL_SIZE  # Switch to actual size mode

            # Calculate the current zoom percentage and round up to the next 10%
            current_percent = self.zoom_factor * 100
            # Use ceiling division to always round up to the next multiple of 10%
            next_multiple = (int(current_percent / 10) + (1 if current_percent % 10 > 0 else 0)) * 10

            # If we're already at a multiple of 10%, go to the next one
            if abs(current_percent - next_multiple) < 0.1:
                next_multiple += 10

            # Set the new zoom factor
            self.zoom_factor = next_multiple / 100

            # Ensure we don't exceed max zoom
            self.zoom_factor = min(self.zoom_factor, self.max_zoom)

            self.resetTransform()
            self.scale(self.zoom_factor, self.zoom_factor)
            # Emit signal with the updated zoom factor
            self.zoom_changed.emit(self.zoom_factor)

    def zoom_out_by_10_percent(self):
        """Zoom out by 10% increments, rounding to the nearest of 10% if needed."""
        if self.zoom_factor > self.min_zoom:
            self.zoom_mode = ZoomMode.ACTUAL_SIZE  # Switch to actual size mode

            # Calculate current zoom percentage and round to nearest 10%
            current_percent = self.zoom_factor * 100
            next_multiple = round(current_percent / 10) * 10

            # If we're already at a multiple of 10%, go to the previous one
            if abs(current_percent - next_multiple) < 0.1:
                next_multiple -= 10

            # Set the new zoom factor
            self.zoom_factor = next_multiple / 100

            # Ensure we don't go below min zoom
            self.zoom_factor = max(self.zoom_factor, self.min_zoom)

            self.resetTransform()
            self.scale(self.zoom_factor, self.zoom_factor)
            # Emit signal with the updated zoom factor
            self.zoom_changed.emit(self.zoom_factor)

    def zoom_reset(self):
        """Reset zoom to 100%."""
        self.zoom_mode = ZoomMode.ACTUAL_SIZE
        self.zoom_factor = 1.0
        self.resetTransform()
        self.scale(self.zoom_factor, self.zoom_factor)
        # Emit signal with updated zoom factor
        self.zoom_changed.emit(self.zoom_factor)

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

    def scrollContentsBy(self, dx, dy):  # noqa: N802
        """Handle scrolling events to load pages as needed."""
        super().scrollContentsBy(dx, dy)

        # Render visible pages after scrolling
        self.render_visible_pages()

        # Update current page based on scroll position
        self.update_current_page()

    def resizeEvent(self, event):  # noqa: N802
        """Handle resize events to maintain zoom mode."""
        super().resizeEvent(event)

        # Reapply zoom mode if fit width or fit page is active
        if self.zoom_mode in [ZoomMode.FIT_WIDTH, ZoomMode.FIT_PAGE]:
            self.apply_zoom_mode()
        else:
            # Just render visible pages after resize
            self.render_visible_pages()

        # Update current page based on new viewport
        self.update_current_page()

    def update_current_page(self):
        """Update the current page based on scroll position."""
        if not self.document or not self.page_positions:
            return

        # Get current scroll position
        scroll_pos = self.verticalScrollBar().value() / self.zoom_factor

        # Find the page that corresponds to the current scroll position
        current_page_index = 0
        for i in range(self.total_pages):
            page_top = self.page_positions[i]

            # If this is the last page or the scroll position is before the next page
            if i == self.total_pages - 1 or scroll_pos < self.page_positions[i + 1]:
                # If scroll position is past the top of this page, consider it the current page
                if scroll_pos >= page_top:
                    current_page_index = i
                break

            # If scroll position is past this page, continue to the next page
            if scroll_pos >= self.page_positions[i + 1]:
                continue

            current_page_index = i
            break

        # Update current page if it has changed
        if current_page_index != self.current_page:
            self.current_page = current_page_index
            # Emit signal with updated page information (convert to 1-based for display)
            self.page_changed.emit(self.current_page + 1, self.total_pages)

    def jump_to_page(self, page_index):
        """Jump to the specified page number."""
        if not self.document or page_index < 0 or page_index > self.total_pages - 1:
            return False

        # Ensure the target page is rendered
        if page_index not in self.rendered_pages:
            self.render_page(page_index)

        # Calculate the position of the page in the scene
        page_pos = self.page_positions[page_index]

        # Scroll to the page
        self.verticalScrollBar().setValue(page_pos * self.zoom_factor)

        # Update current page
        self.current_page = page_index

        # Emit signal with updated page information
        self.page_changed.emit(page_index, self.total_pages)

        return True

    def is_horizontal_scrollbar_visible(self):
        """Check if the horizontal scrollbar is visible."""
        scrollbar = self.horizontalScrollBar()
        return scrollbar.isVisible() and scrollbar.maximum() > 0

    def get_fit_width_zoom_factor(self):
        """Calculate the zoom factor that would be used in 'fit width' mode."""
        if not self.document or not self.page_pixmaps[0]:
            return 1.0

        viewport_width = self.viewport().width()
        page_width = self.page_pixmaps[0].width()
        return viewport_width / page_width

    def is_zoom_larger_than_fit_width(self):
        """Check if the current zoom factor is larger than what would be used in 'fit width' mode."""
        fit_width_factor = self.get_fit_width_zoom_factor()
        return self.zoom_factor > fit_width_factor

    def next_page(self):
        """Go to the next page."""
        self.jump_to_page(self.current_page + 1)

    def previous_page(self):
        """Go to the previous page."""
        self.jump_to_page(self.current_page - 1)
