# -*- coding: utf-8 -*-
"""
VitaApp Context Agent - Simplified Profile Analysis
Focuses on rule-based extraction and data preparation for the safety-first pipeline.
"""

import os
import json
import logging
from datetime import datetime
from typing import Dict, List, Optional, Tuple, Any
import re
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)


@dataclass
class SimpleUserContext:
    """
    Simplified user context focused on actionable data.
    Complex LLM-based "analysis" removed in favor of rule-based extraction.
    """
    # Demographics (objective, rule-based)
    age: int
    gender: str
    bmi: float
    bmi_category: str
    # Anthropometrics (for richer prompts)
    height_feet: int
    height_inches: int
    weight: int
    
    # Health (critical for safety)
    health_conditions: List[str]
    mobility_restrictions: List[str]
    dietary_restrictions: List[str]
    
    # Current fitness (extracted from text)
    current_weekly_mileage: float
    current_pace: Optional[float]
    longest_recent_run: float
    training_frequency: int
    training_history_years: int
    recent_race_times: Dict[str, float]
    fitness_indicators: List[str]
    
    # Goals
    goal_type: str
    goal_description: str
    timeline_weeks: int
    
    # Preferences
    selected_components: List[str]
    location: str
    plan_start_date: Optional[str]
    
    # Additional context
    fitness_goals_text: str
    additional_details_text: str
    other_details_text: str
    
    # Preferences and environment (optional lists)
    preferred_running_days: Optional[List[str]] = field(default_factory=list)
    cross_training_options: Optional[List[str]] = field(default_factory=list)
    environmental_factors: Optional[List[str]] = field(default_factory=list)


