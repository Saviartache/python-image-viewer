"""
Singularity — Точка входа приложения.
"""

import os
import sys

# Добавляем src/ в путь поиска модулей
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "src"))


def main():
    from core.application import run_app
    run_app()


if __name__ == "__main__":
    try:
        main()
    except Exception:
        sys.exit(1)
