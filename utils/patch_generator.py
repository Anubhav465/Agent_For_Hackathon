"""Patch generator utility for applying code fixes.

This module provides utilities for applying patches to source code files,
including diff-based patching and validation.
"""

import difflib
import logging
from typing import Optional

__all__ = ["PatchGenerator"]

logger = logging.getLogger(__name__)


class PatchGenerator:
    """Utility for applying patches to source code.
    
    Provides methods for applying code changes and generating diffs.
    """
    
    def __init__(self):
        """Initialize the patch generator."""
        logger.info("PatchGenerator initialized")
    
    def apply_patch(self, original_content: str, patch_content: str) -> str:
        """Apply a patch to original content.
        
        In this implementation, patch_content is the complete updated file content,
        not a diff. This simplifies the patching process for LLM-generated fixes.
        
        Args:
            original_content: The original file content.
            patch_content: The updated file content (complete file).
        
        Returns:
            The patched content (same as patch_content in this implementation).
        """
        if not patch_content:
            logger.warning("Empty patch content provided")
            return original_content
        
        logger.info(f"Applying patch ({len(patch_content)} bytes)")
        return patch_content
    
    def generate_diff(
        self,
        original_content: str,
        updated_content: str,
        filename: str = "file",
    ) -> str:
        """Generate a unified diff between original and updated content.
        
        Args:
            original_content: Original file content.
            updated_content: Updated file content.
            filename: Name of the file for diff headers.
        
        Returns:
            Unified diff string.
        """
        original_lines = original_content.splitlines(keepends=True)
        updated_lines = updated_content.splitlines(keepends=True)
        
        diff = difflib.unified_diff(
            original_lines,
            updated_lines,
            fromfile=f"a/{filename}",
            tofile=f"b/{filename}",
            lineterm="",
        )
        
        diff_text = "".join(diff)
        logger.info(f"Generated diff for {filename} ({len(diff_text)} bytes)")
        
        return diff_text
    
    def count_changed_lines(self, original_content: str, updated_content: str) -> int:
        """Count the number of changed lines between two versions.
        
        Args:
            original_content: Original file content.
            updated_content: Updated file content.
        
        Returns:
            Number of lines that were added, removed, or modified.
        """
        original_lines = original_content.splitlines()
        updated_lines = updated_content.splitlines()
        
        diff = difflib.unified_diff(original_lines, updated_lines)
        
        # Count lines that start with + or - (excluding header lines)
        changed_count = 0
        for line in diff:
            if line.startswith('+') and not line.startswith('+++'):
                changed_count += 1
            elif line.startswith('-') and not line.startswith('---'):
                changed_count += 1
        
        logger.debug(f"Counted {changed_count} changed lines")
        return changed_count
    
    def validate_patch_size(
        self,
        original_content: str,
        updated_content: str,
        max_lines: int = 500,
    ) -> tuple[bool, str]:
        """Validate that a patch doesn't exceed size limits.
        
        Args:
            original_content: Original file content.
            updated_content: Updated file content.
            max_lines: Maximum allowed changed lines.
        
        Returns:
            Tuple of (is_valid, reason).
        """
        changed_lines = self.count_changed_lines(original_content, updated_content)
        
        if changed_lines > max_lines:
            reason = f"Patch too large: {changed_lines} lines changed (max: {max_lines})"
            logger.warning(reason)
            return False, reason
        
        logger.info(f"Patch size validation passed: {changed_lines} lines changed")
        return True, f"Patch size OK: {changed_lines} lines"

# Made with Bob
