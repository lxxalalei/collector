#!/usr/bin/env python3
"""Gushiwen search-only adapter."""

from __future__ import annotations

from shared.search_adapter import CLISearchAdapter, SCRIPTS_DIR


class GushiwenSearchAdapter(CLISearchAdapter):
    """Search public classical poetry pages."""

    platform_name = "gushiwen"
    search_script = SCRIPTS_DIR / "gushiwen" / "gushiwen_search.py"
    timeout_seconds = 45


ADAPTER = GushiwenSearchAdapter()

