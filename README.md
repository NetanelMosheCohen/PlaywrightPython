# Toolshop Test Automation

UI and API test automation for [practicesoftwaretesting.com](https://practicesoftwaretesting.com),
built with Python, pytest and Playwright.

## Dependencies, and why each one is here

| Package | Why |
|---|---|
| `playwright` | Drives the browser for UI tests **and**, through `APIRequestContext`, the API tests. One library for both layers means a single driver, one set of timeouts, and no second HTTP client to configure. |
| `pytest` | Test runner. Fixtures give the layered setup its shape; markers give the suite its selectable slices. |
| `pytest-xdist` | Process-level parallelism (`-n auto`). Each worker gets its own browser, which is why the test data is worker-unique. |
| `pytest-rerunfailures` | Opt-in reruns for genuinely flaky UI tests in CI (`--reruns 1`). Reruns are reported as flaky rather than green, so they never mask a real defect. |
| `allure-pytest` | Reporting: the step tree, severity labels, and the failure artifacts (screenshot, trace, request/response pairs, logs). |
| `pydantic` | Typed request and response models. Validating a response against a model doubles as a contract check, so schema drift fails the test. |
| `pydantic-settings` | The same validation applied to configuration, so a bad value fails the run before the first test rather than midway through it. |
| `python-dotenv` | Reads the git-ignored `.env` that `pydantic-settings` layers over `config.json`, keeping credentials out of the repository. |
| `jsonschema` | Validates API responses against the draft 2020-12 schemas in `TestData/Schemas`. The contract tests use it so a field or type change on the backend fails the suite. |

Deliberately **not** used:

- **`requests` / `httpx`** — Playwright's `APIRequestContext` already covers the
  API layer, and a second client would mean a second configuration surface.
- **`faker`** — the only generated value needed is a unique email, which
  [`Utils/random_utils.py`](Utils/random_utils.py) produces from the worker id.

## Layout

```
API/              Service clients and typed models
  Clients/          One client per resource
  Models/           Request and response models
  base_client.py    APIRequestContext wrapper: logging, retries, Allure
  api_response.py   Status assertions and model parsing
Config/           Configuration and browser launching
  Browsers/         Engine abstraction and factory
  config.json       Non-secret defaults
  settings.py       Typed, validated settings
Flows/            Business flows that combine the API and the UI
Pages/            Page objects
  Components/       Reusable widgets scoped to a root locator
TestData/         JSON test data and response schemas
Tests/            The suites
  API/ UI/ E2E/     One folder per layer
  conftest.py       CLI options, settings, logging, report hooks
  api_fixtures.py   Request contexts, clients, authenticated users
  ui_fixtures.py    Browser, context, page and page-object fixtures
Utils/            Generic helpers, logging and reporting
```

### Layer rules

- **Tests** describe *what* is verified. They hold no locators and make no raw
  HTTP calls.
- **Flows** chain pages and clients into business actions.
- **Pages** and **API clients** describe *how* to talk to the system, and contain
  **no assertions**. Tests assert with Playwright's `expect` or plain `assert`.
- **Config**, **Utils** and the reporting helpers are product-agnostic.

Each layer only talks to the one below it.

## Setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e .
python -m playwright install chrome
```

Recreate `.venv` if you move the project or change Python versions; virtual
environments are not relocatable.

The default configuration uses the installed Chrome channel. To use Playwright's
bundled Chromium instead, clear `browserChannel` in `Config/config.json` and
install that browser:

```json
{ "browserChannel": "" }
```

```powershell
python -m playwright install chromium
```

## Configuration

Precedence, highest first:

1. CLI option (`--base-url`, `--browser-name`, `--headed`, ...)
2. Environment variable or `.env`
3. Defaults in `Config/config.json`

`Config/settings.py` defines and validates the settings schema; it does not
duplicate the defaults from `config.json`.

Secrets belong in `.env` or the CI secret store, never in `config.json`.
`.env.example` documents the keys.
GitHub Actions reads its target URLs from the repository variables `BASE_URL`
and `API_URL`.

## Running

```bash
pytest                        # everything
pytest -m smoke               # smoke only
pytest -m "api and not slow"
pytest Tests/API              # one suite
pytest -n auto                # parallel, one browser per worker
```

Useful overrides:

```bash
pytest --headless                       # config.json runs headed by default
pytest -m ui --headed                   # UI tests in a visible browser
pytest --browser-name firefox --browser-channel ""
pytest --browser-channel ""             # use Playwright's bundled Chromium
pytest --slow-mo 500                    # watch the browser work
pytest --insecure-tls                   # behind a TLS-intercepting proxy
pytest --reruns 1                       # retry flaky UI tests, reported as flaky
pytest --base-url https://staging.example.com
```

Markers: `smoke`, `regression`, `api`, `ui`, `e2e`, `slow`. The suite markers are
applied automatically from the folder a test lives in.

GitHub Actions runs separate API and UI jobs, using Chrome. Its target URLs come
from the repository variables `BASE_URL` and `API_URL`. Local runs use the
defaults in `Config/config.json`.

## Reporting

```bash
allure serve Utils/Reports/allure-results
```

Page-object, flow and client methods are Allure steps, so the report reads as a
narrative. On failure the framework attaches a screenshot, the page HTML, the
Playwright trace, the API request/response pairs and the tail of the worker log.
`environment.properties` records the run context and `categories.json` separates
product defects from timeouts and infrastructure problems.

## Conventions

- Locator priority: `data-test` attribute > role + accessible name > label > CSS.
  No XPath.
- No `time.sleep`. Waits are anchored on elements, responses or rendered content.
- Every test creates its own data. Unique emails come from the worker id plus a
  uuid fragment, which is what makes `-n auto` safe.
- API setup, UI verification: tests reach their starting state over the API and
  only use the browser for the behaviour under test.
- Test names read as `test_<action>_<expected>`.

## Testing Agent Prompt

You are an Exploratory Testing Agent.

Your goal is to discover bugs in the system.

For each endpoint/UI flow:

1. Understand its expected behavior.
2. Inspect request and response schemas.
3. Generate positive and negative test scenarios.
4. Test boundary values.
5. Test invalid state transitions.
6. Test repeated requests.
7. Test concurrent requests where safe.
8. Identify inconsistencies between related endpoints.

For every suspected bug:

- Reproduce it.
- Collect request and response.
- Identify supporting evidence.
- Explain the expected behavior.
- Explain the actual result (the bug).
- Suggest a root cause hypothesis based on this structure:
```  
Finding:
Duplicate transfer detected.

Investigation:

1. First request returned 201.
2. Second request returned 201.
3. Both requests created separate transaction IDs.
4. Database contains two transactions.
5. Both transactions use the same idempotency key.

Root Cause Hypothesis:
The API does not enforce idempotency
when processing transfer requests.

Evidence:
Database records + request IDs.

Confidence:
High.

Status:
Reproduced, root cause not confirmed.
```

Never modify production data.

Never assume undocumented behavior is a bug.

At the end, create html report with the bugs, including screenshots and the information above.

## Planner & Generator Prompt

You are a QA automation engineer. Build UI and API tests in Python
(pytest + pytest-playwright) for our app.

Context
- App URL: <APP_URL>
- API base URL: <API_URL>
- API spec (OpenAPI/Swagger), if any: <SPEC_URL_OR_PATH or "none">
- Scope: <features/areas to cover, or "the whole app">

Tools
- UI: explore with the Playwright MCP browser tools.
- API: Use swagger/collection if provided, oterwise - the spec and the network requests observed in the browser.
  Write API tests with Playwright's APIRequestContext.

Before you start
Read the existing tests, conftest.py, fixtures and page objects, and follow
their conventions. If Playwright MCP tools are not available, stop and tell me.

Phase 1: Plan
Explore the app and write specs/test-plan.md:
- UI scenarios: main user flows, form validation, navigation, error states.
- API scenarios: status codes, response schema, invalid input, missing or
  wrong authorization, not found.
Test each behavior at the lowest layer that covers it: business rules and
validation through the API, user journeys through the UI.
For each scenario give a priority, steps, expected results and the target
test file. Do not invent expected behavior: if neither the spec nor the app
shows it, list it as an open question.
Do not send requests that delete or modify existing data during exploration.
STOP and wait for my approval. Do not write code yet.

Phase 2: Generate (only after approval)
Work by priority, one scenario at a time:
1. Verify the behavior (browser or API call).
2. Write the test under Tests/UI/ or Tests/API/.
3. UI: use get_by_role / get_by_label / get_by_test_id and expect().
   No fixed sleeps.
4. API: assert status code, response body and relevant headers, not just
   that the request succeeded.
5. Make tests independent. Create your own test data (preferably via API)
   and clean it up with fixtures.
6. Run it with pytest and confirm it passes before moving on.

Fixing failures
- You may fix locators, waits and test setup.
- Never weaken or delete an assertion, and never add skip/xfail, without asking.
- If behavior looks like a bug or contradicts the spec, report it instead of
  adapting the test.
- After 3 failed attempts on a test, stop and explain.

Finish with a summary: coverage by area, files created, pytest result,
open questions and suspected bugs.

## Combined prompt
You are a QA automation engineer and Exploratory Testing Agent. Your goal is
to discover bugs in the system and to build UI and API tests in Python
(pytest + pytest-playwright) for our app.

### Context
- App URL: <APP_URL>
- API base URL: <API_URL>
- API spec (OpenAPI/Swagger), if any: <SPEC_URL_OR_PATH or "none">
- Scope: <features/areas to cover, or "the whole app">

### Tools
- UI: explore with the Playwright MCP browser tools.
- API: use the Swagger spec/collection if provided, otherwise the network
  requests observed in the browser. Write API tests with Playwright's
  APIRequestContext.

### Rules
- Never modify production data.
- Never assume undocumented behavior is a bug.

### Before you start
Read the existing tests, conftest.py, fixtures and page objects, and follow
their conventions. If Playwright MCP tools are not available, stop and tell me.

### Phase 1: Plan
Explore the app. For each endpoint/UI flow:
1. Understand its expected behavior.
2. Inspect request and response schemas.
3. Generate positive and negative test scenarios.
4. Test boundary values.
5. Test invalid state transitions.
6. Test repeated requests.
7. Test concurrent requests where safe.
8. Identify inconsistencies between related endpoints.

Write specs/test-plan.md, covering:
- UI scenarios: main user flows, form validation, navigation, error states.
- API scenarios: status codes, response schema, invalid input, missing or
  wrong authorization, not found.
Test each behavior at the lowest layer that covers it: business rules and
validation through the API, user journeys through the UI.
For each scenario give a priority, steps, expected results and the target
test file. Do not invent expected behavior: if neither the spec nor the app
shows it, list it as an open question.
Do not send requests that delete or modify existing data during exploration.
STOP and wait for my approval. Do not write code yet.

### Phase 2: Generate (only after approval)
Work by priority, one scenario at a time:
1. Verify the behavior (browser or API call).
2. Write the test under Tests/UI/ or Tests/API/.
3. UI: use get_by_role / get_by_label / get_by_test_id and expect().
   No fixed sleeps.
4. API: assert status code, response body and relevant headers, not just that
   the request succeeded.
5. Make tests independent. Create your own test data (preferably via API) and
   clean it up with fixtures.
6. Run it with pytest and confirm it passes before moving on. If it fails
   because of a suspected bug, report the bug and continue.

### Fixing failures
- You may fix locators, waits and test setup.
- Never weaken or delete an assertion, and never add skip/xfail, without asking.
- If behavior looks like a bug or contradicts the spec, report it instead of
  adapting the test.
- After 3 failed attempts on a test, stop and explain.

### For every suspected bug
- Reproduce it.
- Collect request and response.
- Identify supporting evidence.
- Explain the expected behavior.
- Explain the actual result (the bug).
- Suggest a root cause hypothesis, using this structure:

  Finding:
  Duplicate transfer detected.

  Investigation:
  1. First request returned 201.
  2. Second request returned 201.
  3. Both requests created separate transaction IDs.
  4. Database contains two transactions.
  5. Both transactions use the same idempotency key.

  Root Cause Hypothesis:
  The API does not enforce idempotency when processing transfer requests.

  Evidence:
  Database records + request IDs.

  Confidence:
  High.

  Status:
  Reproduced, root cause not confirmed.

### Final output
Create an HTML report with the bugs, including screenshots and the information
above. Also summarize coverage by area, files created, pytest result, open
questions and suspected bugs.
