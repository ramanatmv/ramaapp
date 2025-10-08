import os
import requests
import logging
from typing import Optional
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

logger = logging.getLogger(__name__)

def send_whatsapp_notification(phone_number: str, plan_id: str, method: str = "twilio") -> bool:
    """
    Send WhatsApp notification when plan is ready.
    """
    
    message = f"🏃 Your Running Plan is Ready!\n\nPlan ID: {plan_id}\n\nYour personalized training plan has been generated. Check your email for the full details!"
    
    logger.info(f"Attempting to send WhatsApp to {phone_number} via {method}")
    
    try:
        if method == "twilio":
            return _send_via_twilio(phone_number, message)
        elif method == "green_api":
            return _send_via_green_api(phone_number, message)
        else:
            logger.error(f"Unknown WhatsApp method: {method}")
            return False
    except Exception as e:
        logger.error(f"Error sending WhatsApp notification: {e}", exc_info=True)
        return False


def _send_via_twilio(phone_number: str, message: str) -> bool:
    """Send WhatsApp message via Twilio."""
    
    account_sid = os.getenv("TWILIO_ACCOUNT_SID")
    auth_token = os.getenv("TWILIO_AUTH_TOKEN")
    from_whatsapp_number = os.getenv("TWILIO_WHATSAPP_NUMBER", "whatsapp:+14155238886")
    
    if not account_sid or not auth_token:
        logger.error("❌ Twilio credentials not configured in .env file")
        logger.error("Required: TWILIO_ACCOUNT_SID and TWILIO_AUTH_TOKEN")
        return False
    
    # Ensure phone number has 'whatsapp:' prefix
    to_number = phone_number if phone_number.startswith('whatsapp:') else f'whatsapp:{phone_number}'
    
    url = f"https://api.twilio.com/2010-04-01/Accounts/{account_sid}/Messages.json"
    
    data = {
        'From': from_whatsapp_number,
        'To': to_number,
        'Body': message
    }
    
    logger.info(f"Sending Twilio request to: {to_number}")
    
    try:
        response = requests.post(url, data=data, auth=(account_sid, auth_token), timeout=10)
        
        logger.info(f"Twilio response status: {response.status_code}")
        logger.info(f"Twilio response: {response.text}")
        
        if response.status_code == 201:
            logger.info(f"✅ WhatsApp notification sent successfully to {phone_number}")
            return True
        else:
            logger.error(f"❌ Twilio API error: {response.status_code} - {response.text}")
            return False
        
    except requests.exceptions.Timeout:
        logger.error("❌ Twilio API timeout")
        return False
    except requests.exceptions.RequestException as e:
        logger.error(f"❌ Twilio API error: {e}")
        return False


def _send_via_green_api(phone_number: str, message: str) -> bool:
    """Send WhatsApp message via Green API."""
    
    instance_id = os.getenv("GREEN_API_INSTANCE_ID")
    token = os.getenv("GREEN_API_TOKEN")
    
    if not instance_id or not token:
        logger.error("❌ Green API credentials not configured in .env file")
        logger.error("Required: GREEN_API_INSTANCE_ID and GREEN_API_TOKEN")
        return False
    
    # Remove + and any non-digits
    clean_number = ''.join(filter(str.isdigit, phone_number))
    
    url = f"https://api.green-api.com/waInstance{instance_id}/sendMessage/{token}"
    
    data = {
        "chatId": f"{clean_number}@c.us",
        "message": message
    }
    
    logger.info(f"Sending Green API request to: {clean_number}")
    
    try:
        response = requests.post(url, json=data, timeout=10)
        
        logger.info(f"Green API response status: {response.status_code}")
        logger.info(f"Green API response: {response.text}")
        
        if response.status_code == 200:
            logger.info(f"✅ WhatsApp notification sent successfully via Green API to {phone_number}")
            return True
        else:
            logger.error(f"❌ Green API error: {response.status_code} - {response.text}")
            return False
        
    except requests.exceptions.Timeout:
        logger.error("❌ Green API timeout")
        return False
    except requests.exceptions.RequestException as e:
        logger.error(f"❌ Green API error: {e}")
        return False