# -*- coding: utf-8 -*-
"""
Multi-Agent Runner - Clean Architecture

PURPOSE: Orchestration layer for weather-focused workflows
- Existing users: Weather forecast generation
- New users: Delegates to unified_pipeline for training plans

DOES NOT: Duplicate plan generation or HTML formatting
DOES: Coordinate multi-step weather workflows with proper separation
"""

import requests
import json
import logging
import re
import uuid
import os
from datetime import datetime
from typing import TypedDict, Annotated, Optional, Dict, List, Literal
from langchain_core.messages import BaseMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.graph import StateGraph, END
import operator
from dotenv import load_dotenv
import asyncio
# Import the correct plan formatter with a different name to avoid conflicts
from plan_html_formatter import plan_html_formatter as correct_plan_formatter

# Business Logic
from unified_pipeline import process_user_request
from weather_processing import (
    parse_weather_data,
    score_hour_with_scientific_approach,
)

# Presentation Layer (Phase 2: Complete separation)
from html_formatters import (
    weather_html_formatter,
    mobile_card_formatter
)
# Import the correct plan formatter with a different name to avoid conflicts
from plan_html_formatter import plan_html_formatter as correct_plan_formatter

# Utilities
from helper_functions import safe_get_form_value, send_email_notification
from email_formatter import create_email_html
from session_manager import session_manager
from whatsapp_notifier import send_whatsapp_notification

# Configure
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)
load_dotenv()

llm = ChatGoogleGenerativeAI(model="gemini-2.0-flash", temperature=0, max_tokens=4000)


# ============================================================================
# State Definition
# ============================================================================

class AgentState(TypedDict):
    """State for weather-focused agent workflow"""
    messages: Annotated[List[BaseMessage], operator.add]
    form_data: dict
    location: str
    city: str
    time_windows: dict
    weather_data: Optional[dict]
    aqi_data: Optional[str]
    parsed_weather: Optional[dict]
    scored_hours: Optional[List[dict]]
    final_html: Optional[str]
    final_user_message: Optional[str]
    is_mobile: bool
    card_data: Optional[dict]
    next_agent: Optional[str]
    error: Optional[str]
    session_id: Optional[str]
    email_sent: bool
    pipeline_response: Optional[object]  # For unified_pipeline responses


# ============================================================================
# Weather Tools
# ============================================================================

def get_city_from_zipcode(zip_code: str) -> str:
    """Convert zip code to City, State format."""
    if not re.match(r'^\d{5}$', zip_code):
        return zip_code

    try:
        url = f"https://api.zippopotam.us/us/{zip_code}"
        response = requests.get(url, timeout=5)
        response.raise_for_status()
        data = response.json()
        place_name = data['places'][0]['place name']
        state_abbr = data['places'][0]['state abbreviation']
        return f"{place_name}, {state_abbr}"
    except Exception as e:
        logger.warning(f"Zip conversion failed: {e}")
        return zip_code


def get_weather_forecast_from_server(city: str, granularity: str = 'hourly') -> str:
    """Get weather from MCP server."""
    server_url = os.getenv("WEATHER_SERVER_URL", "http://localhost:8000/get_weather")
    payload = {"city": city, "granularity": granularity}
    
    try:
        response = requests.post(server_url, json=payload, timeout=30)
        response.raise_for_status()
        result = response.json()
        return result.get("forecast", f"No forecast for {city}")
    except Exception as e:
        logger.error(f"Weather server error: {e}")
        return f"Error: {e}"


def get_air_quality_from_server(city: str) -> str:
    """Get AQI from MCP server."""
    server_url = os.getenv("AQI_SERVER_URL", "http://localhost:8001/get_air_quality")
    payload = {"city": city}
    
    try:
        response = requests.post(server_url, json=payload, timeout=30)
        response.raise_for_status()
        result = response.json()
        return result.get("forecast", f"No AQI for {city}")
    except Exception as e:
        logger.error(f"AQI server error: {e}")
        return f"Error: {e}"


# ============================================================================
# Agent Nodes
# ============================================================================

