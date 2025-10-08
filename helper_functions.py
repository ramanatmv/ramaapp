# -*- coding: utf-8 -*-
"""
Helper Functions - Utilities Only
Weather processing → weather_processing.py
HTML formatting → html_formatters.py
Plan generation → unified_pipeline.py
"""

import os
import logging
import re
import smtplib
import ssl
from email.message import EmailMessage
from dotenv import load_dotenv

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)
load_dotenv()


# ============================================================================
# FORM DATA UTILITIES
# ============================================================================

def safe_get_form_value(form_data, key, default=''):
    """
    Safely extract a value from form data, handling both string and list formats.
    
    Args:
        form_data: Form data dictionary
        key: Key to extract
        default: Default value if key not found or empty
    
    Returns:
        String value or default
    """
    value = form_data.get(key, default)
    
    if isinstance(value, list):
        return value[0] if value and value[0] else default
    elif isinstance(value, str):
        return value if value else default
    else:
        return str(value) if value is not None else default


def get_city_from_zipcode(zip_code: str) -> str:
    """
    Convert a 5-digit US zip code to 'City, State' format.
    
    Args:
        zip_code: 5-digit zip code
        
    Returns:
        'City, State' string or original zip if conversion fails
    """
    import requests
    
    if not re.match(r'^\d{5}$', zip_code):
        return zip_code

    try:
        url = f"https://api.zippopotam.us/us/{zip_code}"
        response = requests.get(url, timeout=5)
        response.raise_for_status()
        data = response.json()
        place_name = data['places'][0]['place name']
        state_abbr = data['places'][0]['state abbreviation']
        city_state = f"{place_name}, {state_abbr}"
        logger.info(f"Converted zip code {zip_code} to '{city_state}'")
        return city_state
    except Exception as e:
        logger.warning(f"Failed to convert zip code {zip_code}: {e}")
        return zip_code


# ============================================================================
# CALORIE CALCULATION
# ============================================================================

def calculate_estimated_calories(age: int, weight: int, height_feet: int, height_inches: int, 
                                 gender: str, activity_type: str, duration_minutes: int, 
                                 intensity: str, dewpoint: float) -> dict:
    """
    Calculate estimated calories burned during running activity.
    
    Uses Metabolic Equivalent of Task (MET) values and accounts for:
    - Individual physiology (age, weight, height, gender)
    - Activity intensity
    - Environmental stress (dewpoint/humidity impact)
    
    Args:
        age: Age in years
        weight: Weight in pounds
        height_feet: Height feet component
        height_inches: Height inches component
        gender: 'male' or 'female'
        activity_type: Type of workout (e.g., 'easy run', 'tempo')
        duration_minutes: Duration in minutes
        intensity: Intensity level (e.g., 'easy', 'hard')
        dewpoint: Dewpoint in Fahrenheit
        
    Returns:
        Dict with calorie estimates and metadata
    """
    
    # Calculate BMR using Mifflin-St Jeor Equation
    height_cm = (height_feet * 12 + height_inches) * 2.54
    weight_kg = weight * 0.453592
    
    if gender.lower() == 'male':
        bmr = (10 * weight_kg) + (6.25 * height_cm) - (5 * age) + 5
    else:
        bmr = (10 * weight_kg) + (6.25 * height_cm) - (5 * age) - 161
    
    # MET values for different running intensities
    met_values = {
        'easy': 8.0,
        'moderate': 10.0,
        'hard': 12.0,
        'very_hard': 14.0
    }
    
    # Determine MET
    activity_lower = activity_type.lower()
    intensity_lower = intensity.lower() if intensity else ''
    
    if any(word in activity_lower for word in ['recovery', 'easy', 'light']):
        met = met_values['easy']
    elif any(word in activity_lower for word in ['tempo', 'threshold', 'steady']):
        met = met_values['moderate']
    elif any(word in activity_lower for word in ['interval', 'speed', 'hard', 'race']):
        met = met_values['very_hard']
    elif intensity_lower in met_values:
        met = met_values[intensity_lower]
    else:
        met = met_values['moderate']
    
    # Base calculation
    duration_hours = duration_minutes / 60
    base_calories = met * weight_kg * duration_hours
    
    # Environmental adjustment
    environmental_multiplier = 1.0
    if dewpoint >= 70:
        environmental_multiplier = 1.15
    elif dewpoint >= 65:
        environmental_multiplier = 1.10
    elif dewpoint >= 60:
        environmental_multiplier = 1.05
    
    adjusted_calories = base_calories * environmental_multiplier
    
    return {
        'estimated_calories': round(adjusted_calories),
        'base_calories': round(base_calories),
        'environmental_adjustment': round((environmental_multiplier - 1.0) * 100),
        'met_value': met,
        'intensity_level': 'Easy' if met <= 8 else 'Moderate' if met <= 10 else 'Hard' if met <= 12 else 'Very Hard',
        'dewpoint_impact': 'High' if dewpoint >= 70 else 'Moderate' if dewpoint >= 60 else 'Low'
    }


# ============================================================================
# EMAIL UTILITIES
# ============================================================================

def send_email_notification(recipient_email: str, subject: str, body: str, is_html: bool = True) -> bool:
    """
    Send email using credentials from .env file.
    
    Args:
        recipient_email: Recipient email address
        subject: Email subject
        body: Email body (HTML or plain text)
        is_html: Whether body is HTML
        
    Returns:
        True if successful, False otherwise
    """
    try:
        email_user = os.getenv("EMAIL_USER")
        email_password = os.getenv("EMAIL_PASSWORD")
        email_host = os.getenv("EMAIL_HOST", "smtp.gmail.com")
        email_port = int(os.getenv("EMAIL_PORT", 587))

        if not all([email_user, email_password]):
            raise ValueError("Email credentials not set in .env file.")

        msg = EmailMessage()
        if is_html:
            msg.set_content(body, subtype='html')
        else:
            msg.set_content(body)
            
        msg['Subject'] = subject
        msg['From'] = email_user
        msg['To'] = recipient_email

        context = ssl.create_default_context()
        with smtplib.SMTP(email_host, email_port) as server:
            server.starttls(context=context)
            server.login(email_user, email_password)
            server.send_message(msg)
        
        logger.info(f"Successfully sent email to {recipient_email}")
        return True
        
    except Exception as e:
        logger.error(f"Failed to send email to {recipient_email}: {e}")
        return False


# ============================================================================
# DEPRECATION NOTICE
# ============================================================================

"""
REMOVED IN PHASE 1 (Now in weather_processing.py):
- parse_weather_data()
- calculate_rwi_score()
- score_hour_with_scientific_approach()
- All weather-related functions (~500 lines)

TO BE REMOVED IN PHASE 2 (Moving to html_formatters.py):
- generate_compact_html_analysis()
- generate_enhanced_card_data()
- generate_mobile_card_html()
- All HTML generation functions (~800 lines)

TO BE REMOVED IN PHASE 2 (Moving to unified_pipeline.py):
- All plan generation functions (duplicates)
- generate_full_desktop_training_plan()
- generate_todays_detailed_workout()
- etc. (~600 lines)

FINAL SIZE AFTER PHASE 2: ~150 lines (just utilities)
"""
