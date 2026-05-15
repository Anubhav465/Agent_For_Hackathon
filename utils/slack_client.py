"""Slack client for sending alerts and notifications.

This module provides a client for sending messages to Slack channels,
particularly for escalating incidents that require human review.
"""

import json
import logging
import os
import time
from typing import Optional, Dict, Any

__all__ = ["SlackClient"]

logger = logging.getLogger(__name__)


class SlackClient:
    """Client for sending alerts to Slack.
    
    Supports sending formatted messages to Slack channels for incident
    escalation and notifications.
    """
    
    def __init__(
        self,
        webhook_url: Optional[str] = None,
        channel: Optional[str] = None,
        username: str = "AIRA Bot",
    ):
        """Initialize the Slack client.
        
        Args:
            webhook_url: Slack webhook URL. If None, reads from SLACK_WEBHOOK_URL env var.
            channel: Default channel to post to. If None, uses webhook default.
            username: Bot username for messages.
        """
        self.webhook_url = webhook_url or os.getenv("SLACK_WEBHOOK_URL")
        self.channel = channel or os.getenv("SLACK_CHANNEL")
        self.username = username
        
        if not self.webhook_url:
            logger.warning("No Slack webhook URL provided. Using mock mode.")
    
    def send_alert(
        self,
        message: str,
        severity: str = "warning",
        metadata: Optional[Dict[str, Any]] = None,
    ) -> str:
        """Send an alert message to Slack.
        
        Args:
            message: The alert message text.
            severity: Alert severity ("info", "warning", "error", "critical").
            metadata: Additional metadata to include in the message.
        
        Returns:
            Message timestamp or ID.
        """
        logger.info(f"Sending Slack alert (severity: {severity})")
        
        # Format the message with severity emoji
        emoji_map = {
            "info": "ℹ️",
            "warning": "⚠️",
            "error": "🚨",
            "critical": "🔥",
        }
        emoji = emoji_map.get(severity.lower(), "📢")
        
        formatted_message = f"{emoji} {message}"
        
        # Add metadata if provided
        if metadata:
            formatted_message += "\n\n*Additional Details:*"
            for key, value in metadata.items():
                formatted_message += f"\n• *{key}:* {value}"
        
        # In production, use requests to post to Slack webhook
        # For now, use mock implementation
        if self.webhook_url and self.webhook_url != "mock":
            # Production code would be:
            # import requests
            # payload = {
            #     "text": formatted_message,
            #     "username": self.username,
            #     "channel": self.channel,
            # }
            # response = requests.post(self.webhook_url, json=payload)
            # return response.json().get("ts", "")
            pass
        
        # Mock implementation
        message_ts = str(time.time())
        logger.info(f"Slack alert sent (mock): {formatted_message[:100]}...")
        logger.debug(f"Message timestamp: {message_ts}")
        
        return message_ts
    
    def send_incident_escalation(
        self,
        service_name: str,
        severity: str,
        root_cause: str,
        confidence_score: float,
        reason: str,
        affected_files: list[str],
    ) -> str:
        """Send a formatted incident escalation message.
        
        Args:
            service_name: Name of the affected service.
            severity: Incident severity level.
            root_cause: Root cause summary.
            confidence_score: Diagnosis confidence score.
            reason: Reason for escalation.
            affected_files: List of affected files.
        
        Returns:
            Message timestamp or ID.
        """
        message = f"""🚨 *AIRA Incident Escalation*

*Service:* {service_name}
*Severity:* {severity}
*Confidence:* {confidence_score:.1%}

*Root Cause:*
{root_cause}

*Reason for Escalation:*
{reason}

*Affected Files:*
{self._format_file_list(affected_files)}

_This incident requires human review._"""
        
        metadata = {
            "Service": service_name,
            "Severity": severity,
            "Confidence": f"{confidence_score:.1%}",
        }
        
        return self.send_alert(message, severity="error", metadata=None)
    
    def send_pr_notification(
        self,
        service_name: str,
        pr_url: str,
        branch_name: str,
        confidence_score: float,
        files_changed: list[str],
    ) -> str:
        """Send a notification about an auto-generated PR.
        
        Args:
            service_name: Name of the affected service.
            pr_url: URL of the created pull request.
            branch_name: Name of the branch.
            confidence_score: Fix confidence score.
            files_changed: List of files changed.
        
        Returns:
            Message timestamp or ID.
        """
        message = f"""✅ *AIRA Auto-Fix PR Created*

*Service:* {service_name}
*Branch:* `{branch_name}`
*Confidence:* {confidence_score:.1%}

*Pull Request:*
{pr_url}

*Files Changed:*
{self._format_file_list(files_changed)}

_Please review and merge if appropriate._"""
        
        return self.send_alert(message, severity="info")
    
    def _format_file_list(self, files: list[str]) -> str:
        """Format a list of files for display.
        
        Args:
            files: List of file paths.
        
        Returns:
            Formatted string with bullet points.
        """
        if not files:
            return "• _None_"
        
        return "\n".join(f"• `{file}`" for file in files[:10])

# Made with Bob
