# -*- coding: utf-8 -*-
"""
Weather Processing Module
Handles all weather data parsing, scoring, and analysis.
Extracted from helper_functions.py for clean separation of concerns.
"""

import re
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from enhanced_rwi import calculate_rwi

logger = logging.getLogger(__name__)


# ============================================================================
# Weather Data Parsing
# ============================================================================

def parse_weather_data(forecast_data: str) -> dict:
    """
    Parse weather forecast data from MCP server JSON output.
    
    Args:
        forecast_data: Raw weather data string from MCP server
        
    Returns:
        Dict with 'today' and 'tomorrow' lists of parsed weather hours
    """
    logger.info(f"Parsing forecast data, length: {len(forecast_data) if forecast_data else 0}")
    
    if not forecast_data or not forecast_data.strip():
        logger.info("Received empty forecast data")
        return {'today': [], 'tomorrow': []}
    
    forecast_data_stripped = forecast_data.strip()
    if forecast_data_stripped.startswith('{'):
        return parse_json_weather_data(forecast_data_stripped)
    else:
        logger.warning("Using pipe-delimited fallback")
        return parse_pipe_delimited_weather_data(forecast_data_stripped)


def parse_json_weather_data(forecast_data: str) -> dict:
    """Parse JSON weather data from the MCP server."""
    import json
    
    try:
        weather_json = json.loads(forecast_data)
        periods = weather_json.get('properties', {}).get('periods', [])
        
        if not periods:
            return {'today': [], 'tomorrow': []}
        
        today_data, tomorrow_data = [], []
        now = datetime.now()
        today_date, tomorrow_date = now.date(), now.date() + timedelta(days=1)
        
        for period in periods:
            try:
                day_category = period.get('day_category', '')
                parsed_hour = period.get('parsed_hour', 'N/A')
                
                if parsed_hour == 'N/A': 
                    continue
                
                hour_num = parsed_hour
                if hour_num == 0: 
                    formatted_hour = "12:00 AM"
                elif hour_num < 12: 
                    formatted_hour = f"{hour_num}:00 AM"
                elif hour_num == 12: 
                    formatted_hour = "12:00 PM"
                else: 
                    formatted_hour = f"{hour_num - 12}:00 PM"
                
                temp = period.get('temperature', 'N/A')
                wind_speed_str = str(period.get('wind_speed', '0 mph'))
                wind_match = re.search(r'(\d+)', wind_speed_str)
                wind = int(wind_match.group(1)) if wind_match else 0
                precip = period.get('precipitation', 0)
                humidity = period.get('humidity', 'N/A')
                forecast = period.get('forecast', 'N/A')
                dewpoint = period.get('dewpoint_fahrenheit', 'N/A')

                weather_entry = {
                    'Hour': formatted_hour, 
                    'HourNum': hour_num, 
                    'Temp': temp,
                    'Wind': wind, 
                    'Precip': precip, 
                    'Humidity': humidity,
                    'Forecast': forecast, 
                    'dewpoint_fahrenheit': dewpoint,
                    'solar_phase': period.get('solar_phase', 'unknown'),
                    'is_solar_time': period.get('is_solar_time', False),
                    'solar_score': period.get('solar_score', 'N/A'),
                    'day_category': day_category
                }
                
                if 'TODAY' in day_category.upper():
                    weather_entry['Day'] = 'today'
                    today_data.append(weather_entry)
                elif 'TOMORROW' in day_category.upper():
                    weather_entry['Day'] = 'tomorrow'
                    tomorrow_data.append(weather_entry)
                        
            except Exception as e:
                logger.warning(f"Error parsing period: {e}")
                continue
        
        today_data.sort(key=lambda x: x.get('HourNum', 0))
        tomorrow_data.sort(key=lambda x: x.get('HourNum', 0))
        
        return {'today': today_data, 'tomorrow': tomorrow_data}
        
    except Exception as e:
        logger.error(f"Error in parse_json_weather_data: {e}")
        return {'today': [], 'tomorrow': []}


