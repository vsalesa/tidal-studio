"""Rutas que nunca salen de su carpeta: join() resuelve la ruta y comprueba que sigue dentro de la raíz."""
import os


def join(root, *parts):
    """Como os.path.join, pero ValueError si el resultado (con enlaces simbólicos resueltos) queda fuera de root."""
    base = os.path.realpath(root)
    path = os.path.realpath(os.path.join(base, *[str(p) for p in parts]))
    if path != base and not path.startswith(base + os.sep):
        raise ValueError("Ruta fuera de la carpeta|Path outside the folder")
    return path
