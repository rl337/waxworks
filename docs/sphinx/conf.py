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
exclude_patterns = ["examples/**"]
