"""Public docs; authoring requirements and local media are not published."""
from importlib.metadata import version as package_version

project = "Waxworks"
author = "Richard Lee"
copyright = "2026 Richard Lee"
release = package_version("waxworks")
extensions = ["sphinx.ext.autodoc", "sphinx.ext.doctest", "sphinx.ext.napoleon", "sphinx.ext.githubpages"]
html_theme = "alabaster"
html_title = "Waxworks documentation"
html_baseurl = "https://rl337.org/waxworks/"
autodoc_typehints = "description"
autodoc_member_order = "bysource"
exclude_patterns = ["examples/**", "gallery-static/**"]

html_extra_path = ['gallery-static']

# Curated still artwork only; no local scene data or rendering runtime is shipped.
html_static_path = ['_static']
html_css_files = ['waxworks.css']
html_logo = '_static/brand/waxworks-logo.png'
html_favicon = '_static/brand/waxworks-mark.svg'
html_theme_options = {'logo_name': False, 'description': 'Local modelling and rendering tools'}


def backend_inventory(app, docname, source):
    """Build the public support list from the same classes used by the injector."""
    if docname != "renderer-optimizations":
        return
    from waxworks.rendering.backends import BackendChain, HardwareAcceleration

    lines = []
    for handler in (*BackendChain.handlers, HardwareAcceleration):
        lines.append(f"* **{handler.__name__}**")
        entries = handler.supported_optimizations()
        if not entries:
            lines[-1] += " has no declared tuning."
        for key, owner in entries.items():
            origin = "local" if owner is handler else f"from {owner.__name__}"
            lines.extend(["", f"  * :ref:`{key}` ({origin})"])
        lines.append("")
    source[0] = source[0].replace(".. backend-inventory", "\n".join(lines))


def setup(app):
    app.connect("source-read", backend_inventory)
