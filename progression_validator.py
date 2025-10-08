"""
Weekly Progression Validator
Ensures training plans follow evidence-based progression principles
"""

import logging
from typing import List, Dict, Any
from dataclasses import dataclass

logger = logging.getLogger(__name__)

@dataclass
class ProgressionIssue:
    week_number: int
    severity: str  # 'warning', 'error', 'critical'
    violation_type: str
    description: str
    research_citation: str
    recommended_fix: str

@dataclass
class ProgressionValidationResult:
    is_valid: bool
    overall_quality_score: float  # 0-100
    issues: List[ProgressionIssue]
    compliant_principles: List[str]
    suggestions: List[str]

class ProgressionValidator:
    """
    Validates training plan progression against sports science principles.
    """
    
    # Evidence-based progression rules
    MAX_WEEKLY_INCREASE = 0.10  # 10% rule (Buist et al., 2008)
    RECOVERY_WEEK_FREQUENCY = 4  # Every 3-4 weeks
    RECOVERY_WEEK_REDUCTION = 0.20  # 20-30% volume reduction
    MAX_CONSECUTIVE_HARD_DAYS = 1  # Hard/easy alternation
    
    # Intensity distribution (Seiler's 80/20 rule)
    TARGET_EASY_PERCENTAGE = 0.80
    TARGET_HARD_PERCENTAGE = 0.20
    
    def validate_weekly_progression(
        self, weekly_plan: List[Dict[str, Any]], fitness_level: str = 'intermediate'
    ) -> ProgressionValidationResult:
        """
        Validate entire weekly progression for evidence-based compliance.
        """
        
        logger.info(f"Validating {len(weekly_plan)} weeks of progression")
        
        issues = []
        compliant_principles = []
        
        # Validation 1: Weekly mileage progression
        mileage_issues = self._validate_mileage_progression(weekly_plan)
        issues.extend(mileage_issues)
        if not mileage_issues:
            compliant_principles.append("10% rule for weekly mileage increases")
        
        # Validation 2: Recovery weeks
        recovery_issues = self._validate_recovery_weeks(weekly_plan)
        issues.extend(recovery_issues)
        if not recovery_issues:
            compliant_principles.append("Appropriate recovery week frequency")
        
        # Validation 3: Hard/easy alternation
        intensity_issues = self._validate_intensity_distribution(weekly_plan)
        issues.extend(intensity_issues)
        if not intensity_issues:
            compliant_principles.append("Proper hard/easy day alternation")
        
        # Validation 4: Intensity distribution
        distribution_issues = self._validate_80_20_distribution(weekly_plan)
        issues.extend(distribution_issues)
        if not distribution_issues:
            compliant_principles.append("80/20 intensity distribution (Seiler)")
        
        # Validation 5: Long run progression
        long_run_issues = self._validate_long_run_progression(weekly_plan)
        issues.extend(long_run_issues)
        if not long_run_issues:
            compliant_principles.append("Progressive long run development")
        
        # Calculate quality score
        quality_score = self._calculate_quality_score(issues, len(weekly_plan))
        
        # Generate suggestions
        suggestions = self._generate_suggestions(issues, weekly_plan)
        
        is_valid = len([i for i in issues if i.severity in ['error', 'critical']]) == 0
        
        logger.info(f"Validation complete: {len(issues)} issues found, quality score: {quality_score:.1f}")
        
        return ProgressionValidationResult(
            is_valid=is_valid,
            overall_quality_score=quality_score,
            issues=issues,
            compliant_principles=compliant_principles,
            suggestions=suggestions
        )
    
    def _validate_mileage_progression(self, weekly_plan: List[Dict]) -> List[ProgressionIssue]:
        """Validate weekly mileage increases follow 10% rule."""
        
        issues = []
        
        for i in range(1, len(weekly_plan)):
            current_week = weekly_plan[i]
            previous_week = weekly_plan[i-1]
            
            current_mileage = current_week.get('total_mileage', 0)
            previous_mileage = previous_week.get('total_mileage', 0)
            
            if previous_mileage == 0:
                continue
            
            increase = (current_mileage - previous_mileage) / previous_mileage
            
            # Allow decrease (recovery weeks) or appropriate increases
            if increase > self.MAX_WEEKLY_INCREASE:
                severity = 'error' if increase > 0.15 else 'warning'
                
                issues.append(ProgressionIssue(
                    week_number=i + 1,
                    severity=severity,
                    violation_type='excessive_mileage_increase',
                    description=f"Mileage increased {increase*100:.1f}% from week {i} to {i+1} "
                                f"({previous_mileage:.1f} to {current_mileage:.1f} miles)",
                    research_citation="Buist et al. (2008) BJSM: >10% weekly increases significantly "
                                    "elevate injury risk in runners",
                    recommended_fix=f"Reduce week {i+1} mileage to {previous_mileage * 1.10:.1f} miles "
                                   f"(10% increase)"
                ))
        
        return issues
    
    def _validate_recovery_weeks(self, weekly_plan: List[Dict]) -> List[ProgressionIssue]:
        """Validate recovery weeks occur every 3-4 weeks."""
        
        issues = []
        last_recovery_week = 0
        
        for i in range(1, len(weekly_plan)):
            current_mileage = weekly_plan[i].get('total_mileage', 0)
            previous_mileage = weekly_plan[i-1].get('total_mileage', 0)
            
            if previous_mileage == 0:
                continue
            
            reduction = (previous_mileage - current_mileage) / previous_mileage
            
            # Detect recovery week (20%+ reduction)
            if reduction >= self.RECOVERY_WEEK_REDUCTION:
                weeks_since_recovery = i - last_recovery_week
                last_recovery_week = i
                
                # Check if recovery came too late
                if weeks_since_recovery > 5:
                    issues.append(ProgressionIssue(
                        week_number=i + 1,
                        severity='warning',
                        violation_type='delayed_recovery',
                        description=f"{weeks_since_recovery} weeks without recovery week before week {i+1}",
                        research_citation="Periodization literature recommends recovery weeks every 3-4 weeks "
                                        "to prevent overtraining (Bompa & Haff, 2009)",
                        recommended_fix=f"Insert recovery week around week {last_recovery_week + 4}"
                    ))
            
            # Check if enough time passed since last recovery
            weeks_since_recovery = i - last_recovery_week
            if weeks_since_recovery >= 5:
                issues.append(ProgressionIssue(
                    week_number=i + 1,
                    severity='warning',
                    violation_type='missing_recovery',
                    description=f"{weeks_since_recovery} weeks without recovery week",
                    research_citation="Accumulated training load without recovery increases injury risk",
                    recommended_fix=f"Make week {i + 1} a recovery week (reduce mileage 20-30%)"
                ))
        
        return issues
    
    def _validate_intensity_distribution(self, weekly_plan: List[Dict]) -> List[ProgressionIssue]:
        """Validate hard/easy day alternation within weeks."""
        
        issues = []
        
        for i, week in enumerate(weekly_plan):
            workouts = week.get('workouts', [])
            
            consecutive_hard = 0
            max_consecutive = 0
            
            for j, workout in enumerate(workouts):
                intensity = workout.get('intensity', 'easy').lower()
                
                # Classify as hard or easy
                is_hard = any(term in intensity for term in ['hard', 'tempo', 'interval', 'race', 'threshold'])
                
                if is_hard:
                    consecutive_hard += 1
                    max_consecutive = max(max_consecutive, consecutive_hard)
                else:
                    consecutive_hard = 0
            
            if max_consecutive > self.MAX_CONSECUTIVE_HARD_DAYS:
                issues.append(ProgressionIssue(
                    week_number=i + 1,
                    severity='warning',
                    violation_type='consecutive_hard_days',
                    description=f"Week {i+1} has {max_consecutive} consecutive hard workouts",
                    research_citation="Hard/easy alternation reduces injury risk and improves recovery "
                                    "(Soligard et al., 2016)",
                    recommended_fix=f"Insert easy/rest days between hard sessions in week {i+1}"
                ))
        
        return issues
    
    def _validate_80_20_distribution(self, weekly_plan: List[Dict]) -> List[ProgressionIssue]:
        """Validate 80/20 intensity distribution (Seiler's principle)."""
        
        issues = []
        
        total_easy_miles = 0
        total_hard_miles = 0
        
        for week in weekly_plan:
            for workout in week.get('workouts', []):
                intensity = workout.get('intensity', 'easy').lower()
                distance = workout.get('distance', 0)
                
                if any(term in intensity for term in ['hard', 'tempo', 'interval', 'race', 'threshold']):
                    total_hard_miles += distance
                else:
                    total_easy_miles += distance
        
        total_miles = total_easy_miles + total_hard_miles
        if total_miles == 0:
            return issues
        
        easy_percentage = total_easy_miles / total_miles
        hard_percentage = total_hard_miles / total_miles
        
        # Check if outside acceptable range (70-85% easy)
        if easy_percentage < 0.70 or easy_percentage > 0.90:
            severity = 'warning' if 0.65 <= easy_percentage <= 0.90 else 'error'
            
            issues.append(ProgressionIssue(
                week_number=0,  # Overall plan issue
                severity=severity,
                violation_type='intensity_distribution',
                description=f"Intensity distribution is {easy_percentage*100:.0f}% easy / "
                           f"{hard_percentage*100:.0f}% hard (target: 80/20)",
                research_citation="Seiler & Kjerland (2006): Elite endurance athletes train ~80% easy, "
                                "20% moderate/hard for optimal adaptation",
                recommended_fix="Rebalance training: increase easy mileage and/or reduce hard session volume"
            ))
        
        return issues
    
    def _validate_long_run_progression(self, weekly_plan: List[Dict]) -> List[ProgressionIssue]:
        """Validate long run progression is gradual and appropriate."""
        
        issues = []
        
        long_runs = []
        for i, week in enumerate(weekly_plan):
            week_long_run = 0
            for workout in week.get('workouts', []):
                if 'long' in workout.get('type', '').lower():
                    week_long_run = max(week_long_run, workout.get('distance', 0))
            long_runs.append((i, week_long_run))
        
        # Check long run progression
        for i in range(1, len(long_runs)):
            prev_week, prev_distance = long_runs[i-1]
            curr_week, curr_distance = long_runs[i]
            
            if prev_distance == 0 or curr_distance == 0:
                continue
            
            increase = (curr_distance - prev_distance) / prev_distance
            
            # Long runs should increase more conservatively (1-2 miles max)
            if increase > 0.15 and (curr_distance - prev_distance) > 2:
                issues.append(ProgressionIssue(
                    week_number=curr_week + 1,
                    severity='warning',
                    violation_type='excessive_long_run_increase',
                    description=f"Long run increased {increase*100:.1f}% ({prev_distance:.1f} to "
                               f"{curr_distance:.1f} miles)",
                    research_citation="Long run increases should be conservative (1-2 miles) to prevent "
                                    "overuse injuries",
                    recommended_fix=f"Limit long run increase to {prev_distance + 2:.1f} miles"
                ))
        
        return issues
    
    def _calculate_quality_score(self, issues: List[ProgressionIssue], total_weeks: int) -> float:
        """
        Calculate overall quality score (0-100) based on issues found.
        """
        
        # Start with perfect score
        score = 100.0
        
        # Deduct points based on severity
        severity_penalties = {
            'warning': 2,
            'error': 5,
            'critical': 15
        }
        
        for issue in issues:
            score -= severity_penalties.get(issue.severity, 2)
        
        # Adjust for plan length (longer plans have more opportunity for issues)
        if total_weeks > 12:
            score += (total_weeks - 12) * 0.5  # Slight bonus for longer plans
        
        return max(0, min(100, score))
    
    def _generate_suggestions(
        self, issues: List[ProgressionIssue], weekly_plan: List[Dict]
    ) -> List[str]:
        """Generate actionable suggestions for improvement."""
        
        suggestions = []
        
        # Group issues by type
        issue_types = {}
        for issue in issues:
            if issue.violation_type not in issue_types:
                issue_types[issue.violation_type] = []
            issue_types[issue.violation_type].append(issue)
        
        # Generate targeted suggestions
        if 'excessive_mileage_increase' in issue_types:
            suggestions.append(
                "Smooth out mileage progression - use 10% rule consistently across all weeks"
            )
        
        if 'missing_recovery' in issue_types or 'delayed_recovery' in issue_types:
            suggestions.append(
                "Insert recovery weeks every 3-4 weeks (20-30% volume reduction)"
            )
        
        if 'consecutive_hard_days' in issue_types:
            suggestions.append(
                "Separate hard workouts with easy or rest days for optimal recovery"
            )
        
        if 'intensity_distribution' in issue_types:
            suggestions.append(
                "Rebalance intensity - aim for 80% easy miles, 20% moderate/hard miles"
            )
        
        if 'excessive_long_run_increase' in issue_types:
            suggestions.append(
                "Limit long run increases to 1-2 miles per week maximum"
            )
        
        # Add general suggestions if plan is mostly compliant
        if len(issues) <= 2:
            suggestions.append(
                "Overall progression follows evidence-based principles - minor adjustments only"
            )
        
        return suggestions


# Global validator instance
progression_validator = ProgressionValidator()