def parse_pipe_delimited_weather_data(forecast_data: str) -> dict:
    """Fallback parser for pipe-delimited weather data."""
    weather_lines = [line.strip() for line in forecast_data.split('\n') if line.strip()]
    
    if not weather_lines:
        return {'today': [], 'tomorrow': []}
    
    data_lines = []
    for line in weather_lines:
        if '|' in line and re.search(r'\d+', line) and not line.startswith('+=') and not line.startswith('+--'):
            if not any(header in line.lower() for header in ['num', 'time', 'temp', 'wind', 'forecast', 'precip', 'humidity']):
                data_lines.append(line)
    
    today_data = []
    tomorrow_data = []
    
    for line_num, line in enumerate(data_lines):
        try:
            if '|' in line:
                parts = [part.strip() for part in line.split('|') if part.strip()]
                if len(parts) >= 8:
                    hour_str = parts[1]
                    temp_str = parts[2]
                    wind_str = parts[3]
                    forecast_str = parts[5] if len(parts) > 5 else "N/A"
                    precip_str = parts[6] if len(parts) > 6 else "N/A"
                    humidity_str = parts[7] if len(parts) > 7 else "N/A"
                    
                    # Extract hour number
                    hour_match = re.search(r'(\d{1,2})', hour_str)
                    if hour_match:
                        hour_num = int(hour_match.group(1))
                        if hour_num == 0:
                            formatted_hour = "12:00 AM"
                        elif hour_num < 12:
                            formatted_hour = f"{hour_num}:00 AM"
                        elif hour_num == 12:
                            formatted_hour = "12:00 PM"
                        else:
                            formatted_hour = f"{hour_num - 12}:00 PM"
                    else:
                        hour_num = "N/A"
                        formatted_hour = "N/A"
                    
                    # Extract numeric values
                    temp_numbers = re.findall(r'\d+', temp_str)
                    temp = int(temp_numbers[0]) if temp_numbers else "N/A"
                    
                    wind_numbers = re.findall(r'\d+', wind_str)
                    wind = int(wind_numbers[0]) if wind_numbers else "N/A"
                    
                    precip_numbers = re.findall(r'\d+', precip_str)
                    precip = int(precip_numbers[0]) if precip_numbers else "N/A"
                    
                    humidity_numbers = re.findall(r'\d+', humidity_str)
                    humidity = int(humidity_numbers[0]) if humidity_numbers else "N/A"
                    
                    forecast = forecast_str.strip() if forecast_str.strip() else "N/A"
                    
                    weather_entry = {
                        'Hour': formatted_hour,
                        'HourNum': hour_num,
                        'Temp': temp,
                        'Wind': wind,
                        'Precip': precip,
                        'Humidity': humidity,
                        'Forecast': forecast
                    }
                    
                    # Sequential assignment (first 24 hours = today, next 24 = tomorrow)
                    if line_num < 24:
                        weather_entry['Day'] = 'today'
                        today_data.append(weather_entry)
                    else:
                        weather_entry['Day'] = 'tomorrow'
                        tomorrow_data.append(weather_entry)
                        
        except (ValueError, IndexError) as e:
            logger.warning(f"Error parsing line {line_num}: {e}")
            continue
    
    today_data.sort(key=lambda x: x['HourNum'] if x['HourNum'] != "N/A" else 0)
    tomorrow_data.sort(key=lambda x: x['HourNum'] if x['HourNum'] != "N/A" else 0)
    
    return {'today': today_data, 'tomorrow': tomorrow_data}


# ============================================================================
# Weather Scoring
# ============================================================================

