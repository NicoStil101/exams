"""Schemas available to the SQL trainer. Adding one = new module exposing
SCHEMA_ID, TITLE, DDL, TABLES, generate_data(rng) and TOPICS, then list it here."""

from __future__ import annotations

from . import uni

SCHEMAS = {uni.SCHEMA_ID: uni}