def supervisor_agent(state: AgentState) -> AgentState:
    """
    Clear routing based on explicit user intent.
    No implicit inference from location presence.
    """
    
    form_data = state.get("form_data", {})
    user_type = safe_get_form_value(form_data, 'user_type', '')
    action = safe_get_form_value(form_data, 'action', '')
    # Resilience: infer missing fields from confirm_plan flag
    confirm_flag = safe_get_form_value(form_data, 'confirm_plan', 'false')
    if not action and confirm_flag == 'true':
        action = 'confirm_plan'
    if not user_type and confirm_flag == 'true':
        user_type = 'new'
    
    # Preserve session
    session_id = safe_get_form_value(form_data, 'session_id', '')
    if session_id:
        state["session_id"] = session_id
    
    # Loop prevention
    loop_count = state.get("loop_count", 0) + 1
    state["loop_count"] = loop_count
    
    if loop_count > 15:
        logger.error(f"Loop limit reached: {loop_count}")
        state["error"] = "Processing loop limit exceeded"
        state["next_agent"] = "end"
        return state
    
    # Check if already complete
    if state.get("final_html"):
        if action == 'email_now' and not state.get("email_sent"):
            state["next_agent"] = "email_agent"
        else:
            state["next_agent"] = "end"
        return state
    
    # CRITICAL FIX: Require explicit user type selection
    if not user_type:
        state["error"] = "User type selection required (new/existing)"
        state["next_agent"] = "end"
        return state
    
    # CLEAR ROUTING TABLE
    routing_table = {
        # New users always generate plans
        ('new', 'get_forecast'): 'plan_generation_agent',
        ('new', 'confirm_plan'): 'plan_generation_agent',
        
        # Existing users get weather forecasts
        ('existing', 'get_forecast'): 'weather_workflow_start',
        ('existing', 'email_now'): 'weather_workflow_start',
    }
    
    route_key = (user_type, action if action else 'get_forecast')
    next_step = routing_table.get(route_key)
    
    if not next_step:
        state["error"] = f"Invalid route: user_type={user_type}, action={action}"
        state["next_agent"] = "end"
        return state
    
    # Weather workflow routing
    if next_step == 'weather_workflow_start':
        location = safe_get_form_value(form_data, 'location', '')
        if not location:
            state["error"] = "Location required for weather forecast"
            state["next_agent"] = "end"
        elif not state.get("city"):
            state["next_agent"] = "location_agent"
        elif not state.get("weather_data"):
            state["next_agent"] = "data_collection_agent"
        elif not state.get("parsed_weather"):
            state["next_agent"] = "parsing_agent"
        elif not state.get("scored_hours"):
            state["next_agent"] = "scoring_agent"
        else:
            state["next_agent"] = "presentation_agent"
    else:
        state["next_agent"] = next_step
    
    logger.info(f"Route: {user_type}/{action} -> {state['next_agent']}")
    return state


def location_agent(state: AgentState) -> AgentState:
    """Resolve location."""
    
    location = state["form_data"].get('location', [''])[0]
    
    if not location or len(location.strip()) < 2:
        state["error"] = "Valid location required"
        return state
    
    city = get_city_from_zipcode(location)
    state["city"] = city
    state["location"] = location
    
    # Extract time windows
    time_windows = {}
    for window in ['today_1', 'today_2', 'tomorrow_1', 'tomorrow_2']:
        start = state["form_data"].get(f'{window}_start', [''])[0]
        end = state["form_data"].get(f'{window}_end', [''])[0]
        if start and end:
            time_windows[window] = (start, end)
    
    state["time_windows"] = time_windows
    logger.info(f"Location: {city}")
    
    return state


async def data_collection_agent(state: AgentState) -> AgentState:
    """Parallel weather + AQI collection."""
    
    city = state["city"]
    
    weather_task = asyncio.create_task(
        asyncio.to_thread(get_weather_forecast_from_server, city)
    )
    aqi_task = asyncio.create_task(
        asyncio.to_thread(get_air_quality_from_server, city)
    )
    
    weather_data, aqi_data = await asyncio.gather(weather_task, aqi_task)
    
    state["weather_data"] = weather_data
    state["aqi_data"] = aqi_data
    
    logger.info(f"Data collected: {city}")
    return state


def parsing_agent(state: AgentState) -> AgentState:
    """Parse weather data."""
    
    weather_response = state["weather_data"]
    parsed_data = parse_weather_data(weather_response)
    state["parsed_weather"] = parsed_data
    
    logger.info(f"Parsed: {len(parsed_data.get('today', []))} today, {len(parsed_data.get('tomorrow', []))} tomorrow")
    return state


