# -*- coding: utf-8 -*-
"""
Medical Adapter - Wraps medical_screening with interface
"""

from domain.models import UserContext, MedicalScreening, RiskLevel
from medical_screening import medical_screener as legacy_screener


class MedicalScreener:
    """Adapter for medical screening"""
    
    def screen(self, context: UserContext) -> MedicalScreening:
        """
        Perform medical screening.
        
        Args:
            context: User context
            
        Returns:
            Medical screening results
        """
        # Convert to format expected by legacy screener
        form_data = self._context_to_form_data(context)
        
        # Use existing screener
        legacy_result = legacy_screener.screen_user(form_data)
        
        # Convert to domain model
        return MedicalScreening(
            risk_level=RiskLevel(legacy_result.risk_level),
            clearance_required=legacy_result.clearance_required,
            absolute_contraindications=legacy_result.absolute_contraindications,
            relative_contraindications=legacy_result.relative_contraindications,
            risk_factors=legacy_result.risk_factors,
            specific_recommendations=legacy_result.specific_recommendations,
            professional_referrals=legacy_result.professional_referrals,
            can_generate_plan=legacy_result.can_generate_plan,
            reasoning=legacy_result.reasoning
        )
    
    def _context_to_form_data(self, context: UserContext) -> dict:
        """Convert UserContext back to form data format for legacy code"""
        return {
            'age': [str(context.age)],
            'gender': [context.gender],
            'health_conditions': [', '.join(context.health_conditions)],
            'mobility_restrictions': [', '.join(context.mobility_restrictions)],
            # ... other conversions
        }