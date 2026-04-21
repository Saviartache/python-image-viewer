"""
Точка входа для модуля просмотрщика.
"""

from .viewer import ImageViewer


def run_viewer():
    viewer = ImageViewer()
    viewer.show()
    return viewer
