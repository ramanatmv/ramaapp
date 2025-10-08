# -*- coding: utf-8 -*-
"""
Domain Models - Core data structures
Pure data classes with no business logic
"""

from dataclasses import dataclass, field
from typing import List, Optional, Dict
from enum import Enum
from datetime import datetime


class RiskLevel(Enum):
    """Medical risk levels"""
    LOW = "low"
    MODERATE = "moderate"
    HIGH = "high"
    CRITICAL = "critical"


class ResponseType(Enum):
    """Type of response to provide"""
    FULL_PLAN = "full_plan"
    REFERRAL_ONLY = "referral_only"
    MODIFIED_PLAN = "modified_plan"


class IntensityCap(Enum):
    """Maximum allowed intensity"""
    EASY = "easy"
    MODERATE = "moderate"
    HARD = "hard"
    VERY_HARD = "very_hard"


@dataclass
class UserContext:
    """Complete user context from form data"""
    # Demographics
    age: int
    gender: str
    bmi: float
    bmi_category: str
    
    # Health
    health_conditions: List[str]
    mobility_restrictions: List[str]
    dietary_restrictions: List[str]
    
    # Current fitness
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
    fitness_goals_text: str = ""
    additional_details_text: str = ""
    other_details_text: str = ""


@dataclass
class MedicalScreening:
    """Medical screening results"""
    risk_level: RiskLevel
    clearance_required: bool
    absolute_contraindications: List[str]
    relative_contraindications: List[str]
    risk_factors: List[str]
    specific_recommendations: List[str]
    professional_referrals: List[str]
    can_generate_plan: bool
    reasoning: str


@dataclass
class PlanConstraints:
    """Hard constraints for plan generation"""
    max_weekly_mileage: float
    max_weekly_increase_percent: float
    max_weekly_hard_sessions: int
    required_rest_days: int
    intensity_cap: IntensityCap
    specific_modifications: List[str] = field(default_factory=list)
    
    def to_dict(self) -> dict:
        """Convert to dict for serialization"""
        return {
            'max_weekly_mileage': self.max_weekly_mileage,
            'max_weekly_increase_percent': self.max_weekly_increase_percent,
            'max_weekly_hard_sessions': self.max_weekly_hard_sessions,
            'required_rest_days': self.required_rest_days,
            'intensity_cap': self.intensity_cap.value,
            'specific_modifications': self.specific_modifications
        }


@dataclass
class Workout:
    """Single workout"""
    day: str
    type: str  # easy, tempo, interval, long, rest
    distance: float
    pace: str
    notes: str


@dataclass
class WeekPlan:
    """Single week of training"""
    week_number: int
    total_mileage: float
    focus: str
    workouts: List[Workout]
    
    @classmethod
    def from_dict(cls, data: dict) -> 'WeekPlan':
        """Create from dictionary"""
        return cls(
            week_number=data['week_number'],
            total_mileage=data['total_mileage'],
            focus=data.get('focus', 'Training'),
            workouts=[
                Workout(**w) if isinstance(w, dict) else w
                for w in data['workouts']
            ]
        )


@dataclass
class TrainingPlan:
    """Complete training plan"""
    weeks: List[WeekPlan]
    overall_guidance: str
    safety_notes: List[str]
    success_indicators: List[str]
    
    @classmethod
    def from_dict(cls, data: dict) -> 'TrainingPlan':
        """Create from dictionary"""
        return cls(
            weeks=[WeekPlan.from_dict(w) for w in data['weeks']],
            overall_guidance=data['overall_guidance'],
            safety_notes=data.get('safety_notes', []),
            success_indicators=data.get('success_indicators', [])
        )
    
    def to_dict(self) -> dict:
        """Convert to dict for serialization"""
        return {
            'weeks': [
                {
                    'week_number': w.week_number,
                    'total_mileage': w.total_mileage,
                    'focus': w.focus,
                    'workouts': [
                        {
                            'day': wo.day,
                            'type': wo.type,
                            'distance': wo.distance,
                            'pace': wo.pace,
                            'notes': wo.notes
                        }
                        for wo in w.workouts
                    ]
                }
                for w in self.weeks
            ],
            'overall_guidance': self.overall_guidance,
            'safety_notes': self.safety_notes,
            'success_indicators': self.success_indicators
        }


@dataclass
class WellnessContent:
    """Wellness component content"""
    nutrition: Optional[str] = None
    strength_training: Optional[str] = None
    mindfulness: Optional[str] = None


@dataclass
class ProgressionValidation:
    """Validation results for training progression"""
    is_valid: bool
    overall_quality_score: float
    issues: List[Dict]
    compliant_principles: List[str]
    suggestions: List[str]


@dataclass
class PipelineResponse:
    """Complete response from pipeline"""
    response_type: ResponseType
    content: str
    medical_screening: MedicalScreening
    user_context: UserContext
    constraints_applied: Optional[PlanConstraints]
    training_plan: Optional[TrainingPlan]
    wellness_content: Optional[WellnessContent]
    progression_validation: Optional[ProgressionValidation]
    metadata: Dict
    
    def __post_init__(self):
        """Ensure metadata has timestamp"""
        if 'generated_at' not in self.metadata:
            self.metadata['generated_at'] = datetime.now().isoformat()