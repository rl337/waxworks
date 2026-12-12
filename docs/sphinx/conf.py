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
