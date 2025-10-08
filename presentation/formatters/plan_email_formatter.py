# -*- coding: utf-8 -*-
"""
Format and send complete training plans via email.
"""
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

def format_plan_for_email(card_data: dict, profile_data: dict, city: str) -> str:
    """
    Format the complete plan as a nicely structured email.
    """
    
    # Header
    html = f"""
    <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 25px; border-radius: 10px; margin-bottom: 20px; text-align: center;">
        <h1 style="margin: 0; font-size: 28px;">Your Complete Running Plan</h1>
        <p style="margin: 10px 0 0 0; font-size: 16px; opacity: 0.9;">Location: {city}</p>
    </div>
    """
    
    # Today's Plan Summary
    days_plan = card_data.get('days_plan', {})
    if days_plan and days_plan.get('content'):
        html += f"""
        <div style="background: linear-gradient(135deg, #E3F2FD, #BBDEFB); border: 2px solid #2196F3; border-radius: 10px; padding: 20px; margin-bottom: 20px;">
            <h2 style="color: #1976D2; margin-top: 0;">Today's Plan</h2>
            <div style="white-space: pre-wrap; line-height: 1.8; font-size: 14px;">
                {format_days_plan_content(days_plan.get('content', ''))}
            </div>
        </div>
        """
    
    # Training Program Overview
    if profile_data and profile_data.get('has_profile'):
        html += f"""
        <div style="background: #f8f9fa; border-left: 4px solid #007bff; border-radius: 8px; padding: 20px; margin-bottom: 20px;">
            <h2 style="color: #007bff; margin-top: 0;">Training Program</h2>
            <p style="margin: 5px 0;"><strong>Plan:</strong> {profile_data.get('plan', 'Not specified')}</p>
            <p style="margin: 5px 0;"><strong>Current Week:</strong> Week {profile_data.get('current_week', 1)} of {profile_data.get('total_weeks', 'N/A')}</p>
            <p style="margin: 5px 0;"><strong>Today's Workout:</strong> {profile_data.get('today_workout', 'Rest or recovery')}</p>
        </div>
        """
        
        # Full Weekly Schedule
        if profile_data.get('all_weeks_plan'):
            html += generate_weekly_schedule_html(profile_data)
    
    # Weather Forecast
    summary = card_data.get('summary', {})
    if summary:
        html += f"""
        <div style="background: linear-gradient(135deg, #E8F5E9, #C8E6C9); border: 2px solid #4CAF50; border-radius: 10px; padding: 20px; margin-bottom: 20px;">
            <h2 style="color: #2E7D32; margin-top: 0;">Best Running Conditions</h2>
            <p style="margin: 10px 0;"><strong>Best Time:</strong> {summary.get('best_time', {}).get('day', 'N/A')} {summary.get('best_time', {}).get('time', 'N/A')}</p>
            <p style="margin: 10px 0;"><strong>Score:</strong> {summary.get('best_time', {}).get('score', 'N/A')}/5.0</p>
            <p style="margin: 10px 0;"><strong>Why:</strong> {summary.get('best_time', {}).get('reason', 'Optimal conditions')}</p>
        </div>
        """
    
    # Today's Hourly Forecast
    today_data = card_data.get('today', [])
    if today_data:
        html += generate_hourly_forecast_html('Today', today_data)
    
    # Tomorrow's Hourly Forecast
    tomorrow_data = card_data.get('tomorrow', [])
    if tomorrow_data:
        html += generate_hourly_forecast_html('Tomorrow', tomorrow_data)
    
    # Wellness Components
    if profile_data:
        html += generate_wellness_section_html(profile_data)
    
    return html


def format_days_plan_content(content: str) -> str:
    """Format the day's plan content with better HTML structure."""
    lines = content.split('\n')
    formatted_lines = []
    
    for line in lines:
        line = line.strip()
        if not line:
            continue
            
        # Check for emoji-prefixed lines (main sections)
        if any(emoji in line[:5] for emoji in ['🏃', '💪', '🥗', '🧘', '🌤']):
            formatted_lines.append(f'<p style="margin: 12px 0; font-weight: bold; font-size: 15px;">{line}</p>')
        # Check for bullet points
        elif line.startswith('-') or line.startswith('•'):
            formatted_lines.append(f'<p style="margin: 5px 0 5px 20px; font-size: 14px;">{line}</p>')
        else:
            formatted_lines.append(f'<p style="margin: 8px 0; font-size: 14px;">{line}</p>')
    
    return '\n'.join(formatted_lines)


