"""Generate unique run identifiers."""

from datetime import datetime
import hashlib
import os


def generate_run_id() -> str:
    """
    Generate a unique run identifier.
    
    Format: YYYYMMDD-HHMMSS-{hash6}
    
    Returns:
        Unique run identifier string
    """
    now = datetime.utcnow()
    timestamp = now.strftime("%Y%m%d-%H%M%S")
    
    # Create hash from timestamp + process ID for uniqueness
    hash_input = f"{now.isoformat()}-{os.getpid()}"
    hash6 = hashlib.sha256(hash_input.encode()).hexdigest()[:6]
    
    return f"{timestamp}-{hash6}"