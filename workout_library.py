"""
Scientific Workout Library - Evide            'easy_run': WorkoutTemplate(
                name='Easy Run',
                structure_template='Easy run: {distance:.1f} miles\\n• Maintain conversational effort throughout\\n• Focus on relaxed form and steady rhythm',
                effort_description='Easy conversational pace',
                heart_rate_zone='Zone 2 (60-70% max HR)',
                physiological_purpose='Aerobic base development, mitochondrial density, capillary growth',
                research_citation='Seiler & Tønnessen (2009) - 80/20 polarized training model',
                calculation_rules={
                    'distance': lambda total, pct: round(max(2.0, total * pct), 1)  # Minimum 2 miles for practical easy run
                }
            ),raining Templates
All workouts are grounded in exercise science research.
NO AI creativity - only validated training methods.
"""

import logging
from typing import Dict, List, Tuple, Callable
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class WorkoutTemplate:
    """Evidence-based workout template"""
    name: str
    structure_template: str
    effort_description: str
    heart_rate_zone: str
    physiological_purpose: str
    research_citation: str
    calculation_rules: Dict[str, Callable]


class ScientificWorkoutLibrary:
    """
    Library of scientifically-validated workout types.
    Every workout cites peer-reviewed research.
    """
    
    def __init__(self):
        self.templates = self._build_template_library()
    
    def _build_template_library(self) -> Dict[str, WorkoutTemplate]:
        """Build library of evidence-based workout templates"""
        
        return {
            'easy_run': WorkoutTemplate(
                name='Easy Run',
                structure_template='{distance:.1f} mi continuous @ easy pace',
                effort_description='Easy conversational pace',
                heart_rate_zone='Zone 2 (60-70% max HR)',
                physiological_purpose='Aerobic base development, mitochondrial density, capillary growth',
                research_citation='Seiler & Tønnessen (2009) - 80/20 polarized training model',
                calculation_rules={
                    'distance': lambda total, pct: round(total * pct, 1)
                }
            ),
            
            'tempo_run': WorkoutTemplate(
                name='Tempo Run',
                structure_template='{warmup:.1f} mi warm-up + {tempo:.1f} mi @ tempo pace + {cooldown:.1f} mi cool-down',
                effort_description='Comfortably hard, sustainable for 20-40 minutes',
                heart_rate_zone='Zone 3-4 (75-85% max HR)',
                physiological_purpose='Lactate threshold elevation, running economy improvement',
                research_citation='Billat (2001) - Interval training at VO2max; Midgley et al. (2006) - lactate threshold training',
                calculation_rules={
                    'warmup': lambda total, pct: 1.0,
                    'tempo': lambda total, pct: max(2.0, min(total * pct - 2.0, 6.0)),  # 2-6 miles tempo
                    'cooldown': lambda total, pct: 1.0
                }
            ),
            
            'interval_800m': WorkoutTemplate(
                name='800m Intervals',
                structure_template='{warmup:.1f} mi warm-up + {reps}×800m @ 5K pace ({rest} min jog recovery) + {cooldown:.1f} mi cool-down',
                effort_description='Hard effort, ~90% max HR, 3-5 minutes per rep',
                heart_rate_zone='Zone 4-5 (85-95% max HR)',
                physiological_purpose='VO2max development, running economy, neuromuscular adaptation',
                research_citation='Daniels (2014) Running Formula; Laursen & Jenkins (2002) - optimal interval training',
                calculation_rules={
                    'warmup': lambda total, pct, fitness: 1.5,
                    'reps': lambda total, pct, fitness: 4 if fitness == 'beginner' else 6 if fitness == 'intermediate' else 8,
                    'rest': lambda total, pct, fitness: 2.5,
                    'cooldown': lambda total, pct, fitness: 1.0
                }
            ),
            
            'interval_1mile': WorkoutTemplate(
                name='Mile Intervals',
                structure_template='{warmup:.1f} mi warm-up + {reps}×1 mi @ 10K pace ({rest} min jog) + {cooldown:.1f} mi cool-down',
                effort_description='Moderately hard, sustainable for 6-8 minutes',
                heart_rate_zone='Zone 4 (80-90% max HR)',
                physiological_purpose='Lactate clearance, aerobic power, mental toughness',
                research_citation='Daniels (2014) Running Formula - threshold/interval training',
                calculation_rules={
                    'warmup': lambda total, pct, fitness: 1.5,
                    'reps': lambda total, pct, fitness: 3 if fitness == 'beginner' else 4 if fitness == 'intermediate' else 5,
                    'rest': lambda total, pct, fitness: 3.0,
                    'cooldown': lambda total, pct, fitness: 1.0
                }
            ),
            
            'progression_run': WorkoutTemplate(
                name='Progression Run',
                structure_template='{easy:.1f} mi @ easy pace + {moderate:.1f} mi @ moderate pace + {tempo:.1f} mi @ tempo pace',
                effort_description='Progressive difficulty: easy → moderate → tempo',
                heart_rate_zone='Zone 2 → Zone 3 → Zone 4',
                physiological_purpose='Aerobic system stress, mental preparation for race-day surges',
                research_citation='Pfitzinger & Douglas (2001) - Advanced Marathoning progression runs',
                calculation_rules={
                    'easy': lambda total, pct: round(total * pct * 0.5, 1),
                    'moderate': lambda total, pct: round(total * pct * 0.3, 1),
                    'tempo': lambda total, pct: round(total * pct * 0.2, 1)
                }
            ),
            
            'long_run': WorkoutTemplate(
                name='Long Run',
                structure_template='Long run: {distance:.1f} miles\\n• Mile 1: easy warmup pace\\n• Miles 2-{buildup}: gradual buildup to long run pace\\n• Miles {steady_start}-{steady_end}: steady long run rhythm\\n• Final mile: controlled finish',
                effort_description='Easy to moderate, conversational for first 75%',
                heart_rate_zone='Zone 2 (65-75% max HR)',
                physiological_purpose='Aerobic capacity, glycogen storage, mental endurance',
                research_citation='Lydiard method - aerobic base; Higdon long run progression',
                calculation_rules={
                    'distance': lambda total, pct: round(min(total * pct, total * 0.35), 1),  # Max 35% weekly volume
                    'buildup': lambda total, pct: max(2, int((total * pct) * 0.3)),
                    'steady_start': lambda total, pct: max(3, int((total * pct) * 0.3) + 1),
                    'steady_end': lambda total, pct: max(3, int((total * pct) * 0.9))
                }
            ),
            
            'recovery_run': WorkoutTemplate(
                name='Recovery Run',
                structure_template='Recovery run: {distance:.1f} miles\\n• Very easy effort throughout\\n• Focus on leg turnover and relaxation\\n• Should feel refreshing, not tiring',
                effort_description='Very easy, can hold full conversation',
                heart_rate_zone='Zone 1 (50-60% max HR)',
                physiological_purpose='Active recovery, blood flow without stress, maintain aerobic stimulus',
                research_citation='Seiler (2010) - recovery run importance in polarized training',
                calculation_rules={
                    'distance': lambda total, pct: round(max(1.5, total * pct), 1)  # Minimum 1.5 miles for practical recovery run
                }
            ),
            
            'rest_day': WorkoutTemplate(
                name='Rest Day',
                structure_template='Complete rest or optional light cross-training',
                effort_description='No running - full recovery',
                heart_rate_zone='N/A',
                physiological_purpose='Muscular repair, glycogen restoration, CNS recovery, adaptation',
                research_citation='Bompa & Haff (2009) - Periodization: recovery as training component',
                calculation_rules={}
            )
        }
    
    def create_workout(
        self, 
        workout_type: str, 
        total_mileage: float,
        daily_percentage: float,
        fitness_level: str,
        paces: Dict[str, Tuple[str, str]]
    ) -> Dict:
        """
        Create workout from template using scientific rules.
        NO AI creativity - pure calculation.
        """
        
        if workout_type not in self.templates:
            raise ValueError(f"Unknown workout type: {workout_type}")
        
        template = self.templates[workout_type]
        daily_distance = total_mileage * daily_percentage
        
        # Calculate components using scientific rules
        components = {}
        for param, rule_func in template.calculation_rules.items():
            try:
                if param in ['reps', 'rest']:
                    components[param] = rule_func(daily_distance, daily_percentage, fitness_level)
                else:
                    components[param] = rule_func(daily_distance, daily_percentage)
            except Exception as e:
                logger.error(f"Error calculating {param}: {e}")
                components[param] = 0
        
        # Fill in structure template
        structure = template.structure_template.format(**components)
        
        # Select appropriate pace
        if workout_type in ['easy_run', 'recovery_run', 'long_run']:
            pace = f"{paces['easy'][0]}-{paces['easy'][1]}/mile"
        elif 'tempo' in workout_type or workout_type == 'progression_run':
            pace = f"{paces['tempo'][0]}-{paces['tempo'][1]}/mile"
        elif 'interval' in workout_type:
            pace = f"{paces['tempo'][0]}-{paces['tempo'][1]}/mile"  # Using tempo as proxy for 5K/10K pace
        else:
            pace = "N/A"
        
        return {
            'type': workout_type.replace('_', ' '),
            'distance': round(daily_distance, 1) if workout_type != 'rest_day' else 0,
            'pace': pace,
            'structure': structure,
            'effort': template.effort_description,
            'heart_rate_zone': template.heart_rate_zone,
            'location': self._suggest_location(workout_type),
            'progression': template.physiological_purpose,
            'notes': f"Based on: {template.research_citation}"
        }
    
    def _suggest_location(self, workout_type: str) -> str:
        """Suggest appropriate training location based on workout type"""
        
        location_map = {
            'easy_run': 'Road or trail',
            'tempo_run': 'Flat road or track',
            'interval_800m': 'Track preferred',
            'interval_1mile': 'Flat road or track',
            'progression_run': 'Measured flat course',
            'long_run': 'Trail or varied terrain',
            'recovery_run': 'Flat, soft surface',
            'rest_day': 'N/A'
        }
        
        return location_map.get(workout_type, 'Road')