def calculate_rwi_score(temperature, humidity, wind_speed, precipitation, forecast, dewpoint_fahrenheit, hour_data=None):
    """
    Calculate RWI using enhanced solar data when available.
    
    Args:
        temperature: Temperature in Fahrenheit
        humidity: Relative humidity percentage
        wind_speed: Wind speed (may be string like "10 mph")
        precipitation: Precipitation probability
        forecast: Text forecast description
        dewpoint_fahrenheit: Dewpoint in Fahrenheit
        hour_data: Optional dict with solar phase information
        
    Returns:
        Dict with rwi_score, rating, heat_index, and components
    """
    try:
        # Parse inputs
        if isinstance(wind_speed, str):
            wind_match = re.search(r'(\d+)', str(wind_speed))
            wind_speed = int(wind_match.group(1)) if wind_match else 0
        
        temp = float(temperature) if temperature != "N/A" else 70
        humid = float(humidity) if humidity != "N/A" else 50
        wind = float(wind_speed) if wind_speed != "N/A" else 0
        precip = float(precipitation) if precipitation != "N/A" else 0
        dewpoint = float(dewpoint_fahrenheit) if dewpoint_fahrenheit != "N/A" else temp - 15
        
        # Use enhanced RWI calculation
        result = calculate_rwi(temp, humid, wind, precip, forecast, dewpoint)
        
        # Add solar enhancement if available
        if hour_data and 'solar_score' in hour_data:
            solar_score = float(hour_data['solar_score'])
            result['components']['solar_conditions'] = solar_score
            logger.info(f"Using enhanced solar score {solar_score} from server")
        
        return result
        
    except Exception as e:
        logger.warning(f"RWI calculation failed: {e}")
        return {
            'rwi_score': 3.0, 
            'rating': 3, 
            'heat_index': float(temperature) if temperature != "N/A" else 70.0,
            'components': {
                'thermal_comfort': 3.0, 
                'solar_conditions': 3.0, 
                'wind': 3.0, 
                'precipitation': 3.0, 
                'dewpoint_comfort': 3.0
            }
        }


def score_hour_with_scientific_approach(hour_data, aqi_value=None):
    """
    Enhanced scoring with solar-aware RWI integration.
    
    Args:
        hour_data: Dict with weather data for a specific hour
        aqi_value: Optional Air Quality Index value
        
    Returns:
        Dict with scored hour data including recommendations
    """
    # Extract basic weather data
    temp = hour_data.get('temperature', hour_data.get('Temp', 'N/A'))
    wind = hour_data.get('wind_speed', hour_data.get('Wind', 'N/A'))
    humidity = hour_data.get('humidity', hour_data.get('Humidity', 'N/A'))
    precip = hour_data.get('precipitation', hour_data.get('Precip', 'N/A'))
    dewpoint = hour_data.get('dewpoint_fahrenheit', 'N/A')
    forecast = str(hour_data.get('forecast', hour_data.get('Forecast', 'N/A')))
    
    # Parse wind speed
    if isinstance(wind, str) and wind != "N/A":
        wind_match = re.search(r'(\d+)', wind)
        wind = int(wind_match.group(1)) if wind_match else 0
    
    # Handle missing data
    if temp == "N/A": temp = 70
    if humidity == "N/A": humidity = 50
    if wind == "N/A": wind = 0
    if precip == "N/A": precip = 0
    if dewpoint == "N/A": dewpoint = temp - 15
    
    # Use RWI for scoring
    rwi_result = calculate_rwi_score(temp, humidity, wind, precip, forecast, dewpoint, hour_data)
    final_score = rwi_result['rating'] 
    raw_score = rwi_result['rwi_score'] 
    heat_index = rwi_result['heat_index']
    rwi_components = rwi_result['components']
    
    # Temperature safety overrides
    if temp >= 90:
        final_score = 1
        raw_score = 1.0
    elif temp >= 85:
        final_score = 2
        raw_score = 2.0
    
    # Enhanced heat stress calculation
    heat_stress_level = calculate_enhanced_heat_stress(temp, dewpoint, hour_data)
    
    # Generate recommendations
    recommendation = generate_solar_aware_recommendation(temp, dewpoint, wind, forecast, final_score, raw_score, hour_data)
    
    return {
        **hour_data,
        'raw_score': raw_score, 
        'score_100': final_score * 20,
        'final_score': final_score, 
        'heat_stress_level': heat_stress_level,
        'aqi_category': get_aqi_category(aqi_value),
        'running_recommendation': recommendation,
        'heat_index': heat_index,
        'rwi_components': rwi_components
    }


