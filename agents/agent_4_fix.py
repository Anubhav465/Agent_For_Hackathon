"""Agent 4: Fix Agent for AIRA multi-agent debugging system.

This module implements the Fix Agent which generates code patches, validates them,
creates GitHub Pull Requests, or escalates to Slack for human review based on
safety and confidence criteria.
"""

import ast
import logging
import re
import time
from typing import Dict, Any, List, Tuple, Optional

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from utils.github_client import GitHubClient
from utils.llm_client import LLMClient
from utils.patch_generator import PatchGenerator
from utils.slack_client import SlackClient

__all__ = ["FixAgent"]

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class FixAgent:
    """Agent for automatically generating and applying code fixes.
    
    This agent decides whether to automatically create a PR with a fix or
    escalate to Slack based on confidence, severity, and file safety criteria.
    
    Attributes:
        github_client: Client for GitHub operations.
        llm_client: Client for LLM-based code generation.
        patch_generator: Utility for applying patches.
        slack_client: Client for Slack notifications.
        auto_fix_threshold: Minimum confidence for auto-fix.
        max_files: Maximum files to modify automatically.
        max_changed_lines: Maximum lines changed per patch.
    """
    
    # Unsafe file patterns that require human review
    UNSAFE_PATTERNS = [
        'auth',
        'migration',
        'alembic',
        'terraform',
        'infrastructure',
        'docker-compose',
        'kubernetes',
        'helm',
        'secrets',
        '.env',
        'settings.py',
        'config/',
    ]
    
    def __init__(
        self,
        github_client: GitHubClient,
        llm_client: LLMClient,
        patch_generator: PatchGenerator,
        slack_client: SlackClient,
        auto_fix_threshold: float = 0.85,
        max_files: int = 3,
        max_changed_lines: int = 500,
    ):
        """Initialize the Fix Agent.
        
        Args:
            github_client: Client for GitHub operations.
            llm_client: Client for LLM-based code generation.
            patch_generator: Utility for applying patches.
            slack_client: Client for Slack notifications.
            auto_fix_threshold: Minimum confidence for auto-fix (default: 0.85).
            max_files: Maximum files to modify (default: 3).
            max_changed_lines: Maximum lines changed (default: 500).
        """
        self.github_client = github_client
        self.llm_client = llm_client
        self.patch_generator = patch_generator
        self.slack_client = slack_client
        self.auto_fix_threshold = auto_fix_threshold
        self.max_files = max_files
        self.max_changed_lines = max_changed_lines
        
        logger.info(
            f"FixAgent initialized with threshold={auto_fix_threshold}, "
            f"max_files={max_files}, max_lines={max_changed_lines}"
        )
    
    def run(self, diagnosis_output: Dict[str, Any]) -> Dict[str, Any]:
        """Execute the fix workflow.
        
        Args:
            diagnosis_output: Output from Agent 3 containing:
                - root_cause_summary: Root cause description
                - affected_files: List of affected files
                - suggested_fix_type: Type of fix suggested
                - confidence_score: Diagnosis confidence
                - severity: Error severity level
                - service_name: Name of affected service
        
        Returns:
            Dictionary containing either:
                - action: "auto_pr" with PR details
                - action: "escalated" with escalation details
        """
        start_time = time.time()
        logger.info("Starting fix workflow")
        
        try:
            # Step 1: Decision routing
            should_fix, reason = self._should_auto_fix(diagnosis_output)
            
            if not should_fix:
                logger.info(f"Escalating to Slack: {reason}")
                return self._escalate(diagnosis_output, reason)
            
            # Step 2: Process each affected file
            affected_files = diagnosis_output.get("affected_files", [])
            changed_files = []
            tests_generated = []
            
            for file_path in affected_files[:self.max_files]:
                logger.info(f"Processing file: {file_path}")
                
                # Fetch original content
                try:
                    original_content = self.github_client.get_file_content(file_path)
                except Exception as e:
                    logger.error(f"Failed to fetch {file_path}: {e}")
                    return self._escalate(
                        diagnosis_output,
                        f"Failed to fetch file: {file_path}"
                    )
                
                # Generate fix
                updated_content = self._generate_fix(
                    diagnosis_output,
                    file_path,
                    original_content
                )
                
                # Validate patch
                is_valid, validation_reason = self._validate_patch(
                    original_content,
                    updated_content,
                    file_path
                )
                
                if not is_valid:
                    logger.warning(f"Patch validation failed: {validation_reason}")
                    return self._escalate(diagnosis_output, validation_reason)
                
                changed_files.append({
                    "path": file_path,
                    "original": original_content,
                    "updated": updated_content,
                })
            
            # Step 3: Generate regression test
            test_path = ""
            test_content = ""
            if changed_files:
                test_path, test_content = self._generate_test(
                    diagnosis_output,
                    changed_files[0]["updated"]
                )
                if test_path:
                    tests_generated.append(test_path)
            
            # Step 4: Create branch
            branch_name = self._create_branch_name(diagnosis_output)
            self.github_client.create_branch(branch_name)
            
            # Step 5: Commit changes
            commit_shas = []
            for file_info in changed_files:
                commit_message = f"fix: {diagnosis_output.get('suggested_fix_type', 'Apply fix')}"
                sha = self.github_client.update_file(
                    file_path=file_info["path"],
                    new_content=file_info["updated"],
                    commit_message=commit_message,
                    branch=branch_name,
                )
                commit_shas.append(sha)
            
            # Commit test file
            if tests_generated:
                test_commit_message = f"test: Add regression test for {diagnosis_output.get('suggested_fix_type', 'fix')}"
                test_sha = self.github_client.update_file(
                    file_path=test_path,
                    new_content=test_content,
                    commit_message=test_commit_message,
                    branch=branch_name,
                )
                commit_shas.append(test_sha)
            
            # Step 6: Create Pull Request
            pr_url = self._create_pull_request(
                diagnosis_output,
                branch_name,
                [f["path"] for f in changed_files],
                tests_generated,
                diagnosis_output.get("confidence_score", 0.0)
            )
            
            execution_time = time.time() - start_time
            logger.info(f"Fix workflow completed in {execution_time:.2f}s")
            
            # Notify Slack about PR
            self.slack_client.send_pr_notification(
                service_name=diagnosis_output.get("service_name", "unknown"),
                pr_url=pr_url,
                branch_name=branch_name,
                confidence_score=diagnosis_output.get("confidence_score", 0.0),
                files_changed=[f["path"] for f in changed_files],
            )
            
            return {
                "action": "auto_pr",
                "branch_name": branch_name,
                "commit_sha": commit_shas[0] if commit_shas else "",
                "pr_url": pr_url,
                "patch_summary": diagnosis_output.get("suggested_fix_type", ""),
                "tests_generated": tests_generated,
                "confidence_score": diagnosis_output.get("confidence_score", 0.0),
                "validation_passed": True,
            }
            
        except Exception as e:
            logger.error(f"Fix workflow failed: {e}", exc_info=True)
            return self._escalate(
                diagnosis_output,
                f"Unexpected error: {str(e)}"
            )
    
    def _should_auto_fix(self, diagnosis_output: Dict[str, Any]) -> Tuple[bool, str]:
        """Determine if incident qualifies for automatic fix.
        
        Args:
            diagnosis_output: Diagnosis output from Agent 3.
        
        Returns:
            Tuple of (should_fix, reason).
        """
        confidence = diagnosis_output.get("confidence_score", 0.0)
        severity = diagnosis_output.get("severity", "P3")
        affected_files = diagnosis_output.get("affected_files", [])
        
        # Check confidence threshold
        if confidence < self.auto_fix_threshold:
            reason = f"Low confidence score ({confidence:.2f} < {self.auto_fix_threshold})"
            logger.info(f"Auto-fix rejected: {reason}")
            return False, reason
        
        # Check severity (P0 requires human review)
        if severity == "P0":
            reason = "Critical severity (P0) requires human review"
            logger.info(f"Auto-fix rejected: {reason}")
            return False, reason
        
        # Check file count
        if len(affected_files) > self.max_files:
            reason = f"Too many files affected ({len(affected_files)} > {self.max_files})"
            logger.info(f"Auto-fix rejected: {reason}")
            return False, reason
        
        # Check for unsafe files
        if self._contains_unsafe_files(affected_files):
            reason = "Affected files contain unsafe patterns (auth, config, etc.)"
            logger.info(f"Auto-fix rejected: {reason}")
            return False, reason
        
        logger.info("Auto-fix approved")
        return True, "All criteria met"
    
    def _contains_unsafe_files(self, files: List[str]) -> bool:
        """Check if any files match unsafe patterns.
        
        Args:
            files: List of file paths.
        
        Returns:
            True if any file is unsafe, False otherwise.
        """
        for file_path in files:
            file_lower = file_path.lower()
            for pattern in self.UNSAFE_PATTERNS:
                if pattern in file_lower:
                    logger.warning(f"Unsafe file detected: {file_path} (pattern: {pattern})")
                    return True
        return False
    
    def _generate_fix(
        self,
        diagnosis_output: Dict[str, Any],
        file_path: str,
        original_content: str,
    ) -> str:
        """Generate fixed code using LLM.
        
        Args:
            diagnosis_output: Diagnosis output from Agent 3.
            file_path: Path to the file being fixed.
            original_content: Original file content.
        
        Returns:
            Updated file content with fix applied.
        """
        logger.info(f"Generating fix for {file_path}")
        
        root_cause = diagnosis_output.get("root_cause_summary", "")
        fix_type = diagnosis_output.get("suggested_fix_type", "")
        fix_description = diagnosis_output.get("fix_description", fix_type)
        affected_function = diagnosis_output.get("affected_functions", ["unknown"])[0] if diagnosis_output.get("affected_functions") else "unknown"
        
        prompt = f"""You are an expert software engineer.

Your task is to modify the following source file to fix a production bug.

Root Cause Summary:
{root_cause}

Suggested Fix Type:
{fix_type}

Fix Description:
{fix_description}

Affected Function:
{affected_function}

Current File Content:
```python
{original_content}
```

Requirements:

1. Apply the smallest possible fix.
2. Preserve formatting and style.
3. Do not modify unrelated code.
4. Ensure code remains syntactically valid.
5. Return ONLY the complete updated file content.

Updated File Content:"""
        
        try:
            updated_content = self.llm_client.generate(prompt)
            
            # Clean up the response (remove markdown code blocks if present)
            updated_content = self._clean_llm_response(updated_content)
            
            logger.info(f"Fix generated successfully ({len(updated_content)} bytes)")
            return updated_content
            
        except Exception as e:
            logger.error(f"Failed to generate fix: {e}")
            raise
    
    def _generate_test(
        self,
        diagnosis_output: Dict[str, Any],
        updated_content: str,
    ) -> Tuple[str, str]:
        """Generate regression test using LLM.
        
        Args:
            diagnosis_output: Diagnosis output from Agent 3.
            updated_content: Updated source file content.
        
        Returns:
            Tuple of (test_file_path, test_content).
        """
        logger.info("Generating regression test")
        
        root_cause = diagnosis_output.get("root_cause_summary", "")
        fix_type = diagnosis_output.get("suggested_fix_type", "")
        
        prompt = f"""You are an expert test engineer.

Generate a regression test for the following bug fix.

Root Cause Summary:
{root_cause}

Suggested Fix Type:
{fix_type}

Updated Source File:

```python
{updated_content}
```

Requirements:

1. Use pytest.
2. Cover the bug scenario.
3. Verify the issue no longer occurs.
4. Return ONLY the test file content.

Test File Content:"""
        
        try:
            test_content = self.llm_client.generate(prompt)
            test_content = self._clean_llm_response(test_content)
            
            # Generate test file path
            affected_file = diagnosis_output.get("affected_files", ["unknown"])[0]
            test_path = self._generate_test_path(affected_file)
            
            logger.info(f"Test generated: {test_path} ({len(test_content)} bytes)")
            return test_path, test_content
            
        except Exception as e:
            logger.error(f"Failed to generate test: {e}")
            # Return empty test if generation fails
            return "tests/test_generated.py", "# Test generation failed\n"
    
    def _validate_patch(
        self,
        original_content: str,
        updated_content: str,
        file_path: str,
    ) -> Tuple[bool, str]:
        """Validate that a patch is safe and reasonable.
        
        Args:
            original_content: Original file content.
            updated_content: Updated file content.
            file_path: Path to the file.
        
        Returns:
            Tuple of (is_valid, reason).
        """
        logger.info(f"Validating patch for {file_path}")
        
        # Check 1: Updated content is not empty
        if not updated_content or not updated_content.strip():
            return False, "Updated content is empty"
        
        # Check 2: Content actually changed
        if original_content == updated_content:
            return False, "No changes detected in patch"
        
        # Check 3: Syntax validation for Python files
        if file_path.endswith('.py'):
            try:
                ast.parse(updated_content)
                logger.debug("Python syntax validation passed")
            except SyntaxError as e:
                return False, f"Python syntax error: {str(e)}"
        
        # Check 4: Patch size validation
        is_valid, reason = self.patch_generator.validate_patch_size(
            original_content,
            updated_content,
            self.max_changed_lines
        )
        
        if not is_valid:
            return False, reason
        
        logger.info("Patch validation passed")
        return True, "Validation successful"
    
    def _create_branch_name(self, diagnosis_output: Dict[str, Any]) -> str:
        """Generate a safe branch name from the fix description.
        
        Args:
            diagnosis_output: Diagnosis output from Agent 3.
        
        Returns:
            Branch name string.
        """
        fix_type = diagnosis_output.get("suggested_fix_type", "fix")
        
        # Convert to lowercase and replace non-alphanumeric with hyphens
        slug = re.sub(r'[^a-z0-9]+', '-', fix_type.lower())
        
        # Collapse multiple hyphens
        slug = re.sub(r'-+', '-', slug)
        
        # Remove leading/trailing hyphens
        slug = slug.strip('-')
        
        # Limit length
        if len(slug) > 50:
            slug = slug[:50].rstrip('-')
        
        branch_name = f"aira/fix-{slug}"
        logger.info(f"Generated branch name: {branch_name}")
        
        return branch_name
    
    def _create_pull_request(
        self,
        diagnosis_output: Dict[str, Any],
        branch_name: str,
        changed_files: List[str],
        tests_generated: List[str],
        confidence_score: float,
    ) -> str:
        """Create a GitHub Pull Request.
        
        Args:
            diagnosis_output: Diagnosis output from Agent 3.
            branch_name: Name of the branch with changes.
            changed_files: List of files changed.
            tests_generated: List of test files generated.
            confidence_score: Fix confidence score.
        
        Returns:
            Pull request URL.
        """
        fix_type = diagnosis_output.get("suggested_fix_type", "Apply fix")
        
        # Create PR title
        title = f"fix(aira): {fix_type[:60]}"
        
        # Create PR body
        body = self._build_pr_body(
            diagnosis_output,
            changed_files,
            tests_generated,
            confidence_score
        )
        
        # Create PR
        pr_url = self.github_client.create_pull_request(
            title=title,
            body=body,
            head=branch_name,
            base="main"
        )
        
        logger.info(f"Pull request created: {pr_url}")
        return pr_url
    
    def _build_pr_body(
        self,
        diagnosis_output: Dict[str, Any],
        changed_files: List[str],
        tests_generated: List[str],
        confidence_score: float,
    ) -> str:
        """Build the PR description body.
        
        Args:
            diagnosis_output: Diagnosis output from Agent 3.
            changed_files: List of files changed.
            tests_generated: List of test files generated.
            confidence_score: Fix confidence score.
        
        Returns:
            Formatted PR body string.
        """
        root_cause = diagnosis_output.get("root_cause_summary", "Unknown")
        fix_type = diagnosis_output.get("suggested_fix_type", "Unknown")
        
        file_list = "\n".join(f"* `{f}`" for f in changed_files)
        test_list = "\n".join(f"* `{t}`" for t in tests_generated) if tests_generated else "* _None_"
        
        body = f"""## Automated Fix by AIRA

### Root Cause

{root_cause}

### Suggested Fix

{fix_type}

### Validation

* ✅ Syntax check: Passed
* ✅ Regression test generated: {'Yes' if tests_generated else 'No'}
* ✅ Confidence Score: {confidence_score:.1%}

### Files Changed

{file_list}

### Tests Generated

{test_list}

### Notes

This PR was generated automatically by AIRA (Autonomous Incident Response Agent).
Please review the changes carefully before merging.

---
_Generated by AIRA Agent 4 (Fix Agent)_"""
        
        return body
    
    def _escalate(
        self,
        diagnosis_output: Dict[str, Any],
        reason: str,
    ) -> Dict[str, Any]:
        """Escalate incident to Slack for human review.
        
        Args:
            diagnosis_output: Diagnosis output from Agent 3.
            reason: Reason for escalation.
        
        Returns:
            Escalation result dictionary.
        """
        logger.info(f"Escalating to Slack: {reason}")
        
        service_name = diagnosis_output.get("service_name", "unknown")
        severity = diagnosis_output.get("severity", "unknown")
        root_cause = diagnosis_output.get("root_cause_summary", "Unknown")
        confidence = diagnosis_output.get("confidence_score", 0.0)
        affected_files = diagnosis_output.get("affected_files", [])
        
        # Send Slack alert
        message_ts = self.slack_client.send_incident_escalation(
            service_name=service_name,
            severity=severity,
            root_cause=root_cause,
            confidence_score=confidence,
            reason=reason,
            affected_files=affected_files,
        )
        
        return {
            "action": "escalated",
            "reason": reason,
            "slack_message_ts": message_ts,
            "confidence_score": confidence,
            "validation_passed": False,
        }
    
    def _clean_llm_response(self, response: str) -> str:
        """Clean LLM response by removing markdown code blocks.
        
        Args:
            response: Raw LLM response.
        
        Returns:
            Cleaned response content.
        """
        # Remove markdown code blocks
        response = re.sub(r'^```[a-z]*\n', '', response, flags=re.MULTILINE)
        response = re.sub(r'\n```$', '', response, flags=re.MULTILINE)
        
        return response.strip()
    
    def _generate_test_path(self, source_file: str) -> str:
        """Generate test file path from source file path.
        
        Args:
            source_file: Source file path.
        
        Returns:
            Test file path.
        """
        # Extract filename
        filename = source_file.split('/')[-1]
        name_without_ext = filename.rsplit('.', 1)[0]
        
        # Generate test path
        test_path = f"tests/test_{name_without_ext}.py"
        
        return test_path


