"""Source dependencies for the Reed Bed frame cache and Spark worker."""

import ast
from importlib.util import resolve_name

WORKERS = ("reed_worker", "storm_study")
NATIVE = (
    "bench_camera.c", "strand_raster.h", "growth_raster.h",
    "storm_air.cuh", "storm_cuda.cu", "storm_volume.c",
)


def _exports_only(path):
    """Implicit parent packages may be pure barrels of public aliases."""
    for node in ast.parse(path.read_bytes()).body:
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant):
            continue
        if isinstance(node, ast.ImportFrom):
            continue
        if isinstance(node, ast.Assign) and all(
            isinstance(t, ast.Name) and t.id == "__all__" for t in node.targets
        ) and isinstance(node.value, (ast.Tuple, ast.List)) and all(
            isinstance(v, ast.Constant) for v in node.value.elts
        ):
            continue
        return False
    return True


def dependencies(root, entries):
    """Walk local imports, including deferred imports, without executing them.

    Explicit package imports retain the initializer and its re-exports. Importing
    a submodule alone only needs parent initializers with executable logic.
    Dynamically selected programs must be listed in the entry points.
    """
    pending = list(entries)
    seen = set()
    paths = set()
    while pending:
        name = pending.pop()
        if not name or name in seen:
            continue
        seen.add(name)
        parts = name.split(".")
        base = root / ("src" if parts[0] == "waxworks" else "scripts")
        if parts[0] == "scripts":
            parts = parts[1:]
        if not parts:
            continue
        stem = base.joinpath(*parts)
        path = stem / "__init__.py"
        package = name
        if not path.is_file():
            path = stem.with_suffix(".py")
            package = name.rpartition(".")[0]
        if not path.is_file() or path in paths:
            continue
        paths.add(path)
        for i in range(1, len(parts)):
            init = base.joinpath(*parts[:i]) / "__init__.py"
            parent = ".".join(parts[:i])
            if parent not in seen and init.is_file() and not _exports_only(init):
                pending.append(parent)
        for node in ast.walk(ast.parse(path.read_bytes())):
            if isinstance(node, ast.Import):
                pending.extend(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom):
                module = node.module or ""
                if node.level:
                    module = resolve_name("." * node.level + module, package)
                pending.append(module)
                pending.extend(f"{module}.{a.name}" for a in node.names if a.name != "*")
    return paths


def render_sources(root):
    """Include the host dispatcher, worker entry points and native compile inputs."""
    sources = dependencies(root, (*WORKERS, "reed_idle", "reed_spark", "reed_timeline", "reed_inputs"))
    return sources | {root / "scripts" / name for name in NATIVE}
