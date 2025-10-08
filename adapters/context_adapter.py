# -*- coding: utf-8 -*-
"""
Context Adapter - Wraps context_agent with interface
"""

from domain.models import UserContext
from context_agent import context_agent as legacy_agent


class ContextExtractor:
    """Adapter for context extraction"""
    
    def extract(self, form_data: dict) -> UserContext:
        """
        Extract user context from form data.
        
        Args:
            form_data: Raw form data
            
        Returns:
            Structured UserContext
        """
        # Use existing context_agent
        simple_context = legacy_agent.extract_user_context(form_data)
        
        # Convert to domain model
        return UserContext(
            age=simple_context.age,
            gender=simple_context.gender,
            bmi=simple_context.bmi,
            bmi_category=simple_context.bmi_category,
            health_conditions=simple_context.health_conditions,
            mobility_restrictions=simple_context.mobility_restrictions,
            dietary_restrictions=simple_context.dietary_restrictions,
            current_weekly_mileage=simple_context.current_weekly_mileage,
            current_pace=simple_context.current_pace,
            longest_recent_run=simple_context.longest_recent_run,
            training_frequency=simple_context.training_frequency,
            training_history_years=simple_context.training_history_years,
            recent_race_times=simple_context.recent_race_times,
            fitness_indicators=simple_context.fitness_indicators,
            goal_type=simple_context.goal_type,
            goal_description=simple_context.goal_description,
            timeline_weeks=simple_context.timeline_weeks,
            selected_components=simple_context.selected_components,
            location=simple_context.location,
            plan_start_date=simple_context.plan_start_date,
            fitness_goals_text=simple_context.fitness_goals_text,
            additional_details_text=simple_context.additional_details_text,
            other_details_text=simple_context.other_details_text
        )