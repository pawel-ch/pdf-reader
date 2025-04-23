This is a simple project meant to open PDF files and show them as a set of pages in continuous view without any margins.
Supported features:
- going to fullscreen mode and back to windowed mode with the "f" keyboard shortcut (menu and status bar automatically hide in fullscreen mode)
- zoom-in and zoom-out with Ctrl+mouse wheel
- predefined zoom levels: 100%, fit width to screen width, fit page to screen size – toggle with the "z" key, default is always 100%
- opening PDF files either when the path is provided in the command-line (use argparse) or in the open dialog under Ctrl+O keyboard shortcut
- the app should always start maximized

This is a QT application based on the latest PySide library.

## Build and Configuration Instructions

### Environment Setup

1. **Python Version**: The project requires Python 3.13.1 or higher. You can use the `.python-version` file with pyenv.

2. **Dependencies Management**:
   - The project uses `uv` for dependency management
   - Install dependencies with: `uv sync`
   - The project uses a private GitLab PyPI index for some packages

3. **Environment Variables**:
   - Copy the `.env` file and adjust settings as needed
   - Environment variables are loaded using django-environ in `python/env.py`

At the end of each Junie task:
1. Add all new files to the git staging area using `git add <filename>` or `git add .`
2. Run pre-commit on all files using `pre-commit run --all-files`
3. Fix any issues reported by pre-commit before submitting your work
