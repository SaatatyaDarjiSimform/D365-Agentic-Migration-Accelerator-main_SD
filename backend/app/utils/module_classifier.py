"""
Module classification — delegates to the comprehensive D365 taxonomy.
Kept for backward compatibility with existing imports.
"""

from app.utils.d365_taxonomy import classify_module, get_all_modules, get_taxonomy_for_frontend

__all__ = ["classify_module", "get_all_modules", "get_taxonomy_for_frontend"]