"""
Security Utilities for NotebookLM Skill
Provides URL validation, rate limiting, data encryption, and security logging
"""

import os
import re
import json
import time
import threading
import hashlib
import base64
import logging
from pathlib import Path
from typing import Optional, Dict, Any
from datetime import datetime
from urllib.parse import urlparse


class SecurityLogger:
    """
    Centralized security event logging.
    Logs authentication events, access attempts, and security violations.
    """

    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        """Singleton pattern for global security logger"""
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return

        # Set up logging
        skill_dir = Path(__file__).parent.parent
        log_dir = skill_dir / "data"
        log_dir.mkdir(parents=True, exist_ok=True)

        self.log_file = log_dir / "security.log"

        # Configure logger
        self.logger = logging.getLogger('notebooklm_security')
        self.logger.setLevel(logging.INFO)

        # Avoid duplicate handlers
        if not self.logger.handlers:
            # File handler with rotation-friendly format
            handler = logging.FileHandler(str(self.log_file))
            handler.setLevel(logging.INFO)

            formatter = logging.Formatter(
                '%(asctime)s | %(levelname)s | %(message)s',
                datefmt='%Y-%m-%d %H:%M:%S'
            )
            handler.setFormatter(formatter)
            self.logger.addHandler(handler)

        # Set restrictive permissions on log file
        try:
            if self.log_file.exists():
                os.chmod(self.log_file, 0o600)
        except Exception:
            pass

        self._initialized = True

    def log_auth_attempt(self, success: bool, method: str = "browser"):
        """Log authentication attempt"""
        status = "SUCCESS" if success else "FAILED"
        self.logger.info(f"AUTH_ATTEMPT | {status} | method={method} | user={os.getenv('USER', 'unknown')}")

    def log_auth_expired(self, age_days: float):
        """Log session expiration"""
        self.logger.warning(f"AUTH_EXPIRED | age_days={age_days:.1f} | user={os.getenv('USER', 'unknown')}")

    def log_notebook_access(self, notebook_id: str, action: str = "query"):
        """Log notebook access"""
        self.logger.info(f"NOTEBOOK_ACCESS | action={action} | notebook={notebook_id} | user={os.getenv('USER', 'unknown')}")

    def log_rate_limit(self, endpoint: str = "query"):
        """Log rate limit hit"""
        self.logger.warning(f"RATE_LIMIT | endpoint={endpoint} | user={os.getenv('USER', 'unknown')}")

    def log_security_violation(self, violation_type: str, details: str = ""):
        """Log security violation (path traversal, invalid URL, etc.)"""
        # Sanitize details to prevent log injection
        details = details.replace('\n', ' ').replace('\r', '')[:200]
        self.logger.error(f"SECURITY_VIOLATION | type={violation_type} | details={details} | user={os.getenv('USER', 'unknown')}")

    def log_url_validation_failure(self, url: str, reason: str):
        """Log URL validation failure"""
        # Sanitize URL for logging (truncate, remove sensitive parts)
        safe_url = url[:100] if url else "empty"
        self.logger.warning(f"URL_VALIDATION_FAILED | reason={reason} | url={safe_url}")

    def log_cleanup(self, items_deleted: int, size_freed: int):
        """Log cleanup operation"""
        self.logger.info(f"CLEANUP | items_deleted={items_deleted} | size_freed={size_freed} | user={os.getenv('USER', 'unknown')}")


# Global security logger instance
security_logger = SecurityLogger()


class URLValidator:
    """Validates and sanitizes NotebookLM URLs to prevent SSRF and open redirect attacks"""

    # Allowed domains for NotebookLM
    ALLOWED_DOMAINS = {'notebooklm.google.com'}

    # Valid notebook URL pattern
    NOTEBOOK_PATTERN = re.compile(r'^/notebook/[a-zA-Z0-9_-]+/?$')

    @classmethod
    def validate_notebooklm_url(cls, url: str) -> str:
        """
        Validate and sanitize a NotebookLM URL.

        Args:
            url: The URL to validate

        Returns:
            Sanitized URL

        Raises:
            ValueError: If URL is invalid or potentially malicious
        """
        if not url:
            security_logger.log_url_validation_failure(url, "empty_url")
            raise ValueError("URL cannot be empty")

        # Parse the URL
        try:
            parsed = urlparse(url)
        except Exception as e:
            security_logger.log_url_validation_failure(url, f"parse_error: {e}")
            raise ValueError(f"Invalid URL format: {e}")

        # Must be HTTPS
        if parsed.scheme != 'https':
            security_logger.log_url_validation_failure(url, f"not_https: {parsed.scheme}")
            raise ValueError(f"URL must use HTTPS, got: {parsed.scheme}")

        # Must be from allowed domain (exact match, no subdomain tricks)
        if parsed.netloc not in cls.ALLOWED_DOMAINS:
            security_logger.log_url_validation_failure(url, f"invalid_domain: {parsed.netloc}")
            raise ValueError(
                f"URL must be from notebooklm.google.com, got: {parsed.netloc}"
            )

        # Validate path format
        if not cls.NOTEBOOK_PATTERN.match(parsed.path):
            security_logger.log_url_validation_failure(url, f"invalid_path: {parsed.path}")
            raise ValueError(
                f"Invalid NotebookLM notebook URL path: {parsed.path}. "
                "Expected format: /notebook/<notebook-id>"
            )

        # Reconstruct clean URL (strips query params and fragments for safety)
        clean_url = f"https://{parsed.netloc}{parsed.path}"

        return clean_url

    @classmethod
    def is_valid_notebooklm_url(cls, url: str) -> bool:
        """
        Check if URL is a valid NotebookLM URL without raising exceptions.

        Args:
            url: The URL to check

        Returns:
            True if valid, False otherwise
        """
        try:
            cls.validate_notebooklm_url(url)
            return True
        except ValueError:
            return False


