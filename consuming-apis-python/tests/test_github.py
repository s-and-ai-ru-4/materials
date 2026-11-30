"""Deterministic dependency-seam tests for consuming-apis-python/github.py."""

import contextlib
import importlib.util
import pathlib
import sys
import types
import unittest
from unittest.mock import patch
from urllib.parse import urlencode

GITHUB_PATH = pathlib.Path(__file__).resolve().parents[1] / "github.py"

PRECONDITIONS = (
    "consuming-apis-python/github.py#L1: import requests external HTTP dependency",
    "consuming-apis-python/github.py#L8,L13: module globals CLIENT_ID and REDIRECT_URI",
    "consuming-apis-python/github.py#L18-L48 (baseline #L18-L36): create_oauth_link builds params and calls http_get/requests.get(endpoint, params=params).url",
    "consuming-apis-python/github.py#L30-L35 (baseline #L19-L24): source anchor params = {client_id, redirect_uri, scope: 'user', response_type: 'code'}",
    "consuming-apis-python/github.py#L63 (baseline #L51): source anchor headers = {'Accept': 'application/json'} in exchange_code_for_access_token",
    "consuming-apis-python/github.py#L96-L114 (baseline #L86-L97): interactive flow guarded under __main__ for import isolation",
)


class _FakeResponse:
    def __init__(self, url: str = "", json_data: dict | None = None) -> None:
        self.url = url
        self._json_data = json_data or {}

    def json(self) -> dict:
        return dict(self._json_data)


def make_fake_http_get(recorded_calls: list[dict]):
    """Build deterministic offline http_get stub returning canonical URL."""

    def fake_get(endpoint, params=None, headers=None):
        copied_params = dict(params) if params is not None else None
        recorded_calls.append(
            {
                "endpoint": endpoint,
                "params": copied_params,
                "headers": dict(headers) if headers is not None else None,
            }
        )
        query = urlencode(copied_params or {})
        full_url = f"{endpoint}?{query}" if query else endpoint
        return _FakeResponse(url=full_url)

    return fake_get


@contextlib.contextmanager
def load_github_isolated():
    """Import consuming-apis-python/github.py with network/stdin/stdout isolated."""
    had_requests = "requests" in sys.modules
    orig_requests = sys.modules.get("requests")
    if importlib.util.find_spec("requests") is None and not had_requests:
        stub_requests = types.ModuleType("requests")
        stub_requests.get = lambda *a, **kw: _FakeResponse(
            url="https://github.com/login/oauth/authorize",
            json_data={
                "name": "Demo",
                "login": "demo",
                "total_private_repos": 0,
            },
        )
        stub_requests.post = lambda *a, **kw: _FakeResponse(
            json_data={"access_token": "stub-token"}
        )
        sys.modules["requests"] = stub_requests

    spec = importlib.util.spec_from_file_location(
        "github_example", GITHUB_PATH
    )
    module = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(module)
        yield module
    finally:
        if not had_requests:
            sys.modules.pop("requests", None)
        elif orig_requests is not None:
            sys.modules["requests"] = orig_requests


