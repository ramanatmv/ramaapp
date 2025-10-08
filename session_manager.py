"""
Session Manager for VitaApp
Handles temporary plan storage and session management
"""

import os
import json
import time
import uuid
import logging
from datetime import datetime, timedelta
from typing import Dict, Optional, Any

logger = logging.getLogger(__name__)

class SessionManager:
    def __init__(self, session_dir: str = None, session_timeout_hours: int = 24):
        """
        Initialize session manager
        
        Args:
            session_dir: Directory to store session files
            session_timeout_hours: Hours after which unconfirmed sessions expire
        """
        self.session_dir = session_dir or os.path.join(os.path.dirname(__file__), 'temp_sessions')
        self.session_timeout_hours = session_timeout_hours
        
        # Create session directory if it doesn't exist
        os.makedirs(self.session_dir, exist_ok=True)
        
        # Clean up expired sessions on initialization
        self.cleanup_expired_sessions()
        
        logger.info(f"SessionManager initialized with directory: {self.session_dir}")
    
    def generate_session_id(self) -> str:
        """Generate a unique session ID"""
        return f"session_{uuid.uuid4().hex[:12]}_{int(time.time())}"
    
    def save_unconfirmed_plan(self, session_id: str, plan_data: Dict[str, Any], 
                             form_data: Dict[str, Any], profile_data: Dict[str, Any]) -> bool:
        """
        Save an unconfirmed plan to session storage
        
        Args:
            session_id: Unique session identifier
            plan_data: The generated plan data
            form_data: User form data
            profile_data: User profile data
            
        Returns:
            bool: True if saved successfully
        """
        try:
            session_file = os.path.join(self.session_dir, f"{session_id}.json")
            
            session_data = {
                'session_id': session_id,
                'created_at': datetime.now().isoformat(),
                'status': 'unconfirmed',
                'plan_data': plan_data,
                'form_data': form_data,
                'profile_data': profile_data,
                'expires_at': (datetime.now() + timedelta(hours=self.session_timeout_hours)).isoformat()
            }
            
            # CRITICAL: Ensure wellness data is in profile_data
            logger.info(f"Saving session with wellness - Nutrition: {bool(profile_data.get('nutrition'))}, "
                        f"Strength: {bool(profile_data.get('strength_training'))}, "
                        f"Mindfulness: {bool(profile_data.get('mindfulness'))}")
            
            with open(session_file, 'w') as f:
                json.dump(session_data, f, indent=2, ensure_ascii=False)
            
            logger.info(f"Saved unconfirmed plan to session: {session_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error saving unconfirmed plan: {e}")
            return False
    
    def get_unconfirmed_plan(self, session_id: str) -> Optional[Dict[str, Any]]:
        """
        Retrieve an unconfirmed plan from session storage
        
        Args:
            session_id: Session identifier
            
        Returns:
            Dict containing plan data or None if not found
        """
        try:
            session_file = os.path.join(self.session_dir, f"{session_id}.json")
            
            if not os.path.exists(session_file):
                logger.warning(f"Session file not found: {session_id}")
                return None
            
            with open(session_file, 'r') as f:
                session_data = json.load(f)
            
            # Check if session has expired
            expires_at = datetime.fromisoformat(session_data['expires_at'])
            if datetime.now() > expires_at:
                logger.warning(f"Session expired: {session_id}")
                self.delete_session(session_id)
                return None
            
            # Check if still unconfirmed
            if session_data['status'] != 'unconfirmed':
                logger.warning(f"Session not unconfirmed: {session_id}, status: {session_data['status']}")
                return None
            
            logger.info(f"Retrieved unconfirmed plan from session: {session_id}")
            return session_data
            
        except Exception as e:
            logger.error(f"Error retrieving unconfirmed plan: {e}")
            return None
    
    def confirm_plan(self, session_id: str) -> bool:
        """
        Mark a plan as confirmed and move it to permanent storage
        
        Args:
            session_id: Session identifier
            
        Returns:
            bool: True if confirmed successfully
        """
        try:
            session_data = self.get_unconfirmed_plan(session_id)
            if not session_data:
                return False
            
            # Update status to confirmed
            session_data['status'] = 'confirmed'
            session_data['confirmed_at'] = datetime.now().isoformat()
            
            # Save confirmed plan to permanent storage
            from google_drive_manager import GoogleDriveManager
            drive_manager = GoogleDriveManager()
            
            plan_data = session_data['plan_data']
            form_data = session_data['form_data']
            
            # Generate permanent plan ID
            unique_id = drive_manager.generate_unique_id()
            vita_avatar_raw = form_data.get('vita_avatar', unique_id)
            # Handle both string and list formats for vita_avatar
            if isinstance(vita_avatar_raw, list):
                vita_avatar = vita_avatar_raw[0] if vita_avatar_raw else unique_id
            else:
                vita_avatar = vita_avatar_raw or unique_id
            
            # Save to permanent storage
            permanent_plan_data = {
                'full_html': plan_data['full_html'],
                'comprehensive_plan': plan_data['comprehensive_plan'],
                'profile_data': session_data['profile_data'],
                'form_data_snapshot': dict(form_data),
                'session_id': session_id,
                'confirmed_at': session_data['confirmed_at']
            }
            
            result = drive_manager.save_plan_locally(
                unique_id=unique_id,
                vita_avatar=vita_avatar,
                plan_data=permanent_plan_data,
                form_data=form_data
            )
            
            if result.get('success'):
                # Delete the temporary session file
                self.delete_session(session_id)
                logger.info(f"Plan confirmed and moved to permanent storage: {session_id} -> {unique_id}")
                return unique_id
            
            return False
            
        except Exception as e:
            logger.error(f"Error confirming plan: {e}")
            return False
    
    def delete_session(self, session_id: str) -> bool:
        """
        Delete a session (used for cleanup and cancellation)
        
        Args:
            session_id: Session identifier
            
        Returns:
            bool: True if deleted successfully
        """
        try:
            session_file = os.path.join(self.session_dir, f"{session_id}.json")
            
            if os.path.exists(session_file):
                os.remove(session_file)
                logger.info(f"Deleted session: {session_id}")
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"Error deleting session: {e}")
            return False
    
    def cleanup_expired_sessions(self) -> int:
        """
        Clean up expired unconfirmed sessions
        
        Returns:
            int: Number of sessions cleaned up
        """
        try:
            cleaned_count = 0
            current_time = datetime.now()
            
            for filename in os.listdir(self.session_dir):
                if not filename.endswith('.json'):
                    continue
                
                try:
                    filepath = os.path.join(self.session_dir, filename)
                    with open(filepath, 'r') as f:
                        session_data = json.load(f)
                    
                    expires_at = datetime.fromisoformat(session_data['expires_at'])
                    
                    # Delete if expired and unconfirmed
                    if current_time > expires_at and session_data['status'] == 'unconfirmed':
                        os.remove(filepath)
                        cleaned_count += 1
                        logger.info(f"Cleaned up expired session: {session_data['session_id']}")
                
                except Exception as e:
                    logger.error(f"Error processing session file {filename}: {e}")
                    # Remove corrupted files
                    try:
                        os.remove(os.path.join(self.session_dir, filename))
                        cleaned_count += 1
                    except:
                        pass
            
            if cleaned_count > 0:
                logger.info(f"Cleaned up {cleaned_count} expired sessions")
            
            return cleaned_count
            
        except Exception as e:
            logger.error(f"Error during session cleanup: {e}")
            return 0
    

    def get_session_stats(self) -> Dict[str, int]:
        """
        Get statistics about current sessions
        
        Returns:
            Dict with session statistics
        """
        try:
            stats = {
                'total_sessions': 0,
                'unconfirmed_sessions': 0,
                'expired_sessions': 0
            }
            
            current_time = datetime.now()
            
            for filename in os.listdir(self.session_dir):
                if not filename.endswith('.json'):
                    continue
                
                try:
                    filepath = os.path.join(self.session_dir, filename)
                    with open(filepath, 'r') as f:
                        session_data = json.load(f)
                    
                    stats['total_sessions'] += 1
                    
                    if session_data['status'] == 'unconfirmed':
                        stats['unconfirmed_sessions'] += 1
                    
                    expires_at = datetime.fromisoformat(session_data['expires_at'])
                    if current_time > expires_at:
                        stats['expired_sessions'] += 1
                
                except Exception as e:
                    logger.error(f"Error reading session file {filename}: {e}")
            
            return stats
            
        except Exception as e:
            logger.error(f"Error getting session stats: {e}")
            return {'total_sessions': 0, 'unconfirmed_sessions': 0, 'expired_sessions': 0}

# Global session manager instance
session_manager = SessionManager()

def cleanup_abandoned_sessions(self, max_age_hours: int = 24) -> int:
    """Clean up sessions that were never confirmed."""
    try:
        cleaned = 0
        current_time = datetime.now()
        
        for filename in os.listdir(self.session_dir):
            if not filename.endswith('.json'):
                continue
            
            filepath = os.path.join(self.session_dir, filename)
            
            try:
                with open(filepath, 'r') as f:
                    session_data = json.load(f)
                
                created_at = datetime.fromisoformat(session_data['created_at'])
                age_hours = (current_time - created_at).total_seconds() / 3600
                
                # Delete unconfirmed sessions older than max_age_hours
                if session_data['status'] == 'unconfirmed' and age_hours > max_age_hours:
                    os.remove(filepath)
                    cleaned += 1
                    logger.info(f"Cleaned abandoned session: {session_data['session_id']}")
                    
            except Exception as e:
                logger.error(f"Error processing {filename}: {e}")
        
        return cleaned
        
    except Exception as e:
        logger.error(f"Error cleaning abandoned sessions: {e}")
        return 0
