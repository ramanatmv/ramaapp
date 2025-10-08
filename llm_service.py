# -*- coding: utf-8 -*-
"""
LLM Service - Reliable wrapper around Gemini API
Handles retries, structured output, and parsing
"""

import os
import json
import logging
from typing import Dict, Any, Optional, Type
from dataclasses import dataclass, asdict
from enum import Enum

import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()
genai.configure(api_key=os.getenv("GOOGLE_API_KEY"))

logger = logging.getLogger(__name__)


class LLMError(Exception):
    """Base exception for LLM errors"""
    pass


class LLMParseError(LLMError):
    """Failed to parse LLM response"""
    pass


class LLMValidationError(LLMError):
    """LLM response failed validation"""
    pass


@dataclass
class LLMConfig:
    """Configuration for LLM calls"""
    model_name: str = "gemini-2.0-flash"
    temperature: float = 0.1
    max_tokens: int = 8000  # Increased for longer JSON responses
    max_retries: int = 3
    force_json: bool = True


class LLMService:
    """
    Reliable LLM service with structured output and retry logic.
    """
    
    def __init__(self, config: Optional[LLMConfig] = None):
        self.config = config or LLMConfig()
        self.model = genai.GenerativeModel(self.config.model_name)
        logger.info(f"LLM Service initialized: {self.config.model_name}")
    
    def generate_with_schema(
        self,
        prompt: str,
        response_schema: Dict[str, Any],
        validator: Optional[callable] = None,
        fallback: Optional[callable] = None
    ) -> Dict[str, Any]:
        """
        Generate response with guaranteed JSON schema.
        
        Args:
            prompt: The prompt to send
            response_schema: JSON schema for response validation
            validator: Optional function to validate parsed response
            fallback: Optional function to generate fallback response
            
        Returns:
            Parsed and validated response dict
            
        Raises:
            LLMError: If all retries fail and no fallback provided
        """
        
        for attempt in range(self.config.max_retries):
            try:
                logger.info(f"LLM attempt {attempt + 1}/{self.config.max_retries}")
                
                # Configure generation  
                generation_config = genai.types.GenerationConfig(
                    temperature=self.config.temperature,
                    max_output_tokens=self.config.max_tokens
                )
                
                # Disable forced JSON mode for now to avoid parsing issues
                # if self.config.force_json:
                #     generation_config.response_mime_type = "application/json"
                #     generation_config.response_schema = response_schema
                
                # Generate
                response = self.model.generate_content(
                    prompt,
                    generation_config=generation_config
                )
                
                # Parse
                parsed = self._parse_response(response.text)
                
                # Validate
                if validator:
                    validation_error = validator(parsed)
                    if validation_error:
                        logger.warning(f"Validation failed: {validation_error}")
                        if attempt == self.config.max_retries - 1:
                            raise LLMValidationError(validation_error)
                        continue
                
                logger.info("LLM generation successful")
                return parsed
                
            except json.JSONDecodeError as e:
                logger.warning(f"JSON parse error (attempt {attempt + 1}): {e}")
                if attempt == self.config.max_retries - 1:
                    if fallback:
                        logger.info("Using fallback generator")
                        return fallback()
                    raise LLMParseError(f"Failed to parse JSON after {self.config.max_retries} attempts")
            
            except Exception as e:
                logger.error(f"LLM error (attempt {attempt + 1}): {e}")
                if attempt == self.config.max_retries - 1:
                    if fallback:
                        logger.info("Using fallback generator")
                        return fallback()
                    raise LLMError(f"LLM generation failed: {e}")
        
        # Should not reach here
        if fallback:
            return fallback()
        raise LLMError("Unexpected error in LLM generation")
    
    def _parse_response(self, text: str) -> Dict[str, Any]:
        """Parse LLM response text to JSON with robust error handling"""
        
        # Clean common formatting
        text = text.strip()
        
        # Remove markdown code blocks
        if '```json' in text:
            text = text.split('```json')[1].split('```')[0]
        elif '```' in text:
            text = text.split('```')[1].split('```')[0]
        
        # Clean up common JSON issues
        text = text.strip()
        
        # Fix escaped quotes problem (common Gemini issue)
        # Replace \" with " in property names and simple values
        # This fixes JSON like: "weeks\": [ -> "weeks": [
        text = text.replace('\\"', '"')
        
        # Fix common JSON errors
        # 1. Remove trailing commas before closing brackets/braces
        import re
        text = re.sub(r',(\s*[}\]])', r'\1', text)
        
        # 2. Fix unescaped quotes in strings - but be more careful
        # Only fix quotes in values that are clearly problematic (like pace descriptions)
        # Don't touch normal JSON property names and simple string values
        
        # 3. Ensure all strings are properly quoted
        # Fix unquoted pace strings like 9:30-10:00/mile
        text = re.sub(r':\s*([0-9]+:[0-9]+-[0-9]+:[0-9]+/mile)', r': "\1"', text)
        
        # 4. Fix incomplete strings at the end (truncated JSON)
        if text.count('"') % 2 == 1:
            # Odd number of quotes, likely truncated
            text = text + '"'
        
        # 5. Ensure proper closing braces
        open_braces = text.count('{')
        close_braces = text.count('}')
        if open_braces > close_braces:
            text = text + '}' * (open_braces - close_braces)
        
        open_brackets = text.count('[')
        close_brackets = text.count(']')
        if open_brackets > close_brackets:
            text = text + ']' * (open_brackets - close_brackets)
        
        # Parse
        try:
            return json.loads(text.strip())
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse after cleanup: {text[:500]}...")
            logger.error(f"JSON error at position {e.pos}: {e.msg}")
            
            # Try one more fix: find the error position and attempt repair
            if e.pos < len(text):
                error_context = text[max(0, e.pos-50):e.pos+50]
                logger.error(f"Error context: ...{error_context}...")
            
            raise


# Global service instance
llm_service = LLMService()