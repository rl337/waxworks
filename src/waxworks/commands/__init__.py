"""pyiv CLICommand tree for waxworks.

Root commands are registered explicitly (no package auto-discovery).
"""

from __future__ import annotations

from typing import Dict, Type

from pyiv.command import Command

from waxworks.commands.assets import AssetsCommand
from waxworks.commands.generator import GeneratorCommand
from waxworks.commands.info import InfoCommand
from waxworks.commands.operator_tools import (
    CheckCommand,
    GalleryCommand,
    ProductionCommand,
    RenderStudyCommand,
)
from waxworks.commands.projects import ProjectsCommand
from waxworks.commands.recipes import RecipesCommand
from waxworks.commands.render import RenderCommand
from waxworks.commands.render_devices import RenderDevicesCommand

ROOT_COMMANDS: Dict[str, Type[Command]] = {
    "render-devices": RenderDevicesCommand,
    "render": RenderCommand,
    "info": InfoCommand,
    "check": CheckCommand,
    "gallery": GalleryCommand,
    "render-study": RenderStudyCommand,
    "production": ProductionCommand,
    "projects": ProjectsCommand,
    "assets": AssetsCommand,
    "recipes": RecipesCommand,
    "generator": GeneratorCommand,
}

__all__ = [
    "ROOT_COMMANDS",
    "InfoCommand",
    "AssetsCommand",
    "RecipesCommand",
    "GeneratorCommand",
]
