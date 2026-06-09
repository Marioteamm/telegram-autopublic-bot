"""Import smoke tests for all application modules."""
from __future__ import annotations

import importlib
import pkgutil

import app


def test_import_all_app_submodules() -> None:
    importlib.import_module("app.main")
    importlib.import_module("app.container")
    for mod in pkgutil.walk_packages(app.__path__, app.__name__ + "."):
        if mod.name.endswith(".sql"):
            continue
        importlib.import_module(mod.name)
