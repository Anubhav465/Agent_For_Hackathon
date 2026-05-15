"""GitHub API client for fetching code context and file contents.

This module provides a client for interacting with GitHub's API to retrieve
source code files and specific line ranges for debugging analysis.
"""

import os
import logging
from typing import Optional
from urllib.parse import quote

__all__ = ["GitHubClient"]

logger = logging.getLogger(__name__)


class GitHubClient:
    """Client for fetching code context from GitHub repositories.
    
    Supports fetching full file contents and specific line ranges with context.
    Requires a GitHub personal access token for authentication.
    """
    
    def __init__(
        self,
        token: Optional[str] = None,
        repo_owner: Optional[str] = None,
        repo_name: Optional[str] = None,
        branch: str = "main",
    ):
        """Initialize the GitHub client.
        
        Args:
            token: GitHub personal access token. If None, reads from GITHUB_TOKEN env var.
            repo_owner: Repository owner/organization name.
            repo_name: Repository name.
            branch: Branch name to fetch from (default: "main").
        """
        self.token = token or os.getenv("GITHUB_TOKEN")
        self.repo_owner = repo_owner or os.getenv("GITHUB_REPO_OWNER")
        self.repo_name = repo_name or os.getenv("GITHUB_REPO_NAME")
        self.branch = branch
        self.base_url = "https://api.github.com"
        
        if not self.token:
            logger.warning("No GitHub token provided. API requests may be rate-limited.")
    
    def fetch_file_content(self, file_path: str) -> str:
        """Fetch the complete content of a file from GitHub.
        
        Args:
            file_path: Path to the file relative to repository root.
            
        Returns:
            Complete file content as a string.
            
        Raises:
            Exception: If the file cannot be fetched.
        """
        if not self.repo_owner or not self.repo_name:
            logger.error("Repository owner and name must be configured.")
            raise ValueError("Repository configuration missing.")
        
        try:
            # For production, use requests library to call GitHub API
            # For now, return mock content for demonstration
            logger.info(f"Fetching file: {file_path}")
            
            # Mock implementation - in production, use:
            # url = f"{self.base_url}/repos/{self.repo_owner}/{self.repo_name}/contents/{quote(file_path)}"
            # headers = {"Authorization": f"token {self.token}"}
            # response = requests.get(url, headers=headers)
            # content = base64.b64decode(response.json()["content"]).decode("utf-8")
            
            mock_content = self._generate_mock_content(file_path)
            return mock_content
            
        except Exception as e:
            logger.error(f"Failed to fetch file {file_path}: {e}")
            raise
    
    def fetch_context_around_line(
        self,
        file_path: str,
        line_number: int,
        context_lines: int = 2,
    ) -> str:
        """Fetch code context around a specific line number.
        
        Args:
            file_path: Path to the file relative to repository root.
            line_number: Target line number (1-based).
            context_lines: Number of lines to include before and after target line.
            
        Returns:
            Code snippet with line numbers and context.
        """
        try:
            content = self.fetch_file_content(file_path)
            lines = content.split('\n')
            
            # Calculate range (1-based to 0-based indexing)
            start_line = max(0, line_number - context_lines - 1)
            end_line = min(len(lines), line_number + context_lines)
            
            # Extract lines with line numbers
            context_lines_list = []
            for i in range(start_line, end_line):
                line_num = i + 1
                marker = ">>>" if line_num == line_number else "   "
                context_lines_list.append(f"{marker} {line_num:4d} | {lines[i]}")
            
            result = '\n'.join(context_lines_list)
            logger.info(f"Fetched {len(context_lines_list)} lines of context for {file_path}:{line_number}")
            
            return result
            
        except Exception as e:
            logger.error(f"Failed to fetch context for {file_path}:{line_number}: {e}")
            return f"# Error fetching context: {str(e)}"
    
    def _generate_mock_content(self, file_path: str) -> str:
        """Generate mock file content for demonstration purposes.
        
        Args:
            file_path: Path to the file.
            
        Returns:
            Mock file content.
        """
        # Generate realistic mock content based on file type
        if file_path.endswith('.py'):
            return """import logging
from typing import Optional

logger = logging.getLogger(__name__)


class UserService:
    def __init__(self, db_connection):
        self.db = db_connection
    
    def get_user_by_id(self, user_id: int) -> Optional[dict]:
        \"\"\"Fetch user by ID from database.\"\"\"
        try:
            user = self.db.query("SELECT * FROM users WHERE id = ?", user_id)
            return user
        except Exception as e:
            logger.error(f"Database error: {e}")
            return None
    
    def get_user_name(self, user_id: int) -> str:
        \"\"\"Get user's full name.\"\"\"
        user = self.get_user_by_id(user_id)
        # BUG: user can be None here
        return f"{user['first_name']} {user['last_name']}"
    
    def update_user_email(self, user_id: int, email: str) -> bool:
        \"\"\"Update user's email address.\"\"\"
        try:
            self.db.execute(
                "UPDATE users SET email = ? WHERE id = ?",
                email, user_id
            )
            return True
        except Exception as e:
            logger.error(f"Failed to update email: {e}")
            return False
"""
        elif file_path.endswith('.js'):
            return """const express = require('express');
const router = express.Router();

async function getUserById(userId) {
    const user = await db.query('SELECT * FROM users WHERE id = ?', [userId]);
    return user;
}

router.get('/user/:id', async (req, res) => {
    const userId = req.params.id;
    const user = await getUserById(userId);
    // BUG: user might be undefined
    res.json({
        name: user.name,
        email: user.email
    });
});

module.exports = router;
"""
        else:
            return f"# Mock content for {file_path}\n# Line 1\n# Line 2\n# Line 3\n"

# Made with Bob
