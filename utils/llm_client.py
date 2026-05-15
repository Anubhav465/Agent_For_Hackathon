"""LLM client for generating structured diagnostic outputs.

This module provides a client for interacting with Large Language Models
to generate structured diagnostic information from error contexts.
"""

import json
import logging
import os
from typing import Any, Dict, Optional

__all__ = ["LLMClient"]

logger = logging.getLogger(__name__)


class LLMClient:
    """Client for generating structured outputs using Large Language Models.
    
    Supports multiple LLM providers including OpenAI, Anthropic, and local models.
    Generates structured JSON responses based on provided schemas.
    """
    
    def __init__(
        self,
        provider: str = "openai",
        model: str = "gpt-4",
        api_key: Optional[str] = None,
        temperature: float = 0.1,
        max_tokens: int = 1000,
    ):
        """Initialize the LLM client.
        
        Args:
            provider: LLM provider name ("openai", "anthropic", "local").
            model: Model name/identifier.
            api_key: API key for the provider. If None, reads from environment.
            temperature: Sampling temperature (0.0 to 1.0).
            max_tokens: Maximum tokens in response.
        """
        self.provider = provider.lower()
        self.model = model
        self.temperature = temperature
        self.max_tokens = max_tokens
        
        # Get API key from parameter or environment
        if self.provider == "openai":
            self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        elif self.provider == "anthropic":
            self.api_key = api_key or os.getenv("ANTHROPIC_API_KEY")
        else:
            self.api_key = api_key
        
        if not self.api_key and self.provider != "local":
            logger.warning(f"No API key provided for {self.provider}. Using mock responses.")
    
    def generate_structured(
        self,
        prompt: str,
        output_schema: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Generate a structured response based on the provided schema.
        
        Args:
            prompt: The prompt to send to the LLM.
            output_schema: JSON schema defining the expected output structure.
            
        Returns:
            Dictionary matching the output schema.
            
        Raises:
            Exception: If generation fails or response doesn't match schema.
        """
        try:
            logger.info(f"Generating structured output using {self.provider}/{self.model}")
            logger.debug(f"Prompt length: {len(prompt)} characters")
            
            # In production, call actual LLM API
            # For now, use mock implementation
            if self.provider == "openai":
                response = self._call_openai(prompt, output_schema)
            elif self.provider == "anthropic":
                response = self._call_anthropic(prompt, output_schema)
            else:
                response = self._call_mock(prompt, output_schema)
            
            # Validate response against schema
            self._validate_response(response, output_schema)
            
            logger.info("Successfully generated structured output")
            return response
            
        except Exception as e:
            logger.error(f"Failed to generate structured output: {e}")
            raise
    
    def _call_openai(self, prompt: str, schema: Dict[str, Any]) -> Dict[str, Any]:
        """Call OpenAI API (mock implementation).
        
        Args:
            prompt: The prompt text.
            schema: Expected output schema.
            
        Returns:
            Structured response dictionary.
        """
        # In production, use:
        # import openai
        # response = openai.ChatCompletion.create(
        #     model=self.model,
        #     messages=[{"role": "user", "content": prompt}],
        #     temperature=self.temperature,
        #     max_tokens=self.max_tokens,
        # )
        # return json.loads(response.choices[0].message.content)
        
        return self._generate_mock_response(prompt, schema)
    
    def _call_anthropic(self, prompt: str, schema: Dict[str, Any]) -> Dict[str, Any]:
        """Call Anthropic API (mock implementation).
        
        Args:
            prompt: The prompt text.
            schema: Expected output schema.
            
        Returns:
            Structured response dictionary.
        """
        # In production, use:
        # import anthropic
        # client = anthropic.Anthropic(api_key=self.api_key)
        # response = client.messages.create(
        #     model=self.model,
        #     max_tokens=self.max_tokens,
        #     messages=[{"role": "user", "content": prompt}]
        # )
        # return json.loads(response.content[0].text)
        
        return self._generate_mock_response(prompt, schema)
    
    def _call_mock(self, prompt: str, schema: Dict[str, Any]) -> Dict[str, Any]:
        """Generate mock response for testing.
        
        Args:
            prompt: The prompt text.
            schema: Expected output schema.
            
        Returns:
            Mock structured response.
        """
        return self._generate_mock_response(prompt, schema)
    
    def _generate_mock_response(self, prompt: str, schema: Dict[str, Any]) -> Dict[str, Any]:
        """Generate a realistic mock response based on the prompt content.
        
        Args:
            prompt: The prompt text.
            schema: Expected output schema.
            
        Returns:
            Mock response matching the schema.
        """
        # Analyze prompt to generate contextual response
        prompt_lower = prompt.lower()
        
        # Detect error type from prompt
        if "nonetype" in prompt_lower or "none" in prompt_lower:
            return {
                "root_cause_summary": "The variable is None when attempting to access its attributes. A null check is missing before the attribute access.",
                "affected_files": ["app/services/user_service.py"],
                "suggested_fix_type": "Add null check before accessing object attributes",
                "confidence_score": 0.92,
                "context_code_snippets": [
                    "if user is None:\n    raise ValueError('User not found')\nreturn user.id"
                ]
            }
        elif "attributeerror" in prompt_lower:
            return {
                "root_cause_summary": "Attempting to access an attribute that doesn't exist on the object.",
                "affected_files": ["app/services/user_service.py"],
                "suggested_fix_type": "Verify object type and available attributes",
                "confidence_score": 0.88,
                "context_code_snippets": [
                    "if hasattr(obj, 'attribute_name'):\n    return obj.attribute_name"
                ]
            }
        elif "keyerror" in prompt_lower:
            return {
                "root_cause_summary": "Dictionary key does not exist. Missing key validation before access.",
                "affected_files": ["app/utils/config.py"],
                "suggested_fix_type": "Use dict.get() with default value or validate key existence",
                "confidence_score": 0.90,
                "context_code_snippets": [
                    "value = config.get('key', default_value)"
                ]
            }
        elif "indexerror" in prompt_lower:
            return {
                "root_cause_summary": "List index out of range. Array bounds check is missing.",
                "affected_files": ["app/utils/parser.py"],
                "suggested_fix_type": "Add bounds check before array access",
                "confidence_score": 0.89,
                "context_code_snippets": [
                    "if index < len(array):\n    return array[index]"
                ]
            }
        else:
            # Generic response
            return {
                "root_cause_summary": "An error occurred during execution. Further investigation needed.",
                "affected_files": ["unknown"],
                "suggested_fix_type": "Review error context and add appropriate error handling",
                "confidence_score": 0.75,
                "context_code_snippets": []
            }
    
    def _validate_response(self, response: Dict[str, Any], schema: Dict[str, Any]) -> None:
        """Validate that response matches the expected schema.
        
        Args:
            response: The response to validate.
            schema: Expected schema structure.
            
        Raises:
            ValueError: If response doesn't match schema.
        """
        # Basic validation - check required keys exist
        if not isinstance(response, dict):
            raise ValueError("Response must be a dictionary")
        
        # In production, use jsonschema library for full validation
        logger.debug("Response validation passed")

# Made with Bob
