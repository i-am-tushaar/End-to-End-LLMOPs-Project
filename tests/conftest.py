
"""
===============================================================================
PYTEST CONFIGURATION: SHARED TEST FIXTURES
===============================================================================

MODULE:
    tests/conftest.py

PURPOSE:
    Store reusable pytest fixtures and shared test configuration.

WHY THIS FILE IS USED:
    - Avoids repeating common test setup.
    - Makes shared fixtures available across test modules.
    - Keeps individual test files clean and focused.
    - Supports both unit and integration tests.

FIXTURE DEFINITIONS:
    No shared fixtures are defined yet.
    Add a fixture here only when multiple test modules need it.

NOTES:
    1. Pytest automatically discovers this file.
    2. Fixtures defined here are available to tests in child folders.
    3. No explicit fixture imports are required.
    4. Module-specific fixtures should remain in their test modules.

===============================================================================
"""

# =============================================================================
# IMPORTS
# =============================================================================



# =============================================================================
# SHARED FIXTURES
# =============================================================================

# Add reusable fixtures here when they are needed by multiple test modules.


# =============================================================================
# WORKFLOW
# =============================================================================

# 1. Pytest starts test discovery.
# 2. Pytest discovers this conftest.py file.
# 3. Shared fixtures are registered.
# 4. Test modules request fixtures by parameter name.
# 5. Pytest provides the requested fixture to each test.


# =============================================================================
# FLOWCHART
# =============================================================================

#          Pytest Execution
#                 |
#                 v
#          Test Discovery
#                 |
#                 v
#          Load conftest.py
#                 |
#                 v
#          Register Fixtures
#                 |
#                 v
#          Execute Test Modules
#                 |
#                 v
#          Provide Requested Fixtures
#
# =============================================================================
