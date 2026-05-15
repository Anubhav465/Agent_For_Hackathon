"""Agent 3: Diagnosis Agent for AIRA multi-agent debugging system.

This module implements the Diagnosis Agent which analyzes stack traces and code
context to determine the root cause of errors. It uses progressive context
expansion and LLM-based analysis to provide accurate diagnostics.
"""

import json
import logging
import time
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from utils.github_client import GitHubClient
from utils.llm_client import LLMClient
from utils.stack_parser import StackTraceParser, StackFrame

__all__ = ["DiagnosisAgent"]

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@dataclass
class CacheEntry:
    """Cache entry for storing fetched code context.
    
    Attributes:
        content: The cached content.
        timestamp: Unix timestamp when cached.
    """
    content: str
    timestamp: float


class DiagnosisAgent:
    """Agent for diagnosing root causes of errors from stack traces.
    
    This agent performs the following steps:
    1. Parse stack trace to extract frames
    2. Filter relevant frames (exclude framework code)
    3. Fetch minimal code context from GitHub
    4. Use LLM to diagnose root cause
    5. Progressively expand context if confidence is low
    6. Return structured diagnosis
    
    Attributes:
        github_client: Client for fetching code from GitHub.
        llm_client: Client for LLM-based analysis.
        stack_parser: Parser for extracting stack frames.
        max_frames: Maximum number of frames to analyze.
        token_budget: Maximum token budget for LLM calls.
        cache_ttl_seconds: Cache time-to-live in seconds.
    """
    
    # Framework/library patterns to exclude
    FRAMEWORK_PATTERNS = [
        'site-packages',
        'dist-packages',
        'node_modules',
        'spring',
        'hibernate',
        'javax',
        'jdk',
        'sun.',
        'tomcat',
        'netty',
        'venv',
        'virtualenv',
        '__pycache__',
    ]
    
    def __init__(
        self,
        github_client: GitHubClient,
        llm_client: LLMClient,
        stack_parser: StackTraceParser,
        max_frames: int = 2,
        token_budget: int = 2000,
        cache_ttl_seconds: int = 300,
    ):
        """Initialize the Diagnosis Agent.
        
        Args:
            github_client: Client for fetching code from GitHub.
            llm_client: Client for LLM-based analysis.
            stack_parser: Parser for extracting stack frames.
            max_frames: Maximum number of frames to analyze (default: 2).
            token_budget: Maximum token budget for LLM calls (default: 2000).
            cache_ttl_seconds: Cache TTL in seconds (default: 300).
        """
        self.github_client = github_client
        self.llm_client = llm_client
        self.stack_parser = stack_parser
        self.max_frames = max_frames
        self.token_budget = token_budget
        self.cache_ttl_seconds = cache_ttl_seconds
        
        # In-memory cache for code context
        self._cache: Dict[str, CacheEntry] = {}
        
        logger.info(
            f"DiagnosisAgent initialized with max_frames={max_frames}, "
            f"token_budget={token_budget}, cache_ttl={cache_ttl_seconds}s"
        )
    
    def run(self, triage_output: Dict[str, Any]) -> Dict[str, Any]:
        """Execute the diagnosis workflow.
        
        Args:
            triage_output: Output from Agent 2 (Triage Agent) containing:
                - error_message: The error message
                - stack_trace: Full stack trace
                - severity: Error severity level
                - service_name: Name of the affected service
                - confidence_score: Triage confidence score
        
        Returns:
            Dictionary containing:
                - root_cause_summary: Summary of the root cause
                - affected_files: List of affected files
                - suggested_fix_type: Type of fix suggested
                - confidence_score: Diagnosis confidence (0.0 to 1.0)
                - context_code_snippets: Relevant code snippets
        """
        start_time = time.time()
        logger.info("Starting diagnosis workflow")
        
        try:
            # Step 1: Parse stack trace
            stack_trace = triage_output.get("stack_trace", "")
            frames = self.stack_parser.parse(stack_trace)
            logger.info(f"Parsed {len(frames)} frames from stack trace")
            
            if not frames:
                logger.warning("No frames parsed, using fallback diagnosis")
                return self._fallback_diagnosis(triage_output)
            
            # Step 2: Filter relevant frames
            relevant_frames = self._filter_relevant_frames(frames)
            logger.info(f"Selected {len(relevant_frames)} relevant frames")
            
            if not relevant_frames:
                logger.warning("No relevant frames found, using fallback diagnosis")
                return self._fallback_diagnosis(triage_output)
            
            # Step 3: Progressive diagnosis with context expansion
            best_diagnosis: Dict[str, Any] = {
                "root_cause_summary": "Unable to diagnose",
                "affected_files": [],
                "suggested_fix_type": "Manual investigation required",
                "confidence_score": 0.5,
                "context_code_snippets": [],
            }
            best_confidence = 0.0
            
            for frame in relevant_frames[:self.max_frames]:
                diagnosis = self._progressive_diagnosis(triage_output, frame)
                
                if diagnosis["confidence_score"] > best_confidence:
                    best_diagnosis = diagnosis
                    best_confidence = diagnosis["confidence_score"]
                
                # If we have high confidence, stop early
                if best_confidence >= 0.90:
                    logger.info(f"High confidence achieved: {best_confidence:.2f}")
                    break
            
            execution_time = time.time() - start_time
            logger.info(f"Diagnosis completed in {execution_time:.2f}s with confidence {best_confidence:.2f}")
            
            return best_diagnosis
            
        except Exception as e:
            logger.error(f"Diagnosis failed: {e}", exc_info=True)
            return self._fallback_diagnosis(triage_output)
    
    def _filter_relevant_frames(self, frames: List[StackFrame]) -> List[StackFrame]:
        """Filter stack frames to keep only relevant application code.
        
        Excludes framework and library code, prioritizes frames with valid
        line numbers, and returns the deepest application frames.
        
        Args:
            frames: List of all parsed stack frames.
        
        Returns:
            List of up to max_frames relevant frames.
        """
        # Filter out framework frames
        app_frames = [
            frame for frame in frames
            if not self._is_framework_frame(frame.file_path)
            and frame.line_number > 0
        ]
        
        if not app_frames:
            logger.warning("No application frames found, using all frames")
            app_frames = [f for f in frames if f.line_number > 0]
        
        # Prefer deeper frames (later in the stack)
        # Reverse to get deepest frames first
        app_frames.reverse()
        
        # Return top N frames
        selected = app_frames[:self.max_frames]
        logger.info(f"Filtered {len(frames)} frames to {len(selected)} relevant frames")
        
        return selected
    
    def _is_framework_frame(self, file_path: str) -> bool:
        """Check if a file path belongs to framework or library code.
        
        Args:
            file_path: Path to check.
        
        Returns:
            True if the path is from a framework/library, False otherwise.
        """
        file_path_lower = file_path.lower()
        return any(pattern in file_path_lower for pattern in self.FRAMEWORK_PATTERNS)
    
    def _fetch_context(
        self,
        frame: StackFrame,
        context_lines: int = 2,
    ) -> str:
        """Fetch code context around a stack frame with caching.
        
        Args:
            frame: The stack frame to fetch context for.
            context_lines: Number of lines before and after to include.
        
        Returns:
            Code context string with line numbers.
        """
        cache_key = f"{frame.file_path}:{context_lines}:{frame.line_number}"
        
        # Check cache
        if cache_key in self._cache:
            entry = self._cache[cache_key]
            age = time.time() - entry.timestamp
            
            if age < self.cache_ttl_seconds:
                logger.debug(f"Cache hit for {cache_key}")
                return entry.content
            else:
                logger.debug(f"Cache expired for {cache_key}")
                del self._cache[cache_key]
        
        # Fetch from GitHub
        logger.debug(f"Cache miss for {cache_key}, fetching from GitHub")
        try:
            context = self.github_client.fetch_context_around_line(
                file_path=frame.file_path,
                line_number=frame.line_number,
                context_lines=context_lines,
            )
            
            # Trim and cache
            trimmed_context = self._trim_context(context)
            self._cache[cache_key] = CacheEntry(
                content=trimmed_context,
                timestamp=time.time(),
            )
            
            return trimmed_context
            
        except Exception as e:
            logger.warning(f"Failed to fetch context for {frame.file_path}:{frame.line_number}: {e}")
            return f"# Error fetching context: {str(e)}"
    
    def _trim_context(self, code: str) -> str:
        """Trim code context to remove comments and blank lines.
        
        Args:
            code: Raw code context.
        
        Returns:
            Trimmed code context.
        """
        lines = code.split('\n')
        trimmed_lines = []
        
        for line in lines:
            # Keep line number markers
            if line.strip().startswith('>>>') or line.strip().startswith('   '):
                # Extract the actual code part
                parts = line.split('|', 1)
                if len(parts) == 2:
                    code_part = parts[1]
                    # Skip blank lines and comment-only lines
                    stripped = code_part.strip()
                    if stripped and not stripped.startswith('#'):
                        trimmed_lines.append(line)
                else:
                    trimmed_lines.append(line)
        
        return '\n'.join(trimmed_lines)
    
    def _build_prompt(
        self,
        triage_output: Dict[str, Any],
        frame: StackFrame,
        context: str,
    ) -> str:
        """Build the LLM prompt for diagnosis.
        
        Args:
            triage_output: Output from triage agent.
            frame: The stack frame being analyzed.
            context: Code context around the error.
        
        Returns:
            Formatted prompt string.
        """
        prompt = f"""You are an expert software debugging assistant.

Analyze the following production error and determine the root cause.

Error Message:
{triage_output.get('error_message', 'Unknown error')}

Severity:
{triage_output.get('severity', 'Unknown')}

Service Name:
{triage_output.get('service_name', 'Unknown')}

File:
{frame.file_path}

Line Number:
{frame.line_number}

Function:
{frame.function_name}

Code Context:
```
{context}
```

Return ONLY valid JSON with this schema:
{{
  "root_cause_summary": "string",
  "affected_files": ["string"],
  "suggested_fix_type": "string",
  "confidence_score": 0.0,
  "context_code_snippets": ["string"]
}}"""
        
        return prompt
    
    def _diagnose_with_llm(self, prompt: str) -> Dict[str, Any]:
        """Call LLM to perform diagnosis.
        
        Args:
            prompt: The formatted prompt.
        
        Returns:
            Structured diagnosis dictionary.
        """
        output_schema = {
            "type": "object",
            "properties": {
                "root_cause_summary": {"type": "string"},
                "affected_files": {"type": "array", "items": {"type": "string"}},
                "suggested_fix_type": {"type": "string"},
                "confidence_score": {"type": "number"},
                "context_code_snippets": {"type": "array", "items": {"type": "string"}},
            },
            "required": [
                "root_cause_summary",
                "affected_files",
                "suggested_fix_type",
                "confidence_score",
            ],
        }
        
        try:
            result = self.llm_client.generate_structured(prompt, output_schema)
            logger.info(f"LLM diagnosis confidence: {result.get('confidence_score', 0.0):.2f}")
            return result
        except Exception as e:
            logger.error(f"LLM call failed: {e}")
            raise
    
    def _progressive_diagnosis(
        self,
        triage_output: Dict[str, Any],
        frame: StackFrame,
    ) -> Dict[str, Any]:
        """Perform progressive diagnosis with context expansion.
        
        Starts with minimal context (±2 lines) and expands if confidence is low.
        
        Args:
            triage_output: Output from triage agent.
            frame: The stack frame to analyze.
        
        Returns:
            Best diagnosis result.
        """
        logger.info(f"Progressive diagnosis for {frame.file_path}:{frame.line_number}")
        
        # Attempt 1: Minimal context (±2 lines)
        context = self._fetch_context(frame, context_lines=2)
        prompt = self._build_prompt(triage_output, frame, context)
        
        try:
            diagnosis = self._diagnose_with_llm(prompt)
            confidence = diagnosis.get("confidence_score", 0.0)
            logger.info(f"Attempt 1 (±2 lines): confidence={confidence:.2f}")
            
            if confidence >= 0.85:
                return diagnosis
            
            # Attempt 2: Expanded context (±5 lines)
            logger.info("Expanding context to ±5 lines")
            context = self._fetch_context(frame, context_lines=5)
            prompt = self._build_prompt(triage_output, frame, context)
            diagnosis = self._diagnose_with_llm(prompt)
            confidence = diagnosis.get("confidence_score", 0.0)
            logger.info(f"Attempt 2 (±5 lines): confidence={confidence:.2f}")
            
            if confidence >= 0.85:
                return diagnosis
            
            # Attempt 3: Full function context (±10 lines)
            logger.info("Expanding context to ±10 lines (full function)")
            context = self._fetch_context(frame, context_lines=10)
            prompt = self._build_prompt(triage_output, frame, context)
            diagnosis = self._diagnose_with_llm(prompt)
            confidence = diagnosis.get("confidence_score", 0.0)
            logger.info(f"Attempt 3 (±10 lines): confidence={confidence:.2f}")
            
            return diagnosis
            
        except Exception as e:
            logger.error(f"Progressive diagnosis failed: {e}")
            return {
                "root_cause_summary": f"Analysis failed: {str(e)}",
                "affected_files": [frame.file_path],
                "suggested_fix_type": "Manual investigation required",
                "confidence_score": 0.5,
                "context_code_snippets": [],
            }
    
    def _fallback_diagnosis(self, triage_output: Dict[str, Any]) -> Dict[str, Any]:
        """Provide fallback diagnosis when stack parsing fails.
        
        Uses only the error message and stack trace for analysis.
        
        Args:
            triage_output: Output from triage agent.
        
        Returns:
            Fallback diagnosis dictionary.
        """
        logger.info("Using fallback diagnosis")
        
        prompt = f"""You are an expert software debugging assistant.

Analyze this error message and infer the most likely root cause.

Error Message:
{triage_output.get('error_message', 'Unknown error')}

Stack Trace:
{triage_output.get('stack_trace', 'No stack trace available')}

Return ONLY valid JSON with this schema:
{{
  "root_cause_summary": "string",
  "affected_files": [],
  "suggested_fix_type": "string",
  "confidence_score": 0.0,
  "context_code_snippets": []
}}"""
        
        try:
            output_schema = {
                "type": "object",
                "properties": {
                    "root_cause_summary": {"type": "string"},
                    "affected_files": {"type": "array"},
                    "suggested_fix_type": {"type": "string"},
                    "confidence_score": {"type": "number"},
                    "context_code_snippets": {"type": "array"},
                },
            }
            
            result = self.llm_client.generate_structured(prompt, output_schema)
            # Cap confidence at 0.7 for fallback diagnosis
            result["confidence_score"] = min(result.get("confidence_score", 0.5), 0.7)
            return result
            
        except Exception as e:
            logger.error(f"Fallback diagnosis failed: {e}")
            return {
                "root_cause_summary": "Unable to diagnose error automatically. Manual investigation required.",
                "affected_files": [],
                "suggested_fix_type": "Manual investigation required",
                "confidence_score": 0.5,
                "context_code_snippets": [],
            }


