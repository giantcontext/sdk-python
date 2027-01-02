"""GiantContext Python SDK.

Auto-generated from OpenAPI spec. Do not edit manually.
Run "pnpm generate:sdk" to regenerate.
"""

from __future__ import annotations

import asyncio
import time
from typing import Any
from urllib.parse import quote

import httpx

__version__ = "1.0.0"
__all__ = [
    "GiantContext",
    "create_giant_context",
    "GiantContextConfig",
    "GiantContextTimeoutError",
]


class GiantContextTimeoutError(Exception):
    """A call that had no complete answer within its timeout.

    The request may still have reached the API, so whether a write was applied
    is unknown.
    """

    def __init__(self, timeout: float, method: str, endpoint: str):
        super().__init__(f"No answer in {timeout} s: {method} {endpoint}")
        self.timeout = timeout


# ============================================================================
# Configuration
# ============================================================================


class GiantContextConfig:
    """Configuration for the GiantContext SDK."""

    def __init__(
        self,
        api_key: str,
        base_url: str = "https://api.giantcontext.com",
        timeout: float = 30.0,
    ):
        """Initialize SDK configuration.

        Args:
            api_key: Your API key (starts with gct_)
            base_url: Base URL for the API
            timeout: Request timeout in seconds
        """
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout


# ============================================================================
# HTTP Client
# ============================================================================


class GiantContextClient:
    """Internal HTTP client with token management."""

    def __init__(self, config: GiantContextConfig):
        self._config = config
        self._jwt_token: str | None = None
        self._token_expires_at: float = 0
        self._client = httpx.AsyncClient(
            base_url=config.base_url,
            timeout=config.timeout,
            headers={"Content-Type": "application/json", "x-source": "sdk"},
        )

    async def _get_token(self, timeout: float) -> str:
        """Exchange API key for JWT token (cached until expiry)."""
        # Return cached token if still valid (with 60s buffer)
        if self._jwt_token and time.time() < self._token_expires_at - 60:
            return self._jwt_token

        # Exchange API key for JWT
        response = await self._client.post(
            "/auth/token",
            json={"apiKey": self._config.api_key},
            timeout=timeout,
        )
        response.raise_for_status()
        data = response.json()

        self._jwt_token = data["token"]
        # Parse ISO timestamp to epoch
        from datetime import datetime

        expires_at = datetime.fromisoformat(data["expiresAt"].replace("Z", "+00:00"))
        self._token_expires_at = expires_at.timestamp()

        return self._jwt_token

    async def request(
        self,
        endpoint: str,
        method: str = "GET",
        json: dict[str, Any] | None = None,
        params: dict[str, Any] | None = None,
        timeout: float | None = None,
    ) -> Any:
        """Make an authenticated request.

        The timeout, the call's or else the client's, covers the token, the
        request and the whole answer, so an answer that stalls part way is cut
        off too.
        """
        limit = self._config.timeout if timeout is None else timeout
        try:
            return await asyncio.wait_for(
                self._send(endpoint, method, json, params, limit), limit
            )
        except (TimeoutError, httpx.TimeoutException) as error:
            raise GiantContextTimeoutError(limit, method, endpoint) from error

    async def _send(
        self,
        endpoint: str,
        method: str,
        json: dict[str, Any] | None,
        params: dict[str, Any] | None,
        timeout: float,
    ) -> Any:
        token = await self._get_token(timeout)

        response = await self._client.request(
            method=method,
            url=endpoint,
            json=json,
            params=params,
            headers={"Authorization": f"Bearer {token}"},
            timeout=timeout,
        )
        response.raise_for_status()

        if response.status_code == 204:
            return None
        return response.json()

    async def close(self):
        """Close the HTTP client."""
        await self._client.aclose()

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        await self.close()


# ============================================================================
# Base Resource
# ============================================================================


class BaseResource:
    """Base class for API resources."""

    def __init__(self, client: GiantContextClient):
        self._client = client

    async def _request(
        self,
        endpoint: str,
        method: str = "GET",
        json: dict[str, Any] | None = None,
        params: dict[str, Any] | None = None,
        timeout: float | None = None,
    ) -> Any:
        """Make an authenticated request."""
        return await self._client.request(endpoint, method, json, params, timeout)


# ============================================================================
# Resource Classes
# ============================================================================


