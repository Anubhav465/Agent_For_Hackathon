"""Stack trace parser for extracting structured frame information.

This module provides utilities for parsing stack traces from various programming
languages and extracting relevant frame information for debugging analysis.
"""

import re
from dataclasses import dataclass
from typing import List, Optional

__all__ = ["StackFrame", "StackTraceParser"]


@dataclass
class StackFrame:
    """Represents a single frame in a stack trace.
    
    Attributes:
        file_path: Path to the source file.
        line_number: Line number where the error occurred.
        function_name: Name of the function/method.
        code_snippet: Optional code snippet from the frame.
    """
    file_path: str
    line_number: int
    function_name: str
    code_snippet: Optional[str] = None


class StackTraceParser:
    """Parser for extracting structured information from stack traces.
    
    Supports multiple programming languages including Python, Java, JavaScript,
    and Go. Extracts file paths, line numbers, and function names from stack
    trace strings.
    """
    
    # Python: File "path/to/file.py", line 42, in function_name
    PYTHON_PATTERN = re.compile(
        r'File\s+"([^"]+)",\s+line\s+(\d+)(?:,\s+in\s+(\w+))?'
    )
    
    # Java: at com.example.Class.method(File.java:42)
    JAVA_PATTERN = re.compile(
        r'at\s+[\w.$]+\(([^:]+):(\d+)\)'
    )
    
    # JavaScript: at functionName (path/to/file.js:42:10)
    JS_PATTERN = re.compile(
        r'at\s+(?:(\w+)\s+)?\(([^:]+):(\d+):\d+\)'
    )
    
    # Go: path/to/file.go:42 +0x123
    GO_PATTERN = re.compile(
        r'([^\s]+\.go):(\d+)\s+'
    )
    
    def __init__(self):
        """Initialize the stack trace parser."""
        self.patterns = [
            (self.PYTHON_PATTERN, self._parse_python_frame),
            (self.JAVA_PATTERN, self._parse_java_frame),
            (self.JS_PATTERN, self._parse_js_frame),
            (self.GO_PATTERN, self._parse_go_frame),
        ]
    
    def parse(self, stack_trace: str) -> List[StackFrame]:
        """Parse a stack trace string into structured frames.
        
        Args:
            stack_trace: The raw stack trace string.
            
        Returns:
            List of StackFrame objects extracted from the trace.
        """
        if not stack_trace:
            return []
        
        frames = []
        lines = stack_trace.split('\n')
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            for pattern, parser_func in self.patterns:
                match = pattern.search(line)
                if match:
                    frame = parser_func(match, line)
                    if frame:
                        frames.append(frame)
                    break
        
        return frames
    
    def _parse_python_frame(self, match: re.Match, line: str) -> Optional[StackFrame]:
        """Parse a Python stack frame.
        
        Args:
            match: Regex match object.
            line: Original line text.
            
        Returns:
            StackFrame object or None if parsing fails.
        """
        file_path = match.group(1)
        line_number = int(match.group(2))
        function_name = match.group(3) if match.group(3) else "<module>"
        
        return StackFrame(
            file_path=file_path,
            line_number=line_number,
            function_name=function_name,
        )
    
    def _parse_java_frame(self, match: re.Match, line: str) -> Optional[StackFrame]:
        """Parse a Java stack frame.
        
        Args:
            match: Regex match object.
            line: Original line text.
            
        Returns:
            StackFrame object or None if parsing fails.
        """
        file_path = match.group(1)
        line_number = int(match.group(2))
        
        # Extract function name from the "at" clause
        at_match = re.search(r'at\s+([\w.$]+)\(', line)
        function_name = at_match.group(1).split('.')[-1] if at_match else "unknown"
        
        return StackFrame(
            file_path=file_path,
            line_number=line_number,
            function_name=function_name,
        )
    
    def _parse_js_frame(self, match: re.Match, line: str) -> Optional[StackFrame]:
        """Parse a JavaScript stack frame.
        
        Args:
            match: Regex match object.
            line: Original line text.
            
        Returns:
            StackFrame object or None if parsing fails.
        """
        function_name = match.group(1) if match.group(1) else "anonymous"
        file_path = match.group(2)
        line_number = int(match.group(3))
        
        return StackFrame(
            file_path=file_path,
            line_number=line_number,
            function_name=function_name,
        )
    
    def _parse_go_frame(self, match: re.Match, line: str) -> Optional[StackFrame]:
        """Parse a Go stack frame.
        
        Args:
            match: Regex match object.
            line: Original line text.
            
        Returns:
            StackFrame object or None if parsing fails.
        """
        file_path = match.group(1)
        line_number = int(match.group(2))
        
        # Try to extract function name from previous line context
        function_name = "unknown"
        
        return StackFrame(
            file_path=file_path,
            line_number=line_number,
            function_name=function_name,
        )

# Made with Bob
