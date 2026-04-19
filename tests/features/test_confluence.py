"""Tests for Confluence feature client."""

from __future__ import annotations

import json

import pytest
import responses

from chief_of_staff.features.confluence.client import ConfluenceClient


BASE_URL = "https://test.atlassian.net"


@pytest.fixture
def client():
    return ConfluenceClient(base_url=BASE_URL, email="test@example.com", api_token="fake-token")


class TestConfluenceSearch:
    @responses.activate
    def test_search_returns_pages(self, client):
        responses.add(
            responses.GET,
            f"{BASE_URL}/wiki/rest/api/content/search",
            json={
                "results": [
                    {"id": "123", "title": "PRD: AI Widget", "type": "page", "status": "current", "_links": {}},
                    {"id": "456", "title": "Competitive Intel", "type": "page", "status": "current", "_links": {}},
                ]
            },
            status=200,
        )
        results = client.search('label = "prd"')
        assert len(results) == 2
        assert results[0]["id"] == "123"
        assert results[0]["title"] == "PRD: AI Widget"

    @responses.activate
    def test_search_empty_results(self, client):
        responses.add(
            responses.GET,
            f"{BASE_URL}/wiki/rest/api/content/search",
            json={"results": []},
            status=200,
        )
        results = client.search("nothing here")
        assert results == []

    @responses.activate
    def test_search_auth_error(self, client):
        responses.add(
            responses.GET,
            f"{BASE_URL}/wiki/rest/api/content/search",
            json={"message": "Unauthorized"},
            status=401,
        )
        with pytest.raises(Exception):
            client.search("test")


class TestConfluenceGetPage:
    @responses.activate
    def test_get_page_with_body(self, client):
        responses.add(
            responses.GET,
            f"{BASE_URL}/api/v2/pages/123",
            json={
                "id": "123",
                "title": "My PRD",
                "status": "current",
                "body": {"storage": {"value": "<p>Hello</p>"}},
                "version": {"number": 5},
                "spaceId": "SP1",
            },
            status=200,
        )
        page = client.get_page("123")
        assert page["id"] == "123"
        assert page["title"] == "My PRD"
        assert page["body"] == "<p>Hello</p>"
        assert page["version"] == 5

    @responses.activate
    def test_get_page_not_found(self, client):
        responses.add(
            responses.GET,
            f"{BASE_URL}/api/v2/pages/999",
            json={"message": "Not Found"},
            status=404,
        )
        with pytest.raises(Exception):
            client.get_page("999")


class TestConfluenceByLabel:
    @responses.activate
    def test_get_pages_by_label(self, client):
        responses.add(
            responses.GET,
            f"{BASE_URL}/wiki/rest/api/content/search",
            json={
                "results": [
                    {"id": "789", "title": "Competitor Analysis", "type": "page", "status": "current", "_links": {}},
                ]
            },
            status=200,
        )
        results = client.get_pages_by_label("competitive-intel", space_key="AI")
        assert len(results) == 1
        assert results[0]["title"] == "Competitor Analysis"

    @responses.activate
    def test_get_pages_by_label_no_space(self, client):
        responses.add(
            responses.GET,
            f"{BASE_URL}/wiki/rest/api/content/search",
            json={"results": []},
            status=200,
        )
        results = client.get_pages_by_label("prd")
        assert results == []


class TestConfluenceListPages:
    @responses.activate
    def test_list_pages_in_space(self, client):
        responses.add(
            responses.GET,
            f"{BASE_URL}/wiki/rest/api/content/search",
            json={
                "results": [
                    {"id": "1", "title": "Page 1", "type": "page", "status": "current", "_links": {}},
                    {"id": "2", "title": "Page 2", "type": "page", "status": "current", "_links": {}},
                ]
            },
            status=200,
        )
        results = client.list_pages_in_space("AI")
        assert len(results) == 2

    @responses.activate
    def test_list_pages_with_label(self, client):
        responses.add(
            responses.GET,
            f"{BASE_URL}/wiki/rest/api/content/search",
            json={"results": [{"id": "3", "title": "PRD", "type": "page", "status": "current", "_links": {}}]},
            status=200,
        )
        results = client.list_pages_in_space("AI", label="prd")
        assert len(results) == 1


class TestConfluenceRecentlyModified:
    @responses.activate
    def test_get_recently_modified(self, client):
        responses.add(
            responses.GET,
            f"{BASE_URL}/wiki/rest/api/content/search",
            json={
                "results": [
                    {"id": "5", "title": "Updated Doc", "type": "page", "status": "current", "_links": {}},
                ]
            },
            status=200,
        )
        results = client.get_recently_modified("PRODUCT", days=7)
        assert len(results) == 1
        assert results[0]["title"] == "Updated Doc"
