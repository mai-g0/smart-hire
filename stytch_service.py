"""
SmartHire – Stytch Email Verification Integration
Handles email authentication, OTP verification, and user registration via Stytch
"""
import os
import logging
import stytch
from stytch.core.response_base import ResponseBase
from typing import Dict, Optional, Tuple

logger = logging.getLogger(__name__)

class StytchService:
    """Service for managing Stytch authentication operations"""
    
    def __init__(self):
        """Initialize Stytch client with environment credentials"""
        self.project_id = os.getenv('STYTCH_PROJECT_ID', '')
        self.secret = os.getenv('STYTCH_SECRET', '')
        self.environment = os.getenv('STYTCH_ENVIRONMENT', 'test')  # 'test' or 'live'
        
        if not self.project_id or not self.secret:
            logger.warning("Stytch credentials not configured. Email verification will be disabled.")
            self.client = None
            return
        
        try:
            self.client = stytch.Client(
                project_id=self.project_id,
                secret=self.secret,
                environment=self.environment
            )
        except Exception as e:
            logger.error(f"Failed to initialize Stytch client: {e}")
            self.client = None
    
    def is_configured(self) -> bool:
        """Check if Stytch is properly configured"""
        return self.client is not None
    
    def send_signup_email_otp(self, email: str) -> Tuple[bool, Optional[str], Optional[str]]:
        """
        Send signup email OTP to user email
        
        Args:
            email: User email address
        
        Returns:
            Tuple of (success: bool, email_id: str, error_message: str)
        """
        if not self.is_configured():
            logger.error("Stytch not configured")
            return False, None, "Email service not configured"
        
        try:
            response = self.client.email.send_signup_email(
                email=email,
                attributes={
                    "preferred_language": "en",
                    "email_address": email
                }
            )
            
            if hasattr(response, 'email_id'):
                logger.info(f"Signup OTP sent to {email}, email_id: {response.email_id}")
                return True, response.email_id, None
            else:
                logger.error(f"Unexpected response from Stytch: {response}")
                return False, None, "Failed to send verification email"
                
        except Exception as e:
            logger.error(f"Error sending signup email OTP to {email}: {e}")
            return False, None, str(e)
    
    def verify_email_otp(self, email: str, code: str) -> Tuple[bool, Optional[Dict], Optional[str]]:
        """
        Verify the OTP code sent to user's email
        
        Args:
            email: User email address
            code: 6-digit OTP code
        
        Returns:
            Tuple of (success: bool, user_data: dict, error_message: str)
        """
        if not self.is_configured():
            logger.error("Stytch not configured")
            return False, None, "Email service not configured"
        
        try:
            response = self.client.email.authenticate(
                email=email,
                code=code
            )
            
            if hasattr(response, 'user_id'):
                user_data = {
                    'user_id': response.user_id,
                    'email': email,
                    'email_verified': True
                }
                
                # Extract additional user info if available
                if hasattr(response, 'user') and hasattr(response.user, 'emails'):
                    if response.user.emails:
                        user_data['email_verified'] = response.user.emails[0].verified
                
                logger.info(f"Email OTP verified for {email}, stytch_user_id: {response.user_id}")
                return True, user_data, None
            else:
                logger.error(f"Unexpected response from Stytch: {response}")
                return False, None, "Verification failed"
                
        except Exception as e:
            logger.error(f"Error verifying OTP for {email}: {e}")
            error_msg = str(e)
            
            # Handle specific Stytch error messages
            if "invalid" in error_msg.lower() or "code" in error_msg.lower():
                return False, None, "Invalid or expired verification code"
            else:
                return False, None, error_msg
    
    def resend_signup_email_otp(self, email: str) -> Tuple[bool, Optional[str], Optional[str]]:
        """
        Resend OTP to email address
        
        Args:
            email: User email address
        
        Returns:
            Tuple of (success: bool, email_id: str, error_message: str)
        """
        if not self.is_configured():
            logger.error("Stytch not configured")
            return False, None, "Email service not configured"
        
        try:
            response = self.client.email.send_signup_email(
                email=email,
                attributes={
                    "preferred_language": "en",
                    "email_address": email
                }
            )
            
            if hasattr(response, 'email_id'):
                logger.info(f"Resent signup OTP to {email}")
                return True, response.email_id, None
            else:
                return False, None, "Failed to resend verification email"
                
        except Exception as e:
            logger.error(f"Error resending OTP to {email}: {e}")
            return False, None, str(e)
    
    def create_user(self, email: str, user_attributes: Optional[Dict] = None) -> Tuple[bool, Optional[str], Optional[str]]:
        """
        Create a new user in Stytch (optional - can also rely on email signup)
        
        Args:
            email: User email address
            user_attributes: Optional dict with additional user attributes
        
        Returns:
            Tuple of (success: bool, user_id: str, error_message: str)
        """
        if not self.is_configured():
            logger.error("Stytch not configured")
            return False, None, "Email service not configured"
        
        try:
            attrs = user_attributes or {}
            attrs['email_address'] = email
            
            response = self.client.users.create(
                email=email,
                attributes=attrs
            )
            
            if hasattr(response, 'user_id'):
                logger.info(f"User created in Stytch: {response.user_id}")
                return True, response.user_id, None
            else:
                return False, None, "Failed to create user"
                
        except Exception as e:
            logger.error(f"Error creating user in Stytch: {e}")
            return False, None, str(e)
    
    def get_user(self, user_id: str) -> Tuple[bool, Optional[Dict], Optional[str]]:
        """
        Get user information from Stytch
        
        Args:
            user_id: Stytch user ID
        
        Returns:
            Tuple of (success: bool, user_data: dict, error_message: str)
        """
        if not self.is_configured():
            logger.error("Stytch not configured")
            return False, None, "Email service not configured"
        
        try:
            response = self.client.users.get(user_id)
            
            if hasattr(response, 'user_id'):
                user_data = {
                    'user_id': response.user_id,
                    'emails': []
                }
                
                if hasattr(response, 'emails') and response.emails:
                    user_data['emails'] = [
                        {
                            'email': e.email,
                            'verified': e.verified
                        }
                        for e in response.emails
                    ]
                
                return True, user_data, None
            else:
                return False, None, "User not found"
                
        except Exception as e:
            logger.error(f"Error retrieving user from Stytch: {e}")
            return False, None, str(e)
    
    def delete_user(self, user_id: str) -> Tuple[bool, Optional[str]]:
        """
        Delete a user from Stytch
        
        Args:
            user_id: Stytch user ID
        
        Returns:
            Tuple of (success: bool, error_message: str)
        """
        if not self.is_configured():
            logger.error("Stytch not configured")
            return False, "Email service not configured"
        
        try:
            response = self.client.users.delete(user_id)
            logger.info(f"User deleted from Stytch: {user_id}")
            return True, None
                
        except Exception as e:
            logger.error(f"Error deleting user from Stytch: {e}")
            return False, str(e)


# Global instance
_stytch_service = None

def get_stytch_service() -> StytchService:
    """Get or create the global Stytch service instance"""
    global _stytch_service
    if _stytch_service is None:
        _stytch_service = StytchService()
    return _stytch_service
