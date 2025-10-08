# -*- coding: utf-8 -*-
"""
HTML Formatters Module - Complete Implementation
Handles ALL HTML generation for weather, plans, and mobile cards.
NO business logic - only formatting.
"""

import logging
import json
from datetime import datetime
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)


# ============================================================================
# Weather HTML Formatting
# ============================================================================

class WeatherHtmlFormatter:
    """Formats weather data for desktop HTML display."""
    
    def generate_forecast_html(self, scored_data: List[dict], city: str) -> str:
        """
        Generate compact HTML forecast for desktop view.
        
        Args:
            scored_data: List of scored weather hours from weather_processing
            city: City name for header
            
        Returns:
            HTML string for desktop display
        """
        if not scored_data:
            return f"<div style='color: red;'>No weather data available for {city}.</div>"

        # Header
        header_line = f"<h2 style='color: #333; margin-bottom: 5px;'>Running Forecast for {city}</h2>"
        monitor_line = "<div style='font-weight: bold; color: #FF6600; margin-bottom: 20px;'>🩺 Monitor your body's response and adjust as needed.</div>"
        html_parts = [header_line, monitor_line]
        
        for hour in scored_data:
            hour_html = self._render_hour_card(hour)
            html_parts.append(hour_html)

        return "".join(html_parts)
    
    def _render_hour_card(self, hour: dict) -> str:
        """Render a single hour card for desktop view."""
        # Extract date info
        clean_date_for_line = ""
        date_color = "#4169E1"
        
        try:
            day_category = hour.get('day_category', 'Date Unknown')
            if 'TOMORROW' in day_category.upper():
                date_color = "#9932CC"

            date_part = day_category.split('-')[1]
            day_of_week = date_part.split(', ')[1][:3]
            month_day = date_part.split(', ')[0]
            clean_date_for_line = f"{day_of_week}, {month_day}"
        except (IndexError, AttributeError):
            clean_date_for_line = ""

        # Extract data
        time_str = hour.get('Hour', 'N/A').replace(':00', '')
        temp = hour.get('Temp', 'N/A')
        dew_point = hour.get('dewpoint_fahrenheit', 'N/A')
        wind = hour.get('Wind', 'N/A')
        humidity = hour.get('Humidity', 'N/A')
        precip = hour.get('Precip', 'N/A')
        raw_score = hour.get('raw_score', 0.0)
        final_score = hour.get('final_score', 0)
        full_recommendation = hour.get('running_recommendation', 'No recommendation available.')
        forecast_str = hour.get('Forecast', 'N/A')
        solar_phase = hour.get('solar_phase', 'daylight')

        # Weather icon, color, emoji, status
        weather_icon = self._get_weather_icon(temp, forecast_str, solar_phase)
        score_color, score_bg = self._get_score_colors(final_score)
        score_emoji = self._get_score_emoji(raw_score)
        status_display = self._get_status_display(raw_score)
        
        # Weather details
        score_display = f"{score_emoji} {raw_score:.2f}/5"
        weather_details = (
            f"{weather_icon}<strong>{temp}°F</strong> | "
            f"DewPt <strong>{dew_point}°F</strong> | "
            f"💨{wind}mph | "
            f"💧{humidity}% | "
            f"🌧️{precip}% | "
            f"{status_display}"
        )
        
        weather_line_html = (
            f"<div style='display: flex; justify-content: space-between; align-items: center; font-weight: bold;'>"
            f"  <span style='color: {date_color};'>{clean_date_for_line} . {time_str}</span>"
            f"  <span style='color: {score_color};'>{score_display}</span>"
            f"</div>"
            f"<div style='margin-top: 6px; color: #555; font-size: 0.9em;'>{weather_details}</div>"
        )

        # Forecast conditions
        forecast_html = f"""
            <div style='margin-top: 10px; padding: 10px; background: rgba(33, 150, 243, 0.1); border-left: 4px solid #2196F3; border-radius: 6px; font-size: 0.95em;'>
                <strong>🌤️ Conditions:</strong> {forecast_str}
            </div>
        """

        # Recommendations
        recommendation_html = self._format_recommendations(full_recommendation)

        # Assemble card
        return (
            f"<div style='background: {score_bg}; border-left: 5px solid {score_color}; border-radius: 8px; "
            f"padding: 12px; margin: 10px 0; font-family: Arial, sans-serif; font-size: 15px;'>"
            f"  {weather_line_html}"
            f"  {forecast_html}"
            f"  {recommendation_html}"
            f"</div>"
        )
    
    def _get_weather_icon(self, temp, forecast: str, solar_phase: str) -> str:
        """Get weather icon based on conditions."""
        forecast_lower = forecast.lower()
        
        if temp != 'N/A' and temp >= 90:
            return '🌡️'
        elif 'thunder' in forecast_lower:
            return '⛈️'
        elif solar_phase == 'night':
            return '🌙'
        elif 'sunny' in forecast_lower or 'clear' in forecast_lower:
            return '☀️'
        elif 'partly' in forecast_lower:
            return '🌤️'
        elif 'cloudy' in forecast_lower:
            return '☁️'
        elif 'rain' in forecast_lower:
            return '🌧️'
        else:
            return '🌤️'
    
    def _get_score_colors(self, final_score: int) -> tuple:
        """Get score colors (text, background)."""
        colors = {
            5: ("#4CAF50", "#E8F5E8"),
            4: ("#8BC34A", "#F1F8E9"),
            3: ("#FF9800", "#FFF3E0"),
            2: ("#FF5722", "#FFF3E0"),
            1: ("#F44336", "#FFEBEE"),
            0: ("#9E9E9E", "#F5F5F5")
        }
        return colors.get(final_score, colors[0])
    
    def _get_score_emoji(self, raw_score: float) -> str:
        """Get emoji based on score."""
        if raw_score >= 4.5:
            return "🏃‍♂️🏃‍♀️🏃"
        elif raw_score >= 4.0:
            return "🏃‍♀️🏃‍♂️"
        elif raw_score >= 3.5:
            return "🏃‍♂️"
        elif raw_score >= 3.0:
            return "💪🏃‍♀️"
        elif raw_score >= 2.0:
            return "🔶"
        else:
            return "⛔️"
    
    def _get_status_display(self, raw_score: float) -> str:
        """Get status text based on score."""
        if raw_score >= 4.5:
            return "⭐ EXCELLENT"
        elif raw_score >= 4.0:
            return "🌟 FAVORABLE"
        elif raw_score >= 3.5:
            return "✨ DECENT"
        elif raw_score >= 3.0:
            return "🧡 MODERATE"
        elif raw_score >= 2.0:
            return "⛔ STRESSFUL"
        else:
            return "🚫 UNSAFE"
    
    def _format_recommendations(self, recommendation: str) -> str:
        """Format recommendation text as HTML list."""
        rec_points_html = ""
        if ": " in recommendation:
            parts = recommendation.split(": ", 1)
            rec_points = [f"<li>{point.strip()}</li>" for point in parts[1].split(" • ")]
            rec_points_html = f"<ul style='margin: 5px 0 0 20px; padding: 0;'>{''.join(rec_points)}</ul>"
        else:
            rec_points_html = f"<ul style='margin: 5px 0 0 20px; padding: 0;'><li>{recommendation}</li></ul>"
        
        return f"<div style='margin-top: 12px; font-size: 0.95em;'><strong>💡 Recommendations:</strong>{rec_points_html}</div>"


