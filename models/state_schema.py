"""Data models and schemas for AIRA multi-agent system state management.

This module defines the data structures used for communication between agents
and for maintaining the state of the debugging workflow.
"""

from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any
from enum import Enum

__all__ = [
    "Severity",
    "TriageOutput",
    "DiagnosisOutput",
    "FixOutput",
    "AIRAState",
]


class Severity(Enum):
    """Error severity levels."""
    P0 = "P0"  # Critical - System down
    P1 = "P1"  # High - Major functionality broken
    P2 = "P2"  # Medium - Minor functionality affected
    P3 = "P3"  # Low - Cosmetic or minor issues


@dataclass
class TriageOutput:
    """Output from Agent 2 (Triage Agent).
    
    Attributes:
        error_message: The extracted error message.
        stack_trace: Full stack trace string.
        severity: Error severity level.
        service_name: Name of the affected service.
        confidence_score: Confidence in the triage analysis (0.0 to 1.0).
        metadata: Additional metadata about the error.
    """
    error_message: str
    stack_trace: str
    severity: str
    service_name: str
    confidence_score: float
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary representation."""
        return {
            "error_message": self.error_message,
            "stack_trace": self.stack_trace,
            "severity": self.severity,
            "service_name": self.service_name,
            "confidence_score": self.confidence_score,
            "metadata": self.metadata,
        }


@dataclass
class DiagnosisOutput:
    """Output from Agent 3 (Diagnosis Agent).
    
    Attributes:
        root_cause_summary: Summary of the identified root cause.
        affected_files: List of files affected by the error.
        suggested_fix_type: Type of fix suggested.
        confidence_score: Confidence in the diagnosis (0.0 to 1.0).
        context_code_snippets: Relevant code snippets for context.
        metadata: Additional diagnostic metadata.
    """
    root_cause_summary: str
    affected_files: List[str]
    suggested_fix_type: str
    confidence_score: float
    context_code_snippets: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary representation."""
        return {
            "root_cause_summary": self.root_cause_summary,
            "affected_files": self.affected_files,
            "suggested_fix_type": self.suggested_fix_type,
            "confidence_score": self.confidence_score,
            "context_code_snippets": self.context_code_snippets,
            "metadata": self.metadata,
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "DiagnosisOutput":
        """Create from dictionary representation."""
        return cls(
            root_cause_summary=data.get("root_cause_summary", ""),
            affected_files=data.get("affected_files", []),
            suggested_fix_type=data.get("suggested_fix_type", ""),
            confidence_score=data.get("confidence_score", 0.0),
            context_code_snippets=data.get("context_code_snippets", []),
            metadata=data.get("metadata", {}),
        )


@dataclass
class FixOutput:
    """Output from Agent 4 (Fix Agent).
    
    Attributes:
        patch: The generated code patch.
        file_path: Path to the file to be patched.
        explanation: Explanation of the fix.
        confidence_score: Confidence in the fix (0.0 to 1.0).
        test_cases: Suggested test cases for the fix.
    """
    patch: str
    file_path: str
    explanation: str
    confidence_score: float
    test_cases: List[str] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary representation."""
        return {
            "patch": self.patch,
            "file_path": self.file_path,
            "explanation": self.explanation,
            "confidence_score": self.confidence_score,
            "test_cases": self.test_cases,
        }


@dataclass
class AIRAState:
    """Complete state of the AIRA debugging workflow.
    
    Tracks the progress and outputs of all agents in the debugging pipeline.
    
    Attributes:
        ingestion_data: Raw data from Agent 1.
        triage_output: Structured output from Agent 2.
        diagnosis_output: Diagnostic output from Agent 3.
        fix_output: Fix output from Agent 4.
        workflow_status: Current status of the workflow.
        error_id: Unique identifier for this error.
    """
    ingestion_data: Optional[Dict[str, Any]] = None
    triage_output: Optional[TriageOutput] = None
    diagnosis_output: Optional[DiagnosisOutput] = None
    fix_output: Optional[FixOutput] = None
    workflow_status: str = "initialized"
    error_id: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary representation."""
        return {
            "ingestion_data": self.ingestion_data,
            "triage_output": self.triage_output.to_dict() if self.triage_output else None,
            "diagnosis_output": self.diagnosis_output.to_dict() if self.diagnosis_output else None,
            "fix_output": self.fix_output.to_dict() if self.fix_output else None,
            "workflow_status": self.workflow_status,
            "error_id": self.error_id,
        }

# Made with Bob
