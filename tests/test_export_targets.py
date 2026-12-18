"""Protect the initial submission set and shared output sizes."""

from waxworks.production.delivery import ExportTarget


def test_submission_defaults():
    assert {target.value: target.size for target in ExportTarget} == {
        "youtube": (3840, 2160),
        "instagram": (1080, 1920),
        "tiktok": (1080, 1920),
        "linkedin": (1920, 1080),
        "threads": (1920, 1080),
    }