class WorkoutAssigner:
    """
    Assigns scientifically-validated workouts to training weeks.
    Uses periodization principles from exercise science.
    """
    
    def __init__(self, workout_library: ScientificWorkoutLibrary):
        self.library = workout_library
    
    def assign_week(
        self,
        week_number: int,
        total_mileage: float,
        fitness_level: str,
        training_phase: str,
        paces: Dict[str, Tuple[str, str]]
    ) -> List[Tuple[str, Dict]]:
        """
        Assign workouts for a week using periodization principles.
        
        Periodization based on:
        - Bompa & Haff (2009) - Periodization Training for Sports
        - Lydiard method - base → build → peak → taper
        """
        
        workouts = []
        
        # Monday: 15% - Easy or Tempo (based on phase)
        if training_phase in ['build', 'peak'] and week_number % 3 == 0:
            # Tempo every 3rd week in build/peak phases (Billat 2001)
            workout = self.library.create_workout(
                'tempo_run', total_mileage, 0.15, fitness_level, paces
            )
        else:
            workout = self.library.create_workout(
                'easy_run', total_mileage, 0.15, fitness_level, paces
            )
        workouts.append(('Monday', workout))
        
        # Tuesday: REST (Bompa & Haff - recovery importance)
        workout = self.library.create_workout(
            'rest_day', total_mileage, 0.0, fitness_level, paces
        )
        workouts.append(('Tuesday', workout))
        
        # Wednesday: 20% - Varies by phase and week
        is_recovery_week = week_number % 4 == 0
        
        if training_phase == 'peak' and not is_recovery_week and week_number % 2 == 0:
            # Intervals in peak phase, every other week (Laursen & Jenkins 2002)
            if fitness_level == 'beginner':
                workout_type = 'interval_1mile'  # Longer intervals for beginners
            else:
                workout_type = 'interval_800m'  # Shorter, faster for advanced
            workout = self.library.create_workout(
                workout_type, total_mileage, 0.20, fitness_level, paces
            )
        elif training_phase == 'build' and week_number % 4 == 2:
            # Progression runs in build phase (Pfitzinger method)
            workout = self.library.create_workout(
                'progression_run', total_mileage, 0.20, fitness_level, paces
            )
        else:
            # Default to easy
            workout = self.library.create_workout(
                'easy_run', total_mileage, 0.20, fitness_level, paces
            )
        workouts.append(('Wednesday', workout))
        
        # Thursday: 15% - Always easy (recovery between hard days)
        workout = self.library.create_workout(
            'easy_run', total_mileage, 0.15, fitness_level, paces
        )
        workouts.append(('Thursday', workout))
        
        # Friday: 15% - Always easy (prep for long run)
        workout = self.library.create_workout(
            'easy_run', total_mileage, 0.15, fitness_level, paces
        )
        workouts.append(('Friday', workout))
        
        # Saturday: 30% - Long run (Higdon, Lydiard method)
        workout = self.library.create_workout(
            'long_run', total_mileage, 0.30, fitness_level, paces
        )
        workouts.append(('Saturday', workout))
        
        # Sunday: Smart recovery - minimum practical distance OR rest if total is too low
        if total_mileage < 15:
            # For very low weekly mileage, make Sunday a rest day instead of tiny recovery run
            workout = self.library.create_workout(
                'rest_day', total_mileage, 0.0, fitness_level, paces
            )
        else:
            # Use smart percentage that ensures minimum 1.5-mile recovery run
            recovery_percentage = max(0.05, 1.5 / total_mileage)  # At least 1.5 miles
            workout = self.library.create_workout(
                'recovery_run', total_mileage, recovery_percentage, fitness_level, paces
            )
        workouts.append(('Sunday', workout))
        
        return workouts
    
    def determine_training_phase(self, week_number: int, total_weeks: int) -> str:
        """
        Determine training phase based on periodization.
        Based on Bompa & Haff periodization model.
        """
        
        if total_weeks <= 8:
            if week_number <= total_weeks - 2:
                return 'base'
            elif week_number == total_weeks - 1:
                return 'peak'
            else:
                return 'taper'
        elif total_weeks <= 16:
            base_weeks = total_weeks // 2
            build_weeks = total_weeks // 3
            
            if week_number <= base_weeks:
                return 'base'
            elif week_number <= base_weeks + build_weeks:
                return 'build'
            elif week_number <= total_weeks - 2:
                return 'peak'
            else:
                return 'taper'
        else:
            # Longer plans
            if week_number <= total_weeks * 0.4:
                return 'base'
            elif week_number <= total_weeks * 0.7:
                return 'build'
            elif week_number <= total_weeks - 3:
                return 'peak'
            else:
                return 'taper'


# Global instances
workout_library = ScientificWorkoutLibrary()
workout_assigner = WorkoutAssigner(workout_library)