def scoring_agent(state: AgentState) -> AgentState:
    """Score running conditions."""
    
    parsed_weather = state.get("parsed_weather")
    time_windows = state.get("time_windows")
    aqi_data = state.get("aqi_data", "")
    
    if not parsed_weather or not time_windows:
        state["error"] = "Missing data for scoring"
        return state
    
    today_data = parsed_weather.get('today', [])
    tomorrow_data = parsed_weather.get('tomorrow', [])
    
    # Parse AQI
    aqi_match = re.search(r'\b(\d{1,3})\b', aqi_data)
    today_aqi = int(aqi_match.group(1)) if aqi_match else None
    
    all_scored_hours = []
    seen_hours = set()
    
    def time_to_hour(time_str):
        return int(time_str.split(':')[0])
    
    # Score each time window
    for window_key, times in time_windows.items():
        start_hour = time_to_hour(times[0])
        end_hour = time_to_hour(times[1])
        data_source = today_data if 'today' in window_key else tomorrow_data
        
        filtered = [h for h in data_source 
                   if h['HourNum'] != "N/A" and start_hour <= h['HourNum'] <= end_hour]
        
        scored = [score_hour_with_scientific_approach(h, aqi_value=today_aqi) 
                 for h in filtered]
        
        for hour in scored:
            hour_key = (hour.get('day_category'), hour.get('HourNum'))
            if hour_key not in seen_hours:
                all_scored_hours.append(hour)
                seen_hours.add(hour_key)
    
    all_scored_hours.sort(key=lambda x: (x.get('day_category', 'z'), x.get('HourNum', 0)))
    state["scored_hours"] = all_scored_hours
    
    logger.info(f"Scored: {len(all_scored_hours)} hours")
    return state


def plan_generation_agent(state: AgentState) -> AgentState:
    """
    Generate training plan via unified_pipeline.
    Formats using html_formatters (NO duplication).
    """
    
    form_data = state["form_data"]
    session_id = state.get("session_id") or str(uuid.uuid4())
    state["session_id"] = session_id
    
    plan_confirmed = safe_get_form_value(form_data, 'confirm_plan', 'false') == 'true'
    is_mobile = safe_get_form_value(form_data, 'mobile_view', 'false') == 'true'
    
    try:
        if plan_confirmed:
            # Load from session
            session_data = session_manager.get_unconfirmed_plan(session_id)
            
            if session_data:
                saved = session_data.get('plan_data', {}) or {}
                pipeline_response = saved.get('pipeline_response')
                html_output = saved.get('full_html') or saved.get('html_output')
            else:
                # Regenerate if lost
                logger.warning("Session lost, regenerating")
                pipeline_response = process_user_request(form_data)
                html_output = correct_plan_formatter.format_for_mobile(
                    pipeline_response, session_id, form_data
                ) if is_mobile else correct_plan_formatter.format_for_desktop(pipeline_response)
            
            # Confirm plan
            confirmed_id = session_manager.confirm_plan(session_id)
            if confirmed_id:
                logger.info(f"Plan confirmed: {confirmed_id}")
                
                # Send notifications
                phone = safe_get_form_value(form_data, 'phone_number', '')
                if phone:
                    send_whatsapp_notification(phone, confirmed_id, "twilio")
                
                email = safe_get_form_value(form_data, 'new_user_email', '')
                send_email = safe_get_form_value(form_data, 'send_plan_email', '') in ['on', 'yes', 'true']
                
                if send_email and email:
                    subject = f"Your Training Plan - {confirmed_id}"
                    email_body = create_email_html(html_output, "Your Training Plan")
                    send_email_notification(email, subject, email_body, is_html=True)
                
                # Success banner
                success_banner = f"""
                <div style="background: linear-gradient(135deg, #4CAF50, #45a049); color: white; padding: 20px; border-radius: 10px; margin: 20px; text-align: center;">
                    <h2>✅ Plan Confirmed & Saved!</h2>
                    <p>Plan ID: {confirmed_id}</p>
                </div>
                """
                html_output = (success_banner + (html_output or ""))
            
            state["final_html"] = html_output
            state["final_user_message"] = 'Plan confirmed!'
        
        else:
            # Initial generation
            logger.info("Generating plan via unified_pipeline")
            
            # Call unified pipeline (business logic)
            pipeline_response = process_user_request(form_data)
            state["pipeline_response"] = pipeline_response
            
            # DEBUG: Check pipeline response details
            logger.info(f"DEBUG: Pipeline response type: {pipeline_response.response_type}")
            logger.info(f"DEBUG: Has plan data: {pipeline_response.plan_data is not None}")
            logger.info(f"DEBUG: Has wellness data: {pipeline_response.wellness_data is not None}")
            if pipeline_response.wellness_data:
                logger.info(f"DEBUG: Wellness nutrition: {pipeline_response.wellness_data.nutrition is not None}")
                logger.info(f"DEBUG: Wellness strength: {pipeline_response.wellness_data.strength_training is not None}")
                logger.info(f"DEBUG: Wellness mindfulness: {pipeline_response.wellness_data.mindfulness is not None}")
            
            # DEBUG: Check form_data
            logger.info(f"DEBUG: Form data keys: {list(form_data.keys())}")
            logger.info(f"DEBUG: Running plan: {form_data.get('running_plan', 'MISSING')}")
            logger.info(f"DEBUG: Show nutrition: {form_data.get('show_nutrition', 'MISSING')}")
            logger.info(f"DEBUG: Strength training: {form_data.get('strength_training', 'MISSING')}")
            logger.info(f"DEBUG: Mindfulness plan: {form_data.get('mindfulness_plan', 'MISSING')}")
            
            # Format using html_formatters (presentation)
            if is_mobile:
                html_output = correct_plan_formatter.format_for_mobile(
                    pipeline_response, session_id, form_data
                )
                
                # DEBUG: Log HTML length to identify the issue
                logger.info(f"DEBUG: Generated HTML length: {len(html_output)}")
                logger.info(f"DEBUG: HTML contains wellness content: Nutrition={bool('Nutrition' in html_output)}, Strength={bool('Strength' in html_output)}, Mindfulness={bool('Mindfulness' in html_output)}")
                
                # Save to session
                session_manager.save_unconfirmed_plan(
                    session_id=session_id,
                    plan_data={
                        'pipeline_response': pipeline_response.to_dict(),  # structured pipeline snapshot
                        'html_output': html_output,                        # legacy key
                        # Keys expected by confirm_plan/GoogleDriveManager
                        'full_html': html_output,
                        'comprehensive_plan': pipeline_response.to_dict(),
                    },
                    form_data=dict(form_data),
                    profile_data={}
                )
            else:
                html_output = correct_plan_formatter.format_for_desktop(pipeline_response, form_data)
            
            state["final_html"] = html_output
            logger.info(f"DEBUG: Final HTML set in state, length: {len(state['final_html'])}")
            state["final_user_message"] = 'Plan generated!'
        
        state["is_mobile"] = is_mobile
        
    except Exception as e:
        logger.error(f"Plan generation error: {e}", exc_info=True)
        state["error"] = str(e)
    
    return state


