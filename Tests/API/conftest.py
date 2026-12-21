"""API suite.

No fixtures and no hooks live here on purpose:

- the request contexts and clients are in ``Tests/api_fixtures.py``, because the
  UI and E2E suites need them too (UI tests create their account over the API);
- the ``api`` marker is applied centrally by ``pytest_collection_modifyitems``
  in ``Tests/conftest.py``, based on this folder's name.

The file is kept so the suite stays a package with an obvious home for any
future API-only fixture.
"""