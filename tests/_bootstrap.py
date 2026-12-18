"""Shared test bootstrap for kira_ops.

Makes the test suite runnable both from an installed plugin directory
(``<KiraAI>/data/plugins/kira_ops``) and from a plain repository checkout,
using the framework path from ``KIRAAI_ROOT`` / ``KIRA_FW`` / ``KIRA_CORE``
when provided.
"""

from __future__ import annotations

import hashlib
import os
import sys
import tempfile
import types
from pathlib import Path

PLUGIN_DIR = Path(__file__).resolve().parent.parent


def framework_root() -> Path:
    for key in ("KIRAAI_ROOT", "KIRA_FW", "KIRA_CORE"):
        raw = os.environ.get(key, "").strip()
        if raw:
            candidate = Path(raw)
            if (candidate / "core").is_dir():
                return candidate
    # Installed layout: <root>/data/plugins/kira_ops
    installed = PLUGIN_DIR.parent.parent.parent
    if (installed / "core").is_dir():
        return installed
    # Repository checkout next to a framework checkout
    for candidate in (PLUGIN_DIR.parent, *PLUGIN_DIR.parents):
        if (candidate / "core").is_dir():
            return candidate
    # Keep a deterministic fallback (tests will report missing core clearly).
    return installed


def ensure_plugin_alias(plugin_dir: Path | None = None) -> Path:
    """Register the ``plugins`` package and expose the checkout as ``plugins.kira_ops``.

    Returns a directory named ``kira_ops`` (a stable temp symlink when the
    checkout directory has a different name) so ``PluginManager`` and the tests
    import the exact same module objects instead of duplicate copies.
    """
    source = Path(plugin_dir or PLUGIN_DIR)
    if not source.is_absolute():
        source = source.resolve()
    if source.name != "kira_ops":
        digest = hashlib.sha256(str(source).encode()).hexdigest()[:10]
        alias_root = Path(tempfile.gettempdir()) / f"kira_ops_alias_{digest}"
        alias_root.mkdir(parents=True, exist_ok=True)
        link = alias_root / "kira_ops"
        if link.is_symlink():
            try:
                if link.resolve() == source.resolve():
                    pass
                else:
                    link.unlink()
                    link.symlink_to(source.resolve(), target_is_directory=True)
            except OSError:
                pass
        elif not link.exists():
            link.symlink_to(source.resolve(), target_is_directory=True)
        target = link
    else:
        target = source
    parent = target.parent
    pkg = sys.modules.get("plugins")
    if pkg is None:
        pkg = types.ModuleType("plugins")
        pkg.__path__ = [str(parent)]
        sys.modules["plugins"] = pkg
    else:
        paths = getattr(pkg, "__path__", None)
        if isinstance(paths, list) and str(parent) not in paths:
            paths.insert(0, str(parent))
    return target