class TestCreateOAuthLinkDeterminism(unittest.TestCase):
    """Focused checks for create_oauth_link isolation and repeatability."""

    def test_import_has_no_network_or_stdin_side_effects(self):
        # Verify importing github.py does not execute interactive CLI / HTTP I/O
        with (
            patch(
                "builtins.input",
                side_effect=AssertionError("input called on import"),
            ),
            patch(
                "builtins.print",
                side_effect=AssertionError("print called on import"),
            ),
        ):
            with load_github_isolated() as mod:
                self.assertTrue(callable(mod.create_oauth_link))

    def test_smallest_valid_input_via_default_globals_and_mocked_requests(
        self,
    ):
        # Default zero-arg call preserving existing callers
        with load_github_isolated() as mod:
            calls = []
            fake_get = make_fake_http_get(calls)
            expected_url = (
                "https://github.com/login/oauth/authorize?"
                "client_id=a&redirect_uri=https%3A%2F%2Fa"
                "&scope=user&response_type=code"
            )
            with (
                patch.object(mod, "CLIENT_ID", "a"),
                patch.object(mod, "REDIRECT_URI", "https://a"),
                patch.object(mod.requests, "get", fake_get),
            ):
                actual = mod.create_oauth_link()

        self.assertEqual(actual, expected_url)
        self.assertEqual(
            calls,
            [
                {
                    "endpoint": "https://github.com/login/oauth/authorize",
                    "params": {
                        "client_id": "a",
                        "redirect_uri": "https://a",
                        "scope": "user",
                        "response_type": "code",
                    },
                    "headers": None,
                }
            ],
        )

    def test_ordinary_input_with_injected_dependency_seam(self):
        # Injected dependency parameters preserve defaults while staying pure
        with load_github_isolated() as mod:
            calls = []
            fake_get = make_fake_http_get(calls)
            orig_client = mod.CLIENT_ID
            orig_redirect = mod.REDIRECT_URI
            expected_url = (
                "https://github.com/login/oauth/authorize?"
                "client_id=demo-client-123"
                "&redirect_uri=https%3A%2F%2Fexample.com%2Fcallback"
                "&scope=user&response_type=code"
            )
            actual = mod.create_oauth_link(
                client_id="demo-client-123",
                redirect_uri="https://example.com/callback",
                http_get=fake_get,
            )

        self.assertEqual(actual, expected_url)
        self.assertEqual(mod.CLIENT_ID, orig_client)
        self.assertEqual(mod.REDIRECT_URI, orig_redirect)
        self.assertEqual(len(calls), 1)

    def test_repeatability_and_isolation_across_interleaved_inputs(self):
        # Step 3: run fixture 1 twice in fresh isolated state, then after fixture 2
        expected_1 = (
            "https://github.com/login/oauth/authorize?"
            "client_id=a&redirect_uri=https%3A%2F%2Fa"
            "&scope=user&response_type=code"
        )
        expected_2 = (
            "https://github.com/login/oauth/authorize?"
            "client_id=other-id&redirect_uri=https%3A%2F%2Fother.test%2Fcb"
            "&scope=read%3Auser&response_type=code"
        )

        with load_github_isolated() as mod1:
            run1 = mod1.create_oauth_link(
                client_id="a",
                redirect_uri="https://a",
                http_get=make_fake_http_get([]),
            )

        with load_github_isolated() as mod2:
            run2 = mod2.create_oauth_link(
                client_id="a",
                redirect_uri="https://a",
                http_get=make_fake_http_get([]),
            )
            interleaved = mod2.create_oauth_link(
                client_id="other-id",
                redirect_uri="https://other.test/cb",
                scope="read:user",
                http_get=make_fake_http_get([]),
            )
            run3_after_other = mod2.create_oauth_link(
                client_id="a",
                redirect_uri="https://a",
                http_get=make_fake_http_get([]),
            )

        self.assertEqual(run1, expected_1)
        self.assertEqual(run2, expected_1)
        self.assertEqual(interleaved, expected_2)
        self.assertEqual(run3_after_other, expected_1)

    def test_main_cli_flow_preserved_with_mocked_io(self):
        # Verify preserved main() workflow works completely offline with mocked I/O
        with load_github_isolated() as mod:
            printed = []

            def fake_get(endpoint, params=None, headers=None):
                if endpoint == "https://github.com/login/oauth/authorize":
                    return _FakeResponse(
                        url="https://github.com/login/oauth/authorize?code=mock"
                    )
                return _FakeResponse(
                    json_data={
                        "name": "Ada",
                        "login": "ada",
                        "total_private_repos": 2,
                    }
                )

            def fake_post(endpoint, params=None, headers=None):
                return _FakeResponse(json_data={"access_token": "tok-123"})

            with (
                patch.object(mod.requests, "get", fake_get),
                patch.object(mod.requests, "post", fake_post),
                patch("builtins.input", return_value="auth-code-1"),
                patch(
                    "builtins.print",
                    side_effect=lambda *args: printed.append(
                        " ".join(map(str, args))
                    ),
                ),
            ):
                mod.main()

        self.assertEqual(
            printed,
            [
                "Follow the link to start the authentication with GitHub: "
                "https://github.com/login/oauth/authorize?code=mock",
                "Exchanged code auth-code-1 with access token: tok-123",
                "Ada (ada) | number of private repositories: 2",
            ],
        )


if __name__ == "__main__":
    unittest.main()
