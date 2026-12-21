"""End-to-end suite.

No fixtures and no hooks live here on purpose:

- these journeys combine both layers, so they draw on
  ``Tests/api_fixtures.py`` and ``Tests/ui_fixtures.py``;
- the ``e2e`` marker is applied centrally by ``pytest_collection_modifyitems``
  in ``Tests/conftest.py``, based on this folder's name.

The file is kept so the suite stays a package with an obvious home for any
future journey-only fixture.
"""