# ============================================================================
# Mobile Card Formatting
# ============================================================================

class MobileCardFormatter:
    """Formats weather and plan data for mobile card interface."""
    
    def generate_card_data(
        self,
        scored_data: List[dict],
        city: str,
        form_data: dict,
        profile_data: Optional[dict] = None
    ) -> dict:
        """
        Generate structured data for mobile card interface.
        
        Args:
            scored_data: List of scored weather hours
            city: City name
            form_data: Form submission data
            profile_data: Optional user profile data
            
        Returns:
            Dict with structured card data for JavaScript
        """
        # Split today/tomorrow
        today_hours = [h for h in scored_data if h.get('Day') == 'today']
        tomorrow_hours = [h for h in scored_data if h.get('Day') == 'tomorrow']
        
        # Calculate summary stats
        all_hours = today_hours + tomorrow_hours
        best_hours = len([h for h in all_hours if h.get('raw_score', 0) >= 4.0])
        avg_score = sum(h.get('raw_score', 0) for h in all_hours) / len(all_hours) if all_hours else 0
        avg_temp = sum(h.get('Temp', 0) for h in all_hours if h.get('Temp') != 'N/A') / len(all_hours) if all_hours else 0
        
        # Build card data
        return {
            'location': city,
            'date': datetime.now().strftime("%b %d, %Y"),
            'summary': {
                'best_hours': best_hours,
                'avg_score': round(avg_score, 1),
                'avg_temp': round(avg_temp),
                'air_quality': self._get_aqi_summary(all_hours)
            },
            'today': self._format_hours_for_cards(today_hours),
            'tomorrow': self._format_hours_for_cards(tomorrow_hours),
            'profile': self._format_profile_data(profile_data, form_data) if profile_data else {},
            'details': {
                'heat_stress': self._calculate_heat_stress_summary(all_hours),
                'wind': self._calculate_wind_summary(all_hours),
                'precipitation': self._calculate_precip_summary(today_hours, tomorrow_hours)
            }
        }
    
    def generate_card_html(self, card_data: dict) -> str:
        """
        Generate complete mobile card HTML.
        
        Args:
            card_data: Structured data from generate_card_data()
            
        Returns:
            Complete HTML for mobile card interface
        """
        location = card_data.get('location', 'Unknown')
        date_str = card_data.get('date', '')
        
        # Count visible cards
        visible_cards = self._get_visible_cards(card_data)
        card_count = len(visible_cards)
        
        # Serialize card data for JavaScript
        card_data_json = json.dumps(card_data)
        
        return f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Running Forecast Cards</title>
    <link rel="stylesheet" href="/static/mobile-cards.css">
