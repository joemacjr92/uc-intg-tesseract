"""Device lifecycle boundary.

The device coordinator will own the shared API client, event polling lifecycle,
and validated state. Runtime behavior is deferred until real API responses have
been captured and reviewed.
"""