if __name__ == "__main__":
    # Example usage
    print("=" * 80)
    print("AIRA Diagnosis Agent - Example Usage")
    print("=" * 80)
    
    # Initialize clients
    github_client = GitHubClient(
        repo_owner="example-org",
        repo_name="example-repo",
    )
    llm_client = LLMClient(provider="openai", model="gpt-4")
    stack_parser = StackTraceParser()
    
    # Initialize agent
    agent = DiagnosisAgent(
        github_client=github_client,
        llm_client=llm_client,
        stack_parser=stack_parser,
    )
    
    # Example triage output
    triage_output = {
        "error_message": "AttributeError: 'NoneType' object has no attribute 'id'",
        "stack_trace": """Traceback (most recent call last):
  File "app/services/user_service.py", line 42, in get_user_name
    return f"{user['first_name']} {user['last_name']}"
  File "app/services/user_service.py", line 25, in get_user_by_id
    return user
AttributeError: 'NoneType' object has no attribute 'id'""",
        "severity": "P1",
        "service_name": "user-service",
        "confidence_score": 0.92,
    }
    
    # Run diagnosis
    print("\nRunning diagnosis...")
    result = agent.run(triage_output)
    
    # Display results
    print("\n" + "=" * 80)
    print("DIAGNOSIS RESULTS")
    print("=" * 80)
    print(f"\nRoot Cause: {result['root_cause_summary']}")
    print(f"\nAffected Files: {', '.join(result['affected_files'])}")
    print(f"\nSuggested Fix: {result['suggested_fix_type']}")
    print(f"\nConfidence: {result['confidence_score']:.2%}")
    
    if result['context_code_snippets']:
        print("\nCode Snippets:")
        for i, snippet in enumerate(result['context_code_snippets'], 1):
            print(f"\n{i}. {snippet}")
    
    print("\n" + "=" * 80)

# Made with Bob

