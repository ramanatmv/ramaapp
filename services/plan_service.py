# -*- coding: utf-8 -*-
"""
Plan Service - Training plan generation orchestration
Coordinates between domain logic and external services
"""

import logging
from typing import Dict, Optional

from domain.models import (
    UserContext, MedicalScreening, PlanConstraints,
    TrainingPlan, WellnessContent, PipelineResponse,
    ResponseType, ProgressionValidation
)

logger = logging.getLogger(__name__)


class PlanService:
    """
    Service layer for plan generation.
    Orchestrates between domain logic components.
    """
    
    def __init__(
        self,
        context_extractor,
        medical_screener,
        constraint_calculator,
        plan_generator,
        wellness_generator,
        progression_validator,
        response_assembler
    ):
        """
        Initialize with explicit dependencies.
        
        Args:
            context_extractor: Extracts UserContext from form data
            medical_screener: Performs medical screening
            constraint_calculator: Calculates training constraints
            plan_generator: Generates training plans
            wellness_generator: Generates wellness content
            progression_validator: Validates plan progression
            response_assembler: Assembles final response
        """
        self.context_extractor = context_extractor
        self.medical_screener = medical_screener
        self.constraint_calculator = constraint_calculator
        self.plan_generator = plan_generator
        self.wellness_generator = wellness_generator
        self.progression_validator = progression_validator
        self.response_assembler = response_assembler
        
        logger.info("PlanService initialized with all dependencies")
    
    def generate_plan(self, form_data: dict) -> PipelineResponse:
        """
        Generate training plan from form data.
        
        Args:
            form_data: Raw form data from user
            
        Returns:
            Complete pipeline response
            
        Raises:
            Exception: If critical error occurs
        """
        logger.info("=" * 80)
        logger.info("Starting Plan Generation")
        logger.info("=" * 80)
        
        try:
            # Step 1: Extract context
            logger.info("Step 1: Extracting user context")
            context = self.context_extractor.extract(form_data)
            logger.info(f"Context: {context.age}yr, {context.goal_description}")
            
            # Step 2: Medical screening
            logger.info("Step 2: Performing medical screening")
            screening = self.medical_screener.screen(context)
            logger.info(f"Screening: {screening.risk_level.value}, Can generate: {screening.can_generate_plan}")
            
            # Step 3: Check if we can proceed
            if not screening.can_generate_plan:
                logger.warning("CRITICAL: Cannot generate plan - returning referral")
                return self.response_assembler.assemble_referral(context, screening)
            
            # Step 4: Calculate constraints
            logger.info("Step 3: Calculating constraints")
            constraints = self.constraint_calculator.calculate(context, screening)
            logger.info(f"Constraints: Max {constraints.max_weekly_mileage}mi/wk, "
                       f"{constraints.max_weekly_hard_sessions} hard sessions")
            
            # Step 5: Generate plan
            logger.info("Step 4: Generating training plan")
            plan = self.plan_generator.generate(context, constraints, screening)
            logger.info(f"Plan generated: {len(plan.weeks)} weeks")
            
            # Step 6: Validate progression
            logger.info("Step 5: Validating progression")
            validation = self.progression_validator.validate(
                plan,
                fitness_level=self._determine_fitness_level(context)
            )
            logger.info(f"Validation: {validation.overall_quality_score:.0f}/100, "
                       f"{len(validation.issues)} issues")
            
            # Step 7: Generate wellness content if requested
            wellness = None
            if context.selected_components:
                logger.info(f"Step 6: Generating wellness content: {context.selected_components}")
                wellness = self.wellness_generator.generate(
                    context, constraints, context.selected_components
                )
            
            # Step 8: Assemble response
            logger.info("Step 7: Assembling final response")
            response = self.response_assembler.assemble(
                context=context,
                screening=screening,
                constraints=constraints,
                plan=plan,
                wellness=wellness,
                validation=validation
            )
            
            logger.info("=" * 80)
            logger.info(f"Plan generation completed: {response.response_type.value}")
            logger.info("=" * 80)
            
            return response
            
        except Exception as e:
            logger.error(f"Plan generation failed: {e}", exc_info=True)
            return self._create_error_response(str(e), context if 'context' in locals() else None)
    
    def _determine_fitness_level(self, context: UserContext) -> str:
        """Determine fitness level from context"""
        if context.current_weekly_mileage < 10:
            return 'beginner'
        elif context.current_weekly_mileage < 25:
            return 'intermediate'
        else:
            return 'advanced'
    
    def _create_error_response(
        self,
        error: str,
        context: Optional[UserContext]
    ) -> PipelineResponse:
        """Create safe error response"""
        
        from domain.models import RiskLevel
        
        error_screening = MedicalScreening(
            risk_level=RiskLevel.CRITICAL,
            clearance_required=True,
            absolute_contraindications=['System error'],
            relative_contraindications=[],
            risk_factors=[],
            specific_recommendations=['Consult qualified professional'],
            professional_referrals=['Certified Exercise Physiologist'],
            can_generate_plan=False,
            reasoning=f"System error: {error}"
        )
        
        return PipelineResponse(
            response_type=ResponseType.REFERRAL_ONLY,
            content=f"# System Error\n\nA technical error occurred: {error}\n\n"
                   f"Please consult with qualified exercise professionals.",
            medical_screening=error_screening,
            user_context=context,
            constraints_applied=None,
            training_plan=None,
            wellness_content=None,
            progression_validation=None,
            metadata={'error': error}
        )