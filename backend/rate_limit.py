"""
In-memory rate limiting for the authentication endpoints.

A simple sliding-window counter keyed by an arbitrary bucket name (usually
the client IP and/or the account e-mail).  It is deliberately dependency
free and process-local: it protects a single deployment from credential
stuffing without adding a shared store.
"""

from __future__ import annotations

import threading
import time
from typing import Dict, Tuple


class RateLimiter:
    """Sliding-window limiter with an optional lockout."""

    def __init__(self, max_attempts: int, window_seconds: int, lockout_seconds: int):
        self.max_attempts = max_attempts
        self.window_seconds = window_seconds
        self.lockout_seconds = lockout_seconds
        self._lock = threading.Lock()
        # bucket -> (list of timestamps, locked_until)
        self._buckets: Dict[str, Tuple[list, float]] = {}

    def _prune(self, bucket: str, now: float) -> Tuple[list, float]:
        attempts, locked_until = self._buckets.get(bucket, ([], 0.0))
        cutoff = now - self.window_seconds
        attempts = [t for t in attempts if t > cutoff]
        return attempts, locked_until

    def is_blocked(self, bucket: str) -> bool:
        """True when the bucket is currently locked out."""
        now = time.time()
        with self._lock:
            attempts, locked_until = self._prune(bucket, now)
            self._buckets[bucket] = (attempts, locked_until)
            return locked_until > now

    def retry_after(self, bucket: str) -> int:
        """Seconds until the bucket unlocks (0 when it is not locked)."""
        now = time.time()
        with self._lock:
            attempts, locked_until = self._prune(bucket, now)
            self._buckets[bucket] = (attempts, locked_until)
            return max(0, int(locked_until - now))

    def register_failure(self, bucket: str) -> None:
        """Record a failed attempt, locking the bucket out when it is full."""
        now = time.time()
        with self._lock:
            attempts, locked_until = self._prune(bucket, now)
            attempts.append(now)
            if len(attempts) >= self.max_attempts:
                locked_until = now + self.lockout_seconds
                attempts = []
            self._buckets[bucket] = (attempts, locked_until)

    def reset(self, bucket: str) -> None:
        """Clear the bucket after a successful authentication."""
        with self._lock:
            self._buckets.pop(bucket, None)
