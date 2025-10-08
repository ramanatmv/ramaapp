# -*- coding: utf-8 -*-
"""
Dependency Injection Container
Central place to wire up all dependencies
"""

import logging
from typing import Optional

from llm_service import LLMService, LLMConfig
from services.plan_service import PlanService
from adapters.context_adapter import ContextExtractor
from adapters.medical_adapter import MedicalScreener

# Import remaining components (to be adapted)
from unified_pipeline import (
    ConstraintCalculator,
    PlanGenerator,
    WellnessGenerator,
    ResponseAssembler
)
from progression_validator import progression_validator

logger = logging.getLogger(__name__)


class Container:
    """
    Dependency injection container.
    Manages lifecycle and wiring of all components.
    """
    
    def __init__(self, config: Optional[dict] = None):
        """
        Initialize container with optional configuration.
        
        Args:
            config: Optional configuration dict
        """
        self.config = config or {}
        self._instances = {}
        
        logger.info("Container initialized")
    
    def get_plan_service(self) -> PlanService:
        """Get configured plan service (singleton)"""
        
        if 'plan_service' not in self._instances:
            self._instances['plan_service'] = PlanService(
                context_extractor=self.get_context_extractor(),
                medical_screener=self.get_medical_screener(),
                constraint_calculator=self.get_constraint_calculator(),
                plan_generator=self.get_plan_generator(),
                wellness_generator=self.get_wellness_generator(),
                progression_validator=self.get_progression_validator(),
                response_assembler=self.get_response_assembler()
            )
        
        return self._instances['plan_service']
    
    def get_context_extractor(self) -> ContextExtractor:
        """Get context extractor"""
        if 'context_extractor' not in self._instances:
            self._instances['context_extractor'] = ContextExtractor()
        return self._instances['context_extractor']
    
    def get_medical_screener(self) -> MedicalScreener:
        """Get medical screener"""
        if 'medical_screener' not in self._instances:
            self._instances['medical_screener'] = MedicalScreener()
        return self._instances['medical_screener']
    
    def get_constraint_calculator(self) -> ConstraintCalculator:
        """Get constraint calculator"""
        if 'constraint_calculator' not in self._instances:
            self._instances['constraint_calculator'] = ConstraintCalculator()
        return self._instances['constraint_calculator']
    
    def get_plan_generator(self) -> PlanGenerator:
        """Get plan generator"""
        if 'plan_generator' not in self._instances:
            llm_config = LLMConfig(
                temperature=self.config.get('llm_temperature', 0.1),
                max_retries=self.config.get('llm_max_retries', 3)
            )
            self._instances['plan_generator'] = PlanGenerator(config=llm_config)
        return self._instances['plan_generator']
    
    def get_wellness_generator(self) -> WellnessGenerator:
        """Get wellness generator"""
        if 'wellness_generator' not in self._instances:
            self._instances['wellness_generator'] = WellnessGenerator()
        return self._instances['wellness_generator']
    
    def get_progression_validator(self):
        """Get progression validator"""
        return progression_validator
    
    def get_response_assembler(self) -> ResponseAssembler:
        """Get response assembler"""
        if 'response_assembler' not in self._instances:
            self._instances['response_assembler'] = ResponseAssembler()
        return self._instances['response_assembler']
    
    def get_llm_service(self) -> LLMService:
        """Get LLM service"""
        if 'llm_service' not in self._instances:
            config = LLMConfig(
                temperature=self.config.get('llm_temperature', 0.1),
                max_retries=self.config.get('llm_max_retries', 3)
            )
            self._instances['llm_service'] = LLMService(config)
        return self._instances['llm_service']


# Global container instance
_container: Optional[Container] = None


def get_container(config: Optional[dict] = None) -> Container:
    """
    Get or create global container.
    
    Args:
        config: Optional configuration (only used on first call)
        
    Returns:
        Container instance
    """
    global _container
    if _container is None:
        _container = Container(config)
    return _container


def reset_container():
    """Reset container (mainly for testing)"""
    global _container
    _container = None