def generate_weekly_schedule_html(profile_data: dict) -> str:
    """Generate HTML for the complete weekly training schedule."""
    all_weeks = profile_data.get('all_weeks_plan', [])
    current_week = profile_data.get('current_week', 1)
    
    if not all_weeks:
        return ''
    
    html = '<div style="margin-bottom: 20px;"><h2 style="color: #333;">Complete Training Schedule</h2>'
    
    for week_data in all_weeks:
        week_num = week_data.get('week_number', 0)
        is_current = week_data.get('is_current', False)
        phase = week_data.get('phase', '')
        
        # Style current week differently
        bg_color = 'linear-gradient(135deg, #e3f2fd, #bbdefb)' if is_current else '#f8f9fa'
        border = '3px solid #2196F3' if is_current else '1px solid #ddd'
        
        html += f"""
        <div style="background: {bg_color}; border: {border}; border-radius: 8px; padding: 15px; margin-bottom: 15px;">
            <h3 style="color: #1976D2; margin-top: 0;">Week {week_num} - {phase}</h3>
            <table style="width: 100%; border-collapse: collapse;">
                <thead>
                    <tr style="background: rgba(0,0,0,0.05);">
                        <th style="padding: 8px; text-align: left; border: 1px solid #ddd;">Day</th>
                        <th style="padding: 8px; text-align: left; border: 1px solid #ddd;">Workout</th>
                        <th style="padding: 8px; text-align: center; border: 1px solid #ddd;">Status</th>
                    </tr>
                </thead>
                <tbody>
        """
        
        for day in week_data.get('weekly_plan', []):
            status = '✅' if day.get('completed') else ''
            html += f"""
                    <tr>
                        <td style="padding: 8px; border: 1px solid #ddd; font-weight: bold;">{day.get('day', '')}</td>
                        <td style="padding: 8px; border: 1px solid #ddd;">{day.get('workout', '')}</td>
                        <td style="padding: 8px; border: 1px solid #ddd; text-align: center;">{status}</td>
                    </tr>
            """
        
        html += """
                </tbody>
            </table>
        </div>
        """
    
    html += '</div>'
    return html


def generate_hourly_forecast_html(day_label: str, hours_data: list) -> str:
    """Generate HTML for hourly forecast."""
    if not hours_data:
        return ''
    
    html = f"""
    <div style="margin-bottom: 20px;">
        <h2 style="color: #333;">{day_label}'s Hourly Forecast</h2>
    """
    
    for hour in hours_data:
        score = hour.get('score', 0)
        bg_color = get_background_color(score)
        
        html += f"""
        <div style="background: {bg_color}; border-radius: 8px; padding: 12px; margin-bottom: 10px; border-left: 4px solid {get_border_color(score)};">
            <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px;">
                <strong style="font-size: 16px;">{hour.get('time', 'N/A')}</strong>
                <span style="background: {get_score_bg_color(score)}; color: white; padding: 4px 10px; border-radius: 12px; font-weight: bold;">{score}/5</span>
            </div>
            <p style="margin: 5px 0; font-size: 14px;">
                <strong>Temp:</strong> {hour.get('temp', 'N/A')}°F | 
                <strong>Wind:</strong> {hour.get('wind', 'N/A')}mph | 
                <strong>Humidity:</strong> {hour.get('humidity', 'N/A')}% | 
                <strong>Precip:</strong> {hour.get('precip', 'N/A')}%
            </p>
            <p style="margin: 8px 0; padding: 8px; background: rgba(33, 150, 243, 0.1); border-radius: 6px; font-size: 13px;">
                <strong>Conditions:</strong> {hour.get('forecast', 'N/A')}
            </p>
            <p style="margin: 8px 0; font-size: 13px;">
                {hour.get('recommendation', '')}
            </p>
        </div>
        """
    
    html += '</div>'
    return html


def generate_wellness_section_html(profile_data: dict) -> str:
    """Generate HTML for nutrition, strength, and mindfulness sections."""
    html = ''
    
    # Nutrition
    if profile_data.get('nutrition'):
        nutrition = profile_data['nutrition']
        html += f"""
        <div style="background: linear-gradient(135deg, #E8F5E9, #C8E6C9); border: 2px solid #4CAF50; border-radius: 8px; padding: 15px; margin-bottom: 15px;">
            <h3 style="color: #2E7D32; margin-top: 0;">Nutrition Plan</h3>
            <p style="margin: 8px 0;"><strong>Pre-run:</strong> {nutrition.get('pre_run', 'Not specified')}</p>
            <p style="margin: 8px 0;"><strong>During run:</strong> {nutrition.get('during', 'Not specified')}</p>
            <p style="margin: 8px 0;"><strong>Post-run:</strong> {nutrition.get('post_run', 'Not specified')}</p>
        </div>
        """
    
    # Strength Training
    if profile_data.get('strength_training'):
        strength = profile_data['strength_training']
        html += f"""
        <div style="background: linear-gradient(135deg, #FFF3E0, #FFE0B2); border: 2px solid #FF9800; border-radius: 8px; padding: 15px; margin-bottom: 15px;">
            <h3 style="color: #E65100; margin-top: 0;">Strength Training</h3>
            <p style="margin: 8px 0;"><strong>Schedule:</strong> {strength.get('schedule', 'Not specified')}</p>
            <p style="margin: 8px 0;"><strong>Focus:</strong> {strength.get('focus', 'Not specified')}</p>
            <p style="margin: 8px 0;"><strong>Exercises:</strong> {strength.get('exercises', 'Not specified')}</p>
            <p style="margin: 8px 0;"><strong>Duration:</strong> {strength.get('duration', 'Not specified')}</p>
        </div>
        """
    
    # Mindfulness
    if profile_data.get('mindfulness'):
        mindfulness = profile_data['mindfulness']
        html += f"""
        <div style="background: linear-gradient(135deg, #F3E5F5, #E1BEE7); border: 2px solid #9C27B0; border-radius: 8px; padding: 15px; margin-bottom: 15px;">
            <h3 style="color: #6A1B9A; margin-top: 0;">Mindfulness Practice</h3>
            <p style="margin: 8px 0;"><strong>Daily Practice:</strong> {mindfulness.get('practice', 'Not specified')}</p>
            <p style="margin: 8px 0;"><strong>Focus Areas:</strong> {mindfulness.get('focus', 'Not specified')}</p>
            <p style="margin: 8px 0;"><strong>Running Integration:</strong> {mindfulness.get('running', 'Not specified')}</p>
            <p style="margin: 8px 0;"><strong>Recovery:</strong> {mindfulness.get('recovery', 'Not specified')}</p>
        </div>
        """
    
    return html


def get_background_color(score: float) -> str:
    """Get background color based on score."""
    if score >= 4.5:
        return 'linear-gradient(135deg, #E8F5E9, #C8E6C9)'
    elif score >= 4.0:
        return 'linear-gradient(135deg, #F1F8E9, #DCEDC8)'
    elif score >= 3.5:
        return 'linear-gradient(135deg, #FFF8E1, #FFECB3)'
    elif score >= 3.0:
        return 'linear-gradient(135deg, #FFF3E0, #FFE0B2)'
    else:
        return 'linear-gradient(135deg, #FFEBEE, #FFCDD2)'


def get_border_color(score: float) -> str:
    """Get border color based on score."""
    if score >= 4.5:
        return '#2E7D32'
    elif score >= 4.0:
        return '#4CAF50'
    elif score >= 3.5:
        return '#8BC34A'
    elif score >= 3.0:
        return '#FF9800'
    else:
        return '#F44336'


def get_score_bg_color(score: float) -> str:
    """Get score badge background color."""
    if score >= 4.5:
        return '#2E7D32'
    elif score >= 4.0:
        return '#4CAF50'
    elif score >= 3.5:
        return '#8BC34A'
    elif score >= 3.0:
        return '#FF9800'
    else:
        return '#F44336'