</head>
<body>
    <div class="app-container">
        <div class="header">
            <h1>🏃‍♂️ Running Forecast</h1>
            <div class="location-info">
                <span>📍 {location}</span>
                <span>📅 {date_str}</span>
            </div>
        </div>
        
        <div class="card-controls">
            <div class="section-selector"></div>
            <div class="sequence-controls">
                <div class="sequence-info">Card <span id="current-card">1</span> of <span id="total-cards">{card_count}</span></div>
                <div class="control-buttons">
                    <button class="hide-btn" onclick="toggleCardVisibility()">🙈 Hide</button>
                    <button class="reorder-btn" onclick="openReorderModal()">🔄 Reorder</button>
                </div>
            </div>
        </div>
        
        <div class="card-container" id="card-container"></div>
        
        <div class="navigation">
            <button class="nav-btn" id="prev-btn" onclick="previousCard()">◀️</button>
            <button class="nav-btn" id="next-btn" onclick="nextCard()">▶️</button>
        </div>
    </div>
    
    <div class="reorder-modal" id="reorder-modal">
        <div class="reorder-content">
            <h3>🗂️ Manage Cards</h3>
            <p style="font-size: 12px; color: #666; margin-bottom: 15px;">Drag to reorder, click to hide/show:</p>
            <div id="reorder-list"></div>
            <div style="display: flex; gap: 10px; margin-top: 20px;">
                <button onclick="applyReorder()" style="flex: 1; padding: 10px; background: #4CAF50; color: white; border: none; border-radius: 8px;">Apply Changes</button>
                <button onclick="closeReorderModal()" style="flex: 1; padding: 10px; background: #999; color: white; border: none; border-radius: 8px;">Cancel</button>
            </div>
        </div>
    </div>

    <div class="touch-indicator">Swipe or use arrows to navigate • Tap controls to customize</div>
    
    <script>
        window.cardData = {card_data_json};
    </script>
    <script src="/static/mobile-cards.js"></script>