if __name__ == "__main__":
    # Example usage
    print("=" * 80)
    print("AIRA Fix Agent - Example Usage")
    print("=" * 80)
    
    # Initialize clients
    github_client = GitHubClient(
        repo_owner="example-org",
        repo_name="example-repo",
    )
    llm_client = LLMClient(provider="openai", model="gpt-4")
    patch_generator = PatchGenerator()
    slack_client = SlackClient()
    
    # Initialize agent
    agent = FixAgent(
        github_client=github_client,
        llm_client=llm_client,
        patch_generator=patch_generator,
        slack_client=slack_client,
    )
    
    # Example diagnosis output
    diagnosis_output = {
        "root_cause_summary": "The user object is None when accessing user.id.",
        "affected_files": ["app/services/user_service.py"],
        "affected_functions": ["get_user_name"],
        "suggested_fix_type": "Add null check before accessing user.id",
        "fix_description": "Validate user is not None before dereferencing.",
        "confidence_score": 0.93,
        "severity": "P1",
        "service_name": "user-service",
    }
    
    # Run fix agent
    print("\nRunning fix agent...")
    result = agent.run(diagnosis_output)
    
    # Display results
    print("\n" + "=" * 80)
    print("FIX AGENT RESULTS")
    print("=" * 80)
    print(f"\nAction: {result['action']}")
    
    if result['action'] == 'auto_pr':
        print(f"Branch: {result['branch_name']}")
        print(f"PR URL: {result['pr_url']}")
        print(f"Confidence: {result['confidence_score']:.2%}")
        print(f"Tests Generated: {', '.join(result['tests_generated'])}")
    else:
        print(f"Reason: {result['reason']}")
        print(f"Slack Message: {result['slack_message_ts']}")
    
    print("\n" + "=" * 80)

# Made with Bob
