"""Module for caching PDF viewing positions."""

import hashlib
import json
import os
from pathlib import Path


class PDFPositionCache:
    """Manages caching of PDF viewing positions."""

    def __init__(self):
        """Initialize the cache manager."""
        # Use XDG Base Directory specification for cache location
        self.cache_dir = Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache")) / "pdf-reader"
        self.cache_file = self.cache_dir / "positions.json"

        # Create cache directory if it doesn't exist
        self.cache_dir.mkdir(parents=True, exist_ok=True)

        # Load existing cache or create empty one
        self.positions = self._load_cache()

    def _load_cache(self):
        """Load the cache from disk."""
        if self.cache_file.exists():
            try:
                with open(self.cache_file, "r") as f:
                    return json.load(f)
            except (json.JSONDecodeError, IOError):
                # Return empty dict if the cache file is corrupted
                return {}
        return {}

    def _save_cache(self):
        """Save the cache to disk."""
        with open(self.cache_file, "w") as f:
            json.dump(self.positions, f)

    def _get_file_key(self, file_path):
        """Generate a unique key for a PDF file using partial content hash and file size.

        Args:
            file_path (Path): Path to the PDF file

        Returns:
            str: A unique key for the file
        """
        file_size = file_path.stat().st_size

        # Create a hash of the first 1MB of the file
        file_hash = hashlib.md5()
        with open(file_path, "rb") as f:
            # Read first 1MB (1048576 bytes) of the file
            file_hash.update(f.read(1048576))

        # Combine hash with file size
        return f"{file_hash.hexdigest()}_{file_size}"

    def save_position(self, file_path, page_num, scroll_pos=0):
        """Save the current position for a PDF file.

        Args:
            file_path (Path): Path to the PDF file
            page_num (int): Current page number (0-based)
            scroll_pos (float, optional): Vertical scroll position within the page
        """
        key = self._get_file_key(file_path)
        self.positions[key] = {
            "page": page_num,
            "scroll": scroll_pos,
            "filename": file_path.name,  # Store filename for reference
            "path": str(file_path)  # Store path for reference
        }
        self._save_cache()

    def get_position(self, file_path):
        """Get the saved position for a PDF file.

        Args:
            file_path (Path): Path to the PDF file

        Returns:
            dict: Position information or None if not found
        """
        key = self._get_file_key(file_path)
        return self.positions.get(key)