</body>
</html>
"""
    
    def _format_hours_for_cards(self, hours: List[dict]) -> List[dict]:
        """Format weather hours for mobile cards."""
        return [
            {
                'time': h.get('Hour', 'N/A'),
                'temp': h.get('Temp', 'N/A'),
                'score': h.get('raw_score', 0),
                'recommendation': self._extract_main_reason(h.get('running_recommendation', '')),
                'details': {
                    'wind': h.get('Wind', 'N/A'),
                    'humidity': h.get('Humidity', 'N/A'),
                    'precip': h.get('Precip', 'N/A'),
                    'dewpoint': h.get('dewpoint_fahrenheit', 'N/A'),
                    'forecast': h.get('Forecast', 'N/A')
                }
            }
            for h in hours
        ]
    
    def _format_profile_data(self, profile_data: dict, form_data: dict) -> dict:
        """Format user profile data for cards."""
        return {
            'has_profile': True,
            'nutrition': form_data.get('show_nutrition', ['no'])[0] == 'yes',
            'strength_training': form_data.get('strength_training', ['no'])[0] == 'yes',
            'mindfulness': form_data.get('mindfulness_plan', ['no'])[0] == 'yes'
        }
    
    def _get_visible_cards(self, card_data: dict) -> list:
        """Determine which cards should be visible."""
        visible = ['summary']
        
        if card_data.get('profile', {}).get('has_profile'):
            visible.append('profile')
        
        if self._needs_nutrition_card(card_data):
            visible.append('nutrition')
        
        if card_data.get('today'):
            visible.append('today')
        
        if card_data.get('tomorrow'):
            visible.append('tomorrow')
        
        visible.append('details')
        
        return visible
    
    def _needs_nutrition_card(self, card_data: dict) -> bool:
        """Check if nutrition card is needed."""
        profile = card_data.get('profile', {})
        return (profile.get('has_profile') and 
                (profile.get('nutrition') or 
                 profile.get('strength_training') or 
                 profile.get('mindfulness')))
    
    def _get_aqi_summary(self, hours: List[dict]) -> str:
        """Get air quality summary."""
        # Extract AQI from any hour that has it
        for hour in hours:
            aqi_cat = hour.get('aqi_category')
            if aqi_cat and aqi_cat != 'Unknown':
                return aqi_cat
        return 'Unknown'
    
    def _extract_main_reason(self, recommendation: str) -> str:
        """Extract main reason from recommendation."""
        if ': ' in recommendation:
            parts = recommendation.split(': ', 1)
            if len(parts) > 1:
                detail_parts = parts[1].split(' • ')
                filtered = [p.strip() for p in detail_parts 
                           if 'comfortable temperature' not in p.lower() and
                              'good conditions' not in p.lower() and
                              'excellent conditions' not in p.lower()]
                if filtered:
                    first = filtered[0]
                    return first[:100] + '...' if len(first) > 100 else first
                return detail_parts[0][:100]
        return recommendation[:100] + '...' if len(recommendation) > 100 else recommendation
    
    def _calculate_heat_stress_summary(self, hours: List[dict]) -> dict:
        """Calculate heat stress summary."""
        all_temps = [h.get('Temp') for h in hours if h.get('Temp') != 'N/A']
        all_dewpoints = [h.get('dewpoint_fahrenheit') for h in hours if h.get('dewpoint_fahrenheit') != 'N/A']
        
        return {
            'peak_heat_index': f"<strong>{max(all_temps)}°F</strong>" if all_temps else "N/A",
            'dewpoint_range': f"<strong>{min(all_dewpoints)}°F</strong> - <strong>{max(all_dewpoints)}°F</strong>" if all_dewpoints else "N/A",
            'uv_index': "6 (High)"
        }
    
    def _calculate_wind_summary(self, hours: List[dict]) -> dict:
        """Calculate wind summary."""
        morning_winds = [h.get('Wind') for h in hours if h.get('HourNum', 24) < 12 and h.get('Wind') != 'N/A']
        afternoon_winds = [h.get('Wind') for h in hours if h.get('HourNum', 0) >= 12 and h.get('Wind') != 'N/A']
        
        morning_avg = sum(morning_winds) / len(morning_winds) if morning_winds else 0
        afternoon_avg = sum(afternoon_winds) / len(afternoon_winds) if afternoon_winds else 0
        
        return {
            'morning': f"{morning_avg:.0f} mph (favorable)" if morning_avg < 10 else f"{morning_avg:.0f} mph (strong)",
            'afternoon': f"{afternoon_avg:.0f} mph (variable)",
            'direction': "SW (tailwind on usual route)"
        }
    
    def _calculate_precip_summary(self, today: List[dict], tomorrow: List[dict]) -> dict:
        """Calculate precipitation summary."""
        today_precip = max([h.get('Precip', 0) for h in today], default=0)
        tomorrow_precip = max([h.get('Precip', 0) for h in tomorrow], default=0)
        
        return {
            'today': f"{today_precip}% chance" + (" (2-4 PM)" if today_precip > 0 else ""),
            'tomorrow': f"{tomorrow_precip}% chance all day",
            'type': "Scattered light showers" if max(today_precip, tomorrow_precip) > 0 else "No precipitation expected"
        }


# ============================================================================
# Plan HTML Formatting
# ============================================================================

class PlanHtmlFormatter:
    """Formats training plans from unified_pipeline for HTML display."""
    
    def format_for_mobile(self, pipeline_response, session_id: str, form_data: dict = None) -> str:
        """
        Format unified_pipeline response for mobile display.
        
        Args:
            pipeline_response: Response from unified_pipeline.process_request()
            session_id: Session ID for confirmation tracking
            form_data: Optional form data for confirmation check
            
        Returns:
            Mobile-optimized HTML
        """
        from unified_pipeline import ResponseType
        
        if pipeline_response.response_type == ResponseType.REFERRAL_ONLY:
            return self._format_referral_mobile(pipeline_response)
        
        plan_data = pipeline_response.plan_data
        if not plan_data:
            return f"<div style='padding: 20px;'>{pipeline_response.content}</div>"
        
        html_parts = []
        
        # Plan overview
        html_parts.append(f"""
        <div style="background: linear-gradient(135deg, #E3F2FD, #BBDEFB); padding: 20px; border-radius: 15px; margin: 15px; border: 3px solid #2196F3;">
            <h2 style="color: #1976D2; margin-top: 0; text-align: center;">Your Training Plan</h2>
            <p style="text-align: center;">{plan_data.overall_guidance[:200]}...</p>
        </div>
        """)
        
        # Weekly plans (first 4 weeks for mobile)
        html_parts.append('<div style="margin: 10px;">')
        for week in plan_data.weeks[:4]:
            week_num = week.get('week_number', 0)
            total_miles = week.get('total_mileage', 0)
            focus = week.get('focus', 'Training')
            workouts = week.get('workouts', [])
            
            html_parts.append(f"""
            <div style="background: linear-gradient(135deg, #E8F5E9, #C8E6C9); padding: 15px; margin: 10px 0; border-radius: 10px; border: 2px solid #4CAF50;">
                <h3 style="color: #2E7D32; margin: 0 0 10px 0;">Week {week_num} - {focus}</h3>
                <p style="font-size: 14px; color: #1976D2;"><strong>Total:</strong> {total_miles} miles</p>
                
                <div style="margin-top: 10px;">""")
            
            # Show daily workouts
            for workout in workouts:
                day = workout.get('day', 'Unknown')
                workout_type = workout.get('type', 'run')
                distance = workout.get('distance', 0)
                pace = workout.get('pace', '')
                notes = workout.get('notes', '')
                
                if workout_type == 'rest':
                    workout_display = "REST DAY"
                    color = "#FF9800"
                else:
                    workout_display = f"{distance} miles"
                    if pace:
                        workout_display += f" at {pace}"
                    color = "#2196F3"
                
                html_parts.append(f"""
                    <div style="background: white; padding: 8px; margin: 5px 0; border-radius: 5px; border-left: 3px solid {color};">
                        <div style="font-weight: bold; color: {color};">{day}</div>
                        <div style="font-size: 13px;">{workout_display}</div>
                        {f'<div style="font-size: 11px; color: #666;">{notes}</div>' if notes else ''}
                    </div>
                """)
            
            html_parts.append("""
                </div>
            </div>
            """)
        html_parts.append('</div>')
        
        # Confirmation button (if not confirmed)
        if form_data and not self._is_confirmed(form_data):
            html_parts.append(self._add_confirmation_button(session_id))
        
        return ''.join(html_parts)
    
    def format_for_desktop(self, pipeline_response) -> str:
        """
        Format unified_pipeline response for desktop display.
        
        Args:
            pipeline_response: Response from unified_pipeline.process_request()
            
        Returns:
            Desktop HTML (markdown-style content from pipeline)
        """
        # Desktop uses the content directly from pipeline (already formatted)
        return pipeline_response.content
    
    def _format_referral_mobile(self, pipeline_response) -> str:
        """Format medical referral for mobile."""
        return f"""
        <div style="background: linear-gradient(135deg, #FFEBEE, #FFCDD2); padding: 20px; margin: 15px; border-radius: 15px; border: 3px solid #F44336;">
            <h2 style="color: #C62828; text-align: center;">Medical Clearance Required</h2>
            <div style="background: white; padding: 15px; border-radius: 10px; margin-top: 15px;">
                {pipeline_response.content}
            </div>
        </div>
        """
    
    def _is_confirmed(self, form_data: dict) -> bool:
        """Check if plan is already confirmed."""
        confirmed = form_data.get('confirm_plan', ['false'])[0]
        return confirmed == 'true'
    
    def _add_confirmation_button(self, session_id: str) -> str:
        """Generate confirmation button HTML."""
        return f"""
        <div style="background: #FFF3E0; padding: 20px; margin: 15px; border-radius: 15px;">
            <form method="post">
                <input type="hidden" name="confirm_plan" value="true">
                <input type="hidden" name="session_id" value="{session_id}">
                <input type="hidden" name="user_type" value="new">
                <input type="hidden" name="action" value="confirm_plan">
                <button type="submit" style="width: 100%; padding: 15px; background: #4CAF50; color: white; border: none; border-radius: 10px; font-size: 16px; font-weight: bold;">
                    Confirm & Save Plan
                </button>
            </form>
        </div>
        """


# ============================================================================
# Global Formatter Instances
# ============================================================================

weather_html_formatter = WeatherHtmlFormatter()
mobile_card_formatter = MobileCardFormatter()
plan_html_formatter = PlanHtmlFormatter()


# ============================================================================
# Convenience Functions (for backward compatibility)
# ============================================================================

def generate_compact_html_analysis(scored_data: List[dict], city: str) -> str:
    """Legacy function - delegates to WeatherHtmlFormatter."""
    return weather_html_formatter.generate_forecast_html(scored_data, city)


def generate_enhanced_card_data(scored_data: List[dict], city: str, form_data: dict, profile_data: dict = None) -> dict:
    """Legacy function - delegates to MobileCardFormatter."""
    return mobile_card_formatter.generate_card_data(scored_data, city, form_data, profile_data)


def generate_mobile_card_html(card_data: dict) -> str:
    """Legacy function - delegates to MobileCardFormatter."""
    return mobile_card_formatter.generate_card_html(card_data)


# ============================================================================
# Utility Functions
# ============================================================================

def extract_main_reason(recommendation: str) -> str:
    """Extract the main reason from a recommendation string."""
    if ': ' in recommendation:
        parts = recommendation.split(': ', 1)
        if len(parts) > 1:
            detail_parts = parts[1].split(' • ')
            
            filtered_parts = []
            for part in detail_parts:
                part_lower = part.strip().lower()
                if ('comfortable temperature' not in part_lower and
                    'good to excellent conditions' not in part_lower and
                    'excellent conditions' not in part_lower):
                    filtered_parts.append(part.strip())
            
            if filtered_parts and filtered_parts[0]:
                first_reason = filtered_parts[0]
                return first_reason[:100] + '...' if len(first_reason) > 100 else first_reason
            
            first_reason = detail_parts[0].strip()
            return first_reason[:100] + '...' if len(first_reason) > 100 else first_reason
    
    return recommendation[:100] + '...' if len(recommendation) > 100 else recommendation


def get_score_text(score: float) -> str:
    """Convert numeric score to text description."""
    if score >= 4.5:
        return "Perfect"
    elif score >= 4.0:
        return "Great"
    elif score >= 3.5:
        return "Moderate"
    elif score >= 3.0:
        return "Manageable"
    elif score >= 2.0:
        return "Poor"
    else:
        return "Avoid"