class ContextAgent:
    """
    Simplified Context Agent - Rule-based extraction only.
    No more LLM-based "analysis" that adds latency and uncertainty.
    """
    
    def extract_user_context(self, form_data: dict) -> SimpleUserContext:
        """
        Extract user context using rule-based methods.
        Fast, deterministic, testable.
        """
        try:
            logger.info("📋 Extracting user context (rule-based)...")
            
            # Extract raw data
            raw = self._extract_raw_data(form_data)
            
            # Calculate BMI (deterministic)
            bmi, bmi_category = self._calculate_bmi(
                raw['height_feet'], 
                raw['height_inches'], 
                raw['weight']
            )
            
            # Extract current fitness from text (pattern matching)
            fitness_state = self._extract_fitness_state(
                raw['fitness_goals'],
                raw['additional_details'],
                raw['other_details']
            )
            
            # Build context
            context = SimpleUserContext(
                age=raw['age'],
                gender=raw['gender'],
                bmi=bmi,
                bmi_category=bmi_category,
                height_feet=raw['height_feet'],
                height_inches=raw['height_inches'],
                weight=raw['weight'],
                health_conditions=self._parse_list(raw['health_conditions']),
                mobility_restrictions=self._parse_list(raw['mobility_restrictions']),
                dietary_restrictions=self._parse_list(raw['dietary_restrictions']),
                current_weekly_mileage=fitness_state['weekly_mileage'],
                current_pace=fitness_state['current_pace'],
                longest_recent_run=fitness_state['longest_run'],
                training_frequency=fitness_state['frequency'],
                training_history_years=fitness_state['history_years'],
                recent_race_times=fitness_state['race_times'],
                fitness_indicators=fitness_state['indicators'],
                goal_type=raw['unified_plan_type'],
                goal_description=self._get_goal_description(raw['unified_plan_type']),
                timeline_weeks=raw['timeline_weeks'],
                selected_components=self._extract_components(raw),
                location=raw['location'],
                plan_start_date=raw['plan_start_date'],
                preferred_running_days=self._parse_list(raw.get('preferred_running_days', '')),
                cross_training_options=self._parse_list(raw.get('cross_training_options', '')),
                environmental_factors=self._parse_list(raw.get('environmental_factors', '')),
                fitness_goals_text=raw['fitness_goals'],
                additional_details_text=raw['additional_details'],
                other_details_text=raw['other_details']
            )
            
            logger.info(f"✅ Context extracted: {context.age}yr, {context.fitness_indicators}")
            return context
            
        except Exception as e:
            logger.error(f"Error extracting context: {e}")
            return self._create_minimal_fallback(form_data)
    
    def _extract_raw_data(self, form_data: dict) -> dict:
        """Extract raw data with safe defaults"""
        def safe_get(key, default=''):
            value = form_data.get(key, default)
            return value[0] if isinstance(value, list) and value else value
        
        def safe_int(value, default):
            try:
                return int(value) if value else default
            except (ValueError, TypeError):
                return default
        
        return {
            'age': safe_int(safe_get('age'), 30),
            'gender': safe_get('gender', 'not_specified'),
            'height_feet': safe_int(safe_get('height_feet'), 5),
            'height_inches': safe_int(safe_get('height_inches'), 8),
            'weight': safe_int(safe_get('weight'), 150),
            'preferred_running_days': safe_get('preferred_running_days', ''),
            'cross_training_options': safe_get('cross_training_options', ''),
            'environmental_factors': safe_get('environmental_factors', ''),
            'health_conditions': safe_get('health_conditions', ''),
            'mobility_restrictions': safe_get('mobility_restrictions', ''),
            'dietary_restrictions': safe_get('dietary_restrictions', ''),
            'fitness_goals': safe_get('fitness_goals', ''),
            'additional_details': safe_get('additional_details', ''),
            'other_details': safe_get('other_details', ''),
            'unified_plan_type': safe_get('unified_plan_type', 'starting_fitness'),
            'plan_period_premade': safe_get('plan_period_premade', '12'),
            'timeline_weeks': safe_int(safe_get('plan_period_premade'), 12),
            'show_nutrition': safe_get('show_nutrition', 'no'),
            'strength_training': safe_get('strength_training', 'no'),
            'mindfulness_plan': safe_get('mindfulness_plan', 'no'),
            'location': safe_get('location', ''),
            'plan_start_date': safe_get('plan_start_date', '')
        }
    
    def _calculate_bmi(self, feet: int, inches: int, weight: int) -> Tuple[float, str]:
        """Calculate BMI and category (rule-based)"""
        total_inches = feet * 12 + inches
        bmi = round((weight * 703) / (total_inches ** 2), 1)
        
        if bmi < 18.5:
            category = "underweight"
        elif bmi < 25:
            category = "normal"
        elif bmi < 30:
            category = "overweight"
        else:
            category = "obese"
        
        return bmi, category
    
    def _extract_fitness_state(self, fitness_goals: str, additional: str, other: str) -> Dict:
        """Extract fitness indicators using pattern matching"""
        
        all_text = f"{fitness_goals} {additional} {other}".lower()
        
        state = {
            'weekly_mileage': 0.0,
            'current_pace': None,
            'longest_run': 0.0,
            'frequency': 0,
            'history_years': 0,
            'race_times': {},
            'indicators': []
        }
        
        # Pattern 1: Weekly mileage
        mileage_patterns = [
            r'(\d+)\s*(?:miles?|mi)\s*(?:per|a|each)?\s*week',
            r'weekly.*?(\d+)\s*(?:miles?|mi)',
            r'run(?:ning)?\s*(\d+)\s*(?:miles?|mi).*?week'
        ]
        
        for pattern in mileage_patterns:
            match = re.search(pattern, all_text)
            if match:
                state['weekly_mileage'] = float(match.group(1))
                state['indicators'].append(f"Running {match.group(1)} mi/week")
                break
        
        # Pattern 2: Current pace
        pace_patterns = [
            r'(\d+):(\d+)\s*(?:min|pace)',
            r'pace.*?(\d+):(\d+)'
        ]
        
        for pattern in pace_patterns:
            match = re.search(pattern, all_text)
            if match:
                minutes = int(match.group(1))
                seconds = int(match.group(2))
                state['current_pace'] = minutes + seconds/60
                state['indicators'].append(f"Pace: {minutes}:{seconds:02d}/mile")
                break
        
        # Pattern 3: Training frequency
        freq_patterns = [
            r'(?:run|train|exercise)\s*(\d+)\s*(?:times?|days?)\s*(?:per|a)?\s*week',
            r'(\d+)\s*days?\s*(?:per|a)?\s*week.*?(?:run|train)'
        ]
        
        for pattern in freq_patterns:
            match = re.search(pattern, all_text)
            if match:
                state['frequency'] = int(match.group(1))
                state['indicators'].append(f"Training {match.group(1)} days/week")
                break
        
        # Pattern 4: Training history
        history_patterns = [
            r'(?:running|training)\s*for\s*(\d+)\s*years?',
            r'(\d+)\s*years?\s*(?:of\s*)?(?:running|training)'
        ]
        
        for pattern in history_patterns:
            match = re.search(pattern, all_text)
            if match:
                state['history_years'] = int(match.group(1))
                state['indicators'].append(f"{match.group(1)} years experience")
                break
        
        # Pattern 5: Recent races (for VDOT calculation later)
        race_patterns = [
            (r'5k\s*in\s*(\d+):(\d+)', '5k', 3.1),
            (r'10k\s*in\s*(\d+):(\d+)', '10k', 6.2),
            (r'half\s*(?:marathon)?\s*in\s*(\d+):(\d+)(?::(\d+))?', 'half_marathon', 13.1)
        ]
        
        for pattern, race_type, distance in race_patterns:
            match = re.search(pattern, all_text, re.IGNORECASE)
            if match:
                if len(match.groups()) == 2 or (len(match.groups()) == 3 and not match.group(3)):
                    minutes = int(match.group(1))
                    seconds = int(match.group(2))
                    state['race_times'][race_type] = minutes + seconds/60
                elif len(match.groups()) == 3 and match.group(3):
                    hours = int(match.group(1))
                    minutes = int(match.group(2))
                    seconds = int(match.group(3))
                    state['race_times'][race_type] = hours*60 + minutes + seconds/60
                state['indicators'].append(f"Recent {race_type.replace('_', ' ')}")
        
        # Pattern 6: Continuous running distance
        distance_patterns = [
            (r'(?:run|jog)\s*(?:5k|5\s*k)', 3.1, '5K'),
            (r'(?:run|jog)\s*(?:10k|10\s*k)', 6.2, '10K'),
            (r'(?:run|jog)\s*(?:half|13)', 13.1, 'Half'),
            (r'can\s*run\s*(\d+)\s*(?:miles?|mi)', None, 'distance')
        ]
        
        for pattern, distance, descriptor in distance_patterns:
            match = re.search(pattern, all_text, re.IGNORECASE)
            if match:
                if distance:
                    state['longest_run'] = max(state['longest_run'], distance)
                    state['indicators'].append(f"Can run {descriptor}")
                elif match.group(1):
                    miles = float(match.group(1))
                    state['longest_run'] = max(state['longest_run'], miles)
                    state['indicators'].append(f"Can run {miles} miles")
                break
        
        return state
    
    def _parse_list(self, text: str) -> List[str]:
        """Parse comma/semicolon separated text"""
        if not text:
            return []
        return [item.strip() for item in text.replace(';', ',').split(',') if item.strip()]
    
    def _extract_components(self, raw: dict) -> List[str]:
        """Extract selected wellness components"""
        components = ['running']  # Always included
        
        if raw['show_nutrition'] == 'yes':
            components.append('nutrition')
        if raw['strength_training'] == 'yes':
            components.append('strength')
        if raw['mindfulness_plan'] == 'yes':
            components.append('mindfulness')
        
        return components
    
    def _get_goal_description(self, goal_type: str) -> str:
        """Map goal codes to descriptions"""
        mapping = {
            'hm_300': 'Half Marathon in 3:00',
            'hm_230': 'Half Marathon in 2:30',
            'hm_200': 'Half Marathon in 2:00',
            'hm_130': 'Half Marathon in 1:30',
            'm_530': 'Marathon in 5:30',
            'm_500': 'Marathon in 5:00',
            'm_430': 'Marathon in 4:30',
            'm_400': 'Marathon in 4:00',
            'starting_fitness': 'Begin Running',
            'weight_loss_fitness': 'Weight Loss',
            'endurance_fitness': 'Build Endurance'
        }
        return mapping.get(goal_type, goal_type)
    
    def _create_minimal_fallback(self, form_data: dict) -> SimpleUserContext:
        """Minimal safe fallback context"""
        return SimpleUserContext(
            age=30,
            gender='not_specified',
            bmi=24.0,
            bmi_category='normal',
            height_feet=5,
            height_inches=8,
            weight=150,
            health_conditions=[],
            mobility_restrictions=[],
            dietary_restrictions=[],
            current_weekly_mileage=0.0,
            current_pace=None,
            longest_recent_run=0.0,
            training_frequency=0,
            training_history_years=0,
            recent_race_times={},
            fitness_indicators=[],
            goal_type='starting_fitness',
            goal_description='Begin Running',
            timeline_weeks=12,
            selected_components=['running'],
            location='',
            plan_start_date=None,
            fitness_goals_text='',
            additional_details_text='',
            other_details_text='',
            preferred_running_days=[],
            cross_training_options=[],
            environmental_factors=[]
        )


# Global instance
context_agent = ContextAgent()