def presentation_agent(state: AgentState) -> AgentState:
    """Format weather forecast using html_formatters."""
    
    scored_hours = state.get("scored_hours")
    city = state.get("city")
    form_data = state.get("form_data", {})
    
    if not scored_hours:
        state["error"] = f"No forecast data for {city}"
        return state
    
    is_mobile = safe_get_form_value(form_data, 'mobile_view', 'false') == 'true'
    
    try:
        if is_mobile:
            # Use html_formatters module
            card_data = mobile_card_formatter.generate_card_data(
                scored_hours, city, form_data, {}
            )
            mobile_html = mobile_card_formatter.generate_card_html(card_data)
            
            state["final_html"] = mobile_html
            state["card_data"] = card_data
        else:
            # Use html_formatters module
            forecast_html = weather_html_formatter.generate_forecast_html(
                scored_hours, city
            )
            state["final_html"] = forecast_html
        
        state["is_mobile"] = is_mobile
        state["final_user_message"] = f'Forecast for {city}'
        
    except Exception as e:
        logger.error(f"Presentation error: {e}")
        state["error"] = str(e)
    
    return state


def email_agent(state: AgentState) -> AgentState:
    """Send email notification."""
    
    email = state["form_data"].get('email', [''])[0]
    city = state.get("city", "your location")
    final_html = state.get("final_html")
    
    state["email_sent"] = True
    
    if not email:
        state["error"] = "Email required"
        return state
    
    try:
        subject = f"Your Running Forecast for {city}"
        email_body = create_email_html(final_html, city)
        
        success = send_email_notification(email, subject, email_body, is_html=True)
        
        if success:
            state["final_user_message"] = f'Emailed to {email}'
        else:
            state["error"] = f'Failed to email {email}'
            
    except Exception as e:
        logger.error(f"Email error: {e}")
        state["error"] = str(e)
    
    return state


def router(state: AgentState) -> Literal[
    "location_agent", "data_collection_agent", "parsing_agent", 
    "scoring_agent", "plan_generation_agent", "presentation_agent", 
    "email_agent", "end"
]:
    """Route to next agent."""
    
    if state.get("error"):
        return "end"
    
    next_agent = state.get("next_agent", "end")
    
    # Email routing
    action = state["form_data"].get('action', ['get_forecast'])[0]
    if action == 'email_now' and state.get("final_html") and not state.get("email_sent"):
        return "email_agent"
    
    if state.get("final_html"):
        if state.get("email_sent") or action != 'email_now':
            return "end"
    
    return next_agent


