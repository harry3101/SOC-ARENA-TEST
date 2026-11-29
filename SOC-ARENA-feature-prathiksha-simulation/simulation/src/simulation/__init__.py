"""
simulation package - SOC Arena Log Generation Module
"""

from .windows_events import WindowsTelemetryEvent, TelemetryEvent, WindowsProcessEvent
from .event_generator import EventGenerator
from .process_generator import ProcessGenerator
from .noise_generator import NoiseGenerator
from .ai_scenario_generator import AIScenarioGenerator
from .web_scenario_generator import WebScenarioGenerator
from .event_exporter import EventExporter
from .evaluator_normalizer import (
    normalize_event_for_evaluator,
    normalize_events_for_evaluator,
)

__all__ = [
    "WindowsTelemetryEvent",
    "TelemetryEvent",
    "WindowsProcessEvent",
    "EventGenerator",
    "ProcessGenerator",
    "NoiseGenerator",
    "AIScenarioGenerator",
    "WebScenarioGenerator",
    "EventExporter",
    "normalize_event_for_evaluator",
    "normalize_events_for_evaluator",
]
