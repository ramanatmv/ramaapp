"""
LLM Prompts - Fixed version with clear rest day requirements
"""

import os
import logging
from typing import Dict, List, Optional

import google.generativeai as genai

genai.configure(api_key=os.getenv("GOOGLE_API_KEY"))
logger = logging.getLogger(__name__)


def generate_plan_prompt(simple_context, constraints, safety_screening) -> str:
    """Generate prompt with EXPLICIT rest day requirements"""
    
    # Calculate realistic ranges
    current_base = simple_context.current_weekly_mileage
    
    prompt = f"""You are a certified running coach creating a {simple_context.timeline_weeks}-week training plan.

**USER PROFILE:**
- Age: {simple_context.age}, Current running: {simple_context.current_weekly_mileage} miles/week
- Goal: {simple_context.goal_description}

**ABSOLUTE CONSTRAINTS (NEVER VIOLATE):**
- Maximum weekly mileage: {constraints.max_weekly_mileage} miles
- Maximum weekly increase: {constraints.max_weekly_increase_percent}%
- EXACTLY {constraints.required_rest_days} rest day(s) per week (MANDATORY)
- Maximum {constraints.max_weekly_hard_sessions} hard sessions per week

**CRITICAL REST DAY REQUIREMENT:**
Every week MUST include exactly {constraints.required_rest_days} day(s) with "type": "rest".
Example rest day format:
{{"day": "Tuesday", "type": "rest", "distance": 0, "notes": "Complete rest"}}

**WORKOUT STRUCTURE:**
Each week needs exactly 7 days (Monday through Sunday).
- {7 - constraints.required_rest_days} days should be running workouts
- {constraints.required_rest_days} day(s) should be rest days with "type": "rest"

**OUTPUT FORMAT (JSON):**
{{
  "weeks": [
    {{
      "week_number": 1,
      "total_mileage": {current_base:.1f},
      "focus": "Base building",
      "workouts": [
        {{"day": "Monday", "type": "easy", "distance": 3.0, "pace": "easy", "notes": "Easy run"}},
        {{"day": "Tuesday", "type": "rest", "distance": 0, "notes": "Complete rest"}},
        {{"day": "Wednesday", "type": "easy", "distance": 4.0, "pace": "easy", "notes": "Easy run"}},
        {{"day": "Thursday", "type": "easy", "distance": 3.0, "pace": "easy", "notes": "Easy run"}},
        {{"day": "Friday", "type": "easy", "distance": 3.0, "pace": "easy", "notes": "Easy run"}},
        {{"day": "Saturday", "type": "long", "distance": 5.0, "pace": "easy", "notes": "Long run"}},
        {{"day": "Sunday", "type": "easy", "distance": 2.0, "pace": "easy", "notes": "Recovery run"}}
      ]
    }}
  ],
  "overall_guidance": "Progressive training plan focusing on safe development",
  "safety_notes": ["Listen to your body", "Rest days are mandatory for recovery"],
  "success_indicators": ["Completing runs feeling good", "No persistent fatigue"]
}}

**VALIDATION CHECKLIST:**
✓ Week 1 starts at or near current base ({current_base} miles)
✓ Every week has exactly {constraints.required_rest_days} rest day(s)
✓ No week exceeds {constraints.max_weekly_mileage} miles
✓ Weekly increases don't exceed {constraints.max_weekly_increase_percent}%

Generate ALL {simple_context.timeline_weeks} weeks following this format exactly."""

    return prompt


def generate_nutrition_prompt(simple_context, constraints) -> str:
    """Generate nutrition guidance"""
    return f"""Generate nutrition guidance for a {simple_context.age}-year-old runner training {simple_context.timeline_weeks} weeks for {simple_context.goal_description}."""


def generate_strength_prompt(simple_context, constraints) -> str:
    """Generate strength training guidance"""
    return f"""Generate strength training guidance for a {simple_context.age}-year-old runner training {simple_context.timeline_weeks} weeks for {simple_context.goal_description}."""


def generate_mindfulness_prompt(simple_context) -> str:
    """Generate mindfulness guidance"""
    return f"""Generate mindfulness guidance for a {simple_context.age}-year-old runner training {simple_context.timeline_weeks} weeks for {simple_context.goal_description}."""


def validate_plan_structure(plan_dict, constraints):
    """Basic validation"""
    if 'weeks' not in plan_dict:
        return False
    
    for week in plan_dict['weeks']:
        if 'workouts' not in week:
            return False
        workouts = week['workouts']
        rest_days = [w for w in workouts if w.get('type') == 'rest']
        if len(rest_days) < constraints.required_rest_days:
            return False
    
    return True
