# -*- coding: utf-8 -*-
"""
REST API Routes
Clean separation between frontend and backend
"""

from flask import Blueprint, request, jsonify
from typing import Dict, Any
import logging

from container import get_container
from validation_rules import form_validator

logger = logging.getLogger(__name__)

api_bp = Blueprint('api', __name__, url_prefix='/api/v1')
container = get_container()


@api_bp.route('/validate', methods=['POST'])
def validate_form():
    """
    Validate form data.
    
    POST /api/v1/validate
    {
        "user_type": "new",
        "form_data": {...}
    }
    
    Returns:
    {
        "valid": true/false,
        "errors": ["error1", "error2"]
    }
    """
    try:
        data = request.get_json()
        user_type = data.get('user_type')
        form_data = data.get('form_data', {})
        
        if not user_type:
            return jsonify({
                'valid': False,
                'errors': ['user_type is required']
            }), 400
        
        errors = form_validator.validate(form_data, user_type)
        
        return jsonify({
            'valid': len(errors) == 0,
            'errors': errors
        })
        
    except Exception as e:
        logger.error(f"Validation error: {e}")
        return jsonify({
            'valid': False,
            'errors': [f'Validation failed: {str(e)}']
        }), 500


@api_bp.route('/plan/generate', methods=['POST'])
def generate_plan():
    """
    Generate training plan.
    
    POST /api/v1/plan/generate
    {
        "form_data": {...}
    }
    
    Returns:
    {
        "success": true,
        "session_id": "...",
        "response_type": "full_plan",
        "content": "...",
        "metadata": {...}
    }
    """
    try:
        data = request.get_json()
        form_data = data.get('form_data', {})
        
        # Validate first
        user_type = form_data.get('user_type', [''])[0] if isinstance(
            form_data.get('user_type'), list
        ) else form_data.get('user_type', '')
        
        errors = form_validator.validate(form_data, user_type)
        if errors:
            return jsonify({
                'success': False,
                'errors': errors
            }), 400
        
        # Generate plan
        plan_service = container.get_plan_service()
        response = plan_service.generate_plan(form_data)
        
        # Return structured response
        return jsonify({
            'success': True,
            'session_id': data.get('session_id', ''),  # TODO: generate
            'response_type': response.response_type.value,
            'content': response.content,
            'metadata': {
                'generated_at': response.metadata.get('generated_at'),
                'risk_level': response.medical_screening.risk_level.value,
                'quality_score': (
                    response.progression_validation.overall_quality_score
                    if response.progression_validation else None
                )
            },
            'plan_data': (
                response.training_plan.to_dict()
                if response.training_plan else None
            ),
            'constraints': (
                response.constraints_applied.to_dict()
                if response.constraints_applied else None
            )
        })
        
    except Exception as e:
        logger.error(f"Plan generation error: {e}", exc_info=True)
        return jsonify({
            'success': False,
            'errors': [f'Plan generation failed: {str(e)}']
        }), 500


@api_bp.route('/plan/confirm', methods=['POST'])
def confirm_plan():
    """
    Confirm and save plan.
    
    POST /api/v1/plan/confirm
    {
        "session_id": "..."
    }
    
    Returns:
    {
        "success": true,
        "confirmed_id": "..."
    }
    """
    try:
        data = request.get_json()
        session_id = data.get('session_id')
        
        if not session_id:
            return jsonify({
                'success': False,
                'errors': ['session_id is required']
            }), 400
        
        # TODO: Implement session confirmation
        # confirmed_id = session_manager.confirm_plan(session_id)
        
        return jsonify({
            'success': True,
            'confirmed_id': session_id  # Placeholder
        })
        
    except Exception as e:
        logger.error(f"Confirmation error: {e}")
        return jsonify({
            'success': False,
            'errors': [f'Confirmation failed: {str(e)}']
        }), 500


@api_bp.route('/weather/forecast', methods=['POST'])
def get_weather_forecast():
    """
    Get weather forecast for existing users.
    
    POST /api/v1/weather/forecast
    {
        "location": "New York, NY",
        "time_windows": {...}
    }
    
    Returns:
    {
        "success": true,
        "forecast": {...}
    }
    """
    # TODO: Implement weather workflow via multi_agent_runner
    pass


@api_bp.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Not found'}), 404


@api_bp.errorhandler(500)
def internal_error(error):
    return jsonify({'error': 'Internal server error'}), 500