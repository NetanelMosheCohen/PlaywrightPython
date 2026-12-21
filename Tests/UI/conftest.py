"""UI suite.

No fixtures and no hooks live here on purpose:

- the browser, context, page and page-object fixtures are in
  ``Tests/ui_fixtures.py``, because the E2E suite needs them too;
- the ``ui`` marker is applied centrally by ``pytest_collection_modifyitems``
  in ``Tests/conftest.py``, based on this folder's name.

The file is kept so the suite stays a package with an obvious home for any
future UI-only fixture.
"""