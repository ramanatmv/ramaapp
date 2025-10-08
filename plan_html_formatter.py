# -*- coding: utf-8 -*-
"""
Plan HTML Formatter - Renders training plans and wellness content as HTML
"""

import logging
from typing import Dict, Optional

logger = logging.getLogger(__name__)


class PlanHTMLFormatter:
    """Formats training plans for display"""
    
    def format_for_mobile(
        self,
        pipeline_response,
        session_id: str,
        form_data: dict
    ) -> str:
        """Format plan for mobile display"""
        
        try:
            # Extract components
            plan_data = pipeline_response.plan_data
            wellness_data = pipeline_response.wellness_data
            content = pipeline_response.content
            response_type = pipeline_response.response_type
            
            logger.info(f"Formatting plan: type={response_type}, has_plan={plan_data is not None}, has_wellness={wellness_data is not None}")
            
            # Build HTML
            html = self._mobile_header()
            # Add plan summary with goal and criteria
            html += self._plan_summary_html(pipeline_response, form_data)
            
            # Add plan content based on type
            if hasattr(response_type, 'value'):
                response_type_str = response_type.value
            else:
                response_type_str = str(response_type)
            
            if response_type_str == 'referral_only':
                html += self._format_referral(content)
            elif response_type_str == 'modified_plan':
                html += self._format_modified_plan_notice(pipeline_response)
                html += self._format_training_plan(plan_data, wellness_data)
                html += self._format_wellness_content(wellness_data)
            else:  # full_plan
                html += self._format_training_plan(plan_data, wellness_data)
                html += self._format_wellness_content(wellness_data)
            
            # Add confirmation button for mobile
            html += self._mobile_confirmation_button(session_id)
            html += self._mobile_footer()
            
            return html
            
        except Exception as e:
            logger.error(f"Error formatting mobile plan: {e}", exc_info=True)
            return f"<div style='padding: 20px;'><h2>Error</h2><p>Unable to format plan: {str(e)}</p></div>"
    
    def format_for_desktop(self, pipeline_response, form_data: dict | None = None) -> str:
        """Format plan for desktop display"""
        
        try:
            plan_data = pipeline_response.plan_data
            wellness_data = pipeline_response.wellness_data
            
            html = self._desktop_header()
            html += self._plan_summary_html(pipeline_response, form_data or {})
            html += self._format_training_plan(plan_data, wellness_data)
            html += self._format_wellness_content(wellness_data)
            html += self._desktop_footer()
            
            return html
            
        except Exception as e:
            logger.error(f"Error formatting desktop plan: {e}", exc_info=True)
            return f"<div><h2>Error</h2><p>{str(e)}</p></div>"
    
    def _mobile_header(self) -> str:
        """Mobile HTML header"""
        return """
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Your Training Plan</title>
    <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css" rel="stylesheet">
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { 
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            padding: 20px;
            line-height: 1.6;
            color: #333;
        }
        .container { 
            max-width: 800px; 
            margin: 0 auto; 
            background: white;
            border-radius: 15px;
            padding: 30px;
            box-shadow: 0 10px 40px rgba(0,0,0,0.2);
        }
        h1 { color: #667eea; margin-bottom: 10px; font-size: 28px; }
        h2 { 
            color: #764ba2; 
            margin: 30px 0 15px 0; 
            border-bottom: 3px solid #667eea; 
            padding-bottom: 10px;
            font-size: 24px;
        }
        h3 { color: #667eea; margin: 20px 0 10px 0; font-size: 20px; }
        h4 { color: #764ba2; margin: 15px 0 8px 0; font-size: 16px; }
        
        .week { 
            background: #f8f9fa;
            border-left: 4px solid #667eea;
            padding: 20px;
            margin: 20px 0;
            border-radius: 8px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }
        .week-header {
            background: linear-gradient(135deg, #667eea, #764ba2);
            color: white;
            padding: 12px 15px;
            border-radius: 6px;
            margin-bottom: 15px;
        }
        .week-stats {
            display: flex;
            gap: 20px;
            margin-top: 8px;
            font-size: 14px;
        }
        
        .workout { 
            margin: 12px 0;
            padding: 15px;
            background: white;
            border-radius: 8px;
            border-left: 4px solid #764ba2;
            box-shadow: 0 1px 3px rgba(0,0,0,0.1);
        }
        .workout-day { 
            font-weight: bold; 
            color: #667eea; 
            font-size: 16px;
            margin-bottom: 8px;
        }
        .workout-main {
            display: flex;
            flex-wrap: wrap;
            gap: 15px;
            margin: 10px 0;
            padding: 10px;
            background: #f8f9fa;
            border-radius: 6px;
        }
        .workout-metric {
            display: flex;
            align-items: center;
            gap: 5px;
            font-size: 14px;
        }
        .workout-metric i {
            color: #764ba2;
            font-size: 14px;
        }
        .workout-notes { 
            margin-top: 10px;
            padding: 10px;
            background: #e8f4f8;
            border-radius: 6px;
            font-size: 14px;
            color: #555;
            line-height: 1.5;
        }
        .rest-day {
            background: linear-gradient(135deg, #e8f5e9, #c8e6c9);
            border-left-color: #4caf50;
        }
        
        .guidance { 
            background: #e3f2fd;
            padding: 20px;
            border-radius: 8px;
            margin: 20px 0;
            border-left: 4px solid #2196F3;
            line-height: 1.6;
        }
        
        .wellness-day {
            margin-top: 15px;
            padding: 15px;
            background: #f1f8e9;
            border-radius: 8px;
            border-left: 3px solid #8bc34a;
        }
        .wellness-day h4 {
            color: #558b2f;
            margin: 0 0 10px 0;
        }
        .wellness-item {
            background: white;
            padding: 10px;
            border-radius: 6px;
            margin: 8px 0;
        }
        .wellness-item strong {
            color: #558b2f;
        }
        
        .wellness-section {
            background: linear-gradient(135deg, #f1f8e9, #dcedc8);
            padding: 25px;
            border-radius: 12px;
            margin: 25px 0;
            border-left: 5px solid #8BC34A;
            box-shadow: 0 3px 6px rgba(0,0,0,0.1);
        }
        .wellness-section h3 {
            color: #558b2f;
            margin-top: 0;
            display: flex;
            align-items: center;
            gap: 10px;
        }
        
        .safety-notes {
            background: #fff3e0;
            padding: 20px;
            border-radius: 8px;
            margin: 20px 0;
            border-left: 4px solid #ff9800;
        }
        .safety-notes ul {
            margin: 10px 0 0 20px;
        }
        .safety-notes li {
            margin: 8px 0;
            color: #e65100;
        }
        
        .confirm-btn {
            width: 100%;
            padding: 18px;
            background: linear-gradient(135deg, #667eea, #764ba2);
            color: white;
            border: none;
            border-radius: 10px;
            font-size: 18px;
            font-weight: bold;
            cursor: pointer;
            margin-top: 30px;
            transition: all 0.3s ease;
        }
        .confirm-btn:hover { 
            opacity: 0.9; 
            transform: translateY(-2px);
            box-shadow: 0 4px 12px rgba(102, 126, 234, 0.4);
        }
        
        @media (max-width: 600px) {
            .container { padding: 15px; }
            h1 { font-size: 24px; }
            h2 { font-size: 20px; }
            .workout-main { flex-direction: column; gap: 8px; }
        }
    </style>
</head>
<body>
<div class="container">
"""
    
    def _format_training_plan(self, plan_data, wellness_data=None) -> str:
        """Format with detailed workout specifications and integrated wellness"""
        
        if not plan_data or not hasattr(plan_data, 'weeks'):
            return "<p><em>No training plan data available</em></p>"
        
        html = "<h1><i class='fas fa-running'></i> Your Integrated Training Plan</h1>"
        
        # Marathon daily-text mode: weeks empty but overall_guidance contains day-by-day entries
        if hasattr(plan_data, 'weeks') and isinstance(plan_data.weeks, list) and len(plan_data.weeks) == 0 \
            and getattr(plan_data, 'overall_guidance', None):
            html += self._format_daily_text_content(plan_data.overall_guidance)
            return html

        # Overall guidance (JSON weekly mode)
        if hasattr(plan_data, 'overall_guidance') and plan_data.overall_guidance:
            html += f"<div class='guidance'><strong><i class='fas fa-lightbulb'></i> Training Philosophy:</strong><br>{plan_data.overall_guidance}</div>"

        # Weekly breakdown
        html += "<h2>Daily Training Schedule</h2>"
        
        for week in plan_data.weeks:
            week_num = week.get('week_number', 0)
            total_miles = week.get('total_mileage', 0)
            focus = week.get('focus', 'Training')
            
            html += f"""
            <div class='week'>
                <div class='week-header'>
                    <h3 style='color: white; margin: 0;'>Week {week_num}: {focus}</h3>
                    <div class='week-stats'>
                        <span><i class='fas fa-road'></i> {total_miles} miles total</span>
                    </div>
                </div>
            """
            
            for workout in week.get('workouts', []):
                day = workout.get('day', 'Day')
                workout_type = workout.get('type', 'workout')
                distance = workout.get('distance', 0)
                notes = workout.get('notes', '')
                
                # Generate missing fields based on workout type and context
                pace = self._get_pace_for_workout_type(workout_type, workout)
                effort = self._get_effort_for_workout_type(workout_type, workout)
                heart_rate = self._get_heart_rate_for_workout_type(workout_type, workout)
                location = workout.get('location', 'Flexible')
                progression = workout.get('progression', f"Week {week_num} progression")
                
                # Get wellness coordination for this day
                wellness_day = self._get_wellness_for_day(day, wellness_data)
                
                if workout_type == 'rest':
                    html += f"""
                    <div class='workout rest-day'>
                        <div class='workout-day'><i class='fas fa-bed'></i> {day}: Rest & Recovery</div>
                        <div class='workout-notes'>{notes}</div>
                        
                        {wellness_day}
                    </div>
                    """
                else:
                    # Get detailed structure with smart fallback
                    structure = workout.get('structure', '')
                    
                    # Generate smart structure if missing, too short, or nonsensical
                    needs_smart_structure = (
                        not structure or 
                        len(structure.strip()) < 10 or
                        self._is_structure_nonsensical(structure, distance)
                    )
                    
                    if needs_smart_structure:
                        structure = self._generate_smart_structure(workout_type, distance, pace)
                    
                    # These variables are already set above using helper methods
                    # effort = workout.get('effort', 'N/A')  # OLD - use helper method result
                    # heart_rate = workout.get('heart_rate_zone', 'N/A')  # OLD - use helper method result
                    
                    html += f"""
                    <div class='workout'>
                        <div class='workout-day'>
                            <i class='fas fa-running'></i> {day}: {workout_type.replace('_', ' ').title()}
                        </div>
                        
                        <div class='workout-main' style='background: #e3f2fd; padding: 15px; margin: 10px 0; border-radius: 8px; border-left: 4px solid #2196F3;'>
                            <div style='font-size: 16px; font-weight: 600; color: #1976D2; margin-bottom: 8px;'>
                                <i class='fas fa-route'></i> Workout Structure:
                            </div>
                            <div style='font-family: monospace; font-size: 15px; color: #333; line-height: 1.8;'>
                                {structure}
                            </div>
                        </div>
                        
                        <div class='workout-main'>
                            <div class='workout-metric'>
                                <i class='fas fa-ruler-horizontal'></i>
                                <strong>Total Distance:</strong> {distance} miles
                            </div>
                            <div class='workout-metric'>
                                <i class='fas fa-tachometer-alt'></i>
                                <strong>Target Pace:</strong> {pace}
                            </div>
                            <div class='workout-metric'>
                                <i class='fas fa-heartbeat'></i>
                                <strong>Effort:</strong> {effort}
                            </div>
                            <div class='workout-metric'>
                                <i class='fas fa-chart-line'></i>
                                <strong>HR Zone:</strong> {heart_rate}
                            </div>
                        </div>
                        
                        <div class='workout-notes' style='background: #fff3e0; border-left: 3px solid #ff9800;'>
                            <i class='fas fa-graduation-cap'></i> <strong>Science:</strong> {notes}
                        </div>
                        
                        {wellness_day}
                    </div>
                    """
            
            html += "</div>"  # Close week div
        
        # Safety notes
        if hasattr(plan_data, 'safety_notes') and plan_data.safety_notes:
            html += "<div class='safety-notes'>"
            html += "<h3><i class='fas fa-shield-alt'></i> Important Safety Guidelines</h3><ul>"
            for note in plan_data.safety_notes:
                html += f"<li><strong>{note}</strong></li>"
            html += "</ul></div>"
        
        return html

    def _format_daily_text_content(self, text: str) -> str:
        """Render preformatted day-by-day marathon text into styled HTML cards."""
        if not text:
            return ""

        # Split into day entries by lines starting with **Week
        import re
        entries = re.split(r"\n(?=\*\*Week\s+\d+\s+–\s+)", text.strip())
        cards = []
        for entry in entries:
            if not entry.strip():
                continue
            # Basic markdown replacements for bold and line breaks
            html_entry = entry
            html_entry = re.sub(r"\*\*(.*?)\*\*", r"<strong>\g<1></strong>", html_entry)
            html_entry = html_entry.replace("  \n", "<br>")  # handle two-space line breaks
            html_entry = html_entry.replace("\n\n", "<br><br>").replace("\n", "<br>")
            cards.append(f"""
            <div class='workout' style='margin:12px 0;'>
                <div class='workout-main' style='background:#f8f9fa;padding:12px;border-radius:8px;'>
                    {html_entry}
                </div>
            </div>
            """)

        if not cards:
            # Fallback: show as pre block
            safe = text.replace("<", "&lt;").replace(">", "&gt;")
            return f"<pre style='white-space:pre-wrap;background:#f8f9fa;padding:12px;border-radius:8px;'>{safe}</pre>"

        return "<h2>Daily Training Schedule</h2>" + "".join(cards)
    
    def _is_structure_nonsensical(self, structure: str, total_distance: float) -> bool:
        """Check if structure is nonsensical compared to total distance"""
        import re
        
        try:
            total_distance = float(total_distance)
        except (ValueError, TypeError):
            return True  # If distance is invalid, structure is probably nonsensical
        
        # Extract distance mentions from structure
        distance_pattern = r'(\d+\.?\d*)\s*mi'
        distances_in_structure = re.findall(distance_pattern, structure.lower())
        
        if not distances_in_structure:
            # No distances mentioned - could be okay for some workout types
            return False
        
        # Check if any mentioned distance is much smaller than total
        structure_distances = [float(d) for d in distances_in_structure]
        max_structure_distance = max(structure_distances)
        
        # If the largest distance mentioned is less than 50% of total, it's probably wrong
        if max_structure_distance < (total_distance * 0.5):
            return True
        
        # If structure mentions "continuous" but distance is much smaller than total
        if "continuous" in structure.lower() and max_structure_distance < (total_distance * 0.8):
            return True
        
        return False
    
    def _generate_smart_structure(self, workout_type: str, distance: float, pace: str) -> str:
        """Generate intelligent workout structure based on type and distance"""
        
        try:
            distance = float(distance)
        except (ValueError, TypeError):
            distance = 0.0
        
        if workout_type.lower() in ['easy', 'base']:
            if distance <= 3:
                return f"Easy run: {distance} miles at conversational pace"
            elif distance <= 6:
                return f"Easy run: {distance} miles\n• Start relaxed\n• Maintain conversational effort\n• Focus on form"
            else:
                return f"Easy run: {distance} miles\n• First mile: gentle warmup\n• Miles 2-{int(distance-1)}: comfortable rhythm\n• Final mile: relaxed finish"
        
        elif workout_type.lower() in ['long', 'long_run']:
            if distance <= 5:
                return f"Short long run: {distance} miles\n• Miles 1-2: easy warmup\n• Miles 3-{int(distance)}: steady aerobic pace"
            elif distance <= 10:
                return f"Long run: {distance} miles\n• Mile 1: easy warmup\n• Miles 2-3: gradual buildup\n• Miles 4-{int(distance-1)}: steady long run pace\n• Final mile: strong finish"
            else:
                mid_point = int(distance / 2)
                return f"Long run: {distance} miles\n• Miles 1-2: easy warmup\n• Miles 3-{mid_point}: build to long run pace\n• Miles {mid_point+1}-{int(distance-1)}: steady rhythm\n• Final mile: controlled finish"
        
        elif workout_type.lower() in ['tempo', 'threshold']:
            warmup = max(1, int(distance * 0.2))
            tempo = int(distance * 0.6)
            cooldown = distance - warmup - tempo
            return f"Tempo run: {distance} miles\n• {warmup} mile warmup\n• {tempo} miles at tempo pace ({pace})\n• {cooldown:.1f} mile cooldown"
        
        elif workout_type.lower() in ['interval', 'speed']:
            warmup = max(1, int(distance * 0.25))
            cooldown = max(1, int(distance * 0.25))
            work = distance - warmup - cooldown
            return f"Interval workout: {distance} miles\n• {warmup} mile warmup\n• {work:.1f} miles of intervals\n• {cooldown} mile cooldown\n• Target pace: {pace}"
        
        elif workout_type.lower() in ['recovery', 'shake']:
            return f"Recovery run: {distance} miles\n• Very easy pace\n• Focus on leg turnover\n• Should feel refreshing"
        
        else:
            # Generic fallback
            return f"Run: {distance} miles\n• Pace: {pace}\n• Maintain steady effort throughout"

    def _get_wellness_for_day(self, day: str, wellness_data) -> str:
        """Generate wellness coordination section for a specific day"""
        
        # Check if wellness_data has daily_coordination structure
        if wellness_data and hasattr(wellness_data, 'daily_coordination'):
            day_wellness = wellness_data.daily_coordination.get(day, {})
            if day_wellness:
                return self._format_day_wellness(day_wellness)
        
        # Default placeholder structure
        return """
        <div class='wellness-day'>
            <h4><i class='fas fa-heart'></i> Today's Wellness Coordination</h4>
            
            <div class='wellness-item'>
                <strong><i class='fas fa-apple-alt'></i> Nutrition:</strong>
                <div style='margin-left: 20px; margin-top: 5px; font-size: 13px;'>
                    <div><strong>Pre-workout:</strong> Light meal 1-2 hours before</div>
                    <div><strong>Post-workout:</strong> Recovery snack within 30 minutes</div>
                </div>
            </div>
            
            <div class='wellness-item'>
                <strong><i class='fas fa-dumbbell'></i> Strength:</strong>
                <div style='margin-left: 20px; margin-top: 5px; font-size: 13px;'>
                    <div><strong>Timing:</strong> Evening, 4+ hours after run</div>
                    <div><strong>Focus:</strong> Core and hip stability (20 min)</div>
                </div>
            </div>
            
            <div class='wellness-item'>
                <strong><i class='fas fa-spa'></i> Mindfulness:</strong>
                <div style='margin-left: 20px; margin-top: 5px; font-size: 13px;'>
                    <div>5-10 min morning meditation - breath awareness</div>
                </div>
            </div>
        </div>
        """
    
    def _format_day_wellness(self, day_data: dict) -> str:
        """Format structured daily wellness data"""
        
        html = "<div class='wellness-day'><h4><i class='fas fa-heart'></i> Today's Wellness Coordination</h4>"
        
        # Nutrition - handle both string and dict formats
        if 'nutrition' in day_data:
            nutr = day_data['nutrition']
            if isinstance(nutr, str):
                # New string format from daily coordination
                html += f"""
                <div class='wellness-item'>
                    <strong><i class='fas fa-apple-alt'></i> Nutrition:</strong>
                    <div style='margin-left: 20px; margin-top: 5px; font-size: 13px;'>
                        {nutr}
                    </div>
                </div>
                """
            else:
                # Old dict format (fallback)
                html += f"""
                <div class='wellness-item'>
                    <strong><i class='fas fa-apple-alt'></i> Nutrition:</strong>
                    <div style='margin-left: 20px; margin-top: 5px; font-size: 13px;'>
                        <div><strong>Pre:</strong> {nutr.get('pre_workout', 'N/A')}</div>
                        <div><strong>Post:</strong> {nutr.get('post_workout', 'N/A')}</div>
                        <div><strong>Focus:</strong> {nutr.get('daily_focus', 'N/A')}</div>
                    </div>
                </div>
                """
        
        # Strength - handle both string and dict formats
        if 'strength' in day_data:
            strength = day_data['strength']
            if isinstance(strength, str):
                # New string format from daily coordination
                html += f"""
                <div class='wellness-item'>
                    <strong><i class='fas fa-dumbbell'></i> Strength:</strong>
                    <div style='margin-left: 20px; margin-top: 5px; font-size: 13px;'>
                        {strength}
                    </div>
                </div>
                """
            else:
                # Old dict format (fallback)
                exercises = ', '.join(strength.get('exercises', [])[:3])
                html += f"""
                <div class='wellness-item'>
                    <strong><i class='fas fa-dumbbell'></i> Strength:</strong>
                    <div style='margin-left: 20px; margin-top: 5px; font-size: 13px;'>
                        <div><strong>Timing:</strong> {strength.get('timing', 'N/A')}</div>
                        <div><strong>Focus:</strong> {strength.get('focus', 'N/A')}</div>
                        <div><strong>Exercises:</strong> {exercises}</div>
                    </div>
                </div>
                """
        
        # Mindfulness - handle both string and dict formats
        if 'mindfulness' in day_data:
            mind = day_data['mindfulness']
            if isinstance(mind, str):
                # New string format from daily coordination
                html += f"""
                <div class='wellness-item'>
                    <strong><i class='fas fa-spa'></i> Mindfulness:</strong>
                    <div style='margin-left: 20px; margin-top: 5px; font-size: 13px;'>
                        {mind}
                    </div>
                </div>
                """
            else:
                # Old dict format (fallback)
                html += f"""
                <div class='wellness-item'>
                    <strong><i class='fas fa-spa'></i> Mindfulness:</strong>
                    <div style='margin-left: 20px; margin-top: 5px; font-size: 13px;'>
                        <div>{mind.get('practice', 'N/A')} ({mind.get('duration', 'N/A')})</div>
                        <div><strong>Focus:</strong> {mind.get('focus', 'N/A')}</div>
                    </div>
                </div>
                """
        
        html += "</div>"
        return html
    
    def _format_wellness_content(self, wellness_data) -> str:
        """Format wellness overview sections (kept for backward compatibility)"""
        
        if not wellness_data:
            return ""
        
        # Only show overview if no daily coordination exists
        if hasattr(wellness_data, 'daily_coordination') and wellness_data.daily_coordination:
            return ""  # Skip since wellness is integrated day-by-day
        
        # Legacy format for non-integrated wellness
        html = "<h2><i class='fas fa-heart'></i> Wellness Overview</h2>"
        
        if hasattr(wellness_data, 'nutrition') and wellness_data.nutrition:
            html += f"<div class='wellness-section'><h3><i class='fas fa-apple-alt'></i> Nutrition</h3><p>{wellness_data.nutrition[:300]}...</p></div>"
        
        if hasattr(wellness_data, 'strength_training') and wellness_data.strength_training:
            html += f"<div class='wellness-section' style='background: linear-gradient(135deg, #fce4ec, #f8bbd0); border-left-color: #e91e63;'><h3 style='color: #880e4f;'><i class='fas fa-dumbbell'></i> Strength</h3><p>{wellness_data.strength_training[:300]}...</p></div>"
        
        if hasattr(wellness_data, 'mindfulness') and wellness_data.mindfulness:
            html += f"<div class='wellness-section' style='background: linear-gradient(135deg, #e1f5fe, #b3e5fc); border-left-color: #03a9f4;'><h3 style='color: #01579b;'><i class='fas fa-spa'></i> Mindfulness</h3><p>{wellness_data.mindfulness[:300]}...</p></div>"
        
        return html
    
    def _format_referral(self, content: str) -> str:
        """Format referral message"""
        return f"""
        <div style='background: #fff3cd; padding: 20px; border-radius: 10px; border-left: 4px solid #ffc107;'>
            <h2><i class='fas fa-exclamation-triangle'></i> Medical Consultation Required</h2>
            <div style='white-space: pre-line; margin-top: 15px;'>{content}</div>
        </div>
        """
    
    def _format_modified_plan_notice(self, pipeline_response) -> str:
        """Format notice for modified plans"""
        return """
        <div style='background: #ffebee; padding: 20px; border-radius: 10px; border-left: 4px solid #f44336; margin-bottom: 20px;'>
            <h3><i class='fas fa-exclamation-circle'></i> Medical Clearance Required</h3>
            <p>This plan has been modified for safety. Please obtain medical clearance before starting.</p>
        </div>
        """
    
    def _mobile_confirmation_button(self, session_id: str) -> str:
        """Add confirmation button for mobile"""
        return f"""
        <form method="POST" action="/mobile">
            <input type="hidden" name="session_id" value="{session_id}">
            <input type="hidden" name="confirm_plan" value="true">
            <input type="hidden" name="user_type" value="new">
            <input type="hidden" name="action" value="confirm_plan">
            <button type="submit" class="confirm-btn">
                <i class='fas fa-check-circle'></i> Confirm & Save This Plan
            </button>
        </form>
        """
    
    def _mobile_footer(self) -> str:
        """Mobile HTML footer"""
        return """
</div>
</body>
</html>
"""

    def _get_form_value(self, form_data: dict, key: str, default: str = "") -> str:
        """Safely extract value from form_data where values may be lists or strings."""
        try:
            v = form_data.get(key, default)
            if isinstance(v, list):
                return str(v[0]) if v else default
            return str(v)
        except Exception:
            return default

    def _plan_summary_html(self, pipeline_response, form_data: dict) -> str:
        """Render a compact plan summary with main goal and criteria used to generate the plan."""
        try:
            # Goal from form or fallbacks
            goal = self._get_form_value(form_data, 'goal_type') or \
                   self._get_form_value(form_data, 'athletic_goal') or \
                   self._get_form_value(form_data, 'main_goal') or 'General Running'

            # User baseline
            current_mileage = self._get_form_value(form_data, 'current_weekly_mileage')
            age = self._get_form_value(form_data, 'age')
            gender = self._get_form_value(form_data, 'gender')

            # Constraints and risk
            constraints = getattr(pipeline_response, 'constraints_applied', None)
            screening = getattr(pipeline_response, 'medical_screening', None)
            validation = getattr(pipeline_response, 'validation_result', None)

            max_miles = f"{constraints.max_weekly_mileage:.1f} mi/wk" if constraints and hasattr(constraints, 'max_weekly_mileage') else '—'
            incr = f"{constraints.max_weekly_increase_percent}%" if constraints and hasattr(constraints, 'max_weekly_increase_percent') else '≤10%'
            rest_days = f"{constraints.required_rest_days}" if constraints and hasattr(constraints, 'required_rest_days') else '1–2'
            intensity_cap = getattr(constraints, 'intensity_cap', 'moderate') if constraints else 'moderate'
            risk = getattr(screening, 'risk_level', 'unknown') if screening else 'unknown'
            quality = f"{validation.overall_quality_score:.0f}/100" if validation and hasattr(validation, 'overall_quality_score') else '—'

            # Weeks count (JSON weekly mode) or label for daily text
            plan_data = getattr(pipeline_response, 'plan_data', None)
            if plan_data and hasattr(plan_data, 'weeks') and isinstance(plan_data.weeks, list):
                weeks_label = f"{len(plan_data.weeks)} weeks" if len(plan_data.weeks) > 0 else "Daily plan"
            else:
                weeks_label = "Plan"

            # Generator criteria (high-level rules)
            criteria_items = [
                f"Weekly increase ≤ {incr}",
                "Recovery week roughly every 3–4 weeks",
                "Rotation: Tempo / Intervals / Hills / Fartlek",
                "Long runs ≥ 6.0 miles with sensible rounding",
                "80/20 intensity bias toward easy mileage",
            ]

            # Render summary card
            crit_html = ''.join([f"<li>{c}</li>" for c in criteria_items])
            return f"""
            <div class='week' style='background:#eef2ff;border-left-color:#667eea;'>
                <div class='week-header' style='background:linear-gradient(135deg,#5b6eea,#7a59a2);'>
                    <h3 style='color:white;margin:0;'>Plan Summary</h3>
                </div>
                <div class='week-stats' style='flex-wrap:wrap;'>
                    <span><i class='fas fa-bullseye'></i> Goal: <strong>{goal}</strong></span>
                    <span><i class='fas fa-calendar-alt'></i> Scope: <strong>{weeks_label}</strong></span>
                    <span><i class='fas fa-user'></i> Profile: <strong>{age or '—'} yrs, {gender or '—'}</strong></span>
                    <span><i class='fas fa-road'></i> Baseline: <strong>{current_mileage or '—'} mi/wk</strong></span>
                    <span><i class='fas fa-shield-alt'></i> Risk: <strong>{risk}</strong></span>
                    <span><i class='fas fa-tachometer-alt'></i> Intensity Cap: <strong>{intensity_cap}</strong></span>
                    <span><i class='fas fa-chart-line'></i> Max Mileage: <strong>{max_miles}</strong></span>
                    <span><i class='fas fa-arrows-alt-v'></i> Max Weekly Increase: <strong>{incr}</strong></span>
                    <span><i class='fas fa-bed'></i> Rest Days/Wk: <strong>{rest_days}</strong></span>
                    <span><i class='fas fa-check-circle'></i> Quality Score: <strong>{quality}</strong></span>
                </div>
                <div style='margin-top:10px;'>
                    <strong><i class='fas fa-list-ul'></i> Criteria Used:</strong>
                    <ul style='margin:8px 0 0 20px;'>
                        {crit_html}
                    </ul>
                </div>
            </div>
            """
        except Exception as e:
            logger.error(f"Error rendering plan summary: {e}")
            return ""
    
    def _desktop_header(self) -> str:
        """Desktop HTML header"""
        return self._mobile_header()
    
    def _desktop_footer(self) -> str:
        """Desktop HTML footer"""
        return self._mobile_footer()
    
    def _get_pace_for_workout_type(self, workout_type: str, workout: dict) -> str:
        """Generate appropriate pace description based on workout type"""
        if workout_type == 'rest':
            return 'N/A'
        elif workout_type == 'easy':
            return '8:30-9:30/mile (Easy pace)'
        elif workout_type == 'long':
            return '8:45-9:15/mile (Long run pace)'
        elif workout_type == 'tempo':
            return '7:30-8:00/mile (Tempo pace)'
        elif workout_type == 'interval':
            return '6:45-7:15/mile (Interval pace)'
        elif workout_type == 'recovery':
            return '9:00-10:00/mile (Recovery pace)'
        else:
            return '8:30-9:30/mile (Moderate pace)'
    
    def _get_effort_for_workout_type(self, workout_type: str, workout: dict) -> str:
        """Generate appropriate effort description based on workout type"""
        if workout_type == 'rest':
            return 'Complete rest'
        elif workout_type == 'easy':
            return 'Easy/Conversational'
        elif workout_type == 'long':
            return 'Comfortable/Aerobic'
        elif workout_type == 'tempo':
            return 'Comfortably hard'
        elif workout_type == 'interval':
            return 'Hard/VO2 max'
        elif workout_type == 'recovery':
            return 'Very easy'
        else:
            return 'Moderate effort'
    
    def _get_heart_rate_for_workout_type(self, workout_type: str, workout: dict) -> str:
        """Generate appropriate heart rate zone based on workout type"""
        if workout_type == 'rest':
            return 'N/A'
        elif workout_type == 'easy':
            return 'Zone 2 (60-70% max HR)'
        elif workout_type == 'long':
            return 'Zone 2-3 (65-75% max HR)'
        elif workout_type == 'tempo':
            return 'Zone 4 (80-85% max HR)'
        elif workout_type == 'interval':
            return 'Zone 5 (90-95% max HR)'
        elif workout_type == 'recovery':
            return 'Zone 1 (50-60% max HR)'
        else:
            return 'Zone 2-3 (65-75% max HR)'


# Global formatter instance
plan_html_formatter = PlanHTMLFormatter()