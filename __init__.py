"""AIRA - Autonomous Intelligent Root-cause Analyzer.

A production-grade multi-agent AI debugging system for automatic error analysis,
root cause diagnosis, and fix generation.
"""

__version__ = "1.0.0"
__author__ = "AIRA Development Team"

from .agents import DiagnosisAgent
from .utils import GitHubClient, LLMClient, StackTraceParser, StackFrame
from .models import (
    Severity,
    TriageOutput,
    DiagnosisOutput,
    FixOutput,
    AIRAState,
)

__all__ = [
    # Agents
    "DiagnosisAgent",
    # Utils
    "GitHubClient",
    "LLMClient",
    "StackTraceParser",
    "StackFrame",
    # Models
    "Severity",
    "TriageOutput",
    "DiagnosisOutput",
    "FixOutput",
    "AIRAState",
]

# Made with Bob