def calculate_enhanced_heat_stress(temp, dewpoint, hour_data):
    """
    Calculate heat stress considering solar phase.
    
    Args:
        temp: Temperature in Fahrenheit
        dewpoint: Dewpoint in Fahrenheit
        hour_data: Dict with solar phase information
        
    Returns:
        String heat stress level: Minimal, Low, Moderate, High, or Extreme
    """
    if temp == "N/A" or dewpoint == "N/A":
        return "Unknown"
    
    solar_phase = hour_data.get('solar_phase', 'unknown')
    is_solar_time = hour_data.get('is_solar_time', None)
    
    # More accurate nighttime detection
    is_nighttime = (solar_phase == 'night') or (is_solar_time is False and solar_phase in ['civil_twilight_dawn', 'civil_twilight_dusk'])
    
    if is_nighttime:
        # Nighttime thresholds - higher since no solar load
        if temp <= 75 and dewpoint <= 68:
            return "Minimal"
        elif temp <= 80 and dewpoint <= 72:
            return "Low"
        elif temp <= 85 and dewpoint <= 75:
            return "Moderate"
        elif temp <= 90 and dewpoint <= 78:
            return "High"
        else:
            return "Extreme"
    else:
        # Daytime thresholds
        if dewpoint <= 55 and temp <= 70:
            return "Minimal"
        elif dewpoint <= 60 and temp <= 75:
            return "Low"
        elif dewpoint <= 65 and temp <= 80:
            return "Moderate"
        elif dewpoint <= 70 and temp <= 85:
            return "High"
        else:
            return "Extreme"


def generate_solar_aware_recommendation(temp, dewpoint, wind, forecast, final_score, raw_score, hour_data):
    """
    Generate recommendations using enhanced solar data.
    
    Args:
        temp: Temperature in Fahrenheit
        dewpoint: Dewpoint in Fahrenheit
        wind: Wind speed in mph
        forecast: Text forecast description
        final_score: Integer score 1-5
        raw_score: Float score
        hour_data: Dict with solar phase information
        
    Returns:
        String recommendation
    """
    recommendations = []
    
    # Temperature assessment
    if temp >= 90:
        recommendations.append("Dangerous heat conditions - avoid outdoor running")
    elif temp >= 85:
        recommendations.append("High heat stress - easy pace only with frequent breaks")
    elif temp >= 80:
        recommendations.append("Hot conditions - reduce intensity and increase hydration")
    elif temp >= 75:
        recommendations.append("Warm conditions requiring attention to hydration")
    elif temp >= 65:
        recommendations.append("Comfortable temperature for running")
    elif temp >= 50:
        recommendations.append("Cool but comfortable - allow extra warm-up time")
    elif temp >= 40:
        recommendations.append("Cold conditions - extend warm-up and dress in layers")
    else:
        recommendations.append("Very cold conditions - take precautions against frostbite")

    # Enhanced solar guidance
    solar_phase = hour_data.get('solar_phase', 'unknown')
    solar_explanation = hour_data.get('solar_explanation', '')
    is_solar_time = hour_data.get('is_solar_time', None)
    
    if solar_explanation:
        recommendations.append(solar_explanation)
    elif solar_phase == 'night':
        if 'clear' in forecast.lower():
            recommendations.append("Clear night skies aid natural cooling")
    elif solar_phase == 'daylight' and is_solar_time:
        if 'sunny' in forecast.lower() and temp > 70:
            recommendations.append("Direct sunlight increases effective temperature")
    
    # Humidity and wind
    if dewpoint >= 65:
        recommendations.append(f"High humidity (dewpoint <strong>{dewpoint}°F</strong>) affects cooling significantly")
    elif dewpoint >= 60:
        recommendations.append(f"Noticeable humidity (dewpoint <strong>{dewpoint}°F</strong>)")
    
    if wind == 0:
        recommendations.append("No wind reduces natural cooling effectiveness")
    elif wind <= 3:
        recommendations.append("Minimal wind - heat retention may increase during exercise")
    
    # Overall assessment header
    if final_score >= 4:
        if temp >= 75 or raw_score < 4.0:
            header = "Good Conditions"
        else:
            header = "Good to Excellent Conditions"
    elif final_score == 3:
        header = "Fair Conditions"
    else:
        header = "Challenging Conditions"

    rec_list = " • ".join(recommendations)
    return f"{header}: {rec_list}"


