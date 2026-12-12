"""Shared application package.

Import submodules explicitly (e.g. ``shared.app.config``) to avoid loading
every dependency (SQLAlchemy, Redis, passlib, ...) for services that only need
a small subset of the shared code.
"""