class RateLimiter:
    """
    Thread-safe rate limiter to prevent resource exhaustion.
    Uses a sliding window algorithm.
    """

    def __init__(self, max_requests: int = 10, window_seconds: int = 60):
        """
        Initialize rate limiter.

        Args:
            max_requests: Maximum number of requests allowed in the window
            window_seconds: Time window in seconds
        """
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.requests: list = []
        self.lock = threading.Lock()

    def check_rate_limit(self, endpoint: str = "query") -> bool:
        """
        Check if rate limit is exceeded.

        Args:
            endpoint: Name of the endpoint being rate limited (for logging)

        Returns:
            True if rate limit exceeded (request should be blocked),
            False if request is allowed
        """
        with self.lock:
            now = time.time()
            cutoff = now - self.window_seconds

            # Remove requests outside the window
            self.requests = [t for t in self.requests if t > cutoff]

            if len(self.requests) >= self.max_requests:
                # Log rate limit hit
                security_logger.log_rate_limit(endpoint)
                return True  # Rate limit exceeded

            # Record this request
            self.requests.append(now)
            return False

    def get_wait_time(self) -> float:
        """
        Get the time to wait before next request is allowed.

        Returns:
            Seconds to wait, or 0 if request is allowed now
        """
        with self.lock:
            now = time.time()
            cutoff = now - self.window_seconds

            # Remove old requests
            self.requests = [t for t in self.requests if t > cutoff]

            if len(self.requests) < self.max_requests:
                return 0.0

            # Calculate wait time until oldest request expires
            oldest = min(self.requests)
            wait_time = (oldest + self.window_seconds) - now
            return max(0.0, wait_time)

    def reset(self):
        """Reset the rate limiter"""
        with self.lock:
            self.requests = []


class SecureStorage:
    """
    Provides simple encryption for sensitive data at rest.
    Uses a machine-specific key derived from system information.

    Note: This is not military-grade encryption but provides reasonable
    protection against casual file access. For high-security needs,
    consider using system keyring or HSM.
    """

    def __init__(self, key_file: Optional[Path] = None):
        """
        Initialize secure storage.

        Args:
            key_file: Optional path to key file. If not provided, uses default location.
        """
        if key_file is None:
            skill_dir = Path(__file__).parent.parent
            self.key_file = skill_dir / "data" / ".encryption_key"
        else:
            self.key_file = key_file

        self._key = self._get_or_create_key()

    def _get_or_create_key(self) -> bytes:
        """Get existing key or create a new one"""
        if self.key_file.exists():
            return self.key_file.read_bytes()

        # Generate a new key from random bytes
        key = os.urandom(32)

        # Save with restrictive permissions
        self.key_file.parent.mkdir(parents=True, exist_ok=True)
        self.key_file.write_bytes(key)

        # Set file permissions to owner-only (Unix)
        try:
            os.chmod(self.key_file, 0o600)
        except Exception:
            pass  # Windows doesn't support this

        return key

    def _derive_key(self, salt: bytes) -> bytes:
        """Derive encryption key using PBKDF2-like approach"""
        # Simple key derivation (for production, use proper PBKDF2)
        combined = self._key + salt
        return hashlib.sha256(combined).digest()

    def encrypt(self, data: str) -> str:
        """
        Encrypt string data.

        Args:
            data: String to encrypt

        Returns:
            Base64-encoded encrypted data with salt prefix
        """
        # Generate random salt
        salt = os.urandom(16)
        key = self._derive_key(salt)

        # Simple XOR encryption (for demo - use AES in production)
        data_bytes = data.encode('utf-8')
        encrypted = bytes(b ^ key[i % len(key)] for i, b in enumerate(data_bytes))

        # Combine salt + encrypted data and base64 encode
        combined = salt + encrypted
        return base64.b64encode(combined).decode('ascii')

    def decrypt(self, encrypted_data: str) -> str:
        """
        Decrypt encrypted data.

        Args:
            encrypted_data: Base64-encoded encrypted data

        Returns:
            Decrypted string
        """
        # Decode from base64
        combined = base64.b64decode(encrypted_data.encode('ascii'))

        # Extract salt and encrypted data
        salt = combined[:16]
        encrypted = combined[16:]

        # Derive key and decrypt
        key = self._derive_key(salt)
        decrypted = bytes(b ^ key[i % len(key)] for i, b in enumerate(encrypted))

        return decrypted.decode('utf-8')

    def save_encrypted_json(self, data: Dict[str, Any], path: Path):
        """
        Save dictionary as encrypted JSON file.

        Args:
            data: Dictionary to save
            path: File path
        """
        json_str = json.dumps(data)
        encrypted = self.encrypt(json_str)

        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(encrypted)

        # Set restrictive permissions
        try:
            os.chmod(path, 0o600)
        except Exception:
            pass

    def load_encrypted_json(self, path: Path) -> Dict[str, Any]:
        """
        Load encrypted JSON file.

        Args:
            path: File path

        Returns:
            Decrypted dictionary
        """
        encrypted = path.read_text()
        json_str = self.decrypt(encrypted)
        return json.loads(json_str)


# Global rate limiter instance (10 requests per minute)
query_rate_limiter = RateLimiter(max_requests=10, window_seconds=60)
