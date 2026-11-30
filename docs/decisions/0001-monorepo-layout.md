# ADR 0001: Monorepo layout

**Status:** accepted for Phase 0 (pending founder review).

**Decision:** one repository with `engine/` (Kotlin and C++), `game/` (Flutter), `training/` (Python) and `bench/` (device bench), following CLAUDE.md section 7.

**Why:** one place for the schemas that the three languages share, one CI per language, and one release tag.

**Consequence:** the schemas in `schemas/` are the single source of truth. Each language mirrors them, and the Python tests check them.
