#!/usr/bin/env python3
"""PDF Reader - A simple PDF viewer with continuous view."""

import argparse
import sys
from pathlib import Path

from PySide6.QtWidgets import QApplication

from pdf_reader.main_window import MainWindow


def parse_arguments():
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(description="Simple PDF reader with continuous view")
    parser.add_argument(
        "file_path",
        nargs="?",
        type=str,
        help="Path to the PDF file to open",
    )
    return parser.parse_args()


def main():
    """Main entry point for the application."""
    args = parse_arguments()

    app = QApplication(sys.argv)
    app.setApplicationName("PDF Reader")

    window = MainWindow()
    window.showMaximized()  # Start maximized as per requirements

    # If a file path was provided, open it
    if args.file_path:
        file_path = Path(args.file_path)
        if file_path.exists() and file_path.suffix.lower() == ".pdf":
            window.open_pdf(file_path)

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