def get_aqi_category(aqi_value):
    """
    Get AQI health category.
    
    Args:
        aqi_value: Air Quality Index number
        
    Returns:
        String category: Good, Moderate, Unhealthy for Sensitive, etc.
    """
    if aqi_value is None or aqi_value == "N/A":
        return "Unknown"
    elif aqi_value <= 50:
        return "Good"
    elif aqi_value <= 100:
        return "Moderate"
    elif aqi_value <= 150:
        return "Unhealthy for Sensitive"
    elif aqi_value <= 200:
        return "Unhealthy"
    elif aqi_value <= 300:
        return "Very Unhealthy"
    else:
        return "Hazardous"


# ============================================================================
# Summary Calculations
# ============================================================================

def calculate_heat_stress_summary(scored_data: List) -> dict:
    """Calculate heat stress summary from scored weather data."""
    all_temps = [h.get('Temp') for h in scored_data if h.get('Temp') != 'N/A']
    all_dewpoints = [h.get('dewpoint_fahrenheit') for h in scored_data if h.get('dewpoint_fahrenheit') != 'N/A']
    
    return {
        'peak_heat_index': f"<strong>{max(all_temps)}°F</strong>" if all_temps else "N/A",
        'dewpoint_range': f"<strong>{min(all_dewpoints)}°F</strong> - <strong>{max(all_dewpoints)}°F</strong>" if all_dewpoints else "N/A",
        'uv_index': "6 (High)"  # This would come from weather API in real implementation
    }


def calculate_wind_summary(scored_data: List) -> dict:
    """Calculate wind summary from scored weather data."""
    morning_winds = [h.get('Wind') for h in scored_data if h.get('HourNum', 24) < 12 and h.get('Wind') != 'N/A']
    afternoon_winds = [h.get('Wind') for h in scored_data if h.get('HourNum', 0) >= 12 and h.get('Wind') != 'N/A']
    
    morning_avg = sum(morning_winds) / len(morning_winds) if morning_winds else 0
    afternoon_avg = sum(afternoon_winds) / len(afternoon_winds) if afternoon_winds else 0
    
    return {
        'morning': f"{morning_avg:.0f} mph (favorable)" if morning_avg < 10 else f"{morning_avg:.0f} mph (strong)",
        'afternoon': f"{afternoon_avg:.0f} mph (variable)",
        'direction': "SW (tailwind on usual route)"  # This would come from weather API
    }


def calculate_precip_summary(scored_data: List) -> dict:
    """Calculate precipitation summary from scored weather data."""
    today_precip = max([h.get('Precip', 0) for h in scored_data if h.get('Day') == 'today'], default=0)
    tomorrow_precip = max([h.get('Precip', 0) for h in scored_data if h.get('Day') == 'tomorrow'], default=0)
    
    return {
        'today': f"{today_precip}% chance" + (" (2-4 PM)" if today_precip > 0 else ""),
        'tomorrow': f"{tomorrow_precip}% chance all day", 
        'type': "Scattered light showers" if max(today_precip, tomorrow_precip) > 0 else "No precipitation expected"
    }


def extract_aqi_number(scored_data: List) -> Optional[int]:
    """
    Extract AQI number from scored data.
    
    Args:
        scored_data: List of scored weather hours
        
    Returns:
        AQI number or None if not available
    """
    for hour in scored_data:
        if 'aqi_value' in hour and hour['aqi_value'] != 'N/A':
            return int(hour['aqi_value'])
    
    return None


def get_aqi_restrictions(category: str) -> str:
    """Get AQI restrictions based on category."""
    restrictions = {
        'Good': 'No restrictions',
        'Moderate': 'Sensitive individuals may experience minor issues',
        'Unhealthy for Sensitive': 'Sensitive groups should limit outdoor activity',
        'Unhealthy': 'Everyone should limit outdoor activity',
        'Very Unhealthy': 'Avoid outdoor activity',
        'Hazardous': 'Emergency conditions - avoid all outdoor activity'
    }
    return restrictions.get(category, 'No information available')