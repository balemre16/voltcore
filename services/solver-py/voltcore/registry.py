"""Plugin-based ModuleManifest registry for ITU ELKE_LS modules & MT electives."""
from __future__ import annotations

from typing import Callable, Optional
from .schemas import ModuleManifest


class ModuleRegistry:
    def __init__(self) -> None:
        self._manifests: dict[str, ModuleManifest] = {}
        self._handlers: dict[str, Callable] = {}

    def register(self, manifest: ModuleManifest, handler: Optional[Callable] = None) -> None:
        self._manifests[manifest.id] = manifest
        if handler is not None:
            self._handlers[manifest.id] = handler

    def get(self, module_id: str) -> Optional[ModuleManifest]:
        return self._manifests.get(module_id)

    def get_handler(self, module_id: str) -> Optional[Callable]:
        return self._handlers.get(module_id)

    def list_all(self) -> list[ModuleManifest]:
        return sorted(self._manifests.values(), key=lambda m: (m.layer, m.id))

    def list_by_layer(self, layer: str) -> list[ModuleManifest]:
        return [m for m in self.list_all() if m.layer == layer]


registry = ModuleRegistry()
