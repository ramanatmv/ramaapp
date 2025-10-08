# -*- coding: utf-8 -*-
"""
Centralized Validation Rules
Single source of truth for all form validation
"""

from dataclasses import dataclass
from typing import Callable, List, Optional, Dict
import re
import logging

logger = logging.getLogger(__name__)


@dataclass
class ValidationRule:
    """Single validation rule"""
    field_name: str
    display_name: str
    required: bool = False
    min_length: int = 0
    max_length: Optional[int] = None
    pattern: Optional[str] = None
    custom_validator: Optional[Callable[[str], Optional[str]]] = None
    depends_on: Optional[Dict[str, str]] = None  # Field must have specific value


class FieldValidator:
    """Validates individual fields"""
    
    @staticmethod
    def validate_email(value: str) -> Optional[str]:
        """Validate email format"""
        if not value:
            return None
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        if not re.match(pattern, value):
            return "Invalid email format"
        return None
    
    @staticmethod
    def validate_age(value: str) -> Optional[str]:
        """Validate age range"""
        try:
            age = int(value)
            if age < 15 or age > 75:
                return "Age must be between 15 and 75"
        except (ValueError, TypeError):
            return "Age must be a number"
        return None
    
    @staticmethod
    def validate_weight(value: str) -> Optional[str]:
        """Validate weight"""
        try:
            weight = int(value)
            if weight < 80 or weight > 400:
                return "Weight must be between 80 and 400 lbs"
        except (ValueError, TypeError):
            return "Weight must be a number"
        return None
    
    @staticmethod
    def validate_at_least_one_wellness(form_data: dict) -> Optional[str]:
        """Ensure at least one wellness component selected"""
        wellness_fields = ['running_plan', 'show_nutrition', 'strength_training', 'mindfulness_plan']
        
        has_any = any(
            form_data.get(field, [''])[0] in ['yes', 'on', 'true']
            if isinstance(form_data.get(field), list)
            else form_data.get(field) in ['yes', 'on', 'true']
            for field in wellness_fields
        )
        
        if not has_any:
            return "At least one wellness component must be selected"
        return None


# Define validation rulesets
NEW_USER_RULES = [
    ValidationRule('user_type', 'User Type', required=True),
    ValidationRule('new_user_email', 'Email Address', required=True, 
                   custom_validator=FieldValidator.validate_email),
    ValidationRule('vita_avatar', 'VITA Avatar', required=True),
    ValidationRule('age', 'Age', required=True,
                   custom_validator=FieldValidator.validate_age),
    ValidationRule('gender', 'Gender', required=True),
    ValidationRule('height_feet', 'Height (Feet)', required=True),
    ValidationRule('height_inches', 'Height (Inches)', required=True),
    ValidationRule('weight', 'Weight', required=True,
                   custom_validator=FieldValidator.validate_weight),
    ValidationRule('plan_start_date', 'Plan Start Date', required=True),
    ValidationRule('run_plan', 'Training Plan Category', required=True),
    ValidationRule('unified_plan_type', 'Specific Plan Type', required=True),
    ValidationRule('plan_period_premade', 'Plan Duration', required=True),
    ValidationRule('plan_display', 'Display Option', required=True),
    ValidationRule('plan_integration', 'Plan Integration', required=True),
]

EXISTING_USER_RULES = [
    ValidationRule('user_type', 'User Type', required=True),
    ValidationRule('existing_plan_id', 'Email Address', required=True,
                   custom_validator=FieldValidator.validate_email),
    ValidationRule('location', 'Location', required=True, min_length=2),
]


class FormValidator:
    """Main form validation orchestrator"""
    
    def __init__(self):
        self.field_validator = FieldValidator()
    
    def validate(self, form_data: dict, user_type: str) -> List[str]:
        """
        Validate form data based on user type.
        
        Args:
            form_data: Raw form data dictionary
            user_type: 'new' or 'existing'
            
        Returns:
            List of error messages (empty if valid)
        """
        errors = []
        
        # Select appropriate ruleset
        if user_type == 'new':
            rules = NEW_USER_RULES
        elif user_type == 'existing':
            rules = EXISTING_USER_RULES
        else:
            return [f"Invalid user type: {user_type}"]
        
        # Validate each field
        for rule in rules:
            error = self._validate_field(form_data, rule)
            if error:
                errors.append(error)
        
        # Custom validations
        if user_type == 'new':
            wellness_error = self.field_validator.validate_at_least_one_wellness(form_data)
            if wellness_error:
                errors.append(wellness_error)
        
        return errors
    
    def _validate_field(self, form_data: dict, rule: ValidationRule) -> Optional[str]:
        """Validate single field"""
        
        # Extract value (handle both dict and list formats)
        value = form_data.get(rule.field_name)
        if isinstance(value, list):
            value = value[0] if value else ''
        value = str(value).strip() if value else ''
        
        # Check dependencies
        if rule.depends_on:
            for dep_field, dep_value in rule.depends_on.items():
                actual_value = form_data.get(dep_field)
                if isinstance(actual_value, list):
                    actual_value = actual_value[0] if actual_value else ''
                if actual_value != dep_value:
                    return None  # Skip validation if dependency not met
        
        # Required check
        if rule.required and not value:
            return f"{rule.display_name} is required"
        
        # Skip remaining checks if field is empty and not required
        if not value:
            return None
        
        # Length checks
        if rule.min_length and len(value) < rule.min_length:
            return f"{rule.display_name} must be at least {rule.min_length} characters"
        
        if rule.max_length and len(value) > rule.max_length:
            return f"{rule.display_name} must be no more than {rule.max_length} characters"
        
        # Pattern check
        if rule.pattern and not re.match(rule.pattern, value):
            return f"{rule.display_name} format is invalid"
        
        # Custom validator
        if rule.custom_validator:
            error = rule.custom_validator(value)
            if error:
                return f"{rule.display_name}: {error}"
        
        return None
    
    def validate_and_format_errors(self, form_data: dict, user_type: str) -> tuple[bool, str]:
        """
        Validate and return formatted error message.
        
        Returns:
            (is_valid, error_message)
        """
        errors = self.validate(form_data, user_type)
        
        if not errors:
            return True, ""
        
        error_message = "Please complete required fields:\n\n" + "\n".join(
            f"• {error}" for error in errors
        )
        
        return False, error_message


# Global validator instance
form_validator = FormValidator()