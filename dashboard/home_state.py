"""Dashboard state builder"""
import logging
from core.state_manager import get_state
logger = logging.getLogger(__name__)

def build_home_state():
    """Build complete dashboard state"""
    return get_state()