class APIKeysResource(BaseResource):
    """API Keys API methods."""

    async def list_my_api_keys(
        self,
        page: str | None = None,
        page_size: str | None = None,
        lite: str | None = None,
        sort: str | None = None,
        search: str | None = None,
        name: str | None = None,
        organization_id: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """List your own API keys across organizations; never returns the secret value

        GET /me/api-keys
        """
        endpoint = "/me/api-keys"
        params = {
            "page": page,
            "pageSize": page_size,
            "lite": lite,
            "sort": sort,
            "search": search,
            "name": name,
            "organizationId": organization_id,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )

    async def list_organization_api_keys(
        self,
        organization_id: str,
        page: str | None = None,
        page_size: str | None = None,
        lite: str | None = None,
        sort: str | None = None,
        search: str | None = None,
        name: str | None = None,
        user_id: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """List all API keys in an organization; metadata only, no secret values

        GET /organizations/{organizationId}/api-keys
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/api-keys"
        params = {
            "page": page,
            "pageSize": page_size,
            "lite": lite,
            "sort": sort,
            "search": search,
            "name": name,
            "userId": user_id,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )


class AnalyticsResource(BaseResource):
    """Analytics API methods."""

    async def get_analytics_report(
        self,
        organization_id: str,
        dimension: str,
        page: str | None = None,
        page_size: str | None = None,
        lite: str | None = None,
        project_id: str | None = None,
        app_id: str | None = None,
        start_date: str | None = None,
        end_date: str | None = None,
        interval: str | None = None,
        field: str | None = None,
        limit: str | None = None,
        action: str | None = None,
        app_slug: str | None = None,
        app_type: str | None = None,
        browser: str | None = None,
        category: str | None = None,
        channel: str | None = None,
        city: str | None = None,
        content_type: str | None = None,
        country_code: str | None = None,
        device_type: str | None = None,
        endpoint: str | None = None,
        entity_type: str | None = None,
        hostname: str | None = None,
        http_method: str | None = None,
        kind: str | None = None,
        locale: str | None = None,
        mime_type: str | None = None,
        model: str | None = None,
        os: str | None = None,
        outcome: str | None = None,
        part: str | None = None,
        payments: str | None = None,
        platform: str | None = None,
        project: str | None = None,
        project_slug: str | None = None,
        rating: str | None = None,
        referrer: str | None = None,
        region: str | None = None,
        resource: str | None = None,
        resource_type: str | None = None,
        role: str | None = None,
        sign_ups: str | None = None,
        source: str | None = None,
        source_type: str | None = None,
        status: str | None = None,
        status_code: str | None = None,
        submissions: str | None = None,
        tag: str | None = None,
        template: str | None = None,
        type: str | None = None,
        utm_campaign: str | None = None,
        utm_content: str | None = None,
        utm_medium: str | None = None,
        utm_source: str | None = None,
        utm_term: str | None = None,
        writer: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Run an analytics report

        GET /organizations/{organizationId}/analytics/reports
        """
        endpoint = (
            f"/organizations/{quote(str(organization_id), safe='')}/analytics/reports"
        )
        params = {
            "page": page,
            "pageSize": page_size,
            "lite": lite,
            "dimension": dimension,
            "projectId": project_id,
            "appId": app_id,
            "startDate": start_date,
            "endDate": end_date,
            "interval": interval,
            "field": field,
            "limit": limit,
            "action": action,
            "appSlug": app_slug,
            "appType": app_type,
            "browser": browser,
            "category": category,
            "channel": channel,
            "city": city,
            "contentType": content_type,
            "countryCode": country_code,
            "deviceType": device_type,
            "endpoint": endpoint,
            "entityType": entity_type,
            "hostname": hostname,
            "httpMethod": http_method,
            "kind": kind,
            "locale": locale,
            "mimeType": mime_type,
            "model": model,
            "os": os,
            "outcome": outcome,
            "part": part,
            "payments": payments,
            "platform": platform,
            "project": project,
            "projectSlug": project_slug,
            "rating": rating,
            "referrer": referrer,
            "region": region,
            "resource": resource,
            "resourceType": resource_type,
            "role": role,
            "sign_ups": sign_ups,
            "source": source,
            "sourceType": source_type,
            "status": status,
            "statusCode": status_code,
            "submissions": submissions,
            "tag": tag,
            "template": template,
            "type": type,
            "utm_campaign": utm_campaign,
            "utm_content": utm_content,
            "utm_medium": utm_medium,
            "utm_source": utm_source,
            "utm_term": utm_term,
            "writer": writer,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )


class AppMembersResource(BaseResource):
    """App Members API methods."""

    async def get_app_member(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        member_id: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Get an app member by ID

        GET /organizations/{organizationId}/projects/{projectId}/apps/{appId}/members/{memberId}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/{quote(str(app_id), safe='')}/members/{quote(str(member_id), safe='')}"
        return await self._request(endpoint, method="GET", timeout=timeout)

    async def list_app_members(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        page: str | None = None,
        page_size: str | None = None,
        lite: str | None = None,
        sort: str | None = None,
        search: str | None = None,
        role: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """List an app's members

        GET /organizations/{organizationId}/projects/{projectId}/apps/{appId}/members
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/{quote(str(app_id), safe='')}/members"
        params = {
            "page": page,
            "pageSize": page_size,
            "lite": lite,
            "sort": sort,
            "search": search,
            "role": role,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )


class BugReportsResource(BaseResource):
    """Bug Reports API methods."""

    async def list_my_bug_reports(
        self,
        page: str | None = None,
        page_size: str | None = None,
        lite: str | None = None,
        sort: str | None = None,
        search: str | None = None,
        status: str | None = None,
        severity: str | None = None,
        source: str | None = None,
        report_count: str | None = None,
        created_at: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """List bug reports you filed, with severity, status and GitHub issue link

        GET /me/bug-reports
        """
        endpoint = "/me/bug-reports"
        params = {
            "page": page,
            "pageSize": page_size,
            "lite": lite,
            "sort": sort,
            "search": search,
            "status": status,
            "severity": severity,
            "source": source,
            "reportCount": report_count,
            "createdAt": created_at,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )

    async def list_bug_report_comments(
        self,
        bug_report_id: str,
        page: str | None = None,
        page_size: str | None = None,
        lite: str | None = None,
        sort: str | None = None,
        search: str | None = None,
        author: str | None = None,
        source: str | None = None,
        created_at: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """List comments for a bug report

        GET /me/bug-reports/{bugReportId}/comments
        """
        endpoint = f"/me/bug-reports/{quote(str(bug_report_id), safe='')}/comments"
        params = {
            "page": page,
            "pageSize": page_size,
            "lite": lite,
            "sort": sort,
            "search": search,
            "author": author,
            "source": source,
            "createdAt": created_at,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )


class BuilderResource(BaseResource):
    """Builder API methods."""

    async def delete_element(
        self,
        organization_id: str,
        project_id: str,
        data: dict[str, Any],
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Delete an element from a document

        POST /organizations/{organizationId}/projects/{projectId}/content/elements/delete
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/content/elements/delete"
        return await self._request(endpoint, method="POST", json=data, timeout=timeout)

    async def insert_element(
        self,
        organization_id: str,
        project_id: str,
        data: dict[str, Any],
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Add an element to a document

        POST /organizations/{organizationId}/projects/{projectId}/content/elements/insert
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/content/elements/insert"
        return await self._request(endpoint, method="POST", json=data, timeout=timeout)

    async def update_element(
        self,
        organization_id: str,
        project_id: str,
        data: dict[str, Any],
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Change an element's attributes or words

        POST /organizations/{organizationId}/projects/{projectId}/content/elements/update
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/content/elements/update"
        return await self._request(endpoint, method="POST", json=data, timeout=timeout)

    async def move_element(
        self,
        organization_id: str,
        project_id: str,
        data: dict[str, Any],
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Move an element within its document

        POST /organizations/{organizationId}/projects/{projectId}/content/elements/move
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/content/elements/move"
        return await self._request(endpoint, method="POST", json=data, timeout=timeout)

    async def set_content_visibility(
        self,
        organization_id: str,
        project_id: str,
        data: dict[str, Any],
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Set content visibility

        POST /organizations/{organizationId}/projects/{projectId}/content/visibility
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/content/visibility"
        return await self._request(endpoint, method="POST", json=data, timeout=timeout)

    async def unpublish_content(
        self,
        organization_id: str,
        project_id: str,
        data: dict[str, Any],
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Unpublish content

        POST /organizations/{organizationId}/projects/{projectId}/content/unpublish
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/content/unpublish"
        return await self._request(endpoint, method="POST", json=data, timeout=timeout)

    async def get_content_register(
        self, organization_id: str, project_id: str, *, timeout: float | None = None
    ) -> dict[str, Any]:
        """List document kinds and their fields

        GET /organizations/{organizationId}/projects/{projectId}/content/register
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/content/register"
        return await self._request(endpoint, method="GET", timeout=timeout)

    async def get_content_outline(
        self,
        organization_id: str,
        project_id: str,
        content_type: str,
        content_id: str,
        element_id: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Get a document's outline

        GET /organizations/{organizationId}/projects/{projectId}/content/outline
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/content/outline"
        params = {
            "contentType": content_type,
            "contentId": content_id,
            "elementId": element_id,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )

    async def publish_content(
        self,
        organization_id: str,
        project_id: str,
        data: dict[str, Any],
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Publish content

        POST /organizations/{organizationId}/projects/{projectId}/content/publish
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/content/publish"
        return await self._request(endpoint, method="POST", json=data, timeout=timeout)

    async def search_content(
        self,
        organization_id: str,
        project_id: str,
        query: str | None = None,
        block_types: list[str] | None = None,
        content_types: list[str] | None = None,
        status: str | None = None,
        limit: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Find a string or a block type inside content

        GET /organizations/{organizationId}/projects/{projectId}/content/search
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/content/search"
        params = {
            "query": query,
            "blockTypes": block_types,
            "contentTypes": content_types,
            "status": status,
            "limit": limit,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )

    async def list_contents(
        self,
        organization_id: str,
        project_id: str,
        content_type: str,
        app_id: str,
        page: str | None = None,
        page_size: str | None = None,
        lite: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """List an app's documents of one kind

        GET /organizations/{organizationId}/projects/{projectId}/content/list
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/content/list"
        params = {
            "page": page,
            "pageSize": page_size,
            "lite": lite,
            "contentType": content_type,
            "appId": app_id,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )

    async def get_content_text(
        self,
        organization_id: str,
        project_id: str,
        content_type: str,
        content_id: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Read a document's words as Markdown

        GET /organizations/{organizationId}/projects/{projectId}/content/text
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/content/text"
        params = {
            "contentType": content_type,
            "contentId": content_id,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )

    async def get_content(
        self,
        organization_id: str,
        project_id: str,
        content_type: str,
        content_id: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Get a document to edit

        GET /organizations/{organizationId}/projects/{projectId}/content
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/content"
        params = {
            "contentType": content_type,
            "contentId": content_id,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )

    async def create_content(
        self,
        organization_id: str,
        project_id: str,
        data: dict[str, Any],
        *,
        timeout: float | None = None,
    ) -> Any:
        """Create a document of any kind

        POST /organizations/{organizationId}/projects/{projectId}/content
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/content"
        return await self._request(endpoint, method="POST", json=data, timeout=timeout)

    async def update_content(
        self,
        organization_id: str,
        project_id: str,
        data: dict[str, Any],
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Replace a document's whole markup

        PUT /organizations/{organizationId}/projects/{projectId}/content
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/content"
        return await self._request(endpoint, method="PUT", json=data, timeout=timeout)

    async def delete_content(
        self,
        organization_id: str,
        project_id: str,
        content_type: str,
        content_id: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Delete a document

        DELETE /organizations/{organizationId}/projects/{projectId}/content
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/content"
        params = {
            "contentType": content_type,
            "contentId": content_id,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="DELETE", params=params, timeout=timeout
        )

    async def update_content_meta(
        self,
        organization_id: str,
        project_id: str,
        data: dict[str, Any],
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Change a document's fields

        PATCH /organizations/{organizationId}/projects/{projectId}/content
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/content"
        return await self._request(endpoint, method="PATCH", json=data, timeout=timeout)


class CRMResource(BaseResource):
    """CRM API methods."""

    async def get_crm_activity(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        activity_id: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Get a CRM activity

        GET /organizations/{organizationId}/projects/{projectId}/apps/crm/{appId}/activities/{activityId}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/crm/{quote(str(app_id), safe='')}/activities/{quote(str(activity_id), safe='')}"
        return await self._request(endpoint, method="GET", timeout=timeout)

    async def list_crm_activities(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        page: str | None = None,
        page_size: str | None = None,
        lite: str | None = None,
        sort: str | None = None,
        search: str | None = None,
        contact_id: str | None = None,
        company_id: str | None = None,
        deal_id: str | None = None,
        written_by: str | None = None,
        created_at: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """List a CRM app's activities

        GET /organizations/{organizationId}/projects/{projectId}/apps/crm/{appId}/activities
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/crm/{quote(str(app_id), safe='')}/activities"
        params = {
            "page": page,
            "pageSize": page_size,
            "lite": lite,
            "sort": sort,
            "search": search,
            "contactId": contact_id,
            "companyId": company_id,
            "dealId": deal_id,
            "writtenBy": written_by,
            "createdAt": created_at,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )

    async def log_crm_activity(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        data: dict[str, Any],
        *,
        timeout: float | None = None,
    ) -> Any:
        """Log a CRM activity

        POST /organizations/{organizationId}/projects/{projectId}/apps/crm/{appId}/activities
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/crm/{quote(str(app_id), safe='')}/activities"
        return await self._request(endpoint, method="POST", json=data, timeout=timeout)

    async def list_crm_company_activities(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        company_id: str,
        page: str | None = None,
        page_size: str | None = None,
        lite: str | None = None,
        sort: str | None = None,
        search: str | None = None,
        written_by: str | None = None,
        contact_id: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """List a company's CRM activities

        GET /organizations/{organizationId}/projects/{projectId}/apps/crm/{appId}/companies/{companyId}/activities
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/crm/{quote(str(app_id), safe='')}/companies/{quote(str(company_id), safe='')}/activities"
        params = {
            "page": page,
            "pageSize": page_size,
            "lite": lite,
            "sort": sort,
            "search": search,
            "writtenBy": written_by,
            "contactId": contact_id,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )

    async def list_crm_company_contacts(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        company_id: str,
        page: str | None = None,
        page_size: str | None = None,
        lite: str | None = None,
        sort: str | None = None,
        search: str | None = None,
        status: str | None = None,
        source: str | None = None,
        title: str | None = None,
        department: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """List a company's CRM contacts

        GET /organizations/{organizationId}/projects/{projectId}/apps/crm/{appId}/companies/{companyId}/contacts
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/crm/{quote(str(app_id), safe='')}/companies/{quote(str(company_id), safe='')}/contacts"
        params = {
            "page": page,
            "pageSize": page_size,
            "lite": lite,
            "sort": sort,
            "search": search,
            "status": status,
            "source": source,
            "title": title,
            "department": department,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )

    async def list_crm_company_timeline(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        company_id: str,
        page: str | None = None,
        page_size: str | None = None,
        lite: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """List the activity of a company's people

        GET /organizations/{organizationId}/projects/{projectId}/apps/crm/{appId}/companies/{companyId}/edges
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/crm/{quote(str(app_id), safe='')}/companies/{quote(str(company_id), safe='')}/edges"
        params = {
            "page": page,
            "pageSize": page_size,
            "lite": lite,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )

    async def get_crm_company(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        company_id: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Get a CRM company

        GET /organizations/{organizationId}/projects/{projectId}/apps/crm/{appId}/companies/{companyId}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/crm/{quote(str(app_id), safe='')}/companies/{quote(str(company_id), safe='')}"
        return await self._request(endpoint, method="GET", timeout=timeout)

    async def list_crm_companies(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        page: str | None = None,
        page_size: str | None = None,
        lite: str | None = None,
        sort: str | None = None,
        search: str | None = None,
        name: str | None = None,
        industry: str | None = None,
        size: str | None = None,
        email: str | None = None,
        website: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """List CRM companies

        GET /organizations/{organizationId}/projects/{projectId}/apps/crm/{appId}/companies
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/crm/{quote(str(app_id), safe='')}/companies"
        params = {
            "page": page,
            "pageSize": page_size,
            "lite": lite,
            "sort": sort,
            "search": search,
            "name": name,
            "industry": industry,
            "size": size,
            "email": email,
            "website": website,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )

    async def get_crm_deal(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        deal_id: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Get a CRM deal

        GET /organizations/{organizationId}/projects/{projectId}/apps/crm/{appId}/deals/{dealId}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/crm/{quote(str(app_id), safe='')}/deals/{quote(str(deal_id), safe='')}"
        return await self._request(endpoint, method="GET", timeout=timeout)

    async def delete_crm_deal(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        deal_id: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Delete deal

        DELETE /organizations/{organizationId}/projects/{projectId}/apps/crm/{appId}/deals/{dealId}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/crm/{quote(str(app_id), safe='')}/deals/{quote(str(deal_id), safe='')}"
        return await self._request(endpoint, method="DELETE", timeout=timeout)

    async def update_crm_deal(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        deal_id: str,
        data: dict[str, Any],
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Update deal

        PATCH /organizations/{organizationId}/projects/{projectId}/apps/crm/{appId}/deals/{dealId}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/crm/{quote(str(app_id), safe='')}/deals/{quote(str(deal_id), safe='')}"
        return await self._request(endpoint, method="PATCH", json=data, timeout=timeout)

    async def list_crm_deals(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        page: str | None = None,
        page_size: str | None = None,
        lite: str | None = None,
        sort: str | None = None,
        search: str | None = None,
        stage: str | None = None,
        outcome: str | None = None,
        company_id: str | None = None,
        person_id: str | None = None,
        expected_close: str | None = None,
        closed_at: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """List CRM deals

        GET /organizations/{organizationId}/projects/{projectId}/apps/crm/{appId}/deals
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/crm/{quote(str(app_id), safe='')}/deals"
        params = {
            "page": page,
            "pageSize": page_size,
            "lite": lite,
            "sort": sort,
            "search": search,
            "stage": stage,
            "outcome": outcome,
            "companyId": company_id,
            "personId": person_id,
            "expectedClose": expected_close,
            "closedAt": closed_at,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )

    async def create_crm_deal(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        data: dict[str, Any],
        *,
        timeout: float | None = None,
    ) -> Any:
        """Create deal

        POST /organizations/{organizationId}/projects/{projectId}/apps/crm/{appId}/deals
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/crm/{quote(str(app_id), safe='')}/deals"
        return await self._request(endpoint, method="POST", json=data, timeout=timeout)

    async def get_crm_deal_report(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        start_date: str | None = None,
        end_date: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Report a CRM app's deals

        GET /organizations/{organizationId}/projects/{projectId}/apps/crm/{appId}/deals/report
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/crm/{quote(str(app_id), safe='')}/deals/report"
        params = {
            "startDate": start_date,
            "endDate": end_date,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )


class ChatResource(BaseResource):
    """Chat API methods."""

    async def get_chat_conversation(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        conversation_id: str,
        cursor: str | None = None,
        cursor_id: str | None = None,
        direction: str | None = None,
        limit: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Get a chat conversation

        GET /organizations/{organizationId}/projects/{projectId}/apps/chat/{appId}/conversations/{conversationId}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/chat/{quote(str(app_id), safe='')}/conversations/{quote(str(conversation_id), safe='')}"
        params = {
            "cursor": cursor,
            "cursorId": cursor_id,
            "direction": direction,
            "limit": limit,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )

    async def reply_to_chat_conversation(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        conversation_id: str,
        data: dict[str, Any],
        *,
        timeout: float | None = None,
    ) -> Any:
        """Reply into a chat conversation as a human operator

        POST /organizations/{organizationId}/projects/{projectId}/apps/chat/{appId}/conversations/{conversationId}/reply
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/chat/{quote(str(app_id), safe='')}/conversations/{quote(str(conversation_id), safe='')}/reply"
        return await self._request(endpoint, method="POST", json=data, timeout=timeout)

    async def take_over_chat_conversation(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        conversation_id: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Take over a chat conversation from the AI

        POST /organizations/{organizationId}/projects/{projectId}/apps/chat/{appId}/conversations/{conversationId}/takeover
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/chat/{quote(str(app_id), safe='')}/conversations/{quote(str(conversation_id), safe='')}/takeover"
        return await self._request(endpoint, method="POST", timeout=timeout)

    async def release_chat_conversation(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        conversation_id: str,
        *,
        timeout: float | None = None,
    ) -> Any:
        """Release a chat conversation back to the AI

        DELETE /organizations/{organizationId}/projects/{projectId}/apps/chat/{appId}/conversations/{conversationId}/takeover
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/chat/{quote(str(app_id), safe='')}/conversations/{quote(str(conversation_id), safe='')}/takeover"
        return await self._request(endpoint, method="DELETE", timeout=timeout)

    async def get_chat_conversation_timeline(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        conversation_id: str,
        page: str | None = None,
        page_size: str | None = None,
        lite: str | None = None,
        limit: int | None = None,
        *,
        timeout: float | None = None,
    ) -> list[dict[str, Any]]:
        """Get a chat visitor's activity trail

        GET /organizations/{organizationId}/projects/{projectId}/apps/chat/{appId}/conversations/{conversationId}/timeline
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/chat/{quote(str(app_id), safe='')}/conversations/{quote(str(conversation_id), safe='')}/timeline"
        params = {
            "page": page,
            "pageSize": page_size,
            "lite": lite,
            "limit": limit,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )

    async def list_chat_conversations(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        page: str | None = None,
        page_size: str | None = None,
        lite: str | None = None,
        sort: str | None = None,
        search: str | None = None,
        visitor_id: str | None = None,
        user_id: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """List chat conversations

        GET /organizations/{organizationId}/projects/{projectId}/apps/chat/{appId}/conversations
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/chat/{quote(str(app_id), safe='')}/conversations"
        params = {
            "page": page,
            "pageSize": page_size,
            "lite": lite,
            "sort": sort,
            "search": search,
            "visitorId": visitor_id,
            "userId": user_id,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )

    async def get_chat_document(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Get the chat a chat app shows on a site

        GET /organizations/{organizationId}/projects/{projectId}/apps/chat/{appId}/document
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/chat/{quote(str(app_id), safe='')}/document"
        return await self._request(endpoint, method="GET", timeout=timeout)

    async def list_chat_escalations(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        page: str | None = None,
        page_size: str | None = None,
        lite: str | None = None,
        sort: str | None = None,
        search: str | None = None,
        status: str | None = None,
        visitor_email: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """List chat escalations

        GET /organizations/{organizationId}/projects/{projectId}/apps/chat/{appId}/escalations
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/chat/{quote(str(app_id), safe='')}/escalations"
        params = {
            "page": page,
            "pageSize": page_size,
            "lite": lite,
            "sort": sort,
            "search": search,
            "status": status,
            "visitorEmail": visitor_email,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )


class CollectionsResource(BaseResource):
    """Collections API methods."""

    async def get_collection_item(
        self,
        organization_id: str,
        project_id: str,
        collection_key: str,
        item_id: str,
        app_id: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Read one item of a collection

        GET /organizations/{organizationId}/projects/{projectId}/collections/{collectionKey}/items/{itemId}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/collections/{quote(str(collection_key), safe='')}/items/{quote(str(item_id), safe='')}"
        params = {
            "appId": app_id,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )

    async def delete_collection_item(
        self,
        organization_id: str,
        project_id: str,
        collection_key: str,
        item_id: str,
        app_id: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Remove an item from a collection

        DELETE /organizations/{organizationId}/projects/{projectId}/collections/{collectionKey}/items/{itemId}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/collections/{quote(str(collection_key), safe='')}/items/{quote(str(item_id), safe='')}"
        params = {
            "appId": app_id,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="DELETE", params=params, timeout=timeout
        )

    async def update_collection_item(
        self,
        organization_id: str,
        project_id: str,
        collection_key: str,
        item_id: str,
        data: dict[str, Any],
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Change an item of a collection

        PATCH /organizations/{organizationId}/projects/{projectId}/collections/{collectionKey}/items/{itemId}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/collections/{quote(str(collection_key), safe='')}/items/{quote(str(item_id), safe='')}"
        return await self._request(endpoint, method="PATCH", json=data, timeout=timeout)

    async def list_collection_readers(
        self,
        organization_id: str,
        project_id: str,
        collection_key: str,
        page: str | None = None,
        page_size: str | None = None,
        lite: str | None = None,
        handle: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """List a collection's readers

        GET /organizations/{organizationId}/projects/{projectId}/collections/{collectionKey}/readers
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/collections/{quote(str(collection_key), safe='')}/readers"
        params = {
            "page": page,
            "pageSize": page_size,
            "lite": lite,
            "handle": handle,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )

    async def list_collection_items(
        self,
        organization_id: str,
        project_id: str,
        collection_key: str,
        page: str | None = None,
        page_size: str | None = None,
        lite: str | None = None,
        app_id: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """List a collection's items

        GET /organizations/{organizationId}/projects/{projectId}/collections/{collectionKey}/items
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/collections/{quote(str(collection_key), safe='')}/items"
        params = {
            "page": page,
            "pageSize": page_size,
            "lite": lite,
            "appId": app_id,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )

    async def create_collection_item(
        self,
        organization_id: str,
        project_id: str,
        collection_key: str,
        data: dict[str, Any],
        *,
        timeout: float | None = None,
    ) -> Any:
        """Add an item to a collection

        POST /organizations/{organizationId}/projects/{projectId}/collections/{collectionKey}/items
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/collections/{quote(str(collection_key), safe='')}/items"
        return await self._request(endpoint, method="POST", json=data, timeout=timeout)

    async def get_collection_register(
        self, organization_id: str, project_id: str, *, timeout: float | None = None
    ) -> dict[str, Any]:
        """Read the collection register

        GET /organizations/{organizationId}/projects/{projectId}/collections
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/collections"
        return await self._request(endpoint, method="GET", timeout=timeout)


class ContentVersionsResource(BaseResource):
    """Content Versions API methods."""

    async def restore_content_version(
        self,
        organization_id: str,
        project_id: str,
        version_id: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Restore a content version

        POST /organizations/{organizationId}/projects/{projectId}/content-versions/{versionId}/restore
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/content-versions/{quote(str(version_id), safe='')}/restore"
        return await self._request(endpoint, method="POST", timeout=timeout)

    async def get_content_version(
        self,
        organization_id: str,
        project_id: str,
        version_id: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Get a content version

        GET /organizations/{organizationId}/projects/{projectId}/content-versions/{versionId}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/content-versions/{quote(str(version_id), safe='')}"
        return await self._request(endpoint, method="GET", timeout=timeout)

    async def list_content_versions(
        self,
        organization_id: str,
        project_id: str,
        content_type: str,
        content_id: str,
        page: str | None = None,
        page_size: str | None = None,
        lite: str | None = None,
        sort: str | None = None,
        search: str | None = None,
        source: str | None = None,
        created_by: str | None = None,
        version: str | None = None,
        created_at: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """List a document's version history

        GET /organizations/{organizationId}/projects/{projectId}/content-versions
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/content-versions"
        params = {
            "page": page,
            "pageSize": page_size,
            "lite": lite,
            "sort": sort,
            "search": search,
            "source": source,
            "createdBy": created_by,
            "version": version,
            "createdAt": created_at,
            "contentType": content_type,
            "contentId": content_id,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )


class DevelopersResource(BaseResource):
    """Developers API methods."""

    async def get_developers_doc_category(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        category_id: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Get one category's own fields

        GET /organizations/{organizationId}/projects/{projectId}/apps/developers/{appId}/categories/{categoryId}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/developers/{quote(str(app_id), safe='')}/categories/{quote(str(category_id), safe='')}"
        return await self._request(endpoint, method="GET", timeout=timeout)

    async def delete_developers_doc_category(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        category_id: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Delete developer doc category

        DELETE /organizations/{organizationId}/projects/{projectId}/apps/developers/{appId}/categories/{categoryId}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/developers/{quote(str(app_id), safe='')}/categories/{quote(str(category_id), safe='')}"
        return await self._request(endpoint, method="DELETE", timeout=timeout)

    async def update_developers_doc_category_meta(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        category_id: str,
        data: dict[str, Any],
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Edit a developer docs category's text

        PATCH /organizations/{organizationId}/projects/{projectId}/apps/developers/{appId}/categories/{categoryId}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/developers/{quote(str(app_id), safe='')}/categories/{quote(str(category_id), safe='')}"
        return await self._request(endpoint, method="PATCH", json=data, timeout=timeout)

    async def list_developers_doc_categories(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        page: str | None = None,
        page_size: str | None = None,
        lite: str | None = None,
        sort: str | None = None,
        search: str | None = None,
        slug: str | None = None,
        icon: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """List developer docs categories

        GET /organizations/{organizationId}/projects/{projectId}/apps/developers/{appId}/categories
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/developers/{quote(str(app_id), safe='')}/categories"
        params = {
            "page": page,
            "pageSize": page_size,
            "lite": lite,
            "sort": sort,
            "search": search,
            "slug": slug,
            "icon": icon,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )

    async def create_developers_doc_category(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        data: dict[str, Any],
        *,
        timeout: float | None = None,
    ) -> Any:
        """Create a developer docs category

        POST /organizations/{organizationId}/projects/{projectId}/apps/developers/{appId}/categories
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/developers/{quote(str(app_id), safe='')}/categories"
        return await self._request(endpoint, method="POST", json=data, timeout=timeout)

    async def get_developers_doc(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        doc_id: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Get one doc with its markup, copy, page fields and shell

        GET /organizations/{organizationId}/projects/{projectId}/apps/developers/{appId}/docs/{docId}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/developers/{quote(str(app_id), safe='')}/docs/{quote(str(doc_id), safe='')}"
        return await self._request(endpoint, method="GET", timeout=timeout)

    async def delete_developers_doc(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        doc_id: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Delete developer doc

        DELETE /organizations/{organizationId}/projects/{projectId}/apps/developers/{appId}/docs/{docId}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/developers/{quote(str(app_id), safe='')}/docs/{quote(str(doc_id), safe='')}"
        return await self._request(endpoint, method="DELETE", timeout=timeout)

    async def update_developers_doc_meta(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        doc_id: str,
        data: dict[str, Any],
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Update a developer doc's title, slug, SEO, excerpt, tags, images, shell, categories and menu position

        PATCH /organizations/{organizationId}/projects/{projectId}/apps/developers/{appId}/docs/{docId}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/developers/{quote(str(app_id), safe='')}/docs/{quote(str(doc_id), safe='')}"
        return await self._request(endpoint, method="PATCH", json=data, timeout=timeout)

    async def list_developers_docs(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        page: str | None = None,
        page_size: str | None = None,
        lite: str | None = None,
        sort: str | None = None,
        search: str | None = None,
        status: str | None = None,
        is_listed: str | None = None,
        category_id: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """List docs in a developer portal, newest first

        GET /organizations/{organizationId}/projects/{projectId}/apps/developers/{appId}/docs
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/developers/{quote(str(app_id), safe='')}/docs"
        params = {
            "page": page,
            "pageSize": page_size,
            "lite": lite,
            "sort": sort,
            "search": search,
            "status": status,
            "isListed": is_listed,
            "categoryId": category_id,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )

    async def create_developers_doc(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        data: dict[str, Any],
        *,
        timeout: float | None = None,
    ) -> Any:
        """Create a doc, empty or holding its markup; slug must be unique, status defaults to draft

        POST /organizations/{organizationId}/projects/{projectId}/apps/developers/{appId}/docs
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/developers/{quote(str(app_id), safe='')}/docs"
        return await self._request(endpoint, method="POST", json=data, timeout=timeout)

    async def update_developers_landing_meta(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        data: dict[str, Any],
        draft_id: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Update the developer portal landing page's title, SEO, excerpt, tags, images and shell

        PATCH /organizations/{organizationId}/projects/{projectId}/apps/developers/{appId}/landing
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/developers/{quote(str(app_id), safe='')}/landing"
        params = {
            "draftId": draft_id,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="PATCH", json=data, params=params, timeout=timeout
        )

    async def get_developers_sync_logs(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Get the SDK and OpenAPI sync status and recent runs; diagnostic only, starts nothing

        GET /organizations/{organizationId}/projects/{projectId}/apps/developers/{appId}/sync-logs
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/developers/{quote(str(app_id), safe='')}/sync-logs"
        return await self._request(endpoint, method="GET", timeout=timeout)


class DraftsResource(BaseResource):
    """Drafts API methods."""

    async def unarchive_draft(
        self,
        organization_id: str,
        project_id: str,
        draft_id: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Unarchive a draft

        POST /organizations/{organizationId}/projects/{projectId}/mind/drafts/{draftId}/unarchive
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/mind/drafts/{quote(str(draft_id), safe='')}/unarchive"
        return await self._request(endpoint, method="POST", timeout=timeout)

    async def archive_draft(
        self,
        organization_id: str,
        project_id: str,
        draft_id: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Archive a draft

        POST /organizations/{organizationId}/projects/{projectId}/mind/drafts/{draftId}/archive
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/mind/drafts/{quote(str(draft_id), safe='')}/archive"
        return await self._request(endpoint, method="POST", timeout=timeout)

    async def generate_edit_draft(
        self,
        organization_id: str,
        project_id: str,
        data: dict[str, Any],
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Draft AI edits to existing content

        POST /organizations/{organizationId}/projects/{projectId}/drafts/generate/edit
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/drafts/generate/edit"
        return await self._request(endpoint, method="POST", json=data, timeout=timeout)

    async def get_draft(
        self,
        organization_id: str,
        project_id: str,
        draft_id: str,
        lite: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Get a draft and its build status

        GET /organizations/{organizationId}/projects/{projectId}/mind/drafts/{draftId}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/mind/drafts/{quote(str(draft_id), safe='')}"
        params = {
            "lite": lite,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )

    async def delete_draft(
        self,
        organization_id: str,
        project_id: str,
        draft_id: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Delete a draft

        DELETE /organizations/{organizationId}/projects/{projectId}/mind/drafts/{draftId}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/mind/drafts/{quote(str(draft_id), safe='')}"
        return await self._request(endpoint, method="DELETE", timeout=timeout)

    async def generate_new_draft(
        self,
        organization_id: str,
        project_id: str,
        data: dict[str, Any],
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Draft new content from a prompt

        POST /organizations/{organizationId}/projects/{projectId}/drafts/generate/new
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/drafts/generate/new"
        return await self._request(endpoint, method="POST", json=data, timeout=timeout)

    async def create_edit_draft(
        self,
        organization_id: str,
        project_id: str,
        data: dict[str, Any],
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Create a copy-on-write draft of existing content for manual editing, no AI

        POST /organizations/{organizationId}/projects/{projectId}/drafts/edit
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/drafts/edit"
        return await self._request(endpoint, method="POST", json=data, timeout=timeout)

    async def list_drafts(
        self,
        organization_id: str,
        project_id: str,
        page: str | None = None,
        page_size: str | None = None,
        lite: str | None = None,
        sort: str | None = None,
        search: str | None = None,
        status: str | None = None,
        name: str | None = None,
        prompt: str | None = None,
        content_type: str | None = None,
        created_at: str | None = None,
        updated_at: str | None = None,
        include_archived: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """List a project's drafts

        GET /organizations/{organizationId}/projects/{projectId}/mind/drafts
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/mind/drafts"
        params = {
            "page": page,
            "pageSize": page_size,
            "lite": lite,
            "sort": sort,
            "search": search,
            "status": status,
            "name": name,
            "prompt": prompt,
            "contentType": content_type,
            "createdAt": created_at,
            "updatedAt": updated_at,
            "includeArchived": include_archived,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )


class EmailResource(BaseResource):
    """Email API methods."""

    async def send_transactional_email(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        data: dict[str, Any],
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Send transactional email

        POST /organizations/{organizationId}/projects/{projectId}/apps/email/{appId}/actions/send
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/email/{quote(str(app_id), safe='')}/actions/send"
        return await self._request(endpoint, method="POST", json=data, timeout=timeout)

    async def get_contact_email_timeline(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        contact_id: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Get a contact's email timeline

        GET /organizations/{organizationId}/projects/{projectId}/apps/email/{appId}/contacts/{contactId}/timeline
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/email/{quote(str(app_id), safe='')}/contacts/{quote(str(contact_id), safe='')}/timeline"
        return await self._request(endpoint, method="GET", timeout=timeout)

    async def get_email(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        email_id: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Get one email with its markup, copy, subject and status

        GET /organizations/{organizationId}/projects/{projectId}/apps/email/{appId}/emails/{emailId}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/email/{quote(str(app_id), safe='')}/emails/{quote(str(email_id), safe='')}"
        return await self._request(endpoint, method="GET", timeout=timeout)

    async def delete_email(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        email_id: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Delete email

        DELETE /organizations/{organizationId}/projects/{projectId}/apps/email/{appId}/emails/{emailId}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/email/{quote(str(app_id), safe='')}/emails/{quote(str(email_id), safe='')}"
        return await self._request(endpoint, method="DELETE", timeout=timeout)

    async def update_email_meta(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        email_id: str,
        data: dict[str, Any],
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Update an email's name, slug, subject, preheader, send-trigger sentence, header and footer, not its markup or status

        PATCH /organizations/{organizationId}/projects/{projectId}/apps/email/{appId}/emails/{emailId}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/email/{quote(str(app_id), safe='')}/emails/{quote(str(email_id), safe='')}"
        return await self._request(endpoint, method="PATCH", json=data, timeout=timeout)

    async def list_emails(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        page: str | None = None,
        page_size: str | None = None,
        lite: str | None = None,
        sort: str | None = None,
        search: str | None = None,
        status: str | None = None,
        slug: str | None = None,
        name: str | None = None,
        header_id: str | None = None,
        footer_id: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """List emails in an email app, A to Z by name unless sorted

        GET /organizations/{organizationId}/projects/{projectId}/apps/email/{appId}/emails
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/email/{quote(str(app_id), safe='')}/emails"
        params = {
            "page": page,
            "pageSize": page_size,
            "lite": lite,
            "sort": sort,
            "search": search,
            "status": status,
            "slug": slug,
            "name": name,
            "headerId": header_id,
            "footerId": footer_id,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )

    async def get_email_footer(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        footer_id: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Get one email footer with its markup and copy

        GET /organizations/{organizationId}/projects/{projectId}/apps/email/{appId}/footers/{footerId}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/email/{quote(str(app_id), safe='')}/footers/{quote(str(footer_id), safe='')}"
        return await self._request(endpoint, method="GET", timeout=timeout)

    async def delete_email_footer(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        footer_id: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Delete email footer

        DELETE /organizations/{organizationId}/projects/{projectId}/apps/email/{appId}/footers/{footerId}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/email/{quote(str(app_id), safe='')}/footers/{quote(str(footer_id), safe='')}"
        return await self._request(endpoint, method="DELETE", timeout=timeout)

    async def list_email_footers(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        page: str | None = None,
        page_size: str | None = None,
        lite: str | None = None,
        sort: str | None = None,
        search: str | None = None,
        name: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """List footers in an email app, A to Z by name unless sorted

        GET /organizations/{organizationId}/projects/{projectId}/apps/email/{appId}/footers
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/email/{quote(str(app_id), safe='')}/footers"
        params = {
            "page": page,
            "pageSize": page_size,
            "lite": lite,
            "sort": sort,
            "search": search,
            "name": name,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )

    async def create_email_footer(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        data: dict[str, Any],
        *,
        timeout: float | None = None,
    ) -> Any:
        """Create a reusable email footer, empty or holding its markup

        POST /organizations/{organizationId}/projects/{projectId}/apps/email/{appId}/footers
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/email/{quote(str(app_id), safe='')}/footers"
        return await self._request(endpoint, method="POST", json=data, timeout=timeout)

    async def get_email_header(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        header_id: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Get one email header with its markup and copy

        GET /organizations/{organizationId}/projects/{projectId}/apps/email/{appId}/headers/{headerId}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/email/{quote(str(app_id), safe='')}/headers/{quote(str(header_id), safe='')}"
        return await self._request(endpoint, method="GET", timeout=timeout)

    async def delete_email_header(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        header_id: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Delete email header

        DELETE /organizations/{organizationId}/projects/{projectId}/apps/email/{appId}/headers/{headerId}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/email/{quote(str(app_id), safe='')}/headers/{quote(str(header_id), safe='')}"
        return await self._request(endpoint, method="DELETE", timeout=timeout)

    async def list_email_headers(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        page: str | None = None,
        page_size: str | None = None,
        lite: str | None = None,
        sort: str | None = None,
        search: str | None = None,
        name: str | None = None,
        created_at: str | None = None,
        updated_at: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """List headers in an email app, A to Z by name unless sorted

        GET /organizations/{organizationId}/projects/{projectId}/apps/email/{appId}/headers
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/email/{quote(str(app_id), safe='')}/headers"
        params = {
            "page": page,
            "pageSize": page_size,
            "lite": lite,
            "sort": sort,
            "search": search,
            "name": name,
            "createdAt": created_at,
            "updatedAt": updated_at,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )

    async def create_email_header(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        data: dict[str, Any],
        *,
        timeout: float | None = None,
    ) -> Any:
        """Create a reusable email header, empty or holding its markup

        POST /organizations/{organizationId}/projects/{projectId}/apps/email/{appId}/headers
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/email/{quote(str(app_id), safe='')}/headers"
        return await self._request(endpoint, method="POST", json=data, timeout=timeout)

    async def cancel_email_newsletter(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        newsletter_id: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Cancel a newsletter

        POST /organizations/{organizationId}/projects/{projectId}/apps/email/{appId}/newsletters/{newsletterId}/cancel
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/email/{quote(str(app_id), safe='')}/newsletters/{quote(str(newsletter_id), safe='')}/cancel"
        return await self._request(endpoint, method="POST", timeout=timeout)

    async def list_email_newsletters(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        page: str | None = None,
        page_size: str | None = None,
        lite: str | None = None,
        sort: str | None = None,
        email_id: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """List newsletters

        GET /organizations/{organizationId}/projects/{projectId}/apps/email/{appId}/newsletters
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/email/{quote(str(app_id), safe='')}/newsletters"
        params = {
            "page": page,
            "pageSize": page_size,
            "lite": lite,
            "sort": sort,
            "emailId": email_id,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )

    async def create_email_newsletter(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        data: dict[str, Any],
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Send an email to the newsletter

        POST /organizations/{organizationId}/projects/{projectId}/apps/email/{appId}/newsletters
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/email/{quote(str(app_id), safe='')}/newsletters"
        return await self._request(endpoint, method="POST", json=data, timeout=timeout)

    async def get_email_send(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        send_id: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Get an email send

        GET /organizations/{organizationId}/projects/{projectId}/apps/email/{appId}/sends/{sendId}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/email/{quote(str(app_id), safe='')}/sends/{quote(str(send_id), safe='')}"
        return await self._request(endpoint, method="GET", timeout=timeout)

    async def update_email_send(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        send_id: str,
        data: dict[str, Any],
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Reschedule or cancel an email send

        PATCH /organizations/{organizationId}/projects/{projectId}/apps/email/{appId}/sends/{sendId}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/email/{quote(str(app_id), safe='')}/sends/{quote(str(send_id), safe='')}"
        return await self._request(endpoint, method="PATCH", json=data, timeout=timeout)

    async def list_email_sends(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        page: str | None = None,
        page_size: str | None = None,
        lite: str | None = None,
        sort: str | None = None,
        search: str | None = None,
        email_id: str | None = None,
        contact_id: str | None = None,
        status: str | None = None,
        locale: str | None = None,
        recipient_email: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """List email sends

        GET /organizations/{organizationId}/projects/{projectId}/apps/email/{appId}/sends
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/email/{quote(str(app_id), safe='')}/sends"
        params = {
            "page": page,
            "pageSize": page_size,
            "lite": lite,
            "sort": sort,
            "search": search,
            "emailId": email_id,
            "contactId": contact_id,
            "status": status,
            "locale": locale,
            "recipientEmail": recipient_email,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )

    async def create_email_send(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        data: dict[str, Any],
        *,
        timeout: float | None = None,
    ) -> Any:
        """Create an email send

        POST /organizations/{organizationId}/projects/{projectId}/apps/email/{appId}/sends
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/email/{quote(str(app_id), safe='')}/sends"
        return await self._request(endpoint, method="POST", json=data, timeout=timeout)


class FeatureRequestsResource(BaseResource):
    """Feature Requests API methods."""

    async def list_popular_feature_requests(
        self,
        page: str | None = None,
        page_size: str | None = None,
        lite: str | None = None,
        sort: str | None = None,
        search: str | None = None,
        status: str | None = None,
        priority: str | None = None,
        vote_count: str | None = None,
        created_at: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """List everyone's feature requests ranked by votes, showing whether you voted

        GET /me/feature-requests/popular
        """
        endpoint = "/me/feature-requests/popular"
        params = {
            "page": page,
            "pageSize": page_size,
            "lite": lite,
            "sort": sort,
            "search": search,
            "status": status,
            "priority": priority,
            "voteCount": vote_count,
            "createdAt": created_at,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )

    async def list_my_feature_requests(
        self,
        page: str | None = None,
        page_size: str | None = None,
        lite: str | None = None,
        sort: str | None = None,
        search: str | None = None,
        status: str | None = None,
        priority: str | None = None,
        source: str | None = None,
        vote_count: str | None = None,
        created_at: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """List feature requests you filed, with status, vote count and GitHub issue link

        GET /me/feature-requests
        """
        endpoint = "/me/feature-requests"
        params = {
            "page": page,
            "pageSize": page_size,
            "lite": lite,
            "sort": sort,
            "search": search,
            "status": status,
            "priority": priority,
            "source": source,
            "voteCount": vote_count,
            "createdAt": created_at,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )

    async def list_feature_request_comments(
        self,
        feature_request_id: str,
        page: str | None = None,
        page_size: str | None = None,
        lite: str | None = None,
        sort: str | None = None,
        search: str | None = None,
        author: str | None = None,
        source: str | None = None,
        created_at: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """List comments for a feature request

        GET /me/feature-requests/{featureRequestId}/comments
        """
        endpoint = (
            f"/me/feature-requests/{quote(str(feature_request_id), safe='')}/comments"
        )
        params = {
            "page": page,
            "pageSize": page_size,
            "lite": lite,
            "sort": sort,
            "search": search,
            "author": author,
            "source": source,
            "createdAt": created_at,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )


class FormsResource(BaseResource):
    """Forms API methods."""

    async def get_form_blocked_submissions(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        form_id: str,
        window_days: int | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Count a form's blocked submissions

        GET /organizations/{organizationId}/projects/{projectId}/apps/forms/{appId}/forms/{formId}/blocked-submissions
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/forms/{quote(str(app_id), safe='')}/forms/{quote(str(form_id), safe='')}/blocked-submissions"
        params = {
            "windowDays": window_days,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )

    async def get_form(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        form_id: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Get one form's markup, copy and settings

        GET /organizations/{organizationId}/projects/{projectId}/apps/forms/{appId}/forms/{formId}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/forms/{quote(str(app_id), safe='')}/forms/{quote(str(form_id), safe='')}"
        return await self._request(endpoint, method="GET", timeout=timeout)

    async def delete_form(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        form_id: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Delete form

        DELETE /organizations/{organizationId}/projects/{projectId}/apps/forms/{appId}/forms/{formId}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/forms/{quote(str(app_id), safe='')}/forms/{quote(str(form_id), safe='')}"
        return await self._request(endpoint, method="DELETE", timeout=timeout)

    async def update_form_meta(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        form_id: str,
        data: dict[str, Any],
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Update a form's name, description, settings and whether it accepts answers; not its markup or slug

        PATCH /organizations/{organizationId}/projects/{projectId}/apps/forms/{appId}/forms/{formId}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/forms/{quote(str(app_id), safe='')}/forms/{quote(str(form_id), safe='')}"
        return await self._request(endpoint, method="PATCH", json=data, timeout=timeout)

    async def get_form_submission(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        form_id: str,
        submission_id: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Get a form submission

        GET /organizations/{organizationId}/projects/{projectId}/apps/forms/{appId}/forms/{formId}/submissions/{submissionId}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/forms/{quote(str(app_id), safe='')}/forms/{quote(str(form_id), safe='')}/submissions/{quote(str(submission_id), safe='')}"
        return await self._request(endpoint, method="GET", timeout=timeout)

    async def export_form_submissions(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        form_id: str,
        search: str | None = None,
        created_at: str | None = None,
        sort: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Download a form's submissions as CSV

        GET /organizations/{organizationId}/projects/{projectId}/apps/forms/{appId}/forms/{formId}/submissions/export
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/forms/{quote(str(app_id), safe='')}/forms/{quote(str(form_id), safe='')}/submissions/export"
        params = {
            "search": search,
            "createdAt": created_at,
            "sort": sort,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )

    async def list_form_submissions(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        form_id: str,
        page: str | None = None,
        page_size: str | None = None,
        lite: str | None = None,
        sort: str | None = None,
        search: str | None = None,
        created_at: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """List a form's submissions

        GET /organizations/{organizationId}/projects/{projectId}/apps/forms/{appId}/forms/{formId}/submissions
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/forms/{quote(str(app_id), safe='')}/forms/{quote(str(form_id), safe='')}/submissions"
        params = {
            "page": page,
            "pageSize": page_size,
            "lite": lite,
            "sort": sort,
            "search": search,
            "createdAt": created_at,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )

    async def list_forms(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        page: str | None = None,
        page_size: str | None = None,
        lite: str | None = None,
        sort: str | None = None,
        search: str | None = None,
        slug: str | None = None,
        is_active: str | None = None,
        created_at: str | None = None,
        updated_at: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """List forms in a Forms app with their submission counts, A to Z by name unless sorted

        GET /organizations/{organizationId}/projects/{projectId}/apps/forms/{appId}/forms
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/forms/{quote(str(app_id), safe='')}/forms"
        params = {
            "page": page,
            "pageSize": page_size,
            "lite": lite,
            "sort": sort,
            "search": search,
            "slug": slug,
            "isActive": is_active,
            "createdAt": created_at,
            "updatedAt": updated_at,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )


class HealthResource(BaseResource):
    """Health API methods."""

    async def get_health_echo(self, *, timeout: float | None = None) -> dict[str, Any]:
        """Get an LLM-generated message, proving the AI pipeline is live

        GET /health/echo
        """
        endpoint = "/health/echo"
        return await self._request(endpoint, method="GET", timeout=timeout)


class IdeasResource(BaseResource):
    """Ideas API methods."""

    async def unarchive_idea(
        self,
        organization_id: str,
        project_id: str,
        idea_id: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Unarchive an idea

        POST /organizations/{organizationId}/projects/{projectId}/mind/ideas/{ideaId}/unarchive
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/mind/ideas/{quote(str(idea_id), safe='')}/unarchive"
        return await self._request(endpoint, method="POST", timeout=timeout)

    async def approve_idea(
        self,
        organization_id: str,
        project_id: str,
        idea_id: str,
        data: dict[str, Any],
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Approve an idea

        POST /organizations/{organizationId}/projects/{projectId}/mind/ideas/{ideaId}/approve
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/mind/ideas/{quote(str(idea_id), safe='')}/approve"
        return await self._request(endpoint, method="POST", json=data, timeout=timeout)

    async def archive_idea(
        self,
        organization_id: str,
        project_id: str,
        idea_id: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Archive an idea

        POST /organizations/{organizationId}/projects/{projectId}/mind/ideas/{ideaId}/archive
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/mind/ideas/{quote(str(idea_id), safe='')}/archive"
        return await self._request(endpoint, method="POST", timeout=timeout)

    async def dismiss_idea(
        self,
        organization_id: str,
        project_id: str,
        idea_id: str,
        data: dict[str, Any],
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Dismiss an idea

        POST /organizations/{organizationId}/projects/{projectId}/mind/ideas/{ideaId}/dismiss
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/mind/ideas/{quote(str(idea_id), safe='')}/dismiss"
        return await self._request(endpoint, method="POST", json=data, timeout=timeout)

    async def get_idea(
        self,
        organization_id: str,
        project_id: str,
        idea_id: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Get an idea's rationale and outline

        GET /organizations/{organizationId}/projects/{projectId}/mind/ideas/{ideaId}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/mind/ideas/{quote(str(idea_id), safe='')}"
        return await self._request(endpoint, method="GET", timeout=timeout)

    async def get_mind_status(
        self, organization_id: str, project_id: str, *, timeout: float | None = None
    ) -> dict[str, Any]:
        """Where Mind stands on a project

        GET /organizations/{organizationId}/projects/{projectId}/mind/status
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/mind/status"
        return await self._request(endpoint, method="GET", timeout=timeout)

    async def list_ideas(
        self,
        organization_id: str,
        project_id: str,
        page: str | None = None,
        page_size: str | None = None,
        lite: str | None = None,
        sort: str | None = None,
        search: str | None = None,
        status: str | None = None,
        priority: str | None = None,
        app_id: str | None = None,
        content_type: str | None = None,
        target_content_type: str | None = None,
        operation_key: str | None = None,
        created_at: str | None = None,
        updated_at: str | None = None,
        include_archived: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """List Mind ideas for a project

        GET /organizations/{organizationId}/projects/{projectId}/mind/ideas
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/mind/ideas"
        params = {
            "page": page,
            "pageSize": page_size,
            "lite": lite,
            "sort": sort,
            "search": search,
            "status": status,
            "priority": priority,
            "appId": app_id,
            "contentType": content_type,
            "targetContentType": target_content_type,
            "operationKey": operation_key,
            "createdAt": created_at,
            "updatedAt": updated_at,
            "includeArchived": include_archived,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )

    async def start_idea_generation(
        self, organization_id: str, project_id: str, *, timeout: float | None = None
    ) -> dict[str, Any]:
        """Start this project's idea generation now

        POST /organizations/{organizationId}/projects/{projectId}/mind/ideas
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/mind/ideas"
        return await self._request(endpoint, method="POST", timeout=timeout)


class InvitationsResource(BaseResource):
    """Invitations API methods."""

    async def resend_organization_invitation(
        self, organization_id: str, invitation_id: str, *, timeout: float | None = None
    ) -> dict[str, Any]:
        """Resend an invitation

        POST /organizations/{organizationId}/invitations/{invitationId}/resend
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/invitations/{quote(str(invitation_id), safe='')}/resend"
        return await self._request(endpoint, method="POST", timeout=timeout)

    async def get_organization_invitation(
        self, organization_id: str, invitation_id: str, *, timeout: float | None = None
    ) -> dict[str, Any]:
        """Get an invitation by ID

        GET /organizations/{organizationId}/invitations/{invitationId}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/invitations/{quote(str(invitation_id), safe='')}"
        return await self._request(endpoint, method="GET", timeout=timeout)

    async def list_organization_invitations(
        self,
        organization_id: str,
        page: str | None = None,
        page_size: str | None = None,
        lite: str | None = None,
        sort: str | None = None,
        search: str | None = None,
        role: str | None = None,
        email: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """List organization invitations

        GET /organizations/{organizationId}/invitations
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/invitations"
        params = {
            "page": page,
            "pageSize": page_size,
            "lite": lite,
            "sort": sort,
            "search": search,
            "role": role,
            "email": email,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )


class KBResource(BaseResource):
    """KB API methods."""

    async def get_kb_article(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        article_id: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Get one article with its markup, copy, page fields and shell

        GET /organizations/{organizationId}/projects/{projectId}/apps/kb/{appId}/articles/{articleId}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/kb/{quote(str(app_id), safe='')}/articles/{quote(str(article_id), safe='')}"
        return await self._request(endpoint, method="GET", timeout=timeout)

    async def delete_kb_article(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        article_id: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Delete KB article

        DELETE /organizations/{organizationId}/projects/{projectId}/apps/kb/{appId}/articles/{articleId}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/kb/{quote(str(app_id), safe='')}/articles/{quote(str(article_id), safe='')}"
        return await self._request(endpoint, method="DELETE", timeout=timeout)

    async def update_kb_article_meta(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        article_id: str,
        data: dict[str, Any],
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Update a knowledge base article's title, slug, SEO, excerpt, tags, images, shell, categories and menu position

        PATCH /organizations/{organizationId}/projects/{projectId}/apps/kb/{appId}/articles/{articleId}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/kb/{quote(str(app_id), safe='')}/articles/{quote(str(article_id), safe='')}"
        return await self._request(endpoint, method="PATCH", json=data, timeout=timeout)

    async def list_kb_articles(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        page: str | None = None,
        page_size: str | None = None,
        lite: str | None = None,
        sort: str | None = None,
        search: str | None = None,
        name: str | None = None,
        slug: str | None = None,
        status: str | None = None,
        is_listed: str | None = None,
        category_id: str | None = None,
        created_at: str | None = None,
        updated_at: str | None = None,
        published_at: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """List articles in one KB app, newest first

        GET /organizations/{organizationId}/projects/{projectId}/apps/kb/{appId}/articles
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/kb/{quote(str(app_id), safe='')}/articles"
        params = {
            "page": page,
            "pageSize": page_size,
            "lite": lite,
            "sort": sort,
            "search": search,
            "name": name,
            "slug": slug,
            "status": status,
            "isListed": is_listed,
            "categoryId": category_id,
            "createdAt": created_at,
            "updatedAt": updated_at,
            "publishedAt": published_at,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )

    async def create_kb_article(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        data: dict[str, Any],
        *,
        timeout: float | None = None,
    ) -> Any:
        """Create an article, empty or holding its markup; publishing also adds it to AI chat

        POST /organizations/{organizationId}/projects/{projectId}/apps/kb/{appId}/articles
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/kb/{quote(str(app_id), safe='')}/articles"
        return await self._request(endpoint, method="POST", json=data, timeout=timeout)

    async def get_kb_category(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        category_id: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Get a knowledge base category

        GET /organizations/{organizationId}/projects/{projectId}/apps/kb/{appId}/categories/{categoryId}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/kb/{quote(str(app_id), safe='')}/categories/{quote(str(category_id), safe='')}"
        return await self._request(endpoint, method="GET", timeout=timeout)

    async def delete_kb_category(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        category_id: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Delete KB category

        DELETE /organizations/{organizationId}/projects/{projectId}/apps/kb/{appId}/categories/{categoryId}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/kb/{quote(str(app_id), safe='')}/categories/{quote(str(category_id), safe='')}"
        return await self._request(endpoint, method="DELETE", timeout=timeout)

    async def update_kb_category_meta(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        category_id: str,
        data: dict[str, Any],
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Update a category's handle, public title and description; cannot re-slug, reorder or re-parent it

        PATCH /organizations/{organizationId}/projects/{projectId}/apps/kb/{appId}/categories/{categoryId}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/kb/{quote(str(app_id), safe='')}/categories/{quote(str(category_id), safe='')}"
        return await self._request(endpoint, method="PATCH", json=data, timeout=timeout)

    async def list_kb_categories(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        page: str | None = None,
        page_size: str | None = None,
        lite: str | None = None,
        sort: str | None = None,
        search: str | None = None,
        slug: str | None = None,
        icon: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """List knowledge base categories

        GET /organizations/{organizationId}/projects/{projectId}/apps/kb/{appId}/categories
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/kb/{quote(str(app_id), safe='')}/categories"
        params = {
            "page": page,
            "pageSize": page_size,
            "lite": lite,
            "sort": sort,
            "search": search,
            "slug": slug,
            "icon": icon,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )

    async def create_kb_category(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        data: dict[str, Any],
        *,
        timeout: float | None = None,
    ) -> Any:
        """Create a category, optionally nested under a parent; order assigned automatically

        POST /organizations/{organizationId}/projects/{projectId}/apps/kb/{appId}/categories
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/kb/{quote(str(app_id), safe='')}/categories"
        return await self._request(endpoint, method="POST", json=data, timeout=timeout)

    async def update_kb_landing_meta(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        data: dict[str, Any],
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Update the knowledge base landing page's title, SEO, excerpt, tags, images and shell

        PATCH /organizations/{organizationId}/projects/{projectId}/apps/kb/{appId}/landing
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/kb/{quote(str(app_id), safe='')}/landing"
        return await self._request(endpoint, method="PATCH", json=data, timeout=timeout)


class MeResource(BaseResource):
    """Me API methods."""

    async def list_my_suspension_messages(
        self,
        page: str | None = None,
        page_size: str | None = None,
        lite: str | None = None,
        sort: str | None = None,
        search: str | None = None,
        author_type: str | None = None,
        author_id: str | None = None,
        created_at: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """List your suspension appeal thread, both your messages and admin replies

        GET /me/suspension-messages
        """
        endpoint = "/me/suspension-messages"
        params = {
            "page": page,
            "pageSize": page_size,
            "lite": lite,
            "sort": sort,
            "search": search,
            "authorType": author_type,
            "authorId": author_id,
            "createdAt": created_at,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )

    async def list_my_notifications(
        self,
        page: str | None = None,
        page_size: str | None = None,
        lite: str | None = None,
        sort: str | None = None,
        search: str | None = None,
        id: str | None = None,
        status: str | None = None,
        type: str | None = None,
        kind: str | None = None,
        scope_kind: str | None = None,
        scope_id: str | None = None,
        subject: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """List the caller's notifications, filterable by read status and type

        GET /me/notifications
        """
        endpoint = "/me/notifications"
        params = {
            "page": page,
            "pageSize": page_size,
            "lite": lite,
            "sort": sort,
            "search": search,
            "id": id,
            "status": status,
            "type": type,
            "kind": kind,
            "scopeKind": scope_kind,
            "scopeId": scope_id,
            "subject": subject,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )

    async def list_my_organizations(
        self,
        page: str | None = None,
        page_size: str | None = None,
        lite: str | None = None,
        sort: str | None = None,
        search: str | None = None,
        name: str | None = None,
        slug: str | None = None,
        created_at: str | None = None,
        updated_at: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """List my organizations

        GET /me/organizations
        """
        endpoint = "/me/organizations"
        params = {
            "page": page,
            "pageSize": page_size,
            "lite": lite,
            "sort": sort,
            "search": search,
            "name": name,
            "slug": slug,
            "createdAt": created_at,
            "updatedAt": updated_at,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )

    async def list_my_invitations(
        self,
        page: str | None = None,
        page_size: str | None = None,
        lite: str | None = None,
        sort: str | None = None,
        role: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """List my pending invitations

        GET /me/invitations
        """
        endpoint = "/me/invitations"
        params = {
            "page": page,
            "pageSize": page_size,
            "lite": lite,
            "sort": sort,
            "role": role,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )

    async def list_my_activities(
        self,
        page: str | None = None,
        page_size: str | None = None,
        lite: str | None = None,
        sort: str | None = None,
        search: str | None = None,
        action: str | None = None,
        resource_type: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """List my activity

        GET /me/activities
        """
        endpoint = "/me/activities"
        params = {
            "page": page,
            "pageSize": page_size,
            "lite": lite,
            "sort": sort,
            "search": search,
            "action": action,
            "resourceType": resource_type,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )

    async def get_me(self, *, timeout: float | None = None) -> dict[str, Any]:
        """Get my profile and memberships

        GET /me
        """
        endpoint = "/me"
        return await self._request(endpoint, method="GET", timeout=timeout)


class OrganizationMembersResource(BaseResource):
    """Organization Members API methods."""

    async def list_member_project_memberships(
        self,
        organization_id: str,
        member_id: str,
        page: str | None = None,
        page_size: str | None = None,
        lite: str | None = None,
        sort: str | None = None,
        role: str | None = None,
        joined_at: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """List a member's project access

        GET /organizations/{organizationId}/members/{memberId}/project-memberships
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/members/{quote(str(member_id), safe='')}/project-memberships"
        params = {
            "page": page,
            "pageSize": page_size,
            "lite": lite,
            "sort": sort,
            "role": role,
            "joinedAt": joined_at,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )

    async def list_member_app_memberships(
        self,
        organization_id: str,
        member_id: str,
        page: str | None = None,
        page_size: str | None = None,
        lite: str | None = None,
        sort: str | None = None,
        app_type: str | None = None,
        role: str | None = None,
        project_id: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """List a member's app access

        GET /organizations/{organizationId}/members/{memberId}/app-memberships
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/members/{quote(str(member_id), safe='')}/app-memberships"
        params = {
            "page": page,
            "pageSize": page_size,
            "lite": lite,
            "sort": sort,
            "appType": app_type,
            "role": role,
            "projectId": project_id,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )

    async def list_organization_member_activities(
        self,
        organization_id: str,
        member_id: str,
        page: str | None = None,
        page_size: str | None = None,
        lite: str | None = None,
        sort: str | None = None,
        search: str | None = None,
        action: str | None = None,
        resource_type: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Get member activities

        GET /organizations/{organizationId}/members/{memberId}/activities
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/members/{quote(str(member_id), safe='')}/activities"
        params = {
            "page": page,
            "pageSize": page_size,
            "lite": lite,
            "sort": sort,
            "search": search,
            "action": action,
            "resourceType": resource_type,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )

    async def get_organization_member(
        self, organization_id: str, member_id: str, *, timeout: float | None = None
    ) -> dict[str, Any]:
        """Get an organization member

        GET /organizations/{organizationId}/members/{memberId}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/members/{quote(str(member_id), safe='')}"
        return await self._request(endpoint, method="GET", timeout=timeout)

    async def list_organization_members(
        self,
        organization_id: str,
        page: str | None = None,
        page_size: str | None = None,
        lite: str | None = None,
        sort: str | None = None,
        search: str | None = None,
        role: str | None = None,
        title: str | None = None,
        user_id: str | None = None,
        invited_by: str | None = None,
        joined_at: str | None = None,
        invited_at: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """List organization members

        GET /organizations/{organizationId}/members
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/members"
        params = {
            "page": page,
            "pageSize": page_size,
            "lite": lite,
            "sort": sort,
            "search": search,
            "role": role,
            "title": title,
            "userId": user_id,
            "invitedBy": invited_by,
            "joinedAt": joined_at,
            "invitedAt": invited_at,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )


class OrganizationsResource(BaseResource):
    """Organizations API methods."""

    async def get_service_account(
        self, organization_id: str, account_id: str, *, timeout: float | None = None
    ) -> dict[str, Any]:
        """Get a service account

        GET /organizations/{organizationId}/service-accounts/{accountId}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/service-accounts/{quote(str(account_id), safe='')}"
        return await self._request(endpoint, method="GET", timeout=timeout)

    async def list_service_accounts(
        self,
        organization_id: str,
        page: str | None = None,
        page_size: str | None = None,
        lite: str | None = None,
        sort: str | None = None,
        search: str | None = None,
        name: str | None = None,
        email: str | None = None,
        created_at: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """List an organization's service accounts, newest first

        GET /organizations/{organizationId}/service-accounts
        """
        endpoint = (
            f"/organizations/{quote(str(organization_id), safe='')}/service-accounts"
        )
        params = {
            "page": page,
            "pageSize": page_size,
            "lite": lite,
            "sort": sort,
            "search": search,
            "name": name,
            "email": email,
            "createdAt": created_at,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )

    async def get_organization(
        self, organization_id: str, *, timeout: float | None = None
    ) -> dict[str, Any]:
        """Get an organization

        GET /organizations/{organizationId}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}"
        return await self._request(endpoint, method="GET", timeout=timeout)

    async def get_organization_by_slug(
        self, slug: str, *, timeout: float | None = None
    ) -> dict[str, Any]:
        """Get an organization by slug

        GET /organizations/by-slug/{slug}
        """
        endpoint = f"/organizations/by-slug/{quote(str(slug), safe='')}"
        return await self._request(endpoint, method="GET", timeout=timeout)


class PeopleResource(BaseResource):
    """People API methods."""

    async def approve_segment(
        self,
        organization_id: str,
        project_id: str,
        segment_id: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Approve a segment

        POST /organizations/{organizationId}/projects/{projectId}/segments/{segmentId}/approve
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/segments/{quote(str(segment_id), safe='')}/approve"
        return await self._request(endpoint, method="POST", timeout=timeout)

    async def list_segment_members(
        self,
        organization_id: str,
        project_id: str,
        segment_id: str,
        page: str | None = None,
        page_size: str | None = None,
        lite: str | None = None,
        sort: str | None = None,
        search: str | None = None,
        status: str | None = None,
        source: str | None = None,
        title: str | None = None,
        department: str | None = None,
        locale: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """List a segment's members

        GET /organizations/{organizationId}/projects/{projectId}/segments/{segmentId}/members
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/segments/{quote(str(segment_id), safe='')}/members"
        params = {
            "page": page,
            "pageSize": page_size,
            "lite": lite,
            "sort": sort,
            "search": search,
            "status": status,
            "source": source,
            "title": title,
            "department": department,
            "locale": locale,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )

    async def get_segment_preview(
        self,
        organization_id: str,
        project_id: str,
        segment_id: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Preview a segment's members

        GET /organizations/{organizationId}/projects/{projectId}/segments/{segmentId}/preview
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/segments/{quote(str(segment_id), safe='')}/preview"
        return await self._request(endpoint, method="GET", timeout=timeout)

    async def erase_person(
        self,
        organization_id: str,
        project_id: str,
        person_id: str,
        *,
        timeout: float | None = None,
    ) -> Any:
        """Erase a person — sever, scrub, retain

        POST /organizations/{organizationId}/projects/{projectId}/people/{personId}/erasures
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/people/{quote(str(person_id), safe='')}/erasures"
        return await self._request(endpoint, method="POST", timeout=timeout)

    async def set_person_field(
        self,
        organization_id: str,
        project_id: str,
        person_id: str,
        data: dict[str, Any],
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Set a custom field on a person

        PUT /organizations/{organizationId}/projects/{projectId}/people/{personId}/fields
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/people/{quote(str(person_id), safe='')}/fields"
        return await self._request(endpoint, method="PUT", json=data, timeout=timeout)

    async def list_person_timeline(
        self,
        organization_id: str,
        project_id: str,
        person_id: str,
        page: str | None = None,
        page_size: str | None = None,
        lite: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """List a person's timeline

        GET /organizations/{organizationId}/projects/{projectId}/people/{personId}/edges
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/people/{quote(str(person_id), safe='')}/edges"
        params = {
            "page": page,
            "pageSize": page_size,
            "lite": lite,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )

    async def tag_person(
        self,
        organization_id: str,
        project_id: str,
        person_id: str,
        data: dict[str, Any],
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Tag a person

        POST /organizations/{organizationId}/projects/{projectId}/people/{personId}/tags
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/people/{quote(str(person_id), safe='')}/tags"
        return await self._request(endpoint, method="POST", json=data, timeout=timeout)

    async def untag_person(
        self,
        organization_id: str,
        project_id: str,
        person_id: str,
        data: dict[str, Any],
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Remove a tag from a person

        DELETE /organizations/{organizationId}/projects/{projectId}/people/{personId}/tags
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/people/{quote(str(person_id), safe='')}/tags"
        return await self._request(
            endpoint, method="DELETE", json=data, timeout=timeout
        )

    async def get_person_property_keys(
        self, organization_id: str, project_id: str, *, timeout: float | None = None
    ) -> dict[str, Any]:
        """List people's property keys

        GET /organizations/{organizationId}/projects/{projectId}/people/property-keys
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/people/property-keys"
        return await self._request(endpoint, method="GET", timeout=timeout)

    async def merge_person_property_keys(
        self,
        organization_id: str,
        project_id: str,
        data: dict[str, Any],
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Merge two person property keys

        POST /organizations/{organizationId}/projects/{projectId}/people/property-keys
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/people/property-keys"
        return await self._request(endpoint, method="POST", json=data, timeout=timeout)

    async def get_segment(
        self,
        organization_id: str,
        project_id: str,
        segment_id: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Get a segment

        GET /organizations/{organizationId}/projects/{projectId}/segments/{segmentId}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/segments/{quote(str(segment_id), safe='')}"
        return await self._request(endpoint, method="GET", timeout=timeout)

    async def update_segment(
        self,
        organization_id: str,
        project_id: str,
        segment_id: str,
        data: dict[str, Any],
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Update a segment

        PUT /organizations/{organizationId}/projects/{projectId}/segments/{segmentId}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/segments/{quote(str(segment_id), safe='')}"
        return await self._request(endpoint, method="PUT", json=data, timeout=timeout)

    async def delete_segment(
        self,
        organization_id: str,
        project_id: str,
        segment_id: str,
        *,
        timeout: float | None = None,
    ) -> Any:
        """Delete a segment definition

        DELETE /organizations/{organizationId}/projects/{projectId}/segments/{segmentId}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/segments/{quote(str(segment_id), safe='')}"
        return await self._request(endpoint, method="DELETE", timeout=timeout)

    async def get_person(
        self,
        organization_id: str,
        project_id: str,
        person_id: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Get a person

        GET /organizations/{organizationId}/projects/{projectId}/people/{personId}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/people/{quote(str(person_id), safe='')}"
        return await self._request(endpoint, method="GET", timeout=timeout)

    async def update_person(
        self,
        organization_id: str,
        project_id: str,
        person_id: str,
        data: dict[str, Any],
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Update person

        PATCH /organizations/{organizationId}/projects/{projectId}/people/{personId}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/people/{quote(str(person_id), safe='')}"
        return await self._request(endpoint, method="PATCH", json=data, timeout=timeout)

    async def get_person_by_email(
        self,
        organization_id: str,
        project_id: str,
        email: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Resolve a person by email address

        GET /organizations/{organizationId}/projects/{projectId}/people/by-email
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/people/by-email"
        params = {
            "email": email,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )

    async def identify(
        self,
        organization_id: str,
        project_id: str,
        data: dict[str, Any],
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Attach an email address to an anonymous visitor

        POST /organizations/{organizationId}/projects/{projectId}/people/identify
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/people/identify"
        return await self._request(endpoint, method="POST", json=data, timeout=timeout)

    async def import_people(
        self,
        organization_id: str,
        project_id: str,
        data: dict[str, Any],
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Import people from a file

        POST /organizations/{organizationId}/projects/{projectId}/people/imports
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/people/imports"
        return await self._request(endpoint, method="POST", json=data, timeout=timeout)

    async def list_erasures(
        self,
        organization_id: str,
        project_id: str,
        page: str | None = None,
        page_size: str | None = None,
        lite: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """The deletion ledger, newest first

        GET /organizations/{organizationId}/projects/{projectId}/erasures
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/erasures"
        params = {
            "page": page,
            "pageSize": page_size,
            "lite": lite,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )

    async def list_segments(
        self,
        organization_id: str,
        project_id: str,
        page: str | None = None,
        page_size: str | None = None,
        lite: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """List segments

        GET /organizations/{organizationId}/projects/{projectId}/segments
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/segments"
        params = {
            "page": page,
            "pageSize": page_size,
            "lite": lite,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )

    async def create_segment(
        self,
        organization_id: str,
        project_id: str,
        data: dict[str, Any],
        *,
        timeout: float | None = None,
    ) -> Any:
        """Create a segment

        POST /organizations/{organizationId}/projects/{projectId}/segments
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/segments"
        return await self._request(endpoint, method="POST", json=data, timeout=timeout)

    async def list_people(
        self,
        organization_id: str,
        project_id: str,
        page: str | None = None,
        page_size: str | None = None,
        lite: str | None = None,
        sort: str | None = None,
        search: str | None = None,
        status: str | None = None,
        source: str | None = None,
        title: str | None = None,
        department: str | None = None,
        locale: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """List people

        GET /organizations/{organizationId}/projects/{projectId}/people
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/people"
        params = {
            "page": page,
            "pageSize": page_size,
            "lite": lite,
            "sort": sort,
            "search": search,
            "status": status,
            "source": source,
            "title": title,
            "department": department,
            "locale": locale,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )

    async def create_person(
        self,
        organization_id: str,
        project_id: str,
        data: dict[str, Any],
        *,
        timeout: float | None = None,
    ) -> Any:
        """Create person

        POST /organizations/{organizationId}/projects/{projectId}/people
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/people"
        return await self._request(endpoint, method="POST", json=data, timeout=timeout)

    async def track(
        self,
        organization_id: str,
        project_id: str,
        data: dict[str, Any],
        *,
        timeout: float | None = None,
    ) -> Any:
        """Record something a visitor did

        POST /organizations/{organizationId}/projects/{projectId}/edges
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/edges"
        return await self._request(endpoint, method="POST", json=data, timeout=timeout)


class PlansResource(BaseResource):
    """Plans API methods."""

    async def unarchive_plan(
        self,
        organization_id: str,
        project_id: str,
        plan_id: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Unarchive a plan

        POST /organizations/{organizationId}/projects/{projectId}/mind/plans/{planId}/unarchive
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/mind/plans/{quote(str(plan_id), safe='')}/unarchive"
        return await self._request(endpoint, method="POST", timeout=timeout)

    async def approve_plan(
        self,
        organization_id: str,
        project_id: str,
        plan_id: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Approve a plan

        POST /organizations/{organizationId}/projects/{projectId}/mind/plans/{planId}/approve
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/mind/plans/{quote(str(plan_id), safe='')}/approve"
        return await self._request(endpoint, method="POST", timeout=timeout)

    async def archive_plan(
        self,
        organization_id: str,
        project_id: str,
        plan_id: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Archive a plan

        POST /organizations/{organizationId}/projects/{projectId}/mind/plans/{planId}/archive
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/mind/plans/{quote(str(plan_id), safe='')}/archive"
        return await self._request(endpoint, method="POST", timeout=timeout)

    async def reject_plan(
        self,
        organization_id: str,
        project_id: str,
        plan_id: str,
        data: dict[str, Any],
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Reject a plan

        POST /organizations/{organizationId}/projects/{projectId}/mind/plans/{planId}/reject
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/mind/plans/{quote(str(plan_id), safe='')}/reject"
        return await self._request(endpoint, method="POST", json=data, timeout=timeout)

    async def get_plan(
        self,
        organization_id: str,
        project_id: str,
        plan_id: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Get a plan and its paper trail

        GET /organizations/{organizationId}/projects/{projectId}/mind/plans/{planId}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/mind/plans/{quote(str(plan_id), safe='')}"
        return await self._request(endpoint, method="GET", timeout=timeout)

    async def list_plans(
        self,
        organization_id: str,
        project_id: str,
        page: str | None = None,
        page_size: str | None = None,
        lite: str | None = None,
        sort: str | None = None,
        status: str | None = None,
        content_type: str | None = None,
        target_content_type: str | None = None,
        idea_id: str | None = None,
        created_at: str | None = None,
        updated_at: str | None = None,
        started_at: str | None = None,
        completed_at: str | None = None,
        include_archived: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """List Mind plans for a project

        GET /organizations/{organizationId}/projects/{projectId}/mind/plans
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/mind/plans"
        params = {
            "page": page,
            "pageSize": page_size,
            "lite": lite,
            "sort": sort,
            "status": status,
            "contentType": content_type,
            "targetContentType": target_content_type,
            "ideaId": idea_id,
            "createdAt": created_at,
            "updatedAt": updated_at,
            "startedAt": started_at,
            "completedAt": completed_at,
            "includeArchived": include_archived,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )


class ProjectAppsResource(BaseResource):
    """Project Apps API methods."""

    async def get_project_app_by_slug(
        self,
        organization_id: str,
        project_id: str,
        app_slug: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Get a project app by slug

        GET /organizations/{organizationId}/projects/{projectId}/apps/by-slug/{appSlug}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/by-slug/{quote(str(app_slug), safe='')}"
        return await self._request(endpoint, method="GET", timeout=timeout)

    async def get_app_settings(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Get an app's settings

        GET /organizations/{organizationId}/projects/{projectId}/apps/{appId}/settings
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/{quote(str(app_id), safe='')}/settings"
        return await self._request(endpoint, method="GET", timeout=timeout)

    async def update_app_settings(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        data: dict[str, Any],
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Update an app's settings

        PATCH /organizations/{organizationId}/projects/{projectId}/apps/{appId}/settings
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/{quote(str(app_id), safe='')}/settings"
        return await self._request(endpoint, method="PATCH", json=data, timeout=timeout)

    async def get_project_app(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Get a project app by ID

        GET /organizations/{organizationId}/projects/{projectId}/apps/{appId}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/{quote(str(app_id), safe='')}"
        return await self._request(endpoint, method="GET", timeout=timeout)

    async def list_deleted_project_apps(
        self,
        organization_id: str,
        project_id: str,
        page: str | None = None,
        page_size: str | None = None,
        lite: str | None = None,
        sort: str | None = None,
        search: str | None = None,
        name: str | None = None,
        slug: str | None = None,
        app_type: str | None = None,
        is_active: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """List soft-deleted apps in a project's trash, restorable or permanently deletable

        GET /organizations/{organizationId}/projects/{projectId}/apps/trash
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/trash"
        params = {
            "page": page,
            "pageSize": page_size,
            "lite": lite,
            "sort": sort,
            "search": search,
            "name": name,
            "slug": slug,
            "appType": app_type,
            "isActive": is_active,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )

    async def list_project_apps(
        self,
        organization_id: str,
        project_id: str,
        page: str | None = None,
        page_size: str | None = None,
        lite: str | None = None,
        sort: str | None = None,
        search: str | None = None,
        name: str | None = None,
        slug: str | None = None,
        app_type: str | None = None,
        is_active: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """List a project's apps

        GET /organizations/{organizationId}/projects/{projectId}/apps
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps"
        params = {
            "page": page,
            "pageSize": page_size,
            "lite": lite,
            "sort": sort,
            "search": search,
            "name": name,
            "slug": slug,
            "appType": app_type,
            "isActive": is_active,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )


class ProjectBrandingResource(BaseResource):
    """Project Branding API methods."""

    async def get_project_branding(
        self,
        organization_id: str,
        project_id: str,
        branding_id: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Get a branding profile

        GET /organizations/{organizationId}/projects/{projectId}/brandings/{brandingId}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/brandings/{quote(str(branding_id), safe='')}"
        return await self._request(endpoint, method="GET", timeout=timeout)

    async def list_project_brandings(
        self,
        organization_id: str,
        project_id: str,
        page: str | None = None,
        page_size: str | None = None,
        lite: str | None = None,
        sort: str | None = None,
        search: str | None = None,
        name: str | None = None,
        created_by: str | None = None,
        created_at: str | None = None,
        updated_at: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """List branding profiles

        GET /organizations/{organizationId}/projects/{projectId}/brandings
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/brandings"
        params = {
            "page": page,
            "pageSize": page_size,
            "lite": lite,
            "sort": sort,
            "search": search,
            "name": name,
            "createdBy": created_by,
            "createdAt": created_at,
            "updatedAt": updated_at,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )


class ProjectDomainsResource(BaseResource):
    """Project Domains API methods."""

    async def get_domain_verification_instructions(
        self,
        organization_id: str,
        project_id: str,
        domain_id: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Get a domain's DNS records, checked

        GET /organizations/{organizationId}/projects/{projectId}/domains/{domainId}/verification
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/domains/{quote(str(domain_id), safe='')}/verification"
        return await self._request(endpoint, method="GET", timeout=timeout)

    async def list_project_domains(
        self,
        organization_id: str,
        project_id: str,
        page: str | None = None,
        page_size: str | None = None,
        lite: str | None = None,
        sort: str | None = None,
        search: str | None = None,
        app_id: str | None = None,
        app_type: str | None = None,
        hostname: str | None = None,
        is_generated: str | None = None,
        is_primary: str | None = None,
        is_verified: str | None = None,
        verification_status: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """List project domains

        GET /organizations/{organizationId}/projects/{projectId}/domains
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/domains"
        params = {
            "page": page,
            "pageSize": page_size,
            "lite": lite,
            "sort": sort,
            "search": search,
            "appId": app_id,
            "appType": app_type,
            "hostname": hostname,
            "isGenerated": is_generated,
            "isPrimary": is_primary,
            "isVerified": is_verified,
            "verificationStatus": verification_status,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )


class ProjectFilesResource(BaseResource):
    """Project Files API methods."""

    async def fix_file_conflict(
        self,
        organization_id: str,
        project_id: str,
        conflict_id: str,
        data: dict[str, Any],
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Fix a conflict's files to one answer

        POST /organizations/{organizationId}/projects/{projectId}/files/conflicts/{conflictId}/fix
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/files/conflicts/{quote(str(conflict_id), safe='')}/fix"
        return await self._request(endpoint, method="POST", json=data, timeout=timeout)

    async def restore_file_trash_item(
        self,
        organization_id: str,
        project_id: str,
        item_id: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Restore an item from the file trash

        POST /organizations/{organizationId}/projects/{projectId}/files/trash/{itemId}/restore
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/files/trash/{quote(str(item_id), safe='')}/restore"
        return await self._request(endpoint, method="POST", timeout=timeout)

    async def list_file_references(
        self,
        organization_id: str,
        project_id: str,
        file_id: str,
        page: str | None = None,
        page_size: str | None = None,
        lite: str | None = None,
        sort: str | None = None,
        search: str | None = None,
        type: str | None = None,
        id: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """List places where a file is referenced

        GET /organizations/{organizationId}/projects/{projectId}/files/{fileId}/references
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/files/{quote(str(file_id), safe='')}/references"
        params = {
            "page": page,
            "pageSize": page_size,
            "lite": lite,
            "sort": sort,
            "search": search,
            "type": type,
            "id": id,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )

    async def replace_file_content(
        self,
        organization_id: str,
        project_id: str,
        file_id: str,
        data: dict[str, Any],
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Replace a file's content

        PUT /organizations/{organizationId}/projects/{projectId}/files/{fileId}/content
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/files/{quote(str(file_id), safe='')}/content"
        return await self._request(endpoint, method="PUT", json=data, timeout=timeout)

    async def save_files_from_urls(
        self,
        organization_id: str,
        project_id: str,
        data: dict[str, Any],
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Save files from urls

        POST /organizations/{organizationId}/projects/{projectId}/files/save-from-urls
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/files/save-from-urls"
        return await self._request(endpoint, method="POST", json=data, timeout=timeout)

    async def permanent_delete_file_trash_item(
        self,
        organization_id: str,
        project_id: str,
        item_id: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Permanently delete a file trash item

        DELETE /organizations/{organizationId}/projects/{projectId}/files/trash/{itemId}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/files/trash/{quote(str(item_id), safe='')}"
        return await self._request(endpoint, method="DELETE", timeout=timeout)

    async def open_file(
        self,
        organization_id: str,
        project_id: str,
        file_id: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Read a file's content inline

        GET /organizations/{organizationId}/projects/{projectId}/files/{fileId}/open
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/files/{quote(str(file_id), safe='')}/open"
        return await self._request(endpoint, method="GET", timeout=timeout)

    async def empty_file_trash(
        self,
        organization_id: str,
        project_id: str,
        data: dict[str, Any],
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Empty the file trash

        POST /organizations/{organizationId}/projects/{projectId}/files/trash/empty
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/files/trash/empty"
        return await self._request(endpoint, method="POST", json=data, timeout=timeout)

    async def list_file_conflicts(
        self,
        organization_id: str,
        project_id: str,
        page: str | None = None,
        page_size: str | None = None,
        lite: str | None = None,
        sort: str | None = None,
        search: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """List where the documents disagree

        GET /organizations/{organizationId}/projects/{projectId}/files/conflicts
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/files/conflicts"
        params = {
            "page": page,
            "pageSize": page_size,
            "lite": lite,
            "sort": sort,
            "search": search,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )

    async def get_file(
        self,
        organization_id: str,
        project_id: str,
        file_id: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Get a file's metadata

        GET /organizations/{organizationId}/projects/{projectId}/files/{fileId}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/files/{quote(str(file_id), safe='')}"
        return await self._request(endpoint, method="GET", timeout=timeout)

    async def delete_file(
        self,
        organization_id: str,
        project_id: str,
        file_id: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Delete a file

        DELETE /organizations/{organizationId}/projects/{projectId}/files/{fileId}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/files/{quote(str(file_id), safe='')}"
        return await self._request(endpoint, method="DELETE", timeout=timeout)

    async def update_file(
        self,
        organization_id: str,
        project_id: str,
        file_id: str,
        data: dict[str, Any],
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Update a file's metadata or privacy

        PATCH /organizations/{organizationId}/projects/{projectId}/files/{fileId}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/files/{quote(str(file_id), safe='')}"
        return await self._request(endpoint, method="PATCH", json=data, timeout=timeout)

    async def search_files(
        self,
        organization_id: str,
        project_id: str,
        query: str,
        page: str | None = None,
        page_size: str | None = None,
        lite: str | None = None,
        sort: str | None = None,
        search: str | None = None,
        mime_type: str | None = None,
        similarity: str | None = None,
        filename: str | None = None,
        limit: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Search files by meaning

        GET /organizations/{organizationId}/projects/{projectId}/files/search
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/files/search"
        params = {
            "page": page,
            "pageSize": page_size,
            "lite": lite,
            "sort": sort,
            "search": search,
            "mimeType": mime_type,
            "similarity": similarity,
            "filename": filename,
            "query": query,
            "limit": limit,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )

    async def list_file_trash(
        self,
        organization_id: str,
        project_id: str,
        page: str | None = None,
        page_size: str | None = None,
        lite: str | None = None,
        sort: str | None = None,
        search: str | None = None,
        mime_type: str | None = None,
        deleted_by: str | None = None,
        deleted_at: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """List the file trash

        GET /organizations/{organizationId}/projects/{projectId}/files/trash
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/files/trash"
        params = {
            "page": page,
            "pageSize": page_size,
            "lite": lite,
            "sort": sort,
            "search": search,
            "mimeType": mime_type,
            "deletedBy": deleted_by,
            "deletedAt": deleted_at,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )

    async def save_file(
        self,
        organization_id: str,
        project_id: str,
        data: dict[str, Any],
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Save a file from text or image content

        POST /organizations/{organizationId}/projects/{projectId}/files/save
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/files/save"
        return await self._request(endpoint, method="POST", json=data, timeout=timeout)

    async def list_files(
        self,
        organization_id: str,
        project_id: str,
        page: str | None = None,
        page_size: str | None = None,
        lite: str | None = None,
        sort: str | None = None,
        search: str | None = None,
        is_public: str | None = None,
        mime_type: str | None = None,
        in_use: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """List a project's files

        GET /organizations/{organizationId}/projects/{projectId}/files
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/files"
        params = {
            "page": page,
            "pageSize": page_size,
            "lite": lite,
            "sort": sort,
            "search": search,
            "isPublic": is_public,
            "mimeType": mime_type,
            "inUse": in_use,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )


class ProjectFoundationResource(BaseResource):
    """Project Foundation API methods."""

    async def unlink_project_foundation(
        self,
        organization_id: str,
        project_id: str,
        item: str,
        file_id: str,
        *,
        timeout: float | None = None,
    ) -> Any:
        """Remove a document from a foundation tenet

        DELETE /organizations/{organizationId}/projects/{projectId}/foundation/{item}/{fileId}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/foundation/{quote(str(item), safe='')}/{quote(str(file_id), safe='')}"
        return await self._request(endpoint, method="DELETE", timeout=timeout)

    async def link_project_foundation(
        self,
        organization_id: str,
        project_id: str,
        item: str,
        data: dict[str, Any],
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """List a document under a foundation tenet

        PUT /organizations/{organizationId}/projects/{projectId}/foundation/{item}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/foundation/{quote(str(item), safe='')}"
        return await self._request(endpoint, method="PUT", json=data, timeout=timeout)

    async def get_project_foundation(
        self, organization_id: str, project_id: str, *, timeout: float | None = None
    ) -> dict[str, Any]:
        """Read a project's foundation

        GET /organizations/{organizationId}/projects/{projectId}/foundation
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/foundation"
        return await self._request(endpoint, method="GET", timeout=timeout)


class ProjectLegalDocumentsResource(BaseResource):
    """Project Legal Documents API methods."""

    async def publish_project_legal_document(
        self,
        organization_id: str,
        project_id: str,
        document_id: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Publish a draft project legal document

        POST /organizations/{organizationId}/projects/{projectId}/legal/{documentId}/publish
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/legal/{quote(str(document_id), safe='')}/publish"
        return await self._request(endpoint, method="POST", timeout=timeout)

    async def get_project_legal_document(
        self,
        organization_id: str,
        project_id: str,
        document_id: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Get a project legal document by ID

        GET /organizations/{organizationId}/projects/{projectId}/legal/{documentId}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/legal/{quote(str(document_id), safe='')}"
        return await self._request(endpoint, method="GET", timeout=timeout)

    async def update_project_legal_document(
        self,
        organization_id: str,
        project_id: str,
        document_id: str,
        data: dict[str, Any],
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Update a draft project legal document

        PATCH /organizations/{organizationId}/projects/{projectId}/legal/{documentId}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/legal/{quote(str(document_id), safe='')}"
        return await self._request(endpoint, method="PATCH", json=data, timeout=timeout)

    async def list_project_legal_documents(
        self,
        organization_id: str,
        project_id: str,
        page: str | None = None,
        page_size: str | None = None,
        lite: str | None = None,
        sort: str | None = None,
        type: str | None = None,
        status: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """List project legal documents

        GET /organizations/{organizationId}/projects/{projectId}/legal
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/legal"
        params = {
            "page": page,
            "pageSize": page_size,
            "lite": lite,
            "sort": sort,
            "type": type,
            "status": status,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )

    async def create_project_legal_document(
        self,
        organization_id: str,
        project_id: str,
        data: dict[str, Any],
        *,
        timeout: float | None = None,
    ) -> Any:
        """Create a new draft project legal document

        POST /organizations/{organizationId}/projects/{projectId}/legal
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/legal"
        return await self._request(endpoint, method="POST", json=data, timeout=timeout)


class ProjectMembersResource(BaseResource):
    """Project Members API methods."""

    async def get_project_member(
        self,
        organization_id: str,
        project_id: str,
        member_id: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Get a project member by ID

        GET /organizations/{organizationId}/projects/{projectId}/members/{memberId}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/members/{quote(str(member_id), safe='')}"
        return await self._request(endpoint, method="GET", timeout=timeout)

    async def list_project_members(
        self,
        organization_id: str,
        project_id: str,
        page: str | None = None,
        page_size: str | None = None,
        lite: str | None = None,
        sort: str | None = None,
        search: str | None = None,
        role: str | None = None,
        title: str | None = None,
        user_id: str | None = None,
        joined_at: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """List project members

        GET /organizations/{organizationId}/projects/{projectId}/members
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/members"
        params = {
            "page": page,
            "pageSize": page_size,
            "lite": lite,
            "sort": sort,
            "search": search,
            "role": role,
            "title": title,
            "userId": user_id,
            "joinedAt": joined_at,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )


class ProjectRedirectsResource(BaseResource):
    """Project Redirects API methods."""

    async def get_project_redirect(
        self,
        organization_id: str,
        project_id: str,
        redirect_id: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Get a project redirect

        GET /organizations/{organizationId}/projects/{projectId}/redirects/{redirectId}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/redirects/{quote(str(redirect_id), safe='')}"
        return await self._request(endpoint, method="GET", timeout=timeout)

    async def list_project_redirects(
        self,
        organization_id: str,
        project_id: str,
        page: str | None = None,
        page_size: str | None = None,
        lite: str | None = None,
        sort: str | None = None,
        search: str | None = None,
        source: str | None = None,
        status: str | None = None,
        created_at: str | None = None,
        updated_at: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """List project redirects

        GET /organizations/{organizationId}/projects/{projectId}/redirects
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/redirects"
        params = {
            "page": page,
            "pageSize": page_size,
            "lite": lite,
            "sort": sort,
            "search": search,
            "source": source,
            "status": status,
            "createdAt": created_at,
            "updatedAt": updated_at,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )


class ProjectTrashResource(BaseResource):
    """Project Trash API methods."""

    async def restore_project_trash_batch(
        self,
        organization_id: str,
        project_id: str,
        batch_id: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Restore a trash batch

        POST /organizations/{organizationId}/projects/{projectId}/trash/batches/{batchId}/restore
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/trash/batches/{quote(str(batch_id), safe='')}/restore"
        return await self._request(endpoint, method="POST", timeout=timeout)

    async def restore_project_trash_item(
        self,
        organization_id: str,
        project_id: str,
        trash_id: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Restore a project trash item

        POST /organizations/{organizationId}/projects/{projectId}/trash/{trashId}/restore
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/trash/{quote(str(trash_id), safe='')}/restore"
        return await self._request(endpoint, method="POST", timeout=timeout)

    async def get_project_trash_item(
        self,
        organization_id: str,
        project_id: str,
        trash_id: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Get a project trash item

        GET /organizations/{organizationId}/projects/{projectId}/trash/{trashId}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/trash/{quote(str(trash_id), safe='')}"
        return await self._request(endpoint, method="GET", timeout=timeout)

    async def permanent_delete_project_trash_item(
        self,
        organization_id: str,
        project_id: str,
        trash_id: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Permanently delete a project trash item

        DELETE /organizations/{organizationId}/projects/{projectId}/trash/{trashId}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/trash/{quote(str(trash_id), safe='')}"
        return await self._request(endpoint, method="DELETE", timeout=timeout)

    async def list_project_trash(
        self,
        organization_id: str,
        project_id: str,
        page: str | None = None,
        page_size: str | None = None,
        lite: str | None = None,
        sort: str | None = None,
        search: str | None = None,
        entity_type: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """List the project trash

        GET /organizations/{organizationId}/projects/{projectId}/trash
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/trash"
        params = {
            "page": page,
            "pageSize": page_size,
            "lite": lite,
            "sort": sort,
            "search": search,
            "entityType": entity_type,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )

    async def empty_project_trash(
        self, organization_id: str, project_id: str, *, timeout: float | None = None
    ) -> dict[str, Any]:
        """Empty the project trash

        DELETE /organizations/{organizationId}/projects/{projectId}/trash
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/trash"
        return await self._request(endpoint, method="DELETE", timeout=timeout)


class ProjectVarsResource(BaseResource):
    """Project Vars API methods."""

    async def get_project_var(
        self,
        organization_id: str,
        project_id: str,
        var_id: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Read a variable

        GET /organizations/{organizationId}/projects/{projectId}/vars/{varId}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/vars/{quote(str(var_id), safe='')}"
        return await self._request(endpoint, method="GET", timeout=timeout)

    async def update_project_var(
        self,
        organization_id: str,
        project_id: str,
        var_id: str,
        data: dict[str, Any],
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Change a variable

        PUT /organizations/{organizationId}/projects/{projectId}/vars/{varId}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/vars/{quote(str(var_id), safe='')}"
        return await self._request(endpoint, method="PUT", json=data, timeout=timeout)

    async def delete_project_var(
        self,
        organization_id: str,
        project_id: str,
        var_id: str,
        *,
        timeout: float | None = None,
    ) -> Any:
        """Remove a variable

        DELETE /organizations/{organizationId}/projects/{projectId}/vars/{varId}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/vars/{quote(str(var_id), safe='')}"
        return await self._request(endpoint, method="DELETE", timeout=timeout)

    async def list_project_vars(
        self,
        organization_id: str,
        project_id: str,
        page: str | None = None,
        page_size: str | None = None,
        lite: str | None = None,
        sort: str | None = None,
        search: str | None = None,
        name: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """List a project's variables

        GET /organizations/{organizationId}/projects/{projectId}/vars
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/vars"
        params = {
            "page": page,
            "pageSize": page_size,
            "lite": lite,
            "sort": sort,
            "search": search,
            "name": name,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )

    async def create_project_var(
        self,
        organization_id: str,
        project_id: str,
        data: dict[str, Any],
        *,
        timeout: float | None = None,
    ) -> Any:
        """Define a variable

        POST /organizations/{organizationId}/projects/{projectId}/vars
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/vars"
        return await self._request(endpoint, method="POST", json=data, timeout=timeout)


class ProjectWellKnownFilesResource(BaseResource):
    """Project Well-Known Files API methods."""

    async def get_project_well_known_file(
        self,
        organization_id: str,
        project_id: str,
        well_known_file_id: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Get a project well-known file

        GET /organizations/{organizationId}/projects/{projectId}/well-known-files/{wellKnownFileId}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/well-known-files/{quote(str(well_known_file_id), safe='')}"
        return await self._request(endpoint, method="GET", timeout=timeout)

    async def list_project_well_known_files(
        self,
        organization_id: str,
        project_id: str,
        page: str | None = None,
        page_size: str | None = None,
        lite: str | None = None,
        sort: str | None = None,
        search: str | None = None,
        created_at: str | None = None,
        updated_at: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """List project well-known files

        GET /organizations/{organizationId}/projects/{projectId}/well-known-files
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/well-known-files"
        params = {
            "page": page,
            "pageSize": page_size,
            "lite": lite,
            "sort": sort,
            "search": search,
            "createdAt": created_at,
            "updatedAt": updated_at,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )


class ProjectWorkflowsResource(BaseResource):
    """Project Workflows API methods."""

    async def get_workflow_run(
        self,
        organization_id: str,
        project_id: str,
        run_id: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Get a workflow run

        GET /organizations/{organizationId}/projects/{projectId}/workflows/runs/{runId}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/workflows/runs/{quote(str(run_id), safe='')}"
        return await self._request(endpoint, method="GET", timeout=timeout)

    async def dismiss_workflow_run(
        self,
        organization_id: str,
        project_id: str,
        run_id: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Dismiss a workflow run

        DELETE /organizations/{organizationId}/projects/{projectId}/workflows/runs/{runId}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/workflows/runs/{quote(str(run_id), safe='')}"
        return await self._request(endpoint, method="DELETE", timeout=timeout)

    async def list_workflow_runs(
        self,
        organization_id: str,
        project_id: str,
        page: str | None = None,
        page_size: str | None = None,
        lite: str | None = None,
        sort: str | None = None,
        search: str | None = None,
        status: str | None = None,
        type: str | None = None,
        created_at: str | None = None,
        started_at: str | None = None,
        completed_at: str | None = None,
        include_dismissed: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """List workflow runs

        GET /organizations/{organizationId}/projects/{projectId}/workflows/runs
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/workflows/runs"
        params = {
            "page": page,
            "pageSize": page_size,
            "lite": lite,
            "sort": sort,
            "search": search,
            "status": status,
            "type": type,
            "createdAt": created_at,
            "startedAt": started_at,
            "completedAt": completed_at,
            "includeDismissed": include_dismissed,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )

    async def create_workflow_run(
        self,
        organization_id: str,
        project_id: str,
        data: dict[str, Any],
        *,
        timeout: float | None = None,
    ) -> Any:
        """Start a workflow run

        POST /organizations/{organizationId}/projects/{projectId}/workflows/runs
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/workflows/runs"
        return await self._request(endpoint, method="POST", json=data, timeout=timeout)

    async def dismiss_finished_workflow_runs(
        self, organization_id: str, project_id: str, *, timeout: float | None = None
    ) -> dict[str, Any]:
        """Dismiss every finished workflow run

        DELETE /organizations/{organizationId}/projects/{projectId}/workflows/runs
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/workflows/runs"
        return await self._request(endpoint, method="DELETE", timeout=timeout)


class ProjectsResource(BaseResource):
    """Projects API methods."""

    async def clean_up_mind(
        self, organization_id: str, project_id: str, *, timeout: float | None = None
    ) -> dict[str, Any]:
        """Apply Mind cleanup to finished work

        POST /organizations/{organizationId}/projects/{projectId}/mind/cleanup
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/mind/cleanup"
        return await self._request(endpoint, method="POST", timeout=timeout)

    async def get_project_by_slug(
        self, organization_id: str, project_slug: str, *, timeout: float | None = None
    ) -> dict[str, Any]:
        """Get a project by slug

        GET /organizations/{organizationId}/projects/by-slug/{projectSlug}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/by-slug/{quote(str(project_slug), safe='')}"
        return await self._request(endpoint, method="GET", timeout=timeout)

    async def search_sources(
        self,
        organization_id: str,
        project_id: str,
        query: str,
        page: str | None = None,
        page_size: str | None = None,
        lite: str | None = None,
        sort: str | None = None,
        search: str | None = None,
        source_type: str | None = None,
        source_id: str | None = None,
        similarity: str | None = None,
        limit: str | None = None,
        source_types: list[str] | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Search project knowledge

        GET /organizations/{organizationId}/projects/{projectId}/search
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/search"
        params = {
            "page": page,
            "pageSize": page_size,
            "lite": lite,
            "sort": sort,
            "search": search,
            "sourceType": source_type,
            "sourceId": source_id,
            "similarity": similarity,
            "query": query,
            "limit": limit,
            "sourceTypes": source_types,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )

    async def list_project_urls(
        self,
        organization_id: str,
        project_id: str,
        page: str | None = None,
        page_size: str | None = None,
        lite: str | None = None,
        sort: str | None = None,
        search: str | None = None,
        app: str | None = None,
        type: str | None = None,
        id: str | None = None,
        path: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """List published content paths

        GET /organizations/{organizationId}/projects/{projectId}/urls
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/urls"
        params = {
            "page": page,
            "pageSize": page_size,
            "lite": lite,
            "sort": sort,
            "search": search,
            "app": app,
            "type": type,
            "id": id,
            "path": path,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )

    async def get_project(
        self, organization_id: str, project_id: str, *, timeout: float | None = None
    ) -> dict[str, Any]:
        """Get a project

        GET /organizations/{organizationId}/projects/{projectId}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}"
        return await self._request(endpoint, method="GET", timeout=timeout)

    async def list_projects(
        self,
        organization_id: str,
        page: str | None = None,
        page_size: str | None = None,
        lite: str | None = None,
        sort: str | None = None,
        search: str | None = None,
        name: str | None = None,
        slug: str | None = None,
        created_at: str | None = None,
        updated_at: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """List projects

        GET /organizations/{organizationId}/projects
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects"
        params = {
            "page": page,
            "pageSize": page_size,
            "lite": lite,
            "sort": sort,
            "search": search,
            "name": name,
            "slug": slug,
            "createdAt": created_at,
            "updatedAt": updated_at,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )


class SocialsResource(BaseResource):
    """Socials API methods."""

    async def forget_social_engagement_account(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        data: dict[str, Any],
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Forget a stranger's social account

        POST /organizations/{organizationId}/projects/{projectId}/apps/socials/{appId}/engagement/forget
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/socials/{quote(str(app_id), safe='')}/engagement/forget"
        return await self._request(endpoint, method="POST", json=data, timeout=timeout)

    async def publish_social_post(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        post_id: str,
        data: dict[str, Any],
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Publish a social post

        POST /organizations/{organizationId}/projects/{projectId}/apps/socials/{appId}/posts/{postId}/publish
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/socials/{quote(str(app_id), safe='')}/posts/{quote(str(post_id), safe='')}/publish"
        return await self._request(endpoint, method="POST", json=data, timeout=timeout)

    async def draft_social_post(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        data: dict[str, Any],
        *,
        timeout: float | None = None,
    ) -> Any:
        """Draft a social post from a brief

        POST /organizations/{organizationId}/projects/{projectId}/apps/socials/{appId}/posts/draft
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/socials/{quote(str(app_id), safe='')}/posts/draft"
        return await self._request(endpoint, method="POST", json=data, timeout=timeout)

    async def replace_social_publish_target_credentials(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        target_id: str,
        data: dict[str, Any],
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Replace a publish target's credential

        PUT /organizations/{organizationId}/projects/{projectId}/apps/socials/{appId}/publish-targets/{targetId}/credentials
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/socials/{quote(str(app_id), safe='')}/publish-targets/{quote(str(target_id), safe='')}/credentials"
        return await self._request(endpoint, method="PUT", json=data, timeout=timeout)

    async def get_social_publish_target(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        target_id: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Get a publish target

        GET /organizations/{organizationId}/projects/{projectId}/apps/socials/{appId}/publish-targets/{targetId}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/socials/{quote(str(app_id), safe='')}/publish-targets/{quote(str(target_id), safe='')}"
        return await self._request(endpoint, method="GET", timeout=timeout)

    async def update_social_publish_target(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        target_id: str,
        data: dict[str, Any],
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Update a publish target

        PATCH /organizations/{organizationId}/projects/{projectId}/apps/socials/{appId}/publish-targets/{targetId}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/socials/{quote(str(app_id), safe='')}/publish-targets/{quote(str(target_id), safe='')}"
        return await self._request(endpoint, method="PATCH", json=data, timeout=timeout)

    async def list_social_publish_targets(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        page: str | None = None,
        page_size: str | None = None,
        lite: str | None = None,
        sort: str | None = None,
        search: str | None = None,
        platform: str | None = None,
        enabled: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """List publish targets

        GET /organizations/{organizationId}/projects/{projectId}/apps/socials/{appId}/publish-targets
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/socials/{quote(str(app_id), safe='')}/publish-targets"
        params = {
            "page": page,
            "pageSize": page_size,
            "lite": lite,
            "sort": sort,
            "search": search,
            "platform": platform,
            "enabled": enabled,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )


class WebsiteResource(BaseResource):
    """Website API methods."""

    async def submit_content_to_search_engines(
        self,
        organization_id: str,
        project_id: str,
        data: dict[str, Any],
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Ask search engines to recrawl content

        POST /organizations/{organizationId}/projects/{projectId}/content/search-index
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/content/search-index"
        return await self._request(endpoint, method="POST", json=data, timeout=timeout)

    async def get_website_blog_page(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        draft_id: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Get the one seeded blog archive page

        GET /organizations/{organizationId}/projects/{projectId}/apps/website/{appId}/blog-page
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/website/{quote(str(app_id), safe='')}/blog-page"
        params = {
            "draftId": draft_id,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )

    async def update_website_blog_page_meta(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        data: dict[str, Any],
        draft_id: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Update the website blog archive page's title, slug, SEO, excerpt, tags, images and shell

        PATCH /organizations/{organizationId}/projects/{projectId}/apps/website/{appId}/blog-page
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/website/{quote(str(app_id), safe='')}/blog-page"
        params = {
            "draftId": draft_id,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="PATCH", json=data, params=params, timeout=timeout
        )

    async def get_website_consent_settings(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Get a site's cookie consent settings

        GET /organizations/{organizationId}/projects/{projectId}/apps/website/{appId}/consent
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/website/{quote(str(app_id), safe='')}/consent"
        return await self._request(endpoint, method="GET", timeout=timeout)

    async def get_website_dialog(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        dialog_id: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Get one dialog with its markup and copy

        GET /organizations/{organizationId}/projects/{projectId}/apps/website/{appId}/dialogs/{dialogId}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/website/{quote(str(app_id), safe='')}/dialogs/{quote(str(dialog_id), safe='')}"
        return await self._request(endpoint, method="GET", timeout=timeout)

    async def delete_website_dialog(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        dialog_id: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Delete dialog

        DELETE /organizations/{organizationId}/projects/{projectId}/apps/website/{appId}/dialogs/{dialogId}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/website/{quote(str(app_id), safe='')}/dialogs/{quote(str(dialog_id), safe='')}"
        return await self._request(endpoint, method="DELETE", timeout=timeout)

    async def list_website_dialogs(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        page: str | None = None,
        page_size: str | None = None,
        lite: str | None = None,
        sort: str | None = None,
        search: str | None = None,
        name: str | None = None,
        created_at: str | None = None,
        updated_at: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """List popup dialogs (modals, banners, slide-ins) in a site, A to Z by name

        GET /organizations/{organizationId}/projects/{projectId}/apps/website/{appId}/dialogs
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/website/{quote(str(app_id), safe='')}/dialogs"
        params = {
            "page": page,
            "pageSize": page_size,
            "lite": lite,
            "sort": sort,
            "search": search,
            "name": name,
            "createdAt": created_at,
            "updatedAt": updated_at,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )

    async def create_website_dialog(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        data: dict[str, Any],
        *,
        timeout: float | None = None,
    ) -> Any:
        """Create a popup dialog, empty or holding its markup; nothing shows it until a link opens it

        POST /organizations/{organizationId}/projects/{projectId}/apps/website/{appId}/dialogs
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/website/{quote(str(app_id), safe='')}/dialogs"
        return await self._request(endpoint, method="POST", json=data, timeout=timeout)

    async def get_website_custom_domain(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        domain_id: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Get a site's custom domain

        GET /organizations/{organizationId}/projects/{projectId}/apps/website/{appId}/domains/{domainId}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/website/{quote(str(app_id), safe='')}/domains/{quote(str(domain_id), safe='')}"
        return await self._request(endpoint, method="GET", timeout=timeout)

    async def list_website_custom_domains(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        page: str | None = None,
        page_size: str | None = None,
        lite: str | None = None,
        sort: str | None = None,
        search: str | None = None,
        is_primary: str | None = None,
        is_verified: str | None = None,
        is_generated: str | None = None,
        created_at: str | None = None,
        updated_at: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """List a site's custom domains

        GET /organizations/{organizationId}/projects/{projectId}/apps/website/{appId}/domains
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/website/{quote(str(app_id), safe='')}/domains"
        params = {
            "page": page,
            "pageSize": page_size,
            "lite": lite,
            "sort": sort,
            "search": search,
            "isPrimary": is_primary,
            "isVerified": is_verified,
            "isGenerated": is_generated,
            "createdAt": created_at,
            "updatedAt": updated_at,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )

    async def get_website_footer(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        footer_id: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Get one website footer with its markup and copy

        GET /organizations/{organizationId}/projects/{projectId}/apps/website/{appId}/footers/{footerId}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/website/{quote(str(app_id), safe='')}/footers/{quote(str(footer_id), safe='')}"
        return await self._request(endpoint, method="GET", timeout=timeout)

    async def delete_website_footer(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        footer_id: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Delete website footer

        DELETE /organizations/{organizationId}/projects/{projectId}/apps/website/{appId}/footers/{footerId}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/website/{quote(str(app_id), safe='')}/footers/{quote(str(footer_id), safe='')}"
        return await self._request(endpoint, method="DELETE", timeout=timeout)

    async def list_website_footers(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        page: str | None = None,
        page_size: str | None = None,
        lite: str | None = None,
        sort: str | None = None,
        search: str | None = None,
        name: str | None = None,
        created_at: str | None = None,
        updated_at: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """List a site's footers A to Z by name, each with its markup unless lite

        GET /organizations/{organizationId}/projects/{projectId}/apps/website/{appId}/footers
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/website/{quote(str(app_id), safe='')}/footers"
        params = {
            "page": page,
            "pageSize": page_size,
            "lite": lite,
            "sort": sort,
            "search": search,
            "name": name,
            "createdAt": created_at,
            "updatedAt": updated_at,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )

    async def create_website_footer(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        data: dict[str, Any],
        *,
        timeout: float | None = None,
    ) -> Any:
        """Create a reusable website footer, empty or holding its markup

        POST /organizations/{organizationId}/projects/{projectId}/apps/website/{appId}/footers
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/website/{quote(str(app_id), safe='')}/footers"
        return await self._request(endpoint, method="POST", json=data, timeout=timeout)

    async def get_website_header(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        header_id: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Get one website header with its markup and copy

        GET /organizations/{organizationId}/projects/{projectId}/apps/website/{appId}/headers/{headerId}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/website/{quote(str(app_id), safe='')}/headers/{quote(str(header_id), safe='')}"
        return await self._request(endpoint, method="GET", timeout=timeout)

    async def delete_website_header(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        header_id: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Delete website header

        DELETE /organizations/{organizationId}/projects/{projectId}/apps/website/{appId}/headers/{headerId}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/website/{quote(str(app_id), safe='')}/headers/{quote(str(header_id), safe='')}"
        return await self._request(endpoint, method="DELETE", timeout=timeout)

    async def list_website_headers(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        page: str | None = None,
        page_size: str | None = None,
        lite: str | None = None,
        sort: str | None = None,
        search: str | None = None,
        name: str | None = None,
        created_at: str | None = None,
        updated_at: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """List a site's headers A to Z by name, each with its markup unless lite

        GET /organizations/{organizationId}/projects/{projectId}/apps/website/{appId}/headers
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/website/{quote(str(app_id), safe='')}/headers"
        params = {
            "page": page,
            "pageSize": page_size,
            "lite": lite,
            "sort": sort,
            "search": search,
            "name": name,
            "createdAt": created_at,
            "updatedAt": updated_at,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )

    async def create_website_header(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        data: dict[str, Any],
        *,
        timeout: float | None = None,
    ) -> Any:
        """Create a reusable website header, empty or holding its markup

        POST /organizations/{organizationId}/projects/{projectId}/apps/website/{appId}/headers
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/website/{quote(str(app_id), safe='')}/headers"
        return await self._request(endpoint, method="POST", json=data, timeout=timeout)

    async def get_website_landing(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        draft_id: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Get the one seeded page at the site root

        GET /organizations/{organizationId}/projects/{projectId}/apps/website/{appId}/landing
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/website/{quote(str(app_id), safe='')}/landing"
        params = {
            "draftId": draft_id,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )

    async def update_website_landing_meta(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        data: dict[str, Any],
        draft_id: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Update the website landing page's title, SEO, excerpt, tags, images and shell

        PATCH /organizations/{organizationId}/projects/{projectId}/apps/website/{appId}/landing
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/website/{quote(str(app_id), safe='')}/landing"
        params = {
            "draftId": draft_id,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="PATCH", json=data, params=params, timeout=timeout
        )

    async def get_website_layout(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        layout_id: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Get one layout with its markup and copy

        GET /organizations/{organizationId}/projects/{projectId}/apps/website/{appId}/layouts/{layoutId}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/website/{quote(str(app_id), safe='')}/layouts/{quote(str(layout_id), safe='')}"
        return await self._request(endpoint, method="GET", timeout=timeout)

    async def delete_website_layout(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        layout_id: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Delete website layout

        DELETE /organizations/{organizationId}/projects/{projectId}/apps/website/{appId}/layouts/{layoutId}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/website/{quote(str(app_id), safe='')}/layouts/{quote(str(layout_id), safe='')}"
        return await self._request(endpoint, method="DELETE", timeout=timeout)

    async def list_website_layouts(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        page: str | None = None,
        page_size: str | None = None,
        lite: str | None = None,
        sort: str | None = None,
        search: str | None = None,
        name: str | None = None,
        created_at: str | None = None,
        updated_at: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """List page layouts available when creating a page, A to Z by name

        GET /organizations/{organizationId}/projects/{projectId}/apps/website/{appId}/layouts
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/website/{quote(str(app_id), safe='')}/layouts"
        params = {
            "page": page,
            "pageSize": page_size,
            "lite": lite,
            "sort": sort,
            "search": search,
            "name": name,
            "createdAt": created_at,
            "updatedAt": updated_at,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )

    async def create_website_layout(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        data: dict[str, Any],
        *,
        timeout: float | None = None,
    ) -> Any:
        """Create a layout, empty or holding its markup; pages set layoutId to wear it

        POST /organizations/{organizationId}/projects/{projectId}/apps/website/{appId}/layouts
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/website/{quote(str(app_id), safe='')}/layouts"
        return await self._request(endpoint, method="POST", json=data, timeout=timeout)

    async def get_website_not_found_page(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        draft_id: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Get the one seeded not found page

        GET /organizations/{organizationId}/projects/{projectId}/apps/website/{appId}/not-found-page
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/website/{quote(str(app_id), safe='')}/not-found-page"
        params = {
            "draftId": draft_id,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )

    async def update_website_not_found_page_meta(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        data: dict[str, Any],
        draft_id: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Update the website not-found page's title, SEO, excerpt, tags, images and shell

        PATCH /organizations/{organizationId}/projects/{projectId}/apps/website/{appId}/not-found-page
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/website/{quote(str(app_id), safe='')}/not-found-page"
        params = {
            "draftId": draft_id,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="PATCH", json=data, params=params, timeout=timeout
        )

    async def get_website_page(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        page_id: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Get one page with its markup, copy, page fields and shell

        GET /organizations/{organizationId}/projects/{projectId}/apps/website/{appId}/pages/{pageId}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/website/{quote(str(app_id), safe='')}/pages/{quote(str(page_id), safe='')}"
        return await self._request(endpoint, method="GET", timeout=timeout)

    async def delete_website_page(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        page_id: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Delete website page

        DELETE /organizations/{organizationId}/projects/{projectId}/apps/website/{appId}/pages/{pageId}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/website/{quote(str(app_id), safe='')}/pages/{quote(str(page_id), safe='')}"
        return await self._request(endpoint, method="DELETE", timeout=timeout)

    async def update_website_page_meta(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        page_id: str,
        data: dict[str, Any],
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Update a website page's title, slug, SEO, excerpt, tags, images and shell

        PATCH /organizations/{organizationId}/projects/{projectId}/apps/website/{appId}/pages/{pageId}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/website/{quote(str(app_id), safe='')}/pages/{quote(str(page_id), safe='')}"
        return await self._request(endpoint, method="PATCH", json=data, timeout=timeout)

    async def list_website_pages(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        page: str | None = None,
        page_size: str | None = None,
        lite: str | None = None,
        sort: str | None = None,
        search: str | None = None,
        status: str | None = None,
        slug: str | None = None,
        is_listed: str | None = None,
        layout_id: str | None = None,
        header_id: str | None = None,
        footer_id: str | None = None,
        created_at: str | None = None,
        updated_at: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """List a site's pages with slug, live URL and publish status, A to Z by name

        GET /organizations/{organizationId}/projects/{projectId}/apps/website/{appId}/pages
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/website/{quote(str(app_id), safe='')}/pages"
        params = {
            "page": page,
            "pageSize": page_size,
            "lite": lite,
            "sort": sort,
            "search": search,
            "status": status,
            "slug": slug,
            "isListed": is_listed,
            "layoutId": layout_id,
            "headerId": header_id,
            "footerId": footer_id,
            "createdAt": created_at,
            "updatedAt": updated_at,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )

    async def create_website_page(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        data: dict[str, Any],
        *,
        timeout: float | None = None,
    ) -> Any:
        """Create a page, empty or holding its markup; status defaults to published, live at once

        POST /organizations/{organizationId}/projects/{projectId}/apps/website/{appId}/pages
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/website/{quote(str(app_id), safe='')}/pages"
        return await self._request(endpoint, method="POST", json=data, timeout=timeout)

    async def get_website_post(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        post_id: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Get one blog post with its markup, copy, page fields and shell

        GET /organizations/{organizationId}/projects/{projectId}/apps/website/{appId}/posts/{postId}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/website/{quote(str(app_id), safe='')}/posts/{quote(str(post_id), safe='')}"
        return await self._request(endpoint, method="GET", timeout=timeout)

    async def delete_website_post(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        post_id: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Delete blog post

        DELETE /organizations/{organizationId}/projects/{projectId}/apps/website/{appId}/posts/{postId}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/website/{quote(str(app_id), safe='')}/posts/{quote(str(post_id), safe='')}"
        return await self._request(endpoint, method="DELETE", timeout=timeout)

    async def update_website_post_meta(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        post_id: str,
        data: dict[str, Any],
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Update a blog post's title, slug, SEO, excerpt, tags, images and shell

        PATCH /organizations/{organizationId}/projects/{projectId}/apps/website/{appId}/posts/{postId}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/website/{quote(str(app_id), safe='')}/posts/{quote(str(post_id), safe='')}"
        return await self._request(endpoint, method="PATCH", json=data, timeout=timeout)

    async def list_website_posts(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        page: str | None = None,
        page_size: str | None = None,
        lite: str | None = None,
        sort: str | None = None,
        search: str | None = None,
        status: str | None = None,
        slug: str | None = None,
        is_listed: str | None = None,
        author_id: str | None = None,
        author_name: str | None = None,
        publish_date: str | None = None,
        created_at: str | None = None,
        updated_at: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """List blog posts in a site, newest first, with author, tags and status

        GET /organizations/{organizationId}/projects/{projectId}/apps/website/{appId}/posts
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/website/{quote(str(app_id), safe='')}/posts"
        params = {
            "page": page,
            "pageSize": page_size,
            "lite": lite,
            "sort": sort,
            "search": search,
            "status": status,
            "slug": slug,
            "isListed": is_listed,
            "authorId": author_id,
            "authorName": author_name,
            "publishDate": publish_date,
            "createdAt": created_at,
            "updatedAt": updated_at,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )

    async def create_website_post(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        data: dict[str, Any],
        *,
        timeout: float | None = None,
    ) -> Any:
        """Create a blog post, empty or holding its markup; status defaults to draft

        POST /organizations/{organizationId}/projects/{projectId}/apps/website/{appId}/posts
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/website/{quote(str(app_id), safe='')}/posts"
        return await self._request(endpoint, method="POST", json=data, timeout=timeout)

    async def get_website_sidebar(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        sidebar_id: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Get one sidebar with its markup and copy

        GET /organizations/{organizationId}/projects/{projectId}/apps/website/{appId}/sidebars/{sidebarId}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/website/{quote(str(app_id), safe='')}/sidebars/{quote(str(sidebar_id), safe='')}"
        return await self._request(endpoint, method="GET", timeout=timeout)

    async def delete_website_sidebar(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        sidebar_id: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Delete website sidebar

        DELETE /organizations/{organizationId}/projects/{projectId}/apps/website/{appId}/sidebars/{sidebarId}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/website/{quote(str(app_id), safe='')}/sidebars/{quote(str(sidebar_id), safe='')}"
        return await self._request(endpoint, method="DELETE", timeout=timeout)

    async def list_website_sidebars(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        page: str | None = None,
        page_size: str | None = None,
        lite: str | None = None,
        sort: str | None = None,
        search: str | None = None,
        name: str | None = None,
        created_at: str | None = None,
        updated_at: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """List a site's sidebars A to Z by name, each with its markup unless lite

        GET /organizations/{organizationId}/projects/{projectId}/apps/website/{appId}/sidebars
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/website/{quote(str(app_id), safe='')}/sidebars"
        params = {
            "page": page,
            "pageSize": page_size,
            "lite": lite,
            "sort": sort,
            "search": search,
            "name": name,
            "createdAt": created_at,
            "updatedAt": updated_at,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )

    async def create_website_sidebar(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        data: dict[str, Any],
        *,
        timeout: float | None = None,
    ) -> Any:
        """Create a reusable sidebar, empty or holding its markup

        POST /organizations/{organizationId}/projects/{projectId}/apps/website/{appId}/sidebars
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/website/{quote(str(app_id), safe='')}/sidebars"
        return await self._request(endpoint, method="POST", json=data, timeout=timeout)

    async def get_website_sign_in_page(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        draft_id: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Get the one seeded sign-in page

        GET /organizations/{organizationId}/projects/{projectId}/apps/website/{appId}/sign-in-page
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/website/{quote(str(app_id), safe='')}/sign-in-page"
        params = {
            "draftId": draft_id,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )

    async def update_website_sign_in_page_meta(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        data: dict[str, Any],
        draft_id: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Update the website sign-in page's title, SEO, excerpt, tags, images and shell

        PATCH /organizations/{organizationId}/projects/{projectId}/apps/website/{appId}/sign-in-page
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/website/{quote(str(app_id), safe='')}/sign-in-page"
        params = {
            "draftId": draft_id,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="PATCH", json=data, params=params, timeout=timeout
        )

    async def list_website_tags(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        page: str | None = None,
        page_size: str | None = None,
        lite: str | None = None,
        sort: str | None = None,
        search: str | None = None,
        tag: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """List a site's tags

        GET /organizations/{organizationId}/projects/{projectId}/apps/website/{appId}/tags
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/website/{quote(str(app_id), safe='')}/tags"
        params = {
            "page": page,
            "pageSize": page_size,
            "lite": lite,
            "sort": sort,
            "search": search,
            "tag": tag,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )

    async def get_website_tracking_settings(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Get a site's tracking settings

        GET /organizations/{organizationId}/projects/{projectId}/apps/website/{appId}/tracking
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/website/{quote(str(app_id), safe='')}/tracking"
        return await self._request(endpoint, method="GET", timeout=timeout)

    async def get_website_urls(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Get existing page slugs and each page's layout, to avoid duplicate slugs

        GET /organizations/{organizationId}/projects/{projectId}/apps/website/{appId}/urls
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/website/{quote(str(app_id), safe='')}/urls"
        return await self._request(endpoint, method="GET", timeout=timeout)

    async def get_website_viewer_apple(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Get a site's Apple sign-in state

        GET /organizations/{organizationId}/projects/{projectId}/apps/website/{appId}/viewer-auth/apple
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/website/{quote(str(app_id), safe='')}/viewer-auth/apple"
        return await self._request(endpoint, method="GET", timeout=timeout)

    async def get_website_viewer_auth(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Get a site's viewer sign-in settings

        GET /organizations/{organizationId}/projects/{projectId}/apps/website/{appId}/viewer-auth
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/website/{quote(str(app_id), safe='')}/viewer-auth"
        return await self._request(endpoint, method="GET", timeout=timeout)

    async def get_website_viewer_sso(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Get a site's viewer SSO providers

        GET /organizations/{organizationId}/projects/{projectId}/apps/website/{appId}/viewer-auth/sso
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/website/{quote(str(app_id), safe='')}/viewer-auth/sso"
        return await self._request(endpoint, method="GET", timeout=timeout)

    async def remove_website_viewer(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        uid: str,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Remove a website viewer

        DELETE /organizations/{organizationId}/projects/{projectId}/apps/website/{appId}/viewers/{uid}
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/website/{quote(str(app_id), safe='')}/viewers/{quote(str(uid), safe='')}"
        return await self._request(endpoint, method="DELETE", timeout=timeout)

    async def list_website_viewers(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        page: str | None = None,
        page_size: str | None = None,
        lite: str | None = None,
        sort: str | None = None,
        search: str | None = None,
        signed_in_at: str | None = None,
        invited_at: str | None = None,
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """List website viewers

        GET /organizations/{organizationId}/projects/{projectId}/apps/website/{appId}/viewers
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/website/{quote(str(app_id), safe='')}/viewers"
        params = {
            "page": page,
            "pageSize": page_size,
            "lite": lite,
            "sort": sort,
            "search": search,
            "signedInAt": signed_in_at,
            "invitedAt": invited_at,
        }
        params = {k: v for k, v in params.items() if v is not None}
        return await self._request(
            endpoint, method="GET", params=params, timeout=timeout
        )

    async def invite_website_viewer(
        self,
        organization_id: str,
        project_id: str,
        app_id: str,
        data: dict[str, Any],
        *,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Invite a website viewer

        POST /organizations/{organizationId}/projects/{projectId}/apps/website/{appId}/viewers
        """
        endpoint = f"/organizations/{quote(str(organization_id), safe='')}/projects/{quote(str(project_id), safe='')}/apps/website/{quote(str(app_id), safe='')}/viewers"
        return await self._request(endpoint, method="POST", json=data, timeout=timeout)


# ============================================================================
# Main SDK Class
# ============================================================================


class GiantContext:
    """GiantContext SDK client.

    Example:
        >>> async with create_giant_context(api_key="gct_...") as gc:
        ...     orgs = await gc.organizations.get_organizations()
        ...     print(orgs)
    """

    api_keys: APIKeysResource
    analytics: AnalyticsResource
    app_members: AppMembersResource
    bug_reports: BugReportsResource
    builder: BuilderResource
    crm: CRMResource
    chat: ChatResource
    collections: CollectionsResource
    content_versions: ContentVersionsResource
    developers: DevelopersResource
    drafts: DraftsResource
    email: EmailResource
    feature_requests: FeatureRequestsResource
    forms: FormsResource
    health: HealthResource
    ideas: IdeasResource
    invitations: InvitationsResource
    kb: KBResource
    me: MeResource
    organization_members: OrganizationMembersResource
    organizations: OrganizationsResource
    people: PeopleResource
    plans: PlansResource
    project_apps: ProjectAppsResource
    project_branding: ProjectBrandingResource
    project_domains: ProjectDomainsResource
    project_files: ProjectFilesResource
    project_foundation: ProjectFoundationResource
    project_legal_documents: ProjectLegalDocumentsResource
    project_members: ProjectMembersResource
    project_redirects: ProjectRedirectsResource
    project_trash: ProjectTrashResource
    project_vars: ProjectVarsResource
    project_well_known_files: ProjectWellKnownFilesResource
    project_workflows: ProjectWorkflowsResource
    projects: ProjectsResource
    socials: SocialsResource
    website: WebsiteResource

    def __init__(self, config: GiantContextConfig):
        """Initialize the SDK with configuration."""
        self._client = GiantContextClient(config)
        self.api_keys = APIKeysResource(self._client)
        self.analytics = AnalyticsResource(self._client)
        self.app_members = AppMembersResource(self._client)
        self.bug_reports = BugReportsResource(self._client)
        self.builder = BuilderResource(self._client)
        self.crm = CRMResource(self._client)
        self.chat = ChatResource(self._client)
        self.collections = CollectionsResource(self._client)
        self.content_versions = ContentVersionsResource(self._client)
        self.developers = DevelopersResource(self._client)
        self.drafts = DraftsResource(self._client)
        self.email = EmailResource(self._client)
        self.feature_requests = FeatureRequestsResource(self._client)
        self.forms = FormsResource(self._client)
        self.health = HealthResource(self._client)
        self.ideas = IdeasResource(self._client)
        self.invitations = InvitationsResource(self._client)
        self.kb = KBResource(self._client)
        self.me = MeResource(self._client)
        self.organization_members = OrganizationMembersResource(self._client)
        self.organizations = OrganizationsResource(self._client)
        self.people = PeopleResource(self._client)
        self.plans = PlansResource(self._client)
        self.project_apps = ProjectAppsResource(self._client)
        self.project_branding = ProjectBrandingResource(self._client)
        self.project_domains = ProjectDomainsResource(self._client)
        self.project_files = ProjectFilesResource(self._client)
        self.project_foundation = ProjectFoundationResource(self._client)
        self.project_legal_documents = ProjectLegalDocumentsResource(self._client)
        self.project_members = ProjectMembersResource(self._client)
        self.project_redirects = ProjectRedirectsResource(self._client)
        self.project_trash = ProjectTrashResource(self._client)
        self.project_vars = ProjectVarsResource(self._client)
        self.project_well_known_files = ProjectWellKnownFilesResource(self._client)
        self.project_workflows = ProjectWorkflowsResource(self._client)
        self.projects = ProjectsResource(self._client)
        self.socials = SocialsResource(self._client)
        self.website = WebsiteResource(self._client)

    async def close(self):
        """Close the SDK client."""
        await self._client.close()

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        await self.close()


def create_giant_context(
    api_key: str,
    base_url: str = "https://api.giantcontext.com",
    timeout: float = 30.0,
) -> GiantContext:
    """Create a GiantContext SDK instance.

    Args:
        api_key: Your API key (starts with gct_)
        base_url: Base URL for the API
        timeout: Request timeout in seconds

    Returns:
        GiantContext SDK instance

    Example:
        >>> gc = create_giant_context(api_key="gct_...")
        >>> orgs = await gc.organizations.get_organizations()
    """
    config = GiantContextConfig(api_key=api_key, base_url=base_url, timeout=timeout)
    return GiantContext(config)