# ============================================================================
# Graph Construction
# ============================================================================

def create_agent_graph():
    """Create workflow graph."""
    
    workflow = StateGraph(AgentState)
    
    # Add nodes
    workflow.add_node("supervisor", supervisor_agent)
    workflow.add_node("location_agent", location_agent)
    workflow.add_node("data_collection_agent", 
                     lambda state: asyncio.run(data_collection_agent(state)))
    workflow.add_node("parsing_agent", parsing_agent)
    workflow.add_node("scoring_agent", scoring_agent)
    workflow.add_node("plan_generation_agent", plan_generation_agent)
    workflow.add_node("presentation_agent", presentation_agent)
    workflow.add_node("email_agent", email_agent)
    
    # Entry point
    workflow.set_entry_point("supervisor")
    
    # Conditional routing
    workflow.add_conditional_edges(
        "supervisor",
        router,
        {
            "location_agent": "location_agent",
            "data_collection_agent": "data_collection_agent",
            "parsing_agent": "parsing_agent",
            "scoring_agent": "scoring_agent",
            "plan_generation_agent": "plan_generation_agent",
            "presentation_agent": "presentation_agent",
            "email_agent": "email_agent",
            "end": END
        }
    )
    
    # Return to supervisor
    for agent in ["location_agent", "data_collection_agent", "parsing_agent", 
                  "scoring_agent", "plan_generation_agent", "presentation_agent"]:
        workflow.add_edge(agent, "supervisor")
    
    workflow.add_edge("email_agent", END)
    
    return workflow.compile()


# ============================================================================
# Main Entry Point
# ============================================================================

def run_agent_workflow(form_data: dict) -> dict:
    """
    Main workflow entry point.
    
    NEW USERS: Routes to unified_pipeline → html_formatters
    EXISTING USERS: Weather workflow → html_formatters
    """
    
    try:
        session_id = safe_get_form_value(form_data, 'session_id', str(uuid.uuid4()))
        
        initial_state = {
            "messages": [],
            "form_data": form_data,
            "location": "",
            "city": "",
            "time_windows": {},
            "weather_data": None,
            "aqi_data": None,
            "parsed_weather": None,
            "scored_hours": None,
            "final_html": None,
            "final_user_message": None,
            "is_mobile": False,
            "card_data": None,
            "next_agent": None,
            "error": None,
            "session_id": session_id,
            "email_sent": False,
            "pipeline_response": None
        }
        
        graph = create_agent_graph()
        final_state = graph.invoke(initial_state, config={"recursion_limit": 50})
        
        if final_state.get("error"):
            return {
                'final_html': f'<div style="color: red;">Error: {final_state["error"]}</div>',
                'final_user_message': f'Error: {final_state["error"]}',
                'is_mobile': final_state.get("is_mobile", False)
            }
        
        return {
            'final_html': final_state.get("final_html", ""),
            'final_user_message': final_state.get("final_user_message", ""),
            'is_mobile': final_state.get("is_mobile", False),
            'card_data': final_state.get("card_data"),
            'session_id': final_state.get("session_id")
        }
        
    except Exception as e:
        logger.error(f"Workflow error: {e}", exc_info=True)
        return {
            'final_html': f'<div style="color: red;">Error: {str(e)}</div>',
            'final_user_message': f'Error: {str(e)}',
            'is_mobile': False
        }


# ============================================================================
# Session Management
# ============================================================================

def cleanup_expired_sessions():
    """Clean expired sessions."""
    try:
        cleaned = session_manager.cleanup_expired_sessions()
        logger.info(f"Cleaned {cleaned} sessions")
        return cleaned
    except Exception as e:
        logger.error(f"Cleanup error: {e}")
        return 0


def get_session_statistics():
    """Get session stats."""
    try:
        return session_manager.get_session_stats()
    except Exception as e:
        logger.error(f"Stats error: {e}")
        return {'total_sessions': 0}
    
def run_scheduler():
    """Run background scheduler for session cleanup."""
    import schedule
    import time
    
    # Schedule cleanup every hour
    schedule.every(1).hours.do(cleanup_expired_sessions)
    
    while True:
        schedule.run_pending()
        time.sleep(60)  


if __name__ == "__main__":
    print("Multi-Agent Runner - Clean Architecture")
    print("=" * 80)
    print("\nArchitecture:")
    print("  ✓ Weather workflows: Multi-agent orchestration")
    print("  ✓ Plan generation: Delegates to unified_pipeline")
    print("  ✓ HTML formatting: Delegates to html_formatters")
    print("  ✓ No duplication of business logic")
    print("=" * 80)