# GiantContext Python SDK

Official Python SDK for the [Giant Context](https://giantcontext.com) API -- an autonomous marketing platform.

[![PyPI version](https://img.shields.io/pypi/v/giantcontext.svg)](https://pypi.org/project/giantcontext/)
[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)

| Resource | Link |
|---|---|
| PyPI | [pypi.org/project/giantcontext](https://pypi.org/project/giantcontext/) |
| GitHub | [github.com/giantcontext/sdk-python](https://github.com/giantcontext/sdk-python) |
| TypeScript SDK | [npmjs.com/package/@giantcontext/sdk-typescript](https://www.npmjs.com/package/@giantcontext/sdk-typescript) |
| TypeScript GitHub | [github.com/giantcontext/sdk-typescript](https://github.com/giantcontext/sdk-typescript) |
| Developer Portal | [giantcontext.com/en/developers](https://giantcontext.com/en/developers) |
| Platform | [giantcontext.com](https://giantcontext.com) |

## Installation

```bash
pip install giantcontext
```

```bash
poetry add giantcontext
```

```bash
uv add giantcontext
```

## Usage

```python
import asyncio
import os
from giantcontext import create_giant_context

async def main():
    async with create_giant_context(api_key=os.environ["GIANTCONTEXT_API_KEY"]) as gc:
        # The signed-in account
        me = await gc.me.get_me()
        print(f"Signed in as {me['name']}")

        # Your organizations
        orgs = await gc.me.list_my_organizations()
        org = orgs["data"][0]

        # The organization's projects
        projects = await gc.projects.list_projects(organization_id=org["id"])
        for project in projects["data"]:
            print(f"  {project['name']} ({project['slug']})")

        # The apps in its first project
        apps = await gc.project_apps.list_project_apps(
            organization_id=org["id"],
            project_id=projects["data"][0]["id"],
        )
        for app in apps["data"]:
            print(f"  {app['appType']}: {app['name']}")

asyncio.run(main())
```

## Authentication

### API Keys

API keys use the `gct_` prefix. Create one in the Giant Context console under **API keys** in your account menu, or on an organization's service account.

```python
gc = create_giant_context(api_key="gct_a1b2c3d4e5f6...")
```

The recommended pattern is to store your key in an environment variable:

```bash
export GIANTCONTEXT_API_KEY="gct_a1b2c3d4e5f6..."
```

```python
import os
from giantcontext import create_giant_context

gc = create_giant_context(api_key=os.environ["GIANTCONTEXT_API_KEY"])
```

### Token Exchange

The SDK never sends your API key to a resource endpoint. On the first request it trades the key at `POST /auth/token` for a short-lived token, sends that token as `Authorization: Bearer <token>` on every request, and trades again 60 seconds before it expires. You never handle the token yourself.

The same exchange with curl:

```bash
TOKEN=$(curl -s -X POST "https://api.giantcontext.com/auth/token" \
  -H "Content-Type: application/json" \
  -d "{\"apiKey\": \"$GIANTCONTEXT_API_KEY\"}" | jq -r .token)

curl "https://api.giantcontext.com/me" -H "Authorization: Bearer $TOKEN"
```

## Core Concepts

Giant Context organizes content in a hierarchy:

```
Organization
  └── Project
        ├── People         (the project's contacts, shared by every app)
        ├── Apps
        │     ├── Website  (pages, posts, headers, footers, layouts, dialogs, sidebars)
        │     ├── Email    (emails, sends, headers, footers)
        │     ├── CRM      (companies, activities)
        │     ├── Forms    (forms, submissions)
        │     ├── KB       (articles, categories)
        │     └── Chat     (conversations)
        ├── Files          (images, documents)
        ├── Branding       (colors, fonts, logos, design briefs)
        ├── Drafts         (AI-generated content awaiting review)
        └── Ideas          (AI suggestions from Mind)
```

**Organizations** contain one or more **Projects**. Each project has **Apps** (website, email, CRM, forms, knowledge base, chat), plus shared resources like people, files and branding. **Drafts** are AI-generated content items, and **Ideas** are suggestions surfaced by Mind, the AI engine.

The SDK mirrors this hierarchy with resource namespaces:

```python
gc.organizations       # Organization-level operations
gc.projects            # Project lookup
gc.project_apps        # App discovery within a project
gc.people              # The project's contacts
gc.website             # Website pages, posts, headers, footers, layouts
gc.email               # Emails, sends, headers, footers
gc.crm                 # Companies and activities
gc.forms               # Forms and submissions
gc.kb                  # Knowledge base articles and categories
gc.chat                # Chat conversations
gc.project_files       # File management and search
gc.project_branding    # Branding assets
gc.drafts              # AI-generated drafts
gc.ideas               # Mind suggestions
gc.me                  # Current user profile, notifications, activity
```

## Async Context Manager

The SDK is fully async, built on [httpx](https://www.python-httpx.org/). The recommended pattern is `async with`, which ensures the underlying HTTP connection pool is properly closed:

```python
async with create_giant_context(api_key=os.environ["GIANTCONTEXT_API_KEY"]) as gc:
    orgs = await gc.me.list_my_organizations()
    # Connection pool is closed automatically on exit
```

If you need manual lifecycle control:

```python
gc = create_giant_context(api_key=os.environ["GIANTCONTEXT_API_KEY"])
try:
    orgs = await gc.me.list_my_organizations()
finally:
    await gc.close()
```

## Working with Organizations and Projects

```python
async with create_giant_context(api_key=os.environ["GIANTCONTEXT_API_KEY"]) as gc:
    # List organizations the current user belongs to
    orgs = await gc.me.list_my_organizations()
    org_id = orgs["data"][0]["id"]  # e.g. "d4e5f6a7-1234-5678-9abc-def012345678"

    # Get a specific organization by ID
    org = await gc.organizations.get_organization(organization_id=org_id)
    print(org["name"])  # "Acme Corp"

    # Or look it up by slug
    org = await gc.organizations.get_organization_by_slug(slug="acme-corp")

    # List projects in the organization
    projects = await gc.projects.list_projects(organization_id=org_id)
    # projects == {"data": [...], "meta": {"total": 3, "page": 1, "pageSize": 25, "pageCount": 1}}

    # Get a specific project by ID
    project = await gc.projects.get_project(
        organization_id=org_id,
        project_id="a1b2c3d4-5678-9abc-def0-123456789abc",
    )
    print(project["name"])  # "Marketing Site"

    # Or look it up by slug
    project = await gc.projects.get_project_by_slug(
        organization_id=org_id,
        project_slug="marketing-site",
    )

    # Discover the project's apps, or only those of one type
    apps = await gc.project_apps.list_project_apps(
        organization_id=org_id,
        project_id=project["id"],
        app_type="website",
    )
    website_app = apps["data"][0]

    # Or look up an app by its slug
    app = await gc.project_apps.get_project_app_by_slug(
        organization_id=org_id,
        project_id=project["id"],
        app_slug="main-website",
    )
```

## Working with Website Content

All website methods take `organization_id`, `project_id` and `app_id`.

```python
async with create_giant_context(api_key=os.environ["GIANTCONTEXT_API_KEY"]) as gc:
    org_id = "d4e5f6a7-1234-5678-9abc-def012345678"
    project_id = "a1b2c3d4-5678-9abc-def0-123456789abc"
    app_id = "e5f6a7b8-9012-cdef-3456-789abcdef012"

    # List pages
    pages = await gc.website.list_website_pages(
        organization_id=org_id,
        project_id=project_id,
        app_id=app_id,
    )
    for page in pages["data"]:
        print(f"{page['name']} ({page['slug']})")

    # Get one page
    page = await gc.website.get_website_page(
        organization_id=org_id,
        project_id=project_id,
        app_id=app_id,
        page_id=pages["data"][0]["id"],
    )

    # List blog posts, filtered by a keyword
    posts = await gc.website.list_website_posts(
        organization_id=org_id,
        project_id=project_id,
        app_id=app_id,
        search="product launch",
    )

    # Layouts, headers and footers
    layouts = await gc.website.list_website_layouts(
        organization_id=org_id, project_id=project_id, app_id=app_id
    )
    headers = await gc.website.list_website_headers(
        organization_id=org_id, project_id=project_id, app_id=app_id
    )
    footers = await gc.website.list_website_footers(
        organization_id=org_id, project_id=project_id, app_id=app_id
    )

    # Every page address (useful for sitemaps)
    urls = await gc.website.get_website_urls(
        organization_id=org_id, project_id=project_id, app_id=app_id
    )
    print(urls["slugs"])

    # lite="true" leaves out full content bodies
    light = await gc.website.list_website_pages(
        organization_id=org_id,
        project_id=project_id,
        app_id=app_id,
        lite="true",
    )
```

## Working with People

People are the project's contacts. Every app shares them.

```python
async with create_giant_context(api_key=os.environ["GIANTCONTEXT_API_KEY"]) as gc:
    org_id = "d4e5f6a7-1234-5678-9abc-def012345678"
    project_id = "a1b2c3d4-5678-9abc-def0-123456789abc"

    people = await gc.people.list_people(
        organization_id=org_id,
        project_id=project_id,
        search="jane",
        page="1",
        page_size="50",
    )

    person = await gc.people.get_person(
        organization_id=org_id,
        project_id=project_id,
        person_id=people["data"][0]["id"],
    )

    jane = await gc.people.get_person_by_email(
        organization_id=org_id,
        project_id=project_id,
        email="jane@example.com",
    )

    timeline = await gc.people.list_person_timeline(
        organization_id=org_id,
        project_id=project_id,
        person_id=person["id"],
    )
```

## Working with Email

There are no campaigns. Each email carries a natural-language trigger description, and Mind decides what to send, when, per contact. The sends timeline is the record of what it planned and delivered.

```python
async with create_giant_context(api_key=os.environ["GIANTCONTEXT_API_KEY"]) as gc:
    org_id = "d4e5f6a7-1234-5678-9abc-def012345678"
    project_id = "a1b2c3d4-5678-9abc-def0-123456789abc"
    app_id = "b2c3d4e5-6789-abcd-ef01-23456789abcd"

    emails = await gc.email.list_emails(
        organization_id=org_id, project_id=project_id, app_id=app_id
    )

    email = await gc.email.get_email(
        organization_id=org_id,
        project_id=project_id,
        app_id=app_id,
        email_id=emails["data"][0]["id"],
    )

    # Past and planned deliveries across the app
    sends = await gc.email.list_email_sends(
        organization_id=org_id, project_id=project_id, app_id=app_id
    )

    # One contact's timeline: what Mind sent and has planned
    timeline = await gc.email.get_contact_email_timeline(
        organization_id=org_id,
        project_id=project_id,
        app_id=app_id,
        contact_id="d4e5f6a7-8901-bcde-f012-4567890abcde",
    )
    for entry in timeline["entries"]:
        print(entry)
```

## Working with CRM

The CRM app holds companies and the activities logged against them. Its contacts are the project's people.

```python
async with create_giant_context(api_key=os.environ["GIANTCONTEXT_API_KEY"]) as gc:
    org_id = "d4e5f6a7-1234-5678-9abc-def012345678"
    project_id = "a1b2c3d4-5678-9abc-def0-123456789abc"
    app_id = "c3d4e5f6-789a-bcde-f012-3456789abcde"

    companies = await gc.crm.list_crm_companies(
        organization_id=org_id, project_id=project_id, app_id=app_id
    )

    contacts = await gc.crm.list_crm_company_contacts(
        organization_id=org_id,
        project_id=project_id,
        app_id=app_id,
        company_id=companies["data"][0]["id"],
    )

    # Activities, or only one contact's
    activities = await gc.crm.list_crm_activities(
        organization_id=org_id,
        project_id=project_id,
        app_id=app_id,
        contact_id=contacts["data"][0]["id"],
    )
```

## Working with Forms

```python
async with create_giant_context(api_key=os.environ["GIANTCONTEXT_API_KEY"]) as gc:
    org_id = "d4e5f6a7-1234-5678-9abc-def012345678"
    project_id = "a1b2c3d4-5678-9abc-def0-123456789abc"
    app_id = "f6a7b8c9-0123-4567-89ab-cdef01234567"

    forms = await gc.forms.list_forms(
        organization_id=org_id, project_id=project_id, app_id=app_id
    )
    form_id = forms["data"][0]["id"]

    form = await gc.forms.get_form(
        organization_id=org_id, project_id=project_id, app_id=app_id, form_id=form_id
    )

    submissions = await gc.forms.list_form_submissions(
        organization_id=org_id,
        project_id=project_id,
        app_id=app_id,
        form_id=form_id,
        page="1",
        page_size="25",
    )

    submission = await gc.forms.get_form_submission(
        organization_id=org_id,
        project_id=project_id,
        app_id=app_id,
        form_id=form_id,
        submission_id=submissions["data"][0]["id"],
    )
```

## Working with Knowledge Base

```python
async with create_giant_context(api_key=os.environ["GIANTCONTEXT_API_KEY"]) as gc:
    org_id = "d4e5f6a7-1234-5678-9abc-def012345678"
    project_id = "a1b2c3d4-5678-9abc-def0-123456789abc"
    app_id = "a7b8c9d0-1234-5678-9abc-def012345678"

    categories = await gc.kb.list_kb_categories(
        organization_id=org_id, project_id=project_id, app_id=app_id
    )

    articles = await gc.kb.list_kb_articles(
        organization_id=org_id,
        project_id=project_id,
        app_id=app_id,
        category_id=categories["data"][0]["id"],
        status="published",
    )

    article = await gc.kb.get_kb_article(
        organization_id=org_id,
        project_id=project_id,
        app_id=app_id,
        article_id=articles["data"][0]["id"],
    )
```

## Working with Files

Files are shared across all apps in a project and live on `gc.project_files`.

```python
async with create_giant_context(api_key=os.environ["GIANTCONTEXT_API_KEY"]) as gc:
    org_id = "d4e5f6a7-1234-5678-9abc-def012345678"
    project_id = "a1b2c3d4-5678-9abc-def0-123456789abc"

    files = await gc.project_files.list_files(
        organization_id=org_id, project_id=project_id, page="1", page_size="50"
    )
    for file in files["data"]:
        print(f"{file['filename']} ({file['mimeType']}) {file['url']}")

    file = await gc.project_files.get_file(
        organization_id=org_id,
        project_id=project_id,
        file_id=files["data"][0]["id"],
    )

    # Search files by what they say
    results = await gc.project_files.search_files(
        organization_id=org_id,
        project_id=project_id,
        query="product roadmap",
        limit="10",
    )

    # Save a file from text
    saved = await gc.project_files.save_file(
        organization_id=org_id,
        project_id=project_id,
        data={
            "content": "# Meeting Notes\n\nDiscussed Q3 goals...",
            "filename": "meeting-notes.md",
            "mimeType": "text/markdown",
            "title": "Q3 Planning Meeting Notes",
        },
    )

    # Where a file is used
    references = await gc.project_files.list_file_references(
        organization_id=org_id, project_id=project_id, file_id=file["id"]
    )
```

## Working with Drafts

Drafts are AI-generated content that go through a review workflow. Generation runs asynchronously, so poll the draft until it is ready.

```python
import asyncio

async with create_giant_context(api_key=os.environ["GIANTCONTEXT_API_KEY"]) as gc:
    org_id = "d4e5f6a7-1234-5678-9abc-def012345678"
    project_id = "a1b2c3d4-5678-9abc-def0-123456789abc"

    drafts = await gc.drafts.list_drafts(organization_id=org_id, project_id=project_id)
    for draft in drafts["data"]:
        print(f"{draft['name']} [{draft['status']}]")

    # Ask for an edit of an existing page
    result = await gc.drafts.generate_edit_draft(
        organization_id=org_id,
        project_id=project_id,
        data={
            "contentType": "page",
            "resourceId": "a1b2c3d4-5678-9abc-def0-1234567890ab",
            "prompt": "Rewrite the hero section to focus on enterprise customers",
        },
    )

    while True:
        draft = await gc.drafts.get_draft(
            organization_id=org_id,
            project_id=project_id,
            draft_id=result["draftId"],
        )
        if draft["status"] == "ready":
            break
        if draft["status"] == "failed":
            raise RuntimeError(draft["errorMessage"])
        await asyncio.sleep(3)
```

## Working with Ideas

Ideas are content suggestions from Mind. Approving one starts a draft.

```python
async with create_giant_context(api_key=os.environ["GIANTCONTEXT_API_KEY"]) as gc:
    org_id = "d4e5f6a7-1234-5678-9abc-def012345678"
    project_id = "a1b2c3d4-5678-9abc-def0-123456789abc"

    ideas = await gc.ideas.list_ideas(organization_id=org_id, project_id=project_id)
    for idea in ideas["data"]:
        print(f"[{idea['priority']}] {idea['name']}: {idea['description']}")

    idea = await gc.ideas.get_idea(
        organization_id=org_id,
        project_id=project_id,
        idea_id=ideas["data"][0]["id"],
    )

    approved = await gc.ideas.approve_idea(
        organization_id=org_id,
        project_id=project_id,
        idea_id=idea["id"],
        data={"contentType": "post", "prompt": "Focus on a beginner audience"},
    )

    dismissed = await gc.ideas.dismiss_idea(
        organization_id=org_id,
        project_id=project_id,
        idea_id=ideas["data"][1]["id"],
        data={"reason": "Already covered in the FAQ page"},
    )
```

## Pagination

List methods return a page of `data` and a `meta` object. Use `page` and `page_size` to move through them:

```python
async with create_giant_context(api_key=os.environ["GIANTCONTEXT_API_KEY"]) as gc:
    org_id = "d4e5f6a7-1234-5678-9abc-def012345678"
    project_id = "a1b2c3d4-5678-9abc-def0-123456789abc"
    app_id = "e5f6a7b8-9012-cdef-3456-789abcdef012"

    result = await gc.website.list_website_pages(
        organization_id=org_id,
        project_id=project_id,
        app_id=app_id,
        page="1",
        page_size="10",
    )
    pages = result["data"]  # list of page objects
    meta = result["meta"]   # {"total": 47, "page": 1, "pageSize": 10, "pageCount": 5}

    # Every page
    all_pages = []
    current_page = 1
    while True:
        result = await gc.website.list_website_pages(
            organization_id=org_id,
            project_id=project_id,
            app_id=app_id,
            page=str(current_page),
            page_size="25",
        )
        all_pages.extend(result["data"])
        if current_page >= result["meta"]["pageCount"]:
            break
        current_page += 1

    print(f"Fetched {len(all_pages)} pages total")
```

## Error Handling

The SDK raises `httpx.HTTPStatusError` for non-2xx responses. The response body carries a message and a code:

```python
import httpx

async with create_giant_context(api_key=os.environ["GIANTCONTEXT_API_KEY"]) as gc:
    try:
        project = await gc.projects.get_project(
            organization_id="d4e5f6a7-1234-5678-9abc-def012345678",
            project_id="nonexistent-id",
        )
    except httpx.HTTPStatusError as e:
        print(e.response.status_code)  # 404
        print(e.response.json())       # {"message": "Project not found", "code": "NOT_FOUND"}
```

Common error codes:

| Status | Code             | Meaning                                    |
| ------ | ---------------- | ------------------------------------------ |
| 400    | `BAD_REQUEST`    | Invalid request body or parameters         |
| 401    | `UNAUTHORIZED`   | Invalid or expired API key                 |
| 403    | `FORBIDDEN`      | Insufficient permissions for this resource |
| 404    | `NOT_FOUND`      | Resource does not exist                    |
| 409    | `CONFLICT`       | Resource already exists or state conflict  |
| 429    | `RATE_LIMITED`   | Too many requests, retry after backoff     |
| 500    | `INTERNAL_ERROR` | Server error, contact support              |

## Request IDs and Tracing

Every API response includes an `x-request-id` header. Include this when reporting issues to support:

```python
import httpx

async with create_giant_context(api_key=os.environ["GIANTCONTEXT_API_KEY"]) as gc:
    try:
        await gc.projects.get_project(
            organization_id="d4e5f6a7-1234-5678-9abc-def012345678",
            project_id="nonexistent-id",
        )
    except httpx.HTTPStatusError as e:
        request_id = e.response.headers.get("x-request-id")
        print(f"Request failed. Request ID: {request_id}")
```

## Configuration

```python
import os
from giantcontext import create_giant_context

gc = create_giant_context(
    # Required. Your API key, starting with gct_.
    api_key=os.environ["GIANTCONTEXT_API_KEY"],

    # Optional. API base URL. Default: "https://api.giantcontext.com"
    base_url="https://api.giantcontext.com",

    # Optional. Request timeout in seconds. Default: 30.0
    timeout=30.0,
)
```

| Parameter  | Type    | Default                        | Description                  |
| ---------- | ------- | ------------------------------ | ---------------------------- |
| `api_key`  | `str`   | _required_                     | API key starting with `gct_` |
| `base_url` | `str`   | `https://api.giantcontext.com` | API base URL                 |
| `timeout`  | `float` | `30.0`                         | Request timeout in seconds   |

Every method also takes a keyword-only `timeout`, in seconds, for that call alone. It replaces the client's and runs until the whole answer is read:

```python
me = await gc.me.get_me(timeout=5.0)
```

A call with no complete answer within its timeout raises `GiantContextTimeoutError`. The request may still have reached the API, so before sending a create again, check whether the first one landed.

## API Reference

<!-- API_REFERENCE_START -->
296 methods across 38 resources.

- [API Keys](#api-keys) (2)
- [Analytics](#analytics) (1)
- [App Members](#app-members) (2)
- [Bug Reports](#bug-reports) (2)
- [Builder](#builder) (17)
- [CRM](#crm) (14)
- [Chat](#chat) (8)
- [Collections](#collections) (7)
- [Content Versions](#content-versions) (3)
- [Developers](#developers) (12)
- [Drafts](#drafts) (8)
- [Email](#email) (21)
- [Feature Requests](#feature-requests) (3)
- [Forms](#forms) (8)
- [Health](#health) (1)
- [Ideas](#ideas) (8)
- [Invitations](#invitations) (3)
- [KB](#kb) (11)
- [Me](#me) (6)
- [Organization Members](#organization-members) (5)
- [Organizations](#organizations) (4)
- [People](#people) (24)
- [Plans](#plans) (6)
- [Project Apps](#project-apps) (6)
- [Project Branding](#project-branding) (2)
- [Project Domains](#project-domains) (2)
- [Project Files](#project-files) (16)
- [Project Foundation](#project-foundation) (3)
- [Project Legal Documents](#project-legal-documents) (5)
- [Project Members](#project-members) (2)
- [Project Redirects](#project-redirects) (2)
- [Project Trash](#project-trash) (6)
- [Project Vars](#project-vars) (5)
- [Project Well-Known Files](#project-well-known-files) (2)
- [Project Workflows](#project-workflows) (5)
- [Projects](#projects) (6)
- [Socials](#socials) (7)
- [Website](#website) (51)

### API Keys

`gc.api_keys`

#### `list_my_api_keys`

List your own API keys across organizations; never returns the secret value
Returns all active API keys belonging to the current user. Each key includes its ID, name, creation date, expiration date, and associated organization. The secret key value is not returned for security.

| Parameter | Type | Required |
|-----------|------|----------|
| `page` | `str` | No |
| `page_size` | `str` | No |
| `lite` | `str` | No |
| `sort` | `str` | No |
| `search` | `str` | No |
| `name` | `str` | No |
| `organization_id` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.api_keys.list_my_api_keys(
    page=1,
)
```

---

#### `list_organization_api_keys`

List all API keys in an organization; metadata only, no secret values
Returns all active API keys for an organization. Each key object includes its ID, name, creation date, expiration date, and the user it is associated with. The secret key value is never returned in list responses. Requires admin or owner role within the organization.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `page` | `str` | No |
| `page_size` | `str` | No |
| `lite` | `str` | No |
| `sort` | `str` | No |
| `search` | `str` | No |
| `name` | `str` | No |
| `user_id` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.api_keys.list_organization_api_keys(
    organization_id="uuid-organization",
    page=1,
)
```


---

### Analytics

`gc.analytics`

#### `get_analytics_report`

Run an analytics report
Analytics for this organization, or one project with projectId, by dimension: website traffic, pages, countries, devices, cities, referrers, campaigns and what visitors clicked, form submissions, or platform activity, events, credit cost, operations and health. field=projectSlug splits totals by project. An oversized report is refused with ways to shrink it.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `page` | `str` | No |
| `page_size` | `str` | No |
| `lite` | `str` | No |
| `dimension` | `str` | Yes |
| `project_id` | `str` | No |
| `app_id` | `str` | No |
| `start_date` | `str` | No |
| `end_date` | `str` | No |
| `interval` | `str` | No |
| `field` | `str` | No |
| `limit` | `str` | No |
| `action` | `str` | No |
| `app_slug` | `str` | No |
| `app_type` | `str` | No |
| `browser` | `str` | No |
| `category` | `str` | No |
| `channel` | `str` | No |
| `city` | `str` | No |
| `content_type` | `str` | No |
| `country_code` | `str` | No |
| `device_type` | `str` | No |
| `endpoint` | `str` | No |
| `entity_type` | `str` | No |
| `hostname` | `str` | No |
| `http_method` | `str` | No |
| `kind` | `str` | No |
| `locale` | `str` | No |
| `mime_type` | `str` | No |
| `model` | `str` | No |
| `os` | `str` | No |
| `outcome` | `str` | No |
| `part` | `str` | No |
| `payments` | `str` | No |
| `platform` | `str` | No |
| `project` | `str` | No |
| `project_slug` | `str` | No |
| `rating` | `str` | No |
| `referrer` | `str` | No |
| `region` | `str` | No |
| `resource` | `str` | No |
| `resource_type` | `str` | No |
| `role` | `str` | No |
| `sign_ups` | `str` | No |
| `source` | `str` | No |
| `source_type` | `str` | No |
| `status` | `str` | No |
| `status_code` | `str` | No |
| `submissions` | `str` | No |
| `tag` | `str` | No |
| `template` | `str` | No |
| `type` | `str` | No |
| `utm_campaign` | `str` | No |
| `utm_content` | `str` | No |
| `utm_medium` | `str` | No |
| `utm_source` | `str` | No |
| `utm_term` | `str` | No |
| `writer` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.analytics.get_analytics_report(
    organization_id="uuid-organization",
    page=1,
    dimension="value",
)
```


---

### App Members

`gc.app_members`

#### `get_app_member`

Get an app member by ID
Retrieves the full details of a specific app member by their membership ID. Returns the member's user profile information (name, email, avatar) along with their assigned role within the app and membership timestamps.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `member_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.app_members.get_app_member(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    member_id="uuid-member",
)
```

---

#### `list_app_members`

List an app's members
Lists the users given a role on this app directly, with their name, email, avatar and app role. Organization and project members without an app role are not included.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `page` | `str` | No |
| `page_size` | `str` | No |
| `lite` | `str` | No |
| `sort` | `str` | No |
| `search` | `str` | No |
| `role` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.app_members.list_app_members(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    page=1,
)
```


---

### Bug Reports

`gc.bug_reports`

#### `list_my_bug_reports`

List bug reports you filed, with severity, status and GitHub issue link
Returns a paginated list of bug reports submitted by the current user, filterable by status, severity and source and searchable by title or description. Each report includes its title, description, steps to reproduce, expected/actual behavior, severity, status (open/resolved/cancelled), browser info, page URL, report count, and linked GitHub issue details if any.

| Parameter | Type | Required |
|-----------|------|----------|
| `page` | `str` | No |
| `page_size` | `str` | No |
| `lite` | `str` | No |
| `sort` | `str` | No |
| `search` | `str` | No |
| `status` | `str` | No |
| `severity` | `str` | No |
| `source` | `str` | No |
| `report_count` | `str` | No |
| `created_at` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.bug_reports.list_my_bug_reports(
    page=1,
)
```

---

#### `list_bug_report_comments`

List comments for a bug report
Returns all team comments and responses for a specific bug report owned by the current user. Each comment includes its ID, the comment text, the author name, and a creation timestamp. Comments are returned in chronological order.

| Parameter | Type | Required |
|-----------|------|----------|
| `bug_report_id` | `str` | Yes |
| `page` | `str` | No |
| `page_size` | `str` | No |
| `lite` | `str` | No |
| `sort` | `str` | No |
| `search` | `str` | No |
| `author` | `str` | No |
| `source` | `str` | No |
| `created_at` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.bug_reports.list_bug_report_comments(
    bug_report_id="uuid-bug_report",
    page=1,
)
```


---

### Builder

`gc.builder`

#### `delete_element`

Delete an element from a document
Deletes one element by its id, with everything inside it and the words only it printed; a section's root deletes the section. Nothing inside a guided section is deleted. A save whose markup names a key with no words in a language the project serves is refused, and so is one that would put live an undefined variable, a field its data does not have, a private file or a private collection; each refusal is a 400 naming what it found. A header, footer, layout, sidebar, dialog or form is live on save; others once published.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `data` | `dict` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.builder.delete_element(
    organization_id="uuid-organization",
    project_id="uuid-project",
    data={...},
)
```

---

#### `insert_element`

Add an element to a document
Adds one element or library section: last inside an element, beside one, or at the end. Its keys get fresh names, and words in the default language are enough: the save translates the rest. A section goes beside another, never inside one; nothing goes inside a guided section. A save whose markup names a key with no words in a language the project serves is refused, and so is one that would put live an undefined variable, a field its data does not have, a private file or a private collection; each refusal is a 400 naming what it found. A header, footer, layout, sidebar, dialog or form is live on save; others once published.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `data` | `dict` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.builder.insert_element(
    organization_id="uuid-organization",
    project_id="uuid-project",
    data={...},
)
```

---

#### `update_element`

Change an element's attributes or words
Sets one element's attributes (null removes one) and the words of the keys in it. A word changed in the default language alone is translated on save; one sent in another language is kept. Platform and section-bound attributes and section settings are refused by name; a guided part takes the words of any key it prints, and only the attributes it declares. A save whose markup names a key with no words in a language the project serves is refused, and so is one that would put live an undefined variable, a field its data does not have, a private file or a private collection; each refusal is a 400 naming what it found. A header, footer, layout, sidebar, dialog or form is live on save; others once published.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `data` | `dict` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.builder.update_element(
    organization_id="uuid-organization",
    project_id="uuid-project",
    data={...},
)
```

---

#### `move_element`

Move an element within its document
Moves one element, with its contents, words and id, last inside another element or right before or after one in the same document. Nothing moves into, out of or within a guided section. A save whose markup names a key with no words in a language the project serves is refused, and so is one that would put live an undefined variable, a field its data does not have, a private file or a private collection; each refusal is a 400 naming what it found. A header, footer, layout, sidebar, dialog or form is live on save; others once published.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `data` | `dict` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.builder.move_element(
    organization_id="uuid-organization",
    project_id="uuid-project",
    data={...},
)
```

---

#### `set_content_visibility`

Set content visibility
Changes only who may read a document and whether it is advertised. The two flags are independent; only those sent change. A gated document shows anonymous readers the site's Sign In Page when the site has viewer sign-in, and no one can open it when the site has none; a help article or developer doc has that sign-in only when its knowledge base or portal sits under the website's address. A gated document leaves the sitemap, feed and site search, but a listed gated post stays in the blog's post list with its title, excerpt and picture, marked members-only and never pictured from its body; isListed false takes it out. An unlisted document still opens for anyone who has its address. Website pages and posts, help articles and developer docs can be gated; gating a landing or a 404 page is refused.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `data` | `dict` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.builder.set_content_visibility(
    organization_id="uuid-organization",
    project_id="uuid-project",
    data={...},
)
```

---

#### `unpublish_content`

Unpublish content
Takes a published document off the public site and returns it to draft, keeping its body, slug, metadata and first-published date. A pending scheduled publish is cancelled, and search engines are told the URL is gone. alreadyInState is true when it was already a draft.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `data` | `dict` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.builder.unpublish_content(
    organization_id="uuid-organization",
    project_id="uuid-project",
    data={...},
)
```

---

#### `get_content_register`

List document kinds and their fields
Lists every kind of document: its contentType, its app type, which of list, create, meta, html and delete it offers, and the fields a create and a field update take, each with its type and whether it is required.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.builder.get_content_register(
    organization_id="uuid-organization",
    project_id="uuid-project",
)
```

---

#### `get_content_outline`

Get a document's outline
Returns a document's top-level elements in order, each with its element id, section type, first words and size. With an elementId, it also returns that element in full as `element`, its ids and words in every language, so a long document is read a part at a time. An unknown element id answers 404.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `content_type` | `str` | Yes |
| `content_id` | `str` | Yes |
| `element_id` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.builder.get_content_outline(
    organization_id="uuid-organization",
    project_id="uuid-project",
    content_type="value",
    content_id="uuid-content",
)
```

---

#### `publish_content`

Publish content
Sets a document's status to published and changes nothing else. Headers, footers, layouts and forms are always live and are refused. Publishing re-indexes it, signals search engines and purges the public cache; alreadyInState means it was live already. Publishing is refused when the content names a key with no words in a language the project serves, an undefined variable, a field its data does not have, a private file or a private collection, and the refusal names each one.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `data` | `dict` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.builder.publish_content(
    organization_id="uuid-organization",
    project_id="uuid-project",
    data={...},
)
```

---

#### `search_content`

Find a string or a block type inside content
Search the content of pages, posts, KB articles and developer docs in a project — by exact case-insensitive string (query), by block type (blockTypes), or both. A text query also searches each section's heading and subheading, not just block copy. Filter by content type and by draft/published status. Every match reports its full location — contentId (canonical type), sectionId, columnId and blockId — plus matchIn (block, heading or subheading). blockTypes is validated against the content type's palette, so an unknown type errors rather than returning an empty result. The field path, locale and snippet are populated for a text query and null for a pure block-type match, and the locale a match reports is the one that holds it — patching a different locale overwrites another language.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `query` | `str` | No |
| `block_types` | `list[str]` | No |
| `content_types` | `list[str]` | No |
| `status` | `str` | No |
| `limit` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.builder.search_content(
    organization_id="uuid-organization",
    project_id="uuid-project",
)
```

---

#### `list_contents`

List an app's documents of one kind
Returns an app's pages, posts, headers, footers, layouts, sidebars, dialogs, articles, docs, emails, email headers or footers, or forms, a page at a time, drafts included. A landing has one, answered as a list of one. Each row's id is the contentId the other content tools take.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `page` | `str` | No |
| `page_size` | `str` | No |
| `lite` | `str` | No |
| `content_type` | `str` | Yes |
| `app_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.builder.list_contents(
    organization_id="uuid-organization",
    project_id="uuid-project",
    page=1,
    content_type="value",
    app_id="uuid-app",
)
```

---

#### `get_content_text`

Read a document's words as Markdown
Returns what a document says as Markdown in reading order, compiled as its page publishes, in the site's default language. Header, footer, sidebar, buttons, form controls, scripts, decorative images and hidden content are left out. A document no site serves answers 409.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `content_type` | `str` | Yes |
| `content_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.builder.get_content_text(
    organization_id="uuid-organization",
    project_id="uuid-project",
    content_type="value",
    content_id="uuid-content",
)
```

---

#### `get_content`

Get a document to edit
Returns any document: `html` with a data-gc-id on every element and each word in place in the default language, its key in data-gc-key; `locales` with other languages and `{{ 'key' | t }}` words; its fields; its shell, forms and dialogs as references; the collections it reads; and the site's theme.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `content_type` | `str` | Yes |
| `content_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.builder.get_content(
    organization_id="uuid-organization",
    project_id="uuid-project",
    content_type="value",
    content_id="uuid-content",
)
```

---

#### `create_content`

Create a document of any kind
Creates a page, post, header, footer, layout, sidebar, dialog, article, doc, email, email header or footer, or form in an app, with the fields its kind takes. Answers the new document, whose id is the contentId the other content tools take.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `data` | `dict` | Yes |

```python
result = await gc.builder.create_content(
    organization_id="uuid-organization",
    project_id="uuid-project",
    data={...},
)
```

---

#### `update_content`

Replace a document's whole markup
Replaces one document's markup and, when sent, the words behind its keys, by locale; words not sent are kept. Saved through the document's own save, so it is checked, versioned and, when the document is live, republished.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `data` | `dict` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.builder.update_content(
    organization_id="uuid-organization",
    project_id="uuid-project",
    data={...},
)
```

---

#### `delete_content`

Delete a document
Moves one document to the project's trash, where it can be restored. It stops being served at once.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `content_type` | `str` | Yes |
| `content_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.builder.delete_content(
    organization_id="uuid-organization",
    project_id="uuid-project",
    content_type="value",
    content_id="uuid-content",
)
```

---

#### `update_content_meta`

Change a document's fields
Writes the fields sent to one document, such as its name, slug, title, SEO, layout, header or footer, as its kind takes them. Fields not sent keep their values.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `data` | `dict` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.builder.update_content_meta(
    organization_id="uuid-organization",
    project_id="uuid-project",
    data={...},
)
```


---

### CRM

`gc.crm`

#### `get_crm_activity`

Get a CRM activity
Returns one CRM activity: a sentence describing something that happened, the app that wrote it, optional JSON data, and the contact or company it is linked to.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `activity_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.crm.get_crm_activity(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    activity_id="uuid-activity",
)
```

---

#### `list_crm_activities`

List a CRM app's activities
Lists a CRM app's activity timeline, newest first. Each activity is a sentence describing something that happened for a contact or company, tagged with the app that wrote it, with optional JSON data. Search matches the sentence.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `page` | `str` | No |
| `page_size` | `str` | No |
| `lite` | `str` | No |
| `sort` | `str` | No |
| `search` | `str` | No |
| `contact_id` | `str` | No |
| `company_id` | `str` | No |
| `deal_id` | `str` | No |
| `written_by` | `str` | No |
| `created_at` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.crm.list_crm_activities(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    page=1,
)
```

---

#### `log_crm_activity`

Log a CRM activity
Appends a past-tense sentence ('Viewed pricing page') to a contact's or company's timeline, tagged with the app that wrote it and optional JSON data. Activities are append-only.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `data` | `dict` | Yes |

```python
result = await gc.crm.log_crm_activity(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    data={...},
)
```

---

#### `list_crm_company_activities`

List a company's CRM activities
Lists the activities logged against a company, newest first, whatever app logged them. Each is a sentence describing what happened, tagged with the app that wrote it, with optional JSON data.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `company_id` | `str` | Yes |
| `page` | `str` | No |
| `page_size` | `str` | No |
| `lite` | `str` | No |
| `sort` | `str` | No |
| `search` | `str` | No |
| `written_by` | `str` | No |
| `contact_id` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.crm.list_crm_company_activities(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    company_id="uuid-company",
    page=1,
)
```

---

#### `list_crm_company_contacts`

List a company's CRM contacts
Lists the CRM contacts linked to a company, by last name then first name, each with name, email, phone, title, department, status, source, tags and company.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `company_id` | `str` | Yes |
| `page` | `str` | No |
| `page_size` | `str` | No |
| `lite` | `str` | No |
| `sort` | `str` | No |
| `search` | `str` | No |
| `status` | `str` | No |
| `source` | `str` | No |
| `title` | `str` | No |
| `department` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.crm.list_crm_company_contacts(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    company_id="uuid-company",
    page=1,
)
```

---

#### `list_crm_company_timeline`

List the activity of a company's people
Merges the activity of everyone at a company into one list, newest first. It reads people across the project, so it is refused without permission to read people as well as access to the company.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `company_id` | `str` | Yes |
| `page` | `str` | No |
| `page_size` | `str` | No |
| `lite` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.crm.list_crm_company_timeline(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    company_id="uuid-company",
    page=1,
)
```

---

#### `get_crm_company`

Get a CRM company
Returns one CRM company: name, website, industry, size, annual revenue, contact details, address, tags, custom properties and a count of its contacts.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `company_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.crm.get_crm_company(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    company_id="uuid-company",
)
```

---

#### `list_crm_companies`

List CRM companies
Lists a CRM app's companies, alphabetical by name, each with a count of its contacts. Search matches name or industry.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `page` | `str` | No |
| `page_size` | `str` | No |
| `lite` | `str` | No |
| `sort` | `str` | No |
| `search` | `str` | No |
| `name` | `str` | No |
| `industry` | `str` | No |
| `size` | `str` | No |
| `email` | `str` | No |
| `website` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.crm.list_crm_companies(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    page=1,
)
```

---

#### `get_crm_deal`

Get a CRM deal
Returns one CRM deal: its name, amount and currency, stage, outcome, expected close, when it closed, and the company and person it belongs to.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `deal_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.crm.get_crm_deal(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    deal_id="uuid-deal",
)
```

---

#### `delete_crm_deal`

Delete deal
Moves a CRM deal to the project trash, from where it can be restored. Its timeline entries stay on its company's and person's timelines.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `deal_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.crm.delete_crm_deal(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    deal_id="uuid-deal",
)
```

---

#### `update_crm_deal`

Update deal
Changes the fields sent. A new stage moves the deal and an outcome closes or reopens it, each recorded on its timeline. Refused with a stage the app does not have or with neither a company nor a person left.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `deal_id` | `str` | Yes |
| `data` | `dict` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.crm.update_crm_deal(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    deal_id="uuid-deal",
    data={...},
)
```

---

#### `list_crm_deals`

List CRM deals
Lists a CRM app's deals, most recently changed first, each with its amount, stage, outcome (open, won or lost) and the company or person it belongs to. Search matches the name.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `page` | `str` | No |
| `page_size` | `str` | No |
| `lite` | `str` | No |
| `sort` | `str` | No |
| `search` | `str` | No |
| `stage` | `str` | No |
| `outcome` | `str` | No |
| `company_id` | `str` | No |
| `person_id` | `str` | No |
| `expected_close` | `str` | No |
| `closed_at` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.crm.list_crm_deals(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    page=1,
)
```

---

#### `create_crm_deal`

Create deal
Opens a deal for a company, a person or both, with a name, an amount and a stage, and records it on their timelines. Refused with neither a company nor a person, or with a stage the app does not have.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `data` | `dict` | Yes |

```python
result = await gc.crm.create_crm_deal(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    data={...},
)
```

---

#### `get_crm_deal_report`

Report a CRM app's deals
Counts the open deals in each stage, in the app's stage order, and the deals won and lost that closed from `startDate` up to `endDate`, each with a total per currency. A deal in a stage the app no longer has counts in the first. With no `startDate` or `endDate` the window is unbounded on that side.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `start_date` | `str` | No |
| `end_date` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.crm.get_crm_deal_report(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
)
```


---

### Chat

`gc.chat`

#### `get_chat_conversation`

Get a chat conversation
Retrieve a chat conversation with cursor-based paginated messages. Without a cursor, returns the most recent messages (up to limit). direction=older with cursor/cursorId walks back through history.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `conversation_id` | `str` | Yes |
| `cursor` | `str` | No |
| `cursor_id` | `str` | No |
| `direction` | `str` | No |
| `limit` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.chat.get_chat_conversation(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    conversation_id="uuid-conversation",
)
```

---

#### `reply_to_chat_conversation`

Reply into a chat conversation as a human operator
Send a human operator's reply into a conversation. Persists an 'operator' role message and claims the conversation for the operator if it was not already held. With onlyIfFree it sends only when nobody else holds the conversation, and answers 409 CONVERSATION_HELD naming who does. The visitor's widget receives it on its next poll.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `conversation_id` | `str` | Yes |
| `data` | `dict` | Yes |

```python
result = await gc.chat.reply_to_chat_conversation(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    conversation_id="uuid-conversation",
    data={...},
)
```

---

#### `take_over_chat_conversation`

Take over a chat conversation from the AI
A human operator takes control of a live conversation. While held, the AI answer path stands down and the operator's replies drive the conversation. Returns the resulting hold state.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `conversation_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.chat.take_over_chat_conversation(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    conversation_id="uuid-conversation",
)
```

---

#### `release_chat_conversation`

Release a chat conversation back to the AI
Release a conversation a human was holding. The AI answer path resumes for the conversation's next visitor message.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `conversation_id` | `str` | Yes |

```python
result = await gc.chat.release_chat_conversation(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    conversation_id="uuid-conversation",
)
```

---

#### `get_chat_conversation_timeline`

Get a chat visitor's activity trail
Returns what the visitor in this conversation has done across the project, newest first: pages read, forms submitted, other conversations. An identified visitor's whole history is included; otherwise it is that browser's own activity.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `conversation_id` | `str` | Yes |
| `page` | `str` | No |
| `page_size` | `str` | No |
| `lite` | `str` | No |
| `limit` | `int` | No |

**Returns:** `list[dict[str, Any]]`

```python
result = await gc.chat.get_chat_conversation_timeline(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    conversation_id="uuid-conversation",
    page=1,
)
```

---

#### `list_chat_conversations`

List chat conversations
Lists a chat app's conversations, most recently updated first, with each one's title, visitor, message, feedback and escalation counts, who holds it, and whether its visitor is typing. Search matches the title or visitor ID.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `page` | `str` | No |
| `page_size` | `str` | No |
| `lite` | `str` | No |
| `sort` | `str` | No |
| `search` | `str` | No |
| `visitor_id` | `str` | No |
| `user_id` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.chat.list_chat_conversations(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    page=1,
)
```

---

#### `get_chat_document`

Get the chat a chat app shows on a site
Returns the chat app's one chat document in the envelope every canvas document answers: `html` (its markup, a data-gc-id on every element and each word written as `{{ 'key' | t }}`) and `locales` (every word in every language), its ids, name and timestamps. The markup is the library's chat sections, one of each part — bubble, panel, visitor, ai, operator, thinking, typing, joined, released, newsletter, error, ask and input — each naming its part in `data-gc-chat-part`. While the chat app's setting `showOnWebsite` is on, every page of the project's website carries this chat. The first read of an app that has none makes it from the default.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.chat.get_chat_document(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
)
```

---

#### `list_chat_escalations`

List chat escalations
Lists a chat app's escalations, newest first, with status, visitor contact, summary, originating URL and linked conversation. collecting_contact and collecting_summary are open handoffs; answered means an operator replied before the visitor finished. Search matches visitor email or summary.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `page` | `str` | No |
| `page_size` | `str` | No |
| `lite` | `str` | No |
| `sort` | `str` | No |
| `search` | `str` | No |
| `status` | `str` | No |
| `visitor_email` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.chat.list_chat_escalations(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    page=1,
)
```


---

### Collections

`gc.collections`

#### `get_collection_item`

Read one item of a collection
Returns one item by its id, as its owner keeps it, drafts included, or else as a page listing it receives it.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `collection_key` | `str` | Yes |
| `item_id` | `str` | Yes |
| `app_id` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.collections.get_collection_item(
    organization_id="uuid-organization",
    project_id="uuid-project",
    collection_key="value",
    item_id="uuid-item",
)
```

---

#### `delete_collection_item`

Remove an item from a collection
Moves one item to the project trash through the app or project that owns the collection, with the verb its owner declared for delete.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `collection_key` | `str` | Yes |
| `item_id` | `str` | Yes |
| `app_id` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.collections.delete_collection_item(
    organization_id="uuid-organization",
    project_id="uuid-project",
    collection_key="value",
    item_id="uuid-item",
)
```

---

#### `update_collection_item`

Change an item of a collection
Writes the fields sent to one item through the app or project that owns the collection, checked against what it declares for update, with the verb its owner declared.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `collection_key` | `str` | Yes |
| `item_id` | `str` | Yes |
| `data` | `dict` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.collections.update_collection_item(
    organization_id="uuid-organization",
    project_id="uuid-project",
    collection_key="value",
    item_id="uuid-item",
    data={...},
)
```

---

#### `list_collection_readers`

List a collection's readers
Returns the published documents across the project that read a collection or include a header, footer, layout, sidebar, form, dialog or file, from the read index their publish wrote, with the rows each names. A change to what they read rebuilds them.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `collection_key` | `str` | Yes |
| `page` | `str` | No |
| `page_size` | `str` | No |
| `lite` | `str` | No |
| `handle` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.collections.list_collection_readers(
    organization_id="uuid-organization",
    project_id="uuid-project",
    collection_key="value",
    page=1,
)
```

---

#### `list_collection_items`

List a collection's items
Returns one collection's items, resolved through the register as a page that loops over it receives them at publish, a page at a time. An app's collection is that app's items; the project's are the same from anywhere. With lite, each item leaves out long text and nested lists.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `collection_key` | `str` | Yes |
| `page` | `str` | No |
| `page_size` | `str` | No |
| `lite` | `str` | No |
| `app_id` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.collections.list_collection_items(
    organization_id="uuid-organization",
    project_id="uuid-project",
    collection_key="value",
    page=1,
)
```

---

#### `create_collection_item`

Add an item to a collection
Adds a collection item: a website page, post or team member, a knowledge base article or category, a project variable, a legal document version, or an item of an authored collection. A page, post or article gets its fields, not its markup. Fields are checked against what the collection takes.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `collection_key` | `str` | Yes |
| `data` | `dict` | Yes |

```python
result = await gc.collections.create_collection_item(
    organization_id="uuid-organization",
    project_id="uuid-project",
    collection_key="value",
    data={...},
)
```

---

#### `get_collection_register`

Read the collection register
Returns the project's collection register: each collection's name, owner, item schema, readers, availability and what may be written to it, and the fields of `site` and `page`. Describes data; returns no items.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.collections.get_collection_register(
    organization_id="uuid-organization",
    project_id="uuid-project",
)
```


---

### Content Versions

`gc.content_versions`

#### `restore_content_version`

Restore a content version
Saves a prior version's markup and words back to its document as an edit is saved, so it goes live as an edit does. A new 'revert' version is added and later history is kept. A version from before the document had markup is refused with a 409. A save whose markup names a key with no words in a language the project serves is refused, and so is one that would put live an undefined variable, a field its data does not have, a private file or a private collection; each refusal is a 400 naming what it found.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `version_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.content_versions.restore_content_version(
    organization_id="uuid-organization",
    project_id="uuid-project",
    version_id="uuid-version",
)
```

---

#### `get_content_version`

Get a content version
Returns a single content version with its snapshot: the document as that version left it, its markup and the copy behind its keys. A version recorded before versions held the document has no markup.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `version_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.content_versions.get_content_version(
    organization_id="uuid-organization",
    project_id="uuid-project",
    version_id="uuid-version",
)
```

---

#### `list_content_versions`

List a document's version history
Returns one document's version history, newest first, without snapshots. It opens to whoever may read that document in its own app. Each agent edit and each restore records its own version; a person's saves from one place within ten minutes fold into one.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `page` | `str` | No |
| `page_size` | `str` | No |
| `lite` | `str` | No |
| `sort` | `str` | No |
| `search` | `str` | No |
| `source` | `str` | No |
| `created_by` | `str` | No |
| `version` | `str` | No |
| `created_at` | `str` | No |
| `content_type` | `str` | Yes |
| `content_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.content_versions.list_content_versions(
    organization_id="uuid-organization",
    project_id="uuid-project",
    page=1,
    content_type="value",
    content_id="uuid-content",
)
```


---

### Developers

`gc.developers`

#### `get_developers_doc_category`

Get one category's own fields
Retrieves a single developer docs category by its ID, including its name, slug, description, parent relationship, icon, and display order. Returns 404 if the category does not exist or has been soft-deleted.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `category_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.developers.get_developers_doc_category(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    category_id="uuid-category",
)
```

---

#### `delete_developers_doc_category`

Delete developer doc category
Soft-deletes a developer docs category by moving it to the trash. Returns 404 if the category does not exist or is already deleted.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `category_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.developers.delete_developers_doc_category(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    category_id="uuid-category",
)
```

---

#### `update_developers_doc_category_meta`

Edit a developer docs category's text
Updates a developer docs category's internal handle (name), the title readers see in navigation, and its description. Only the fields sent change. It cannot change the slug, parent, order or icon.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `category_id` | `str` | Yes |
| `data` | `dict` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.developers.update_developers_doc_category_meta(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    category_id="uuid-category",
    data={...},
)
```

---

#### `list_developers_doc_categories`

List developer docs categories
Lists a developer docs app's categories as a tree: each carries its children inline, sorted by display order, and a root has a null parentId. Trashed categories are left out.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `page` | `str` | No |
| `page_size` | `str` | No |
| `lite` | `str` | No |
| `sort` | `str` | No |
| `search` | `str` | No |
| `slug` | `str` | No |
| `icon` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.developers.list_developers_doc_categories(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    page=1,
)
```

---

#### `create_developers_doc_category`

Create a developer docs category
Creates a developer docs category. Its slug must be unique within the app or it is refused with a 409. parentId nests it under another category; order sets its place among siblings and is assigned when absent.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `data` | `dict` | Yes |

```python
result = await gc.developers.create_developers_doc_category(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    data={...},
)
```

---

#### `get_developers_doc`

Get one doc with its markup, copy, page fields and shell
Returns one developer doc by ID in the envelope every canvas document answers: `html` (its markup, a data-gc-id on every element and each word written as `{{ 'key' | t }}`) and `locales` (every word in every language), its ids, name, draft and timestamps, its page fields (its own layout, header and footer ids, slug, title, status, publish dates, SEO, listing, excerpt, tags, featured image, background and viewer sign-in), and what only its type has in `properties` (its order, its categoryIds, and a stored `websiteAppId` that neither its address nor its shell reads). Beside it, by reference (contentType, id and name): the layout, header, footer and sidebar it is published inside, the forms and dialogs its markup names, and the collections it reads (fields and count). `style` is the site's theme.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `doc_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.developers.get_developers_doc(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    doc_id="uuid-doc",
)
```

---

#### `delete_developers_doc`

Delete developer doc
Moves a developer doc to the project trash, where it can be restored. Its published page is taken down, its files stop counting as in use, and it leaves what the developer docs assistant answers from. Returns 404 if the doc does not exist or is already in the trash.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `doc_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.developers.delete_developers_doc(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    doc_id="uuid-doc",
)
```

---

#### `update_developers_doc_meta`

Update a developer doc's title, slug, SEO, excerpt, tags, images, shell, categories and menu position
Updates the page fields of a developer doc, which every page type takes under the same names: title, slug, SEO title, description, image and noindex, excerpt, tags, featured image, background colour, and the layout, header and footer it renders inside, and a stored website app id that neither its address nor its shell reads. It also takes the categories the doc is filed in and its position in the docs menu. Only the fields you send are changed. Title, excerpt and the SEO title and description each take one string or a locale-keyed map. featuredImageUrl and seo.image take a file reference (file:{uuid}), which keeps the file recorded as in use. The slug is unique within the app, and a published doc whose slug changes moves its page to the new address and keeps a redirect from the old one. Cannot change its content, status or who can read it.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `doc_id` | `str` | Yes |
| `data` | `dict` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.developers.update_developers_doc_meta(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    doc_id="uuid-doc",
    data={...},
)
```

---

#### `list_developers_docs`

List docs in a developer portal, newest first
Lists all developer docs for the specified app, with support for pagination, filtering by category, filtering by publish status, and full-text search across names and slugs. Returns docs sorted by creation date (newest first) by default.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `page` | `str` | No |
| `page_size` | `str` | No |
| `lite` | `str` | No |
| `sort` | `str` | No |
| `search` | `str` | No |
| `status` | `str` | No |
| `is_listed` | `str` | No |
| `category_id` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.developers.list_developers_docs(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    page=1,
)
```

---

#### `create_developers_doc`

Create a doc, empty or holding its markup; slug must be unique, status defaults to draft
Creates a new developer doc in the specified app. name and slug are both required, and the slug is the URL segment: it must be unique within the app or the call fails with a 409. `html` and `locales` create it holding its document, written as a save writes them: the markup carries each element's settings as attributes and each word as `{{ 'key' | t }}`, and `locales` is the text behind those keys. Without them it starts empty. categoryIds files the doc under one or more categories, and order sets its position among the app's docs, after the last one when absent. status defaults to 'draft' while isListed defaults to true. A doc created as 'published' is also added to what the developer docs assistant answers from, so publishing is more than a visibility change. A document created naming a key with no words in a language the project serves is refused, and so is one that would go live printing an undefined variable, a field its data does not have, a private file or a private collection, before anything is created; each refusal is a 400 naming what it found.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `data` | `dict` | Yes |

```python
result = await gc.developers.create_developers_doc(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    data={...},
)
```

---

#### `update_developers_landing_meta`

Update the developer portal landing page's title, SEO, excerpt, tags, images and shell
Updates the page fields of the developer portal landing page, which every page type takes under the same names: title, slug, SEO title, description, image and noindex, excerpt, tags, featured image, background colour, and the layout, header and footer it renders inside, and a stored website app id that neither its address nor its shell reads. Only the fields you send are changed. Title, excerpt and the SEO title and description each take one string or a locale-keyed map. featuredImageUrl and seo.image take a file reference (file:{uuid}), which keeps the file recorded as in use. Its slug is its address and cannot change, though sending the slug it has is accepted. Cannot change its content, status or who can read it.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `data` | `dict` | Yes |
| `draft_id` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.developers.update_developers_landing_meta(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    data={...},
)
```

---

#### `get_developers_sync_logs`

Get the SDK and OpenAPI sync status and recent runs; diagnostic only, starts nothing
Returns recent SDK sync events and last-synced timestamps for both OpenAPI and SDK sync, newest first. It is diagnostic only: it reports syncs and cannot start one.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.developers.get_developers_sync_logs(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
)
```


---

### Drafts

`gc.drafts`

#### `unarchive_draft`

Unarchive a draft
Puts an archived draft back in the default list. A draft that is not archived is returned unchanged.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `draft_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.drafts.unarchive_draft(
    organization_id="uuid-organization",
    project_id="uuid-project",
    draft_id="uuid-draft",
)
```

---

#### `archive_draft`

Archive a draft
Hides an accepted or partially accepted draft from the default list without deleting it, keeping it as a record of what was proposed and decided. A draft in any other status is refused.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `draft_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.drafts.archive_draft(
    organization_id="uuid-organization",
    project_id="uuid-project",
    draft_id="uuid-draft",
)
```

---

#### `generate_edit_draft`

Draft AI edits to existing content
Stages AI edits to existing content as a reviewable draft. The AI builds the edited copy in the background, so this returns a draftId with status 'pending'. Live content changes only when the draft is accepted.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `data` | `dict` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.drafts.generate_edit_draft(
    organization_id="uuid-organization",
    project_id="uuid-project",
    data={...},
)
```

---

#### `get_draft`

Get a draft and its build status
Returns one AI-generated draft: its prompt, generated content, tool calls and sources, with a quality score and issues when vision QA ran. status is 'pending' while it builds, five to fifteen minutes for a new page and less for an edit, then 'ready', 'failed' or 'cancelled'.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `draft_id` | `str` | Yes |
| `lite` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.drafts.get_draft(
    organization_id="uuid-organization",
    project_id="uuid-project",
    draft_id="uuid-draft",
)
```

---

#### `delete_draft`

Delete a draft
Permanently deletes a rejected, failed or cancelled draft. A draft in any other status is refused with 409.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `draft_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.drafts.delete_draft(
    organization_id="uuid-organization",
    project_id="uuid-project",
    draft_id="uuid-draft",
)
```

---

#### `generate_new_draft`

Draft new content from a prompt
Generates new content as a reviewable draft from a prompt; nothing publishes until it is accepted. The AI builds layout, copy, styles and a vision check in the background, in five to fifteen minutes, so this returns a draftId with status 'pending'. contentType defaults to 'website_page'.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `data` | `dict` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.drafts.generate_new_draft(
    organization_id="uuid-organization",
    project_id="uuid-project",
    data={...},
)
```

---

#### `create_edit_draft`

Create a copy-on-write draft of existing content for manual editing, no AI
Creates a draft copy of existing content for non-destructive editing. The original stays untouched until the draft is accepted. On accept, the copy's content replaces the original. On reject, the copy is deleted.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `data` | `dict` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.drafts.create_edit_draft(
    organization_id="uuid-organization",
    project_id="uuid-project",
    data={...},
)
```

---

#### `list_drafts`

List a project's drafts
Lists a project's AI-generated drafts, newest first. Archived drafts are left out unless includeArchived is true.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `page` | `str` | No |
| `page_size` | `str` | No |
| `lite` | `str` | No |
| `sort` | `str` | No |
| `search` | `str` | No |
| `status` | `str` | No |
| `name` | `str` | No |
| `prompt` | `str` | No |
| `content_type` | `str` | No |
| `created_at` | `str` | No |
| `updated_at` | `str` | No |
| `include_archived` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.drafts.list_drafts(
    organization_id="uuid-organization",
    project_id="uuid-project",
    page=1,
)
```


---

### Email

`gc.email`

#### `send_transactional_email`

Send transactional email
Sends a single transactional email to a specific recipient using an email template. Used for one-off emails like order confirmations, password resets, etc.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `data` | `dict` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.email.send_transactional_email(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    data={...},
)
```

---

#### `get_contact_email_timeline`

Get a contact's email timeline
Returns a contact's past and planned email sends, upcoming first, then recent, each with opens, clicks, bounces and complaints, and the contact's replies to it as text. A send staged in a ready Mind sends draft carries that draftId, and the response's draftId names the contact's active sends draft.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `contact_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.email.get_contact_email_timeline(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    contact_id="uuid-contact",
)
```

---

#### `get_email`

Get one email with its markup, copy, subject and status
Returns one email by ID in the envelope every canvas document answers: `html` (its markup, a data-gc-id on every element and each word written as `{{ 'key' | t }}`) and `locales` (every word in every language), its ids, name, draft and timestamps, its page fields (its slug, status, publish dates and header and footer ids, the rest null), and what only an email has in `properties` (its subject, preheader and trigger description). Beside it, by reference (contentType, id and name): the header and footer it is sent inside and the forms and dialogs its markup names, and the collections it reads (fields and count). `style` is the site's theme.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `email_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.email.get_email(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    email_id="uuid-email",
)
```

---

#### `delete_email`

Delete email
Soft-deletes an email by moving it to the project trash. Can be restored from trash later. Refused with 409 EMAIL_HAS_SENDS once the email has gone out to people, because those sends are kept. Test sends alone do not refuse it: they are deleted with the email and do not come back on restore.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `email_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.email.delete_email(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    email_id="uuid-email",
)
```

---

#### `update_email_meta`

Update an email's name, slug, subject, preheader, send-trigger sentence, header and footer, not its markup or status
Updates the fields that describe an email rather than govern it: its internal name and slug, the subject line, the preheader, and the trigger description saying when the Mind should send it. Only the fields you send are changed. An email is sent rather than served, so its slug is no public address, but a code-triggered send finds the email by it. Subject and preheader are the two reader-facing strings, and they are what an inbox prints side by side; emails have no title. Left null, the preheader slot is filled by whatever the body opens with. Can rebind the header and footer. Cannot change the email's markup, copy or status.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `email_id` | `str` | Yes |
| `data` | `dict` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.email.update_email_meta(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    email_id="uuid-email",
    data={...},
)
```

---

#### `list_emails`

List emails in an email app, A to Z by name unless sorted
Returns a list of all emails for the specified app. Each email includes its name, subject line, trigger description, markup (`html`) and words (`locales`), and associated header/footer references. The trigger description is natural language, and it is what Mind reads to decide what to send to which contact and when.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `page` | `str` | No |
| `page_size` | `str` | No |
| `lite` | `str` | No |
| `sort` | `str` | No |
| `search` | `str` | No |
| `status` | `str` | No |
| `slug` | `str` | No |
| `name` | `str` | No |
| `header_id` | `str` | No |
| `footer_id` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.email.list_emails(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    page=1,
)
```

---

#### `get_email_footer`

Get one email footer with its markup and copy
Returns one email footer by ID in the envelope every canvas document answers: `html` (its markup, a data-gc-id on every element and each word written as `{{ 'key' | t }}`) and `locales` (every word in every language), its ids, name, draft and timestamps, and what only its type has in `properties`. Beside it, by reference (contentType, id and name): the forms and dialogs its markup names and the collections it reads (fields and count). `style` is the site's theme.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `footer_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.email.get_email_footer(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    footer_id="uuid-footer",
)
```

---

#### `delete_email_footer`

Delete email footer
Moves an email footer to the project trash. It stops being served at once and can be restored from the trash afterwards, so this is recoverable rather than permanent. Refused with 409 EMAIL_FOOTER_IN_USE, naming them, while emails use it.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `footer_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.email.delete_email_footer(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    footer_id="uuid-footer",
)
```

---

#### `list_email_footers`

List footers in an email app, A to Z by name unless sorted
Returns a list of all email footers for the specified app. A footer is the branded close shared by the emails that name it; the sender's details and the unsubscribe link are not in it, the send prints them below it from the email app's settings.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `page` | `str` | No |
| `page_size` | `str` | No |
| `lite` | `str` | No |
| `sort` | `str` | No |
| `search` | `str` | No |
| `name` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.email.list_email_footers(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    page=1,
)
```

---

#### `create_email_footer`

Create a reusable email footer, empty or holding its markup
Creates a new email footer, the branded close shared by the emails that name it. Leave the unsubscribe link, the postal address and the why-you-get-this line out: every campaign prints them below the footer from the email app's settings. `html` and `locales` create it holding its document, written as a save writes them: the markup carries each element's settings as attributes and each word as `{{ 'key' | t }}`, and `locales` is the text behind those keys. Without them it starts empty. A document created naming a key with no words in a language the project serves is refused, and so is one that would go live printing an undefined variable, a field its data does not have, a private file or a private collection, before anything is created; each refusal is a 400 naming what it found.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `data` | `dict` | Yes |

```python
result = await gc.email.create_email_footer(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    data={...},
)
```

---

#### `get_email_header`

Get one email header with its markup and copy
Returns one email header by ID in the envelope every canvas document answers: `html` (its markup, a data-gc-id on every element and each word written as `{{ 'key' | t }}`) and `locales` (every word in every language), its ids, name, draft and timestamps, and what only its type has in `properties`. Beside it, by reference (contentType, id and name): the forms and dialogs its markup names and the collections it reads (fields and count). `style` is the site's theme.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `header_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.email.get_email_header(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    header_id="uuid-header",
)
```

---

#### `delete_email_header`

Delete email header
Moves an email header to the project trash. It stops being served at once and can be restored from the trash afterwards, so this is recoverable rather than permanent. Refused with 409 EMAIL_HEADER_IN_USE, naming them, while emails use it.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `header_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.email.delete_email_header(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    header_id="uuid-header",
)
```

---

#### `list_email_headers`

List headers in an email app, A to Z by name unless sorted
Returns a list of all email headers for the specified app. Headers contain branding and navigation elements prepended to emails.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `page` | `str` | No |
| `page_size` | `str` | No |
| `lite` | `str` | No |
| `sort` | `str` | No |
| `search` | `str` | No |
| `name` | `str` | No |
| `created_at` | `str` | No |
| `updated_at` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.email.list_email_headers(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    page=1,
)
```

---

#### `create_email_header`

Create a reusable email header, empty or holding its markup
Creates a new email header for branding and navigation. A header is shared across emails rather than built per send. `html` and `locales` create it holding its document, written as a save writes them: the markup carries each element's settings as attributes and each word as `{{ 'key' | t }}`, and `locales` is the text behind those keys. Without them it starts empty. A document created naming a key with no words in a language the project serves is refused, and so is one that would go live printing an undefined variable, a field its data does not have, a private file or a private collection, before anything is created; each refusal is a 400 naming what it found.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `data` | `dict` | Yes |

```python
result = await gc.email.create_email_header(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    data={...},
)
```

---

#### `cancel_email_newsletter`

Cancel a newsletter
Stops a newsletter. One still waiting for its time sends nothing; one already going cancels every send not yet handed to the mail provider, such as those held for the next day by the daily limit. A send already gone cannot be called back. Cancelling again answers the newsletter as it is.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `newsletter_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.email.cancel_email_newsletter(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    newsletter_id="uuid-newsletter",
)
```

---

#### `list_email_newsletters`

List newsletters
Lists an email app's newsletters, newest first: each email sent once to everyone on the newsletter, when it goes or went, how many it reached, and how many of its sends have gone, wait, failed or were cancelled. Filters by email.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `page` | `str` | No |
| `page_size` | `str` | No |
| `lite` | `str` | No |
| `sort` | `str` | No |
| `email_id` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.email.list_email_newsletters(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    page=1,
)
```

---

#### `create_email_newsletter`

Send an email to the newsletter
Sends a published email once to everyone on the newsletter, now or at scheduledFor: each active person whose address is subscribed and not suppressed, and who has not had this email as a newsletter. Each gets one send, which goes through the same checks as any campaign send; past the project's daily limit the rest go the next day. dryRun answers how many it reaches and what it costs and sends nothing. Refused with 409 for an email no newsletter can carry (EMAIL_NOT_PUBLISHED, EMAIL_REQUIRED_BY_CODE, EMAIL_SENT_BY_MIND), while the email app's settings lack the sender's details (SENDER_DETAILS_MISSING) or the email prints a name nothing fills (UNFILLABLE_NAMES), while a newsletter of this email is already waiting (NEWSLETTER_WAITING), and when nobody is left to send it to (NEWSLETTER_NOBODY); with 402 when the balance cannot pay for it.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `data` | `dict` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.email.create_email_newsletter(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    data={...},
)
```

---

#### `get_email_send`

Get an email send
Returns one send and its full event log: delivered, open, click, bounce, complaint and unsubscribe.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `send_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.email.get_email_send(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    send_id="uuid-send",
)
```

---

#### `update_email_send`

Reschedule or cancel an email send
Reschedules or cancels a send that has not gone out, or replaces its notes; status queued with no scheduledFor sends it at once. A send already sent or failed is refused with 404.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `send_id` | `str` | Yes |
| `data` | `dict` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.email.update_email_send(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    send_id="uuid-send",
    data={...},
)
```

---

#### `list_email_sends`

List email sends
Lists an email app's past, queued and planned sends, latest first by sent time, else scheduled time, else creation time. Filters by email, contact or status.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `page` | `str` | No |
| `page_size` | `str` | No |
| `lite` | `str` | No |
| `sort` | `str` | No |
| `search` | `str` | No |
| `email_id` | `str` | No |
| `contact_id` | `str` | No |
| `status` | `str` | No |
| `locale` | `str` | No |
| `recipient_email` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.email.list_email_sends(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    page=1,
)
```

---

#### `create_email_send`

Create an email send
Creates a send to one contact, planned or queued. A planned send emails nothing and Mind may reorder it; a queued send is sent at its scheduledFor, or at once without one. Only the delivery records sent or failed. Refused with 409 until the email app's settings give the sender's name, postal address and one more way to reach them, which every campaign prints at its foot, and the address a reply goes to, with 409 UNFILLABLE_NAMES while the email prints a name no contact field, contact property or tracking link fills, and with 409 EMAIL_NOT_PUBLISHED while the email is a draft.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `data` | `dict` | Yes |

```python
result = await gc.email.create_email_send(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    data={...},
)
```


---

### Feature Requests

`gc.feature_requests`

#### `list_popular_feature_requests`

List everyone's feature requests ranked by votes, showing whether you voted
Returns all non-merged, non-cancelled feature requests sorted by vote count. Includes whether the current user has voted for each request and the comment count. Does not expose user identity information for privacy.

| Parameter | Type | Required |
|-----------|------|----------|
| `page` | `str` | No |
| `page_size` | `str` | No |
| `lite` | `str` | No |
| `sort` | `str` | No |
| `search` | `str` | No |
| `status` | `str` | No |
| `priority` | `str` | No |
| `vote_count` | `str` | No |
| `created_at` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.feature_requests.list_popular_feature_requests(
    page=1,
)
```

---

#### `list_my_feature_requests`

List feature requests you filed, with status, vote count and GitHub issue link
Returns all feature requests submitted by the current user (up to 100). Each request includes its title, description, priority, status (open/planned/shipped/cancelled), vote count, and linked GitHub issue details if any.

| Parameter | Type | Required |
|-----------|------|----------|
| `page` | `str` | No |
| `page_size` | `str` | No |
| `lite` | `str` | No |
| `sort` | `str` | No |
| `search` | `str` | No |
| `status` | `str` | No |
| `priority` | `str` | No |
| `source` | `str` | No |
| `vote_count` | `str` | No |
| `created_at` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.feature_requests.list_my_feature_requests(
    page=1,
)
```

---

#### `list_feature_request_comments`

List comments for a feature request
Returns all team comments and responses for a specific feature request owned by the current user. Each comment includes its ID, the comment text, the author name, and a creation timestamp. Comments are returned in chronological order.

| Parameter | Type | Required |
|-----------|------|----------|
| `feature_request_id` | `str` | Yes |
| `page` | `str` | No |
| `page_size` | `str` | No |
| `lite` | `str` | No |
| `sort` | `str` | No |
| `search` | `str` | No |
| `author` | `str` | No |
| `source` | `str` | No |
| `created_at` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.feature_requests.list_feature_request_comments(
    feature_request_id="uuid-feature_request",
    page=1,
)
```


---

### Forms

`gc.forms`

#### `get_form_blocked_submissions`

Count a form's blocked submissions
Returns how many submissions this form refused in the last windowDays, grouped by reason, with each reason's latest occurrence. Reasons are 'honeypot' for the always-on trap and 'captcha:<verdict>' for the paid bot check, which runs while the project's website has settings.botCheck on. Refused payloads are never stored, so only counts return.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `form_id` | `str` | Yes |
| `window_days` | `int` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.forms.get_form_blocked_submissions(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    form_id="uuid-form",
)
```

---

#### `get_form`

Get one form's markup, copy and settings
Returns one form by ID in the envelope every canvas document answers: `html` (its markup, a data-gc-id on every element and each word written as `{{ 'key' | t }}`) and `locales` (every word in every language), its ids, name, draft and timestamps, its page fields (its slug, the rest null for a form), and what only its type has in `properties` (its description, settings, whether it is active, and `submissionCount`, the submissions it holds, which a `settings.maxSubmissions` caps). Beside it, by reference (contentType, id and name): the forms and dialogs its markup names and the collections it reads (fields and count). `style` is the site's theme.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `form_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.forms.get_form(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    form_id="uuid-form",
)
```

---

#### `delete_form`

Delete form
Soft-delete a form by moving it to the trash. The form and its data are not permanently destroyed and can potentially be restored. Requires app settings write permission. Returns a success indicator.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `form_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.forms.delete_form(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    form_id="uuid-form",
)
```

---

#### `update_form_meta`

Update a form's name, description, settings and whether it accepts answers; not its markup or slug
Updates the fields that describe a form rather than its markup: its internal name, its description, whether it accepts answers (isActive), and its settings — the message a visitor sees after submitting, the submission limit, the most submissions it takes, the words shown once it is full or switched off, and the CRM tags. Only the fields you send are changed, and settings merge per key, so sending one leaves the rest alone; a key sent as null is cleared. The editable settings are successMessage, submissionLimit, maxSubmissions, fullMessage, closedMessage, hideFormOnComplete, closeDialogOnComplete, gcUrlRedirect, tags and source; the bot check is the site's (the website app's settings.botCheck), not a form's. Every page showing the form is rebuilt after a change. Cannot change the form's slug, markup or copy.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `form_id` | `str` | Yes |
| `data` | `dict` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.forms.update_form_meta(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    form_id="uuid-form",
    data={...},
)
```

---

#### `get_form_submission`

Get a form submission
Returns one form submission: its answers keyed by form field, a label for each answer in the caller's language, and metadata including user agent, IP address, referer, time, tags and source.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `form_id` | `str` | Yes |
| `submission_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.forms.get_form_submission(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    form_id="uuid-form",
    submission_id="uuid-submission",
)
```

---

#### `export_form_submissions`

Download a form's submissions as CSV
Writes every submission of a form that matches the search and filters as one CSV file, unpaged, newest first unless sort says otherwise. The first column is the time each was sent, in UTC, written as 2026-12-29 14:05:00; then one column per form field in the form's order, headed by its label in the caller's language, a choice written in its option's words; then any stored answer no current field claims, under its key. A file answer is written as the file's name, never its address. A value starting with =, +, - or @ that is not a plain number is written after an apostrophe, so a spreadsheet does not run it as a formula. The content starts with a byte-order mark so Excel and Google Sheets read its accents as written. It reads only; it changes no submission.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `form_id` | `str` | Yes |
| `search` | `str` | No |
| `created_at` | `str` | No |
| `sort` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.forms.export_form_submissions(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    form_id="uuid-form",
)
```

---

#### `list_form_submissions`

List a form's submissions
Lists a form's submissions, newest first, each with its answers and metadata: user agent, IP address, referer, time, tags and source. Search matches any value inside the answers, ignoring case. Sorts on createdAt only.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `form_id` | `str` | Yes |
| `page` | `str` | No |
| `page_size` | `str` | No |
| `lite` | `str` | No |
| `sort` | `str` | No |
| `search` | `str` | No |
| `created_at` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.forms.list_form_submissions(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    form_id="uuid-form",
    page=1,
)
```

---

#### `list_forms`

List forms in a Forms app with their submission counts, A to Z by name unless sorted
Returns a paginated list of the forms in the specified Forms app. Each form includes its id, name, slug, description, markup (`html`) and copy (`locales`), settings, whether it is active, its timestamps and how many submissions it has received. search matches name or slug case-insensitively, and the filter keys are slug, isActive, createdAt and updatedAt. Sorting is available over name, slug, isActive, createdAt and updatedAt, by name A to Z by default; submissionCount cannot be sorted on, because it is counted by a join the pager does not carry.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `page` | `str` | No |
| `page_size` | `str` | No |
| `lite` | `str` | No |
| `sort` | `str` | No |
| `search` | `str` | No |
| `slug` | `str` | No |
| `is_active` | `str` | No |
| `created_at` | `str` | No |
| `updated_at` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.forms.list_forms(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    page=1,
)
```


---

### Health

`gc.health`

#### `get_health_echo`

Get an LLM-generated message, proving the AI pipeline is live
Sends a prompt to the AI service, which calls the language model to generate a unique message. A successful response with a message confirms the full chain is working: API, then AI service, then the model. The model is asked at most once a minute; within the minute every caller gets that minute's message.

**Returns:** `dict[str, Any]`

```python
result = await gc.health.get_health_echo()
```


---

### Ideas

`gc.ideas`

#### `unarchive_idea`

Unarchive an idea
Puts an archived idea back in the default list. Any archived idea can be unarchived, whatever its status.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `idea_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.ideas.unarchive_idea(
    organization_id="uuid-organization",
    project_id="uuid-project",
    idea_id="uuid-idea",
)
```

---

#### `approve_idea`

Approve an idea
Approves a pending idea and prepares its plan, the stage before a draft. When a ready plan already exists, it accepts that plan instead and starts its draft. An idea not in 'pending' status, or one whose active plan is not 'ready', is refused.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `idea_id` | `str` | Yes |
| `data` | `dict` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.ideas.approve_idea(
    organization_id="uuid-organization",
    project_id="uuid-project",
    idea_id="uuid-idea",
    data={...},
)
```

---

#### `archive_idea`

Archive an idea
Hides a finished idea from the default list without deleting it; nothing else about it changes. A dismissed idea can always be archived. An idea that became a draft can be archived once that draft is finished.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `idea_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.ideas.archive_idea(
    organization_id="uuid-organization",
    project_id="uuid-project",
    idea_id="uuid-idea",
)
```

---

#### `dismiss_idea`

Dismiss an idea
Dismisses a pending idea, with an optional reason Mind weighs: it offers neither the same change to the same item until the item changes, nor an idea on the subject until the owner's newer material says otherwise.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `idea_id` | `str` | Yes |
| `data` | `dict` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.ideas.dismiss_idea(
    organization_id="uuid-organization",
    project_id="uuid-project",
    idea_id="uuid-idea",
    data={...},
)
```

---

#### `get_idea`

Get an idea's rationale and outline
Returns one Mind idea: title, rationale, outline, priority, similarity score and status. The rationale says why the content should exist and the outline is a brief for generating it. A lower similarity score means a bigger gap from existing content.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `idea_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.ideas.get_idea(
    organization_id="uuid-organization",
    project_id="uuid-project",
    idea_id="uuid-idea",
)
```

---

#### `get_mind_status`

Where Mind stands on a project
Answers what waits on a person, how many proposals wait for room, whether Mind is reading the project now, when it last did, whether it is caught up, and this month's spend against its budget.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.ideas.get_mind_status(
    organization_id="uuid-organization",
    project_id="uuid-project",
)
```

---

#### `list_ideas`

List Mind ideas for a project
Lists a project's Mind ideas. An idea proposes one change: an edit to a page new material bears on, a new page for material with no home, or removing something nothing reaches any more. Each has a name, rationale, priority, target content type and status.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `page` | `str` | No |
| `page_size` | `str` | No |
| `lite` | `str` | No |
| `sort` | `str` | No |
| `search` | `str` | No |
| `status` | `str` | No |
| `priority` | `str` | No |
| `app_id` | `str` | No |
| `content_type` | `str` | No |
| `target_content_type` | `str` | No |
| `operation_key` | `str` | No |
| `created_at` | `str` | No |
| `updated_at` | `str` | No |
| `include_archived` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.ideas.list_ideas(
    organization_id="uuid-organization",
    project_id="uuid-project",
    page=1,
)
```

---

#### `start_idea_generation`

Start this project's idea generation now
Generates this project's ideas now, when its inputs have changed and settled, instead of waiting for the ten-minute tick. It does not force a run: a project with nothing pending, mid-ingest or already running answers started=false with the reason, and no model is called. It returns no ideas itself.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.ideas.start_idea_generation(
    organization_id="uuid-organization",
    project_id="uuid-project",
)
```


---

### Invitations

`gc.invitations`

#### `resend_organization_invitation`

Resend an invitation
Sends the invitation email again to the same address and extends the expiry by seven days. Each email carries a new link, and the links in earlier emails keep working until the invitation is accepted or expires. The 'invitationId' param is the invitation UUID. Returns the invitation with 'emailSent' reporting whether the mail went out — a false value means the invitation is still pending and the email failed, not that the call failed. Returns 400 if the invitation was already accepted, and 404 if it does not exist. Requires owner or admin role.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `invitation_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.invitations.resend_organization_invitation(
    organization_id="uuid-organization",
    invitation_id="uuid-invitation",
)
```

---

#### `get_organization_invitation`

Get an invitation by ID
Retrieves a single invitation by its ID within an organization. Returns the invitation object including invitee email, assigned role, status (pending, accepted, expired), creator, and timestamps. The 'invitationId' param is the invitation UUID. Returns 404 if the invitation does not exist.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `invitation_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.invitations.get_organization_invitation(
    organization_id="uuid-organization",
    invitation_id="uuid-invitation",
)
```

---

#### `list_organization_invitations`

List organization invitations
Lists an organization's invitations, open, accepted and expired, each with the invitee's email, role, creation date and expiry. There is no status field: acceptedAt is set once accepted, and one not accepted is open until expiresAt passes. Only an owner or admin may list them.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `page` | `str` | No |
| `page_size` | `str` | No |
| `lite` | `str` | No |
| `sort` | `str` | No |
| `search` | `str` | No |
| `role` | `str` | No |
| `email` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.invitations.list_organization_invitations(
    organization_id="uuid-organization",
    page=1,
)
```


---

### KB

`gc.kb`

#### `get_kb_article`

Get one article with its markup, copy, page fields and shell
Returns one knowledge base article by ID in the envelope every canvas document answers: `html` (its markup, a data-gc-id on every element and each word written as `{{ 'key' | t }}`) and `locales` (every word in every language), its ids, name, draft and timestamps, its page fields (its own layout, header and footer ids, slug, title, status, publish dates, SEO, listing, excerpt, tags, featured image, background and viewer sign-in), and what only its type has in `properties` (its order, its categoryIds, and a stored `websiteAppId` that neither its address nor its shell reads). Beside it, by reference (contentType, id and name): the layout, header, footer and sidebar it is published inside, the forms and dialogs its markup names, and the collections it reads (fields and count). `style` is the site's theme.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `article_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.kb.get_kb_article(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    article_id="uuid-article",
)
```

---

#### `delete_kb_article`

Delete KB article
Soft-deletes a knowledge base article by moving it to the trash. Also removes the article from the AI knowledge base. Returns 404 if the article does not exist or is already deleted.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `article_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.kb.delete_kb_article(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    article_id="uuid-article",
)
```

---

#### `update_kb_article_meta`

Update a knowledge base article's title, slug, SEO, excerpt, tags, images, shell, categories and menu position
Updates the page fields of a knowledge base article, which every page type takes under the same names: title, slug, SEO title, description, image and noindex, excerpt, tags, featured image, background colour, and the layout, header and footer it renders inside, and the website app whose shell it borrows. It also takes the categories the article is filed in, the first of which is in its address, and its position in the knowledge base menu. Only the fields you send are changed. Title, excerpt and the SEO title and description each take one string or a locale-keyed map. featuredImageUrl and seo.image take a file reference (file:{uuid}), which keeps the file recorded as in use. The slug is unique within the app, and a published article whose slug changes keeps a redirect from its old address. Cannot change its content, status or who can read it.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `article_id` | `str` | Yes |
| `data` | `dict` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.kb.update_kb_article_meta(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    article_id="uuid-article",
    data={...},
)
```

---

#### `list_kb_articles`

List articles in one KB app, newest first
Lists all knowledge base articles for the specified app, with support for pagination, filtering by category, filtering by publish status, and full-text search across names and slugs. Returns articles sorted by creation date (newest first) by default.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `page` | `str` | No |
| `page_size` | `str` | No |
| `lite` | `str` | No |
| `sort` | `str` | No |
| `search` | `str` | No |
| `name` | `str` | No |
| `slug` | `str` | No |
| `status` | `str` | No |
| `is_listed` | `str` | No |
| `category_id` | `str` | No |
| `created_at` | `str` | No |
| `updated_at` | `str` | No |
| `published_at` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.kb.list_kb_articles(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    page=1,
)
```

---

#### `create_kb_article`

Create an article, empty or holding its markup; publishing also adds it to AI chat
Creates a new knowledge base article in the specified app. name and slug are both required, and the slug is the URL segment: it must be unique within the app or the call fails with a 409. `html` and `locales` create it holding its document, written as a save writes them: the markup carries each element's settings as attributes and each word as `{{ 'key' | t }}`, and `locales` is the text behind those keys. Without them it starts empty. Display order is assigned automatically, categoryIds files the article under one or more categories, and order sets its position within them. featuredImageUrl takes a file reference (file:{uuid}) rather than a resolved URL, which keeps the image tracked as in-use so it cannot be deleted out from under the article. layoutId, headerId and footerId bind the shell it renders inside, and omitting them inherits the app default. status defaults to 'draft' while isListed defaults to true. An article created as 'published' is added to what the knowledge base assistant answers from. A document created naming a key with no words in a language the project serves is refused, and so is one that would go live printing an undefined variable, a field its data does not have, a private file or a private collection, before anything is created; each refusal is a 400 naming what it found.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `data` | `dict` | Yes |

```python
result = await gc.kb.create_kb_article(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    data={...},
)
```

---

#### `get_kb_category`

Get a knowledge base category
Returns one knowledge base category: name, slug, description, parent, icon and display order, without its articles. A missing or trashed category is a 404.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `category_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.kb.get_kb_category(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    category_id="uuid-category",
)
```

---

#### `delete_kb_category`

Delete KB category
Soft-deletes a knowledge base category by moving it to the trash. Returns 404 if the category does not exist or is already deleted.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `category_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.kb.delete_kb_category(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    category_id="uuid-category",
)
```

---

#### `update_kb_category_meta`

Update a category's handle, public title and description; cannot re-slug, reorder or re-parent it
Updates a knowledge base category's internal handle, its public title and its description, the blurb shown beneath it in listings and on its own page. Only the fields you send are changed. name is the handle operators search by and no reader ever sees; title is the label on the page and in listings. Cannot change the category's slug or icon, reorder it, or move it in the hierarchy — a category slug sits in the public path of every article beneath it and re-slugging leaves no redirect.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `category_id` | `str` | Yes |
| `data` | `dict` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.kb.update_kb_category_meta(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    category_id="uuid-category",
    data={...},
)
```

---

#### `list_kb_categories`

List knowledge base categories
Lists a knowledge base app's categories as a tree: each carries its children inline, sorted by display order, and a root has a null parentId. Trashed categories are left out.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `page` | `str` | No |
| `page_size` | `str` | No |
| `lite` | `str` | No |
| `sort` | `str` | No |
| `search` | `str` | No |
| `slug` | `str` | No |
| `icon` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.kb.list_kb_categories(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    page=1,
)
```

---

#### `create_kb_category`

Create a category, optionally nested under a parent; order assigned automatically
Creates a new knowledge base category in the specified app. name and slug are both required, and the slug is the URL segment: it must be unique within the app or the call fails with a 409. parentId nests the category under another, order sets its position among siblings and is assigned automatically when absent, and icon and description are display only. Categories are used to organize articles within the knowledge base.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `data` | `dict` | Yes |

```python
result = await gc.kb.create_kb_category(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    data={...},
)
```

---

#### `update_kb_landing_meta`

Update the knowledge base landing page's title, SEO, excerpt, tags, images and shell
Updates the page fields of the knowledge base landing page, which every page type takes under the same names: title, slug, SEO title, description, image and noindex, excerpt, tags, featured image, background colour, and the layout, header and footer it renders inside, and a stored website app id that neither its address nor its shell reads. Only the fields you send are changed. Title, excerpt and the SEO title and description each take one string or a locale-keyed map. featuredImageUrl and seo.image take a file reference (file:{uuid}), which keeps the file recorded as in use. Its slug is its address and cannot change, though sending the slug it has is accepted. Cannot change its content, status or who can read it.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `data` | `dict` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.kb.update_kb_landing_meta(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    data={...},
)
```


---

### Me

`gc.me`

#### `list_my_suspension_messages`

List your suspension appeal thread, both your messages and admin replies
Returns the full suspension appeal message thread for the current user. Each message includes the sender (user or admin), the message content, and a timestamp. Only available to users with an active or past suspension.

| Parameter | Type | Required |
|-----------|------|----------|
| `page` | `str` | No |
| `page_size` | `str` | No |
| `lite` | `str` | No |
| `sort` | `str` | No |
| `search` | `str` | No |
| `author_type` | `str` | No |
| `author_id` | `str` | No |
| `created_at` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.me.list_my_suspension_messages(
    page=1,
)
```

---

#### `list_my_notifications`

List the caller's notifications, filterable by read status and type
Returns a paginated list of notifications for the authenticated user. Filters are read status, type, subject — what a notification is about, such as ai-content, billing, or platform for operator notices — and scope, as a scopeKind with its scopeId. Each notification includes its type, title, message, read status, and associated resource reference.

| Parameter | Type | Required |
|-----------|------|----------|
| `page` | `str` | No |
| `page_size` | `str` | No |
| `lite` | `str` | No |
| `sort` | `str` | No |
| `search` | `str` | No |
| `id` | `str` | No |
| `status` | `str` | No |
| `type` | `str` | No |
| `kind` | `str` | No |
| `scope_kind` | `str` | No |
| `scope_id` | `str` | No |
| `subject` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.me.list_my_notifications(
    page=1,
)
```

---

#### `list_my_organizations`

List my organizations
Lists the organizations the signed-in user belongs to, each with its ID, name, slug, logo URL and the user's role in it (owner, admin, editor or viewer).

| Parameter | Type | Required |
|-----------|------|----------|
| `page` | `str` | No |
| `page_size` | `str` | No |
| `lite` | `str` | No |
| `sort` | `str` | No |
| `search` | `str` | No |
| `name` | `str` | No |
| `slug` | `str` | No |
| `created_at` | `str` | No |
| `updated_at` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.me.list_my_organizations(
    page=1,
)
```

---

#### `list_my_invitations`

List my pending invitations
Lists the pending organization invitations addressed to the signed-in user's email, each with the organization, the role offered, who sent it and when.

| Parameter | Type | Required |
|-----------|------|----------|
| `page` | `str` | No |
| `page_size` | `str` | No |
| `lite` | `str` | No |
| `sort` | `str` | No |
| `role` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.me.list_my_invitations(
    page=1,
)
```

---

#### `list_my_activities`

List my activity
Lists the signed-in user's own actions and those taken on their own account, never another member's activity in an organization or project. Each entry has the action, the resource type and ID it touched, the actor and a timestamp.

| Parameter | Type | Required |
|-----------|------|----------|
| `page` | `str` | No |
| `page_size` | `str` | No |
| `lite` | `str` | No |
| `sort` | `str` | No |
| `search` | `str` | No |
| `action` | `str` | No |
| `resource_type` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.me.list_my_activities(
    page=1,
)
```

---

#### `get_me`

Get my profile and memberships
Returns the signed-in user's profile, preferences, suspension status and isPlatformAdmin flag. Roles are per organization, project and app, in organizations[].memberRole, projects[].role and apps[].role; `permissions` is empty except for platform admins. Creates the user on first sign-in.

**Returns:** `dict[str, Any]`

```python
result = await gc.me.get_me()
```


---

### Organization Members

`gc.organization_members`

#### `list_member_project_memberships`

List a member's project access
Lists every project in the organization with the given member's role on it, or null where they have no direct project membership.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `member_id` | `str` | Yes |
| `page` | `str` | No |
| `page_size` | `str` | No |
| `lite` | `str` | No |
| `sort` | `str` | No |
| `role` | `str` | No |
| `joined_at` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.organization_members.list_member_project_memberships(
    organization_id="uuid-organization",
    member_id="uuid-member",
    page=1,
)
```

---

#### `list_member_app_memberships`

List a member's app access
Lists every app across the organization's projects with the given member's role on it, or null where they have none, each with its project. A project role does not grant access inside an app.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `member_id` | `str` | Yes |
| `page` | `str` | No |
| `page_size` | `str` | No |
| `lite` | `str` | No |
| `sort` | `str` | No |
| `app_type` | `str` | No |
| `role` | `str` | No |
| `project_id` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.organization_members.list_member_app_memberships(
    organization_id="uuid-organization",
    member_id="uuid-member",
    page=1,
)
```

---

#### `list_organization_member_activities`

Get member activities
Returns a paginated activity feed for a specific member within an organization. Activities include actions the member has performed such as project updates, document edits, member management changes, and settings modifications. Each activity entry includes the action type, resource details, and timestamp. Supports pagination via page and pageSize query parameters.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `member_id` | `str` | Yes |
| `page` | `str` | No |
| `page_size` | `str` | No |
| `lite` | `str` | No |
| `sort` | `str` | No |
| `search` | `str` | No |
| `action` | `str` | No |
| `resource_type` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.organization_members.list_organization_member_activities(
    organization_id="uuid-organization",
    member_id="uuid-member",
    page=1,
)
```

---

#### `get_organization_member`

Get an organization member
Returns one organization member by member ID, not user ID: their name, email, avatar, role, title and join date. A member not in this organization is a 404.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `member_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.organization_members.get_organization_member(
    organization_id="uuid-organization",
    member_id="uuid-member",
)
```

---

#### `list_organization_members`

List organization members
Lists an organization's members, each with member ID, name, email, avatar, role (owner, admin, editor or viewer), title and join date.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `page` | `str` | No |
| `page_size` | `str` | No |
| `lite` | `str` | No |
| `sort` | `str` | No |
| `search` | `str` | No |
| `role` | `str` | No |
| `title` | `str` | No |
| `user_id` | `str` | No |
| `invited_by` | `str` | No |
| `joined_at` | `str` | No |
| `invited_at` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.organization_members.list_organization_members(
    organization_id="uuid-organization",
    page=1,
)
```


---

### Organizations

`gc.organizations`

#### `get_service_account`

Get a service account
Returns the full details of a specific service account, including its name, description, role, and creation metadata. Only organization owners and admins can view service account details.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `account_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.organizations.get_service_account(
    organization_id="uuid-organization",
    account_id="uuid-account",
)
```

---

#### `list_service_accounts`

List an organization's service accounts, newest first
Returns all service accounts configured for the organization. Service accounts are non-human identities used for programmatic API access via API keys. Only organization owners and admins can view service accounts.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `page` | `str` | No |
| `page_size` | `str` | No |
| `lite` | `str` | No |
| `sort` | `str` | No |
| `search` | `str` | No |
| `name` | `str` | No |
| `email` | `str` | No |
| `created_at` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.organizations.list_service_accounts(
    organization_id="uuid-organization",
    page=1,
)
```

---

#### `get_organization`

Get an organization
Returns one organization by ID: its name, slug, logo URL, status, member count and timestamps.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.organizations.get_organization(
    organization_id="uuid-organization",
)
```

---

#### `get_organization_by_slug`

Get an organization by slug
Returns one organization by its slug, such as 'my-company': its ID, name, slug, logo URL, status, member count and timestamps. Anyone who may list the organization's projects reads it, a member with no organization role included. No organization with that slug is a 404.

| Parameter | Type | Required |
|-----------|------|----------|
| `slug` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.organizations.get_organization_by_slug(
    slug="my-slug",
)
```


---

### People

`gc.people`

#### `approve_segment`

Approve a segment
Records that a person reviewed a segment's compiled tree and its preview, and approved it. A segment that is not compiled, or whose compile failed, cannot be approved. Editing the description later clears the approval.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `segment_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.people.approve_segment(
    organization_id="uuid-organization",
    project_id="uuid-project",
    segment_id="uuid-segment",
)
```

---

#### `list_segment_members`

List a segment's members
Lists every person in the project that a segment's compiled filter matches now, a page at a time, alphabetical by last name. Each row is the same person record the project's people list returns. Membership is evaluated on every read and never stored, so the total always equals the segment's live count. Works before approval. A segment not yet compiled is refused with a conflict.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `segment_id` | `str` | Yes |
| `page` | `str` | No |
| `page_size` | `str` | No |
| `lite` | `str` | No |
| `sort` | `str` | No |
| `search` | `str` | No |
| `status` | `str` | No |
| `source` | `str` | No |
| `title` | `str` | No |
| `department` | `str` | No |
| `locale` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.people.list_segment_members(
    organization_id="uuid-organization",
    project_id="uuid-project",
    segment_id="uuid-segment",
    page=1,
)
```

---

#### `get_segment_preview`

Preview a segment's members
Evaluates a segment's compiled tree over live people now and returns the total, how many can be emailed, and a sample of members. Membership is never stored. Works before approval. A segment not yet compiled is refused with a conflict carrying its last compile error.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `segment_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.people.get_segment_preview(
    organization_id="uuid-organization",
    project_id="uuid-project",
    segment_id="uuid-segment",
)
```

---

#### `erase_person`

Erase a person — sever, scrub, retain
The delete-me flow (artefact-retention-and-scrubbing): runs every app's forget handler while the person still resolves — chat transcripts blanked wholesale, submission values and delivery addresses scrubbed by field type, tenant-authored content untouched — then tombstones the email identifiers (Apollo's rule: deletion without a tombstone is a revolving door) and deletes the person, severing every reference. Every row and every aggregate survives; the only data destroyed is data that could name somebody. The returned ledger row stays pending until every handler reports done; a failed request is visible and safely re-run. One behavior, no settings. Operator-authenticated, so no email confirmation is required on this path.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `person_id` | `str` | Yes |

```python
result = await gc.people.erase_person(
    organization_id="uuid-organization",
    project_id="uuid-project",
    person_id="uuid-person",
)
```

---

#### `set_person_field`

Set a custom field on a person
Merges one key into a person's custom properties, leaving the others as they are. The value is stored as {value, at, source: 'manual'}: a plain value is wrapped, and an envelope read earlier passes through unchanged.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `person_id` | `str` | Yes |
| `data` | `dict` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.people.set_person_field(
    organization_id="uuid-organization",
    project_id="uuid-project",
    person_id="uuid-person",
    data={...},
)
```

---

#### `list_person_timeline`

List a person's timeline
Lists everything one person has done across the project, newest first: pages read, forms submitted, chats, emails received. Includes their anonymous activity from before they were identified. Each entry has a plain-language description and any counts behind it. An erased person's timeline is empty.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `person_id` | `str` | Yes |
| `page` | `str` | No |
| `page_size` | `str` | No |
| `lite` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.people.list_person_timeline(
    organization_id="uuid-organization",
    project_id="uuid-project",
    person_id="uuid-person",
    page=1,
)
```

---

#### `tag_person`

Tag a person
Adds a free-form tag to a person and returns the person. Tags group people for segments and for gating marketing messages. Adding a tag the person already has changes nothing.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `person_id` | `str` | Yes |
| `data` | `dict` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.people.tag_person(
    organization_id="uuid-organization",
    project_id="uuid-project",
    person_id="uuid-person",
    data={...},
)
```

---

#### `untag_person`

Remove a tag from a person
Removes a tag from a person and returns the person. Removing a tag the person does not have changes nothing.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `person_id` | `str` | Yes |
| `data` | `dict` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.people.untag_person(
    organization_id="uuid-organization",
    project_id="uuid-project",
    person_id="uuid-person",
    data={...},
)
```

---

#### `get_person_property_keys`

List people's property keys
Lists every custom property key on the project's people, with how many people carry it, a few sample values and the sources that wrote it. Shows keys that have drifted apart, such as team_size and company_size.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.people.get_person_property_keys(
    organization_id="uuid-organization",
    project_id="uuid-project",
)
```

---

#### `merge_person_property_keys`

Merge two person property keys
Renames fromKey to toKey on every person carrying it. Where a person has both, the newer value wins, and a moved value records mergedFrom so the rename stays on the record.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `data` | `dict` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.people.merge_person_property_keys(
    organization_id="uuid-organization",
    project_id="uuid-project",
    data={...},
)
```

---

#### `get_segment`

Get a segment
Returns one segment: its description, the compiled filter tree, any compile error, and its two gates, compiledAt and approvedAt.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `segment_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.people.get_segment(
    organization_id="uuid-organization",
    project_id="uuid-project",
    segment_id="uuid-segment",
)
```

---

#### `update_segment`

Update a segment
Updates a segment. A new description clears its compilation and approval and queues a recompile for a person to approve again. A rename alone clears neither.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `segment_id` | `str` | Yes |
| `data` | `dict` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.people.update_segment(
    organization_id="uuid-organization",
    project_id="uuid-project",
    segment_id="uuid-segment",
    data={...},
)
```

---

#### `delete_segment`

Delete a segment definition
Removes the saved definition and its compilation. Membership is computed, never stored, so deletion touches no person and leaves nothing behind.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `segment_id` | `str` | Yes |

```python
result = await gc.people.delete_segment(
    organization_id="uuid-organization",
    project_id="uuid-project",
    segment_id="uuid-segment",
)
```

---

#### `get_person`

Get a person
Returns one person: name, email address and its subscription state, phone, title, department, status, source, tags, and their CRM company when one is linked.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `person_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.people.get_person(
    organization_id="uuid-organization",
    project_id="uuid-project",
    person_id="uuid-person",
)
```

---

#### `update_person`

Update person
Updates a person. Every field is optional, and only the fields sent change. A changed email replaces the person's email identifier, which starts unsubscribed and unverified because the consent and the checks belonged to the old address; 409 on an email or phone another person already holds, and 409 ERASED_EMAIL on an address whose owner had it erased.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `person_id` | `str` | Yes |
| `data` | `dict` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.people.update_person(
    organization_id="uuid-organization",
    project_id="uuid-project",
    person_id="uuid-person",
    data={...},
)
```

---

#### `get_person_by_email`

Resolve a person by email address
Looks the address up in the project's identifier table and returns the person it points at. 404 when the address is unknown or unlinked. The lookup is one identifier read — no app hunt, no search.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `email` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.people.get_person_by_email(
    organization_id="uuid-organization",
    project_id="uuid-project",
    email="value",
)
```

---

#### `identify`

Attach an email address to an anonymous visitor
Attaches an email address to the person behind a browser, finding them or creating them, so everything that browser did before now belongs to a named person. Profile fields are filled in from the traits provided, and existing values are never overwritten. Typing an address does not prove ownership of it, so the address is recorded as claimed rather than verified and grants no access to anything. An address that has asked to be forgotten creates nobody and is treated as if the visitor were still anonymous.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `data` | `dict` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.people.identify(
    organization_id="uuid-organization",
    project_id="uuid-project",
    data={...},
)
```

---

#### `import_people`

Import people from a file
Adds the people in a CSV, or in a Mailchimp audience export as Mailchimp writes it, in one action. Names, email, phone and tags are taken. A row whose address the project already holds fills that person's blank name or phone and adds its tags, and never changes their subscription. An address erased from the project is skipped, never brought back. Addresses new to the project arrive subscribed only from a subscribed file or a plain list, and only when consented is true; nobody is emailed. dryRun answers the same result and changes nothing. 400 names a file that cannot be read.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `data` | `dict` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.people.import_people(
    organization_id="uuid-organization",
    project_id="uuid-project",
    data={...},
)
```

---

#### `list_erasures`

The deletion ledger, newest first
Every erasure the project has run — the tenant's record that a deletion request was honoured, and the work queue that makes a half-finished one visible: a request stays pending until every app's forget handler reports done, and a failed row shows which handler stopped and why. Rows deliberately identify nobody: no name, no address — the suppression tombstone on the identifier is what blocks a re-add; this only proves the erasure ran.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `page` | `str` | No |
| `page_size` | `str` | No |
| `lite` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.people.list_erasures(
    organization_id="uuid-organization",
    project_id="uuid-project",
    page=1,
)
```

---

#### `list_segments`

List segments
Lists the project's segments: groups of people described in plain words and compiled by Mind into a filter tree. Membership is evaluated on every read, never stored. Each row shows compiledAt and approvedAt. A segment is a live group of people in the CRM, not an email list.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `page` | `str` | No |
| `page_size` | `str` | No |
| `lite` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.people.list_segments(
    organization_id="uuid-organization",
    project_id="uuid-project",
    page=1,
)
```

---

#### `create_segment`

Create a segment
Creates a segment from a plain-language description, which Mind then compiles into a filter tree for a person to approve. A segment is a live group of people in the CRM, not an email list. Names are unique in the project, ignoring case.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `data` | `dict` | Yes |

```python
result = await gc.people.create_segment(
    organization_id="uuid-organization",
    project_id="uuid-project",
    data={...},
)
```

---

#### `list_people`

List people
Lists the project's people, whether or not a CRM app is installed, alphabetical by last name. Each person has their email address and its subscription state, and their CRM company when one exists.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `page` | `str` | No |
| `page_size` | `str` | No |
| `lite` | `str` | No |
| `sort` | `str` | No |
| `search` | `str` | No |
| `status` | `str` | No |
| `source` | `str` | No |
| `title` | `str` | No |
| `department` | `str` | No |
| `locale` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.people.list_people(
    organization_id="uuid-organization",
    project_id="uuid-project",
    page=1,
)
```

---

#### `create_person`

Create person
Creates a person in the project. Requires firstName and lastName. An email becomes a linked identifier (asserted — typing an address proves nothing about owning it), and email uniqueness is per project: 409 DUPLICATE_EMAIL when another person holds it, 409 ERASED_EMAIL when its owner had it erased, which is the tombstone working and not a fault to retry. Optionally file under a CRM company via companyId.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `data` | `dict` | Yes |

```python
result = await gc.people.create_person(
    organization_id="uuid-organization",
    project_id="uuid-project",
    data={...},
)
```

---

#### `track`

Record something a visitor did
Records one thing a visitor did, permanently: who it was, what it concerned, a plain-language description of what happened, and any exact values worth keeping. It works for visitors nobody has named yet — the activity is held against the browser and joins a person later if an email is ever attached to it. The description must not contain personal details such as a name or an address; those live on the person and are looked up when the activity is read.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `data` | `dict` | Yes |

```python
result = await gc.people.track(
    organization_id="uuid-organization",
    project_id="uuid-project",
    data={...},
)
```


---

### Plans

`gc.plans`

#### `unarchive_plan`

Unarchive a plan
Puts an archived plan back in the default list. Any archived plan can be unarchived, whatever its status.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `plan_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.plans.unarchive_plan(
    organization_id="uuid-organization",
    project_id="uuid-project",
    plan_id="uuid-plan",
)
```

---

#### `approve_plan`

Approve a plan
Approves a ready Mind plan and starts generating a draft from its draft prompt. A plan not in 'ready' status is refused.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `plan_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.plans.approve_plan(
    organization_id="uuid-organization",
    project_id="uuid-project",
    plan_id="uuid-plan",
)
```

---

#### `archive_plan`

Archive a plan
Hides a finished plan from the default list without deleting it; nothing else about it changes. A plan still pending, running or awaiting review is refused, because each has work outstanding, and so is an accepted plan whose draft is not yet finished.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `plan_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.plans.archive_plan(
    organization_id="uuid-organization",
    project_id="uuid-project",
    plan_id="uuid-plan",
)
```

---

#### `reject_plan`

Reject a plan
Rejects a ready Mind plan so it cannot be used to generate a draft.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `plan_id` | `str` | Yes |
| `data` | `dict` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.plans.reject_plan(
    organization_id="uuid-organization",
    project_id="uuid-project",
    plan_id="uuid-plan",
    data={...},
)
```

---

#### `get_plan`

Get a plan and its paper trail
Returns one Mind plan with its stream selection, discovery, plan, design, audit, retry history, and draft prompt and spec.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `plan_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.plans.get_plan(
    organization_id="uuid-organization",
    project_id="uuid-project",
    plan_id="uuid-plan",
)
```

---

#### `list_plans`

List Mind plans for a project
Lists a project's Mind plans. A plan is how an idea was prepared for draft generation, with its status, stream, planning and audit artifacts, and the final draft prompt and spec.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `page` | `str` | No |
| `page_size` | `str` | No |
| `lite` | `str` | No |
| `sort` | `str` | No |
| `status` | `str` | No |
| `content_type` | `str` | No |
| `target_content_type` | `str` | No |
| `idea_id` | `str` | No |
| `created_at` | `str` | No |
| `updated_at` | `str` | No |
| `started_at` | `str` | No |
| `completed_at` | `str` | No |
| `include_archived` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.plans.list_plans(
    organization_id="uuid-organization",
    project_id="uuid-project",
    page=1,
)
```


---

### Project Apps

`gc.project_apps`

#### `get_project_app_by_slug`

Get a project app by slug
Returns one app in the project by its slug: the same object a lookup by ID returns, with name, slug, app type, configuration and timestamps.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_slug` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.project_apps.get_project_app_by_slug(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_slug="my-app",
)
```

---

#### `get_app_settings`

Get an app's settings
Returns an app's settings and the schema of what that app accepts, for any app type. A type with no settings answers 404 NO_APP_SETTINGS, naming the types that have them. Holds the forms app's notifyUserIds, the chat app's escalationEmail and the website app's pageDesign for new pages.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.project_apps.get_app_settings(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
)
```

---

#### `update_app_settings`

Update an app's settings
Merges the given keys into an app's settings, checked against that app's schema; an unknown key or a wrong type is a 400 naming it, and keys not sent keep their value. App-level, not one page's, form's or email's. Some keys change the live site: the website's siteName, pageDesign and postDesign republish it, and a design naming a layout, header or footer that prints what a page's save refuses is refused the same way, llmsTxt rewrites its llms.txt, robots.txt, sitemap and feeds but no page, botCheck rebuilds every page showing a form, the chat's showOnWebsite republishes the project's websites, and a kb or developer docs rootUrl moves every page there with no redirect from the old address.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `data` | `dict` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.project_apps.update_app_settings(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    data={...},
)
```

---

#### `get_project_app`

Get a project app by ID
Retrieves the full details of a single app by its unique ID within the specified project. Returns the app's name, slug, app type, configuration settings, and timestamps. The app must belong to the specified project or a 404 error is returned.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.project_apps.get_project_app(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
)
```

---

#### `list_deleted_project_apps`

List soft-deleted apps in a project's trash, restorable or permanently deletable
Returns a list of all soft-deleted (trashed) apps within the specified project. These are apps that have been deleted but not yet permanently removed. Each app includes its full details including name, slug, app type, and deletion timestamp. Trashed apps can be restored using the restore endpoint or permanently deleted using the permanent delete endpoint.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `page` | `str` | No |
| `page_size` | `str` | No |
| `lite` | `str` | No |
| `sort` | `str` | No |
| `search` | `str` | No |
| `name` | `str` | No |
| `slug` | `str` | No |
| `app_type` | `str` | No |
| `is_active` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.project_apps.list_deleted_project_apps(
    organization_id="uuid-organization",
    project_id="uuid-project",
    page=1,
)
```

---

#### `list_project_apps`

List a project's apps
Lists the project's apps, such as website, email, forms, knowledge base, chat, CRM, developer docs and socials, each with its ID, name, slug, type and configuration. The app ID addresses every app-level operation. Trashed apps are not listed.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `page` | `str` | No |
| `page_size` | `str` | No |
| `lite` | `str` | No |
| `sort` | `str` | No |
| `search` | `str` | No |
| `name` | `str` | No |
| `slug` | `str` | No |
| `app_type` | `str` | No |
| `is_active` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.project_apps.list_project_apps(
    organization_id="uuid-organization",
    project_id="uuid-project",
    page=1,
)
```


---

### Project Branding

`gc.project_branding`

#### `get_project_branding`

Get a branding profile
Returns one branding profile: its name, theme colours, fonts, logo URLs, favicon and other styling, with each resolved value marked derived or chosen.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `branding_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.project_branding.get_project_branding(
    organization_id="uuid-organization",
    project_id="uuid-project",
    branding_id="uuid-branding",
)
```

---

#### `list_project_brandings`

List branding profiles
Returns a page of the project's named branding profiles (such as 'Website Brand'), each with its id, name, colours, fonts, logo URLs, favicon and other styling.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `page` | `str` | No |
| `page_size` | `str` | No |
| `lite` | `str` | No |
| `sort` | `str` | No |
| `search` | `str` | No |
| `name` | `str` | No |
| `created_by` | `str` | No |
| `created_at` | `str` | No |
| `updated_at` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.project_branding.list_project_brandings(
    organization_id="uuid-organization",
    project_id="uuid-project",
    page=1,
)
```


---

### Project Domains

`gc.project_domains`

#### `get_domain_verification_instructions`

Get a domain's DNS records, checked
Returns every DNS record the owner adds at their DNS host for a custom domain: an A record to Giant Context for the domain and, for a bare domain, its www, and the CNAME that lets the HTTPS certificate be issued. Each is looked up in public DNS and marked ok, missing, wrong or unknown, and records at the host that block verification are named, such as an IPv6 record, an old TXT on the certificate name, Cloudflare's proxy or GoDaddy's Parked record. dnsHost names the company hosting the DNS when its nameservers match one Giant Context has a guide for. oneClick, when the host supports Domain Connect, is a link where the owner approves the records instead of copying them. The domain cannot be verified or serve content until its records are in place.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `domain_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.project_domains.get_domain_verification_instructions(
    organization_id="uuid-organization",
    project_id="uuid-project",
    domain_id="uuid-domain",
)
```

---

#### `list_project_domains`

List project domains
Returns every domain across the project's apps, generated and custom, grouped by app with generated and primary ones first. Each has its hostname, verificationStatus (pending_dns, verifying_dns, provisioning_cert, provisioning_map, active, failed or null), whether it is primary, and its app's name and slug.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `page` | `str` | No |
| `page_size` | `str` | No |
| `lite` | `str` | No |
| `sort` | `str` | No |
| `search` | `str` | No |
| `app_id` | `str` | No |
| `app_type` | `str` | No |
| `hostname` | `str` | No |
| `is_generated` | `str` | No |
| `is_primary` | `str` | No |
| `is_verified` | `str` | No |
| `verification_status` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.project_domains.list_project_domains(
    organization_id="uuid-organization",
    project_id="uuid-project",
    page=1,
)
```


---

### Project Files

`gc.project_files`

#### `fix_file_conflict`

Fix a conflict's files to one answer
Settles a conflict by the claim given as right. Only the words of each file that give another answer are rewritten, in its own voice and format: a text file or Word document is edited in place, formatting kept, and a PDF's extracted words are corrected while its pages keep the old ones. A copy of each changed file goes to the trash first, so restoring it undoes the fix. Each changed file is read again, and the conflict goes once none disagrees. A file whose words cannot be found in one place is not changed. Published pages and ready drafts giving another answer have their words corrected in an edit draft, or in the ready draft they are in, with other languages translated again; nothing reaches the site until the draft is accepted. A page whose words cannot be found, or whose save refuses the change, is left as it is and named.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `conflict_id` | `str` | Yes |
| `data` | `dict` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.project_files.fix_file_conflict(
    organization_id="uuid-organization",
    project_id="uuid-project",
    conflict_id="uuid-conflict",
    data={...},
)
```

---

#### `restore_file_trash_item`

Restore an item from the file trash
Restores a file from the file trash, rebuilt from the snapshot taken when it was deleted.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `item_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.project_files.restore_file_trash_item(
    organization_id="uuid-organization",
    project_id="uuid-project",
    item_id="uuid-item",
)
```

---

#### `list_file_references`

List places where a file is referenced
Lists everything in the project that uses this file: pages, posts, headers, footers, sidebars, dialogs, forms, emails, drafts, branding and more. It shows what deleting or replacing the file would affect.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `file_id` | `str` | Yes |
| `page` | `str` | No |
| `page_size` | `str` | No |
| `lite` | `str` | No |
| `sort` | `str` | No |
| `search` | `str` | No |
| `type` | `str` | No |
| `id` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.project_files.list_file_references(
    organization_id="uuid-organization",
    project_id="uuid-project",
    file_id="uuid-file",
    page=1,
)
```

---

#### `replace_file_content`

Replace a file's content
Replaces a file's content with new text, or with new bytes of its own type up to 20 MB: an image, video, recording, PDF, Word or Excel file. A video or recording takes any container of its medium, such as an MP4 for a compressed webm, and the file takes the new type. The file keeps its ID and every reference, and its address moves so no cache serves the old bytes. The old bytes and their embeddings are deleted, the new content is processed as an upload is (dimensions, variants, alt text, title and caption; a transcript; a document's text), and published pages printing the file rebuild.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `file_id` | `str` | Yes |
| `data` | `dict` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.project_files.replace_file_content(
    organization_id="uuid-organization",
    project_id="uuid-project",
    file_id="uuid-file",
    data={...},
)
```

---

#### `save_files_from_urls`

Save files from urls
Saves 1 to 50 files from public https urls, fetched by the server: images, PDF, SVG and video up to 25 MB, at most 3 redirects, public internet addresses only. A transform resizes or converts an image; a url saved before answers its earlier file. Results come in order, each a file or its own error.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `data` | `dict` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.project_files.save_files_from_urls(
    organization_id="uuid-organization",
    project_id="uuid-project",
    data={...},
)
```

---

#### `permanent_delete_file_trash_item`

Permanently delete a file trash item
Permanently deletes one file from the file trash, with its object in cloud storage. Nothing brings it back, and anything still pointing at the file, such as a page's image, is left referencing something that no longer exists.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `item_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.project_files.permanent_delete_file_trash_item(
    organization_id="uuid-organization",
    project_id="uuid-project",
    item_id="uuid-item",
)
```

---

#### `open_file`

Read a file's content inline
Returns a file's content inline. Text files (Markdown, CSV, JSON, YAML, plain text, HTML, CSS, JS, XML, SVG) come as a string in content, and images (PNG, JPG, GIF, WebP) as base64 in base64Content. Files over 10 MB and other types return 404.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `file_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.project_files.open_file(
    organization_id="uuid-organization",
    project_id="uuid-project",
    file_id="uuid-file",
)
```

---

#### `empty_file_trash`

Empty the file trash
Permanently deletes every file in the file trash, with their objects in cloud storage, including items someone else trashed and may have meant to restore. An age in days limits it to entries older than that. Returns the count of files deleted.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `data` | `dict` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.project_files.empty_file_trash(
    organization_id="uuid-organization",
    project_id="uuid-project",
    data={...},
)
```

---

#### `list_file_conflicts`

List where the documents disagree
Lists each fact the project's uploaded documents state more than one way, newest first, with a sentence saying what they disagree on. Each conflict holds its claims, each with the documents stating it, when each was last edited and what each says. The claim of the document edited last is in force: every generator reads it as true until the conflict is fixed or a document is deleted or edited. This lists conflicts and changes nothing.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `page` | `str` | No |
| `page_size` | `str` | No |
| `lite` | `str` | No |
| `sort` | `str` | No |
| `search` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.project_files.list_file_conflicts(
    organization_id="uuid-organization",
    project_id="uuid-project",
    page=1,
)
```

---

#### `get_file`

Get a file's metadata
Returns one file's metadata, not its content: filename, MIME type, size, dimensions, storage URL, alt text and caption.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `file_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.project_files.get_file(
    organization_id="uuid-organization",
    project_id="uuid-project",
    file_id="uuid-file",
)
```

---

#### `delete_file`

Delete a file
Soft-deletes a file from the project file manager by moving it to the file trash. The file can be restored from trash before it is permanently deleted. Also removes the file from cloud storage if permanently deleted later.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `file_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.project_files.delete_file(
    organization_id="uuid-organization",
    project_id="uuid-project",
    file_id="uuid-file",
)
```

---

#### `update_file`

Update a file's metadata or privacy
Changes an uploaded file's title, alt text, caption or privacy. Only the fields sent change. A change of privacy moves the file's bytes to the project's other bucket, and how the AI uses the file follows it. Making a file private answers 409 FILE_IN_USE while anything prints it, and 409 FILE_PROCESSING while the file is still being processed: a video or audio file being compressed, or any file whose processing run has not finished. A copy a browser or cache already holds can outlive a change to private.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `file_id` | `str` | Yes |
| `data` | `dict` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.project_files.update_file(
    organization_id="uuid-organization",
    project_id="uuid-project",
    file_id="uuid-file",
    data={...},
)
```

---

#### `search_files`

Search files by meaning
Searches project files by meaning and returns the matching files ranked by relevance: id, filename, MIME type and URL, each with the snippet that matched. Each result is a file rather than a passage.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `page` | `str` | No |
| `page_size` | `str` | No |
| `lite` | `str` | No |
| `sort` | `str` | No |
| `search` | `str` | No |
| `mime_type` | `str` | No |
| `similarity` | `str` | No |
| `filename` | `str` | No |
| `query` | `str` | Yes |
| `limit` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.project_files.search_files(
    organization_id="uuid-organization",
    project_id="uuid-project",
    page=1,
    query="search term",
)
```

---

#### `list_file_trash`

List the file trash
Lists the files in the project's file trash, newest first, each with its original metadata and when it was trashed. Items stay until they are restored or purged.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `page` | `str` | No |
| `page_size` | `str` | No |
| `lite` | `str` | No |
| `sort` | `str` | No |
| `search` | `str` | No |
| `mime_type` | `str` | No |
| `deleted_by` | `str` | No |
| `deleted_at` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.project_files.list_file_trash(
    organization_id="uuid-organization",
    project_id="uuid-project",
    page=1,
)
```

---

#### `save_file`

Save a file from text or image content
Saves a file to the project from text in content, or base64 binary in base64Content, up to 20 MB. Images, PDF, Word and Excel are accepted. Text is embedded for AI search and images are classified, as a console upload does. It is the complete upload path over a tool, in one call.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `data` | `dict` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.project_files.save_file(
    organization_id="uuid-organization",
    project_id="uuid-project",
    data={...},
)
```

---

#### `list_files`

List a project's files
Lists the files (images, documents, media) uploaded to the project, newest first; sort takes uploadedAt:asc, filename:asc or sizeBytes:desc. mimeType_like=image/ finds every image. inUse=false lists the files nothing uses, each deletable; inUse=true the ones in use.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `page` | `str` | No |
| `page_size` | `str` | No |
| `lite` | `str` | No |
| `sort` | `str` | No |
| `search` | `str` | No |
| `is_public` | `str` | No |
| `mime_type` | `str` | No |
| `in_use` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.project_files.list_files(
    organization_id="uuid-organization",
    project_id="uuid-project",
    page=1,
)
```


---

### Project Foundation

`gc.project_foundation`

#### `unlink_project_foundation`

Remove a document from a foundation tenet
Removes one document from a tenet, leaving the tenet's other documents and the file itself. A tenet left with none is not written. Removing a document that is not listed is not an error.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `item` | `str` | Yes |
| `file_id` | `str` | Yes |

```python
result = await gc.project_foundation.unlink_project_foundation(
    organization_id="uuid-organization",
    project_id="uuid-project",
    item="value",
    file_id="uuid-file",
)
```

---

#### `link_project_foundation`

List a document under a foundation tenet
Lists one of the project's documents under a tenet, beside any already there. A tenet holds any number of documents and a document can sit under several tenets; listing one twice changes nothing. It must be a PDF, Word or Markdown file. A listed document is in use, so it cannot be moved to the trash until it is removed from every tenet. With keep, a document the platform drafted becomes the person's own, and Mind reads it as their word.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `item` | `str` | Yes |
| `data` | `dict` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.project_foundation.link_project_foundation(
    organization_id="uuid-organization",
    project_id="uuid-project",
    item="value",
    data={...},
)
```

---

#### `get_project_foundation`

Read a project's foundation
Returns the eight tenets a project's marketing stands on (mission, vision, philosophy, audience, positioning, offer, voice and look) in a fixed order, each with its question and the documents the owner listed under it, words included, and the tenets with no document. The documents are the foundation; nothing else is.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.project_foundation.get_project_foundation(
    organization_id="uuid-organization",
    project_id="uuid-project",
)
```


---

### Project Legal Documents

`gc.project_legal_documents`

#### `publish_project_legal_document`

Publish a draft project legal document
Publishes a draft legal document. This cannot be undone: a published document can never be edited or deleted, because users' acceptances point at it. Every enabled locale needs non-empty content first. Earlier versions of the type stay as proof of what earlier users accepted.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `document_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.project_legal_documents.publish_project_legal_document(
    organization_id="uuid-organization",
    project_id="uuid-project",
    document_id="uuid-document",
)
```

---

#### `get_project_legal_document`

Get a project legal document by ID
Returns a single legal document version for the project, including its localized content map and publish status.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `document_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.project_legal_documents.get_project_legal_document(
    organization_id="uuid-organization",
    project_id="uuid-project",
    document_id="uuid-document",
)
```

---

#### `update_project_legal_document`

Update a draft project legal document
Updates the localized content of a draft legal document, keyed by locale code. It works only while the document is a draft: a published one is permanent and the database refuses to change it, because the records of who accepted it point at that exact row and would otherwise describe something those people never agreed to. There is no delete for these documents, so correcting a draft in place is the only way to fix a mistake before it goes live, and a published mistake is superseded by a new version rather than edited.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `document_id` | `str` | Yes |
| `data` | `dict` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.project_legal_documents.update_project_legal_document(
    organization_id="uuid-organization",
    project_id="uuid-project",
    document_id="uuid-document",
    data={...},
)
```

---

#### `list_project_legal_documents`

List project legal documents
Returns a paginated list of legal document versions for the project, including drafts and published versions across all document types (terms of service, privacy policy, acceptable use policy, cookie policy, custom).

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `page` | `str` | No |
| `page_size` | `str` | No |
| `lite` | `str` | No |
| `sort` | `str` | No |
| `type` | `str` | No |
| `status` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.project_legal_documents.list_project_legal_documents(
    organization_id="uuid-organization",
    project_id="uuid-project",
    page=1,
)
```

---

#### `create_project_legal_document`

Create a new draft project legal document
Creates a new draft legal document for the project with auto-incremented version per (project, type). type is one of tos, privacy, aup, cookie or custom. Content is a record keyed by locale code, and every locale the project has enabled must hold non-empty content before the document can be published. A published legal document can never be edited or deleted, because the record of who accepted it points at that exact row.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `data` | `dict` | Yes |

```python
result = await gc.project_legal_documents.create_project_legal_document(
    organization_id="uuid-organization",
    project_id="uuid-project",
    data={...},
)
```


---

### Project Members

`gc.project_members`

#### `get_project_member`

Get a project member by ID
Retrieves the full details of a single project member by their membership ID, including their user profile information, assigned role, and membership metadata.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `member_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.project_members.get_project_member(
    organization_id="uuid-organization",
    project_id="uuid-project",
    member_id="uuid-member",
)
```

---

#### `list_project_members`

List project members
Lists the users who are members of the project, with their profile and role.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `page` | `str` | No |
| `page_size` | `str` | No |
| `lite` | `str` | No |
| `sort` | `str` | No |
| `search` | `str` | No |
| `role` | `str` | No |
| `title` | `str` | No |
| `user_id` | `str` | No |
| `joined_at` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.project_members.list_project_members(
    organization_id="uuid-organization",
    project_id="uuid-project",
    page=1,
)
```


---

### Project Redirects

`gc.project_redirects`

#### `get_project_redirect`

Get a project redirect
Returns one of the project's URL redirects by id, with its fromPath, toPath, status and source.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `redirect_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.project_redirects.get_project_redirect(
    organization_id="uuid-organization",
    project_id="uuid-project",
    redirect_id="uuid-redirect",
)
```

---

#### `list_project_redirects`

List project redirects
Returns a paginated list of the project's URL redirects, which every host of the project answers. Each maps an old path (fromPath) to the current path (toPath) with a status (301 or 308) and a source: auto (recorded when a page, post, article or doc changed slug) or manual (added by hand).

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `page` | `str` | No |
| `page_size` | `str` | No |
| `lite` | `str` | No |
| `sort` | `str` | No |
| `search` | `str` | No |
| `source` | `str` | No |
| `status` | `str` | No |
| `created_at` | `str` | No |
| `updated_at` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.project_redirects.list_project_redirects(
    organization_id="uuid-organization",
    project_id="uuid-project",
    page=1,
)
```


---

### Project Trash

`gc.project_trash`

#### `restore_project_trash_batch`

Restore a trash batch
Restores every project trash entry that shares a batch ID. Every file removed in one bulk delete shares one batch.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `batch_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.project_trash.restore_project_trash_batch(
    organization_id="uuid-organization",
    project_id="uuid-project",
    batch_id="uuid-batch",
)
```

---

#### `restore_project_trash_item`

Restore a project trash item
Restores one item from the project trash to where it was, and returns its entity type, entity ID and app ID.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `trash_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.project_trash.restore_project_trash_item(
    organization_id="uuid-organization",
    project_id="uuid-project",
    trash_id="uuid-trash",
)
```

---

#### `get_project_trash_item`

Get a project trash item
Returns one item in the project trash: its entity type, entity ID, name, when it was deleted, and the stored snapshot of its data.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `trash_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.project_trash.get_project_trash_item(
    organization_id="uuid-organization",
    project_id="uuid-project",
    trash_id="uuid-trash",
)
```

---

#### `permanent_delete_project_trash_item`

Permanently delete a project trash item
Permanently deletes one item from the project trash, and for a file item its stored file too. This cannot be undone.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `trash_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.project_trash.permanent_delete_project_trash_item(
    organization_id="uuid-organization",
    project_id="uuid-project",
    trash_id="uuid-trash",
)
```

---

#### `list_project_trash`

List the project trash
Lists everything deleted across the project, such as pages, posts, files and forms, with each item's metadata, when it was deleted and who deleted it. This is the project trash, separate from the file trash.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `page` | `str` | No |
| `page_size` | `str` | No |
| `lite` | `str` | No |
| `sort` | `str` | No |
| `search` | `str` | No |
| `entity_type` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.project_trash.list_project_trash(
    organization_id="uuid-organization",
    project_id="uuid-project",
    page=1,
)
```

---

#### `empty_project_trash`

Empty the project trash
Permanently deletes every item in the project trash, including items other people trashed and may mean to restore, and the stored files of file items. This cannot be undone. Only someone who may manage the project empties it. Returns how many items were deleted.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.project_trash.empty_project_trash(
    organization_id="uuid-organization",
    project_id="uuid-project",
)
```


---

### Project Vars

`gc.project_vars`

#### `get_project_var`

Read a variable
Returns a single variable by id. Values are public — they render into pages anyone can load.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `var_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.project_vars.get_project_var(
    organization_id="uuid-organization",
    project_id="uuid-project",
    var_id="uuid-var",
)
```

---

#### `update_project_var`

Change a variable
Replaces a variable's value, and its type when given; a value that does not fit its type is refused with 400. Every published page that prints the variable is rebuilt with the new value. The name itself is not editable — renaming would break the pages printing the old name without telling anyone. Values are public: they render into pages anyone can load, so they must never hold credentials, and a request to remember a credential should be refused rather than stored here.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `var_id` | `str` | Yes |
| `data` | `dict` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.project_vars.update_project_var(
    organization_id="uuid-organization",
    project_id="uuid-project",
    var_id="uuid-var",
    data={...},
)
```

---

#### `delete_project_var`

Remove a variable
Moves a variable to the project trash, where restoreProjectTrashItem puts it back. One a published page still prints cannot be deleted: the request is refused with 409 and the message names every page, article or doc that prints it, so it can be removed from them first. This is the same protection a file in use already has.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `var_id` | `str` | Yes |

```python
result = await gc.project_vars.delete_project_var(
    organization_id="uuid-organization",
    project_id="uuid-project",
    var_id="uuid-var",
)
```

---

#### `list_project_vars`

List a project's variables
Returns every variable defined for the project, each with its type. They are the rows of the project-wide collection `vars`, printed from content as {{ vars.name }} and resolved when a page compiles, so that a value lives in one place rather than being copied into each page that needs it. All values are public.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `page` | `str` | No |
| `page_size` | `str` | No |
| `lite` | `str` | No |
| `sort` | `str` | No |
| `search` | `str` | No |
| `name` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.project_vars.list_project_vars(
    organization_id="uuid-organization",
    project_id="uuid-project",
    page=1,
)
```

---

#### `create_project_var`

Define a variable
Creates a variable every page, email and section can print as {{ vars.name }}, typed text unless given another type; a value that does not fit its type is refused with 400. Values are public — they render into pages anyone can load — so they must never hold credentials: an API key, password, token or private URL stored here is published. If you were asked to remember a credential, refuse and say this is not a secret store. A name may be defined once per project.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `data` | `dict` | Yes |

```python
result = await gc.project_vars.create_project_var(
    organization_id="uuid-organization",
    project_id="uuid-project",
    data={...},
)
```


---

### Project Well-Known Files

`gc.project_well_known_files`

#### `get_project_well_known_file`

Get a project well-known file
Returns one of the files the project's hosts answer at /.well-known/<name>, by id, with its name, the text served and the type it is served as.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `well_known_file_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.project_well_known_files.get_project_well_known_file(
    organization_id="uuid-organization",
    project_id="uuid-project",
    well_known_file_id="uuid-well_known_file",
)
```

---

#### `list_project_well_known_files`

List project well-known files
Returns a paginated list of the files every host of the project answers at /.well-known/<name>, which is how a service such as the MCP registry, Apple, Android or Bluesky checks that a domain belongs to the project. Each carries its name, the text served and the type it is served as.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `page` | `str` | No |
| `page_size` | `str` | No |
| `lite` | `str` | No |
| `sort` | `str` | No |
| `search` | `str` | No |
| `created_at` | `str` | No |
| `updated_at` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.project_well_known_files.list_project_well_known_files(
    organization_id="uuid-organization",
    project_id="uuid-project",
    page=1,
)
```


---

### Project Workflows

`gc.project_workflows`

#### `get_workflow_run`

Get a workflow run
A project run with its tasks and their steps. Each task carries its attempt, most attempts and last error; each step its attempt and duration. A waiting or running run says the steps done, expected and waited on. Its failures name each step that died, by path through its child runs, with what it was working on and its error.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `run_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.project_workflows.get_workflow_run(
    organization_id="uuid-organization",
    project_id="uuid-project",
    run_id="uuid-run",
)
```

---

#### `dismiss_workflow_run`

Dismiss a workflow run
Soft-hide a run from the default list view. The run itself is preserved for audit and can still be fetched by ID or listed with includeDismissed=true.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `run_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.project_workflows.dismiss_workflow_run(
    organization_id="uuid-organization",
    project_id="uuid-project",
    run_id="uuid-run",
)
```

---

#### `list_workflow_runs`

List workflow runs
The project's workflow runs, a page at a time: each publish, import, translation and other run, with its status (pending, running, succeeded, failed or cancelled), its error, its task counts and, while it waits or runs, how far along it is. Dismissed runs are left out unless asked for.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `page` | `str` | No |
| `page_size` | `str` | No |
| `lite` | `str` | No |
| `sort` | `str` | No |
| `search` | `str` | No |
| `status` | `str` | No |
| `type` | `str` | No |
| `created_at` | `str` | No |
| `started_at` | `str` | No |
| `completed_at` | `str` | No |
| `include_dismissed` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.project_workflows.list_workflow_runs(
    organization_id="uuid-organization",
    project_id="uuid-project",
    page=1,
)
```

---

#### `create_workflow_run`

Start a workflow run
Starts a run of a workflow a person may start: `onboarding-migrate`, which imports a site's pages into the project's files and its look into the project's branding, `onboarding-rebuild`, which then rebuilds those pages into the project's website, or `save-link`, which saves one web page's words into the project's files as context Mind reads. A rebuilt page whose address the website already holds waits as a draft over it or is left as it is, never replaced. Into a website that already holds content of its own, the look is taken and what is new published only when the input asks. A type that is not one of those is refused.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `data` | `dict` | Yes |

```python
result = await gc.project_workflows.create_workflow_run(
    organization_id="uuid-organization",
    project_id="uuid-project",
    data={...},
)
```

---

#### `dismiss_finished_workflow_runs`

Dismiss every finished workflow run
Soft-hides every succeeded, failed or cancelled run of the project from the default list view, and answers how many. Runs still pending or running stay. Each run is preserved for audit and can still be fetched by ID or listed with includeDismissed=true.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.project_workflows.dismiss_finished_workflow_runs(
    organization_id="uuid-organization",
    project_id="uuid-project",
)
```


---

### Projects

`gc.projects`

#### `clean_up_mind`

Apply Mind cleanup to finished work
Archives every finished idea, plan and draft in the project, applying its Mind cleanup setting to work that finished before the setting was on. Nothing is deleted and each row can be unarchived. Returns how many were archived. Does nothing when mindCleanup is 'off'.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.projects.clean_up_mind(
    organization_id="uuid-organization",
    project_id="uuid-project",
)
```

---

#### `get_project_by_slug`

Get a project by slug
Returns one project in the organization by its slug: the same object a lookup by ID returns, with name, slug, description, settings and timestamps.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_slug` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.projects.get_project_by_slug(
    organization_id="uuid-organization",
    project_slug="my-project",
)
```

---

#### `search_sources`

Search project knowledge
Semantic search across all project knowledge — files, pages, posts, KB articles, developer docs, SDK methods, emails, and private CRM data. Returns the most relevant text chunks, ranked by meaning and matching words together, with sourceType and sourceId citations.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `page` | `str` | No |
| `page_size` | `str` | No |
| `lite` | `str` | No |
| `sort` | `str` | No |
| `search` | `str` | No |
| `source_type` | `str` | No |
| `source_id` | `str` | No |
| `similarity` | `str` | No |
| `query` | `str` | Yes |
| `limit` | `str` | No |
| `source_types` | `list[str]` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.projects.search_sources(
    organization_id="uuid-organization",
    project_id="uuid-project",
    page=1,
    query="search term",
)
```

---

#### `list_project_urls`

List published content paths
Returns the resolved relative URL of every published document across the project's apps (pages, posts, articles and more), with its name, path, the host it is read at, type and SEO metadata, for building links, menus and navigation. A knowledge base or developer portal on its own domain has its own host, and its paths start at `/` there.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `page` | `str` | No |
| `page_size` | `str` | No |
| `lite` | `str` | No |
| `sort` | `str` | No |
| `search` | `str` | No |
| `app` | `str` | No |
| `type` | `str` | No |
| `id` | `str` | No |
| `path` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.projects.list_project_urls(
    organization_id="uuid-organization",
    project_id="uuid-project",
    page=1,
)
```

---

#### `get_project`

Get a project
Returns one project in the organization: its name, slug, description, settings and timestamps. A project in another organization is a 404.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.projects.get_project(
    organization_id="uuid-organization",
    project_id="uuid-project",
)
```

---

#### `list_projects`

List projects
Lists the organization's projects, which hold its apps, brandings and domains. Each has its ID, name, slug, description and timestamps, and canAddFiles, whether the caller may add files to it.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `page` | `str` | No |
| `page_size` | `str` | No |
| `lite` | `str` | No |
| `sort` | `str` | No |
| `search` | `str` | No |
| `name` | `str` | No |
| `slug` | `str` | No |
| `created_at` | `str` | No |
| `updated_at` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.projects.list_projects(
    organization_id="uuid-organization",
    page=1,
)
```


---

### Socials

`gc.socials`

#### `forget_social_engagement_account`

Forget a stranger's social account
For a person who asks to be forgotten by a social app's connected accounts. Every reply, mention, like, repost, quote and follow that this app recorded from the account loses the account's profile and the post it sent, and an idea made from one of its replies or mentions loses its handle and its words. The events themselves stay, so engagement counts do not change. Nothing is asked of the platform, and what the account posted there stays there.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `data` | `dict` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.socials.forget_social_engagement_account(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    data={...},
)
```

---

#### `publish_social_post`

Publish a social post
Sends a post to each enabled destination. Each gets an outcome: published with a permalink, refused, unavailable, or indeterminate when no answer came. An indeterminate one must not be retried blindly: a retry can publish twice, as no platform takes an idempotency key. publishTargetIds retries only those; a published one is not re-sent.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `post_id` | `str` | Yes |
| `data` | `dict` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.socials.publish_social_post(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    post_id="uuid-post",
    data={...},
)
```

---

#### `draft_social_post`

Draft a social post from a brief
Writes one post from a paragraph and fits a variant to every chosen destination, each inside that platform's declared limit. Creating never publishes. Refuses with 422 a send time when a destination's text, pictures or link would break that platform's limit, naming the destination; a draft with no send time is saved as it is.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `data` | `dict` | Yes |

```python
result = await gc.socials.draft_social_post(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    data={...},
)
```

---

#### `replace_social_publish_target_credentials`

Replace a publish target's credential
Replaces a destination's whole credential with the fields given, after the platform accepts them; a refused credential is a 400 and the stored one stands. The stored value cannot be read back, so there is no partial edit, and rotating on the platform's side means pasting the new value here.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `target_id` | `str` | Yes |
| `data` | `dict` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.socials.replace_social_publish_target_credentials(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    target_id="uuid-target",
    data={...},
)
```

---

#### `get_social_publish_target`

Get a publish target
Returns one destination this app can post to. The sealed credential is no part of the response and no route exposes it; what is readable is whether one is present, the non-secret hint its driver declared, and when it was last used.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `target_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.socials.get_social_publish_target(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    target_id="uuid-target",
)
```

---

#### `update_social_publish_target`

Update a publish target
Renames a destination, enables or disables it, or changes its voice. It does not change the destination's credential.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `target_id` | `str` | Yes |
| `data` | `dict` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.socials.update_social_publish_target(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    target_id="uuid-target",
    data={...},
)
```

---

#### `list_social_publish_targets`

List publish targets
Returns the destinations this app can post to: a platform, a label, and whether a credential is sealed into it. A credential is write-only and never returned, so changing one means pasting it again. These are not the social links a site displays.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `page` | `str` | No |
| `page_size` | `str` | No |
| `lite` | `str` | No |
| `sort` | `str` | No |
| `search` | `str` | No |
| `platform` | `str` | No |
| `enabled` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.socials.list_social_publish_targets(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    page=1,
)
```


---

### Website

`gc.website`

#### `submit_content_to_search_engines`

Ask search engines to recrawl content
Submits a published document's URL to search engines that take instant indexing, and nudges the rest to re-read the sitemap. Publishing and editing already submit. Repeats for one URL within five minutes collapse into one. submitted: false means no public URL: a draft, or no verified domain.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `data` | `dict` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.website.submit_content_to_search_engines(
    organization_id="uuid-organization",
    project_id="uuid-project",
    data={...},
)
```

---

#### `get_website_blog_page`

Get the one seeded blog archive page
Returns the site's blog archive page in the envelope every canvas document answers: `html` (its markup, a data-gc-id on every element and each word written as `{{ 'key' | t }}`) and `locales` (every word in every language), its ids, name, draft and timestamps, its page fields (its own layout, header and footer ids, slug, title, status, publish dates, SEO, listing, excerpt, tags, featured image, background and viewer sign-in), and what only its type has in `properties`. Beside it, by reference (contentType, id and name): the layout, header, footer and sidebar it is published inside, the forms and dialogs its markup names, and the collections it reads (fields and count). `style` is the site's theme.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `draft_id` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.website.get_website_blog_page(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
)
```

---

#### `update_website_blog_page_meta`

Update the website blog archive page's title, slug, SEO, excerpt, tags, images and shell
Updates the page fields of the website blog archive page, which every page type takes under the same names: title, slug, SEO title, description, image and noindex, excerpt, tags, featured image, background colour, and the layout, header and footer it renders inside. Only the fields you send are changed. Title, excerpt and the SEO title and description each take one string or a locale-keyed map. featuredImageUrl and seo.image take a file reference (file:{uuid}), which keeps the file recorded as in use. Its slug is the path every post sits under: a new one moves the archive and every post to it, takes the old addresses down and publishes the site again. Cannot change its content, status or who can read it.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `data` | `dict` | Yes |
| `draft_id` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.website.update_website_blog_page_meta(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    data={...},
)
```

---

#### `get_website_consent_settings`

Get a site's cookie consent settings
Returns the site's cookie consent settings: banner text, consent categories, policy links and GDPR/CCPA options.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.website.get_website_consent_settings(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
)
```

---

#### `get_website_dialog`

Get one dialog with its markup and copy
Returns one dialog by ID in the envelope every canvas document answers: `html` (its markup, a data-gc-id on every element and each word written as `{{ 'key' | t }}`) and `locales` (every word in every language), its ids, name, draft and timestamps. Beside it, by reference (contentType, id and name): the forms and dialogs its markup names and the collections it reads (fields and count). `style` is the site's theme.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `dialog_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.website.get_website_dialog(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    dialog_id="uuid-dialog",
)
```

---

#### `delete_website_dialog`

Delete dialog
Moves a website dialog to the project trash. It stops being served at once and can be restored from the trash afterwards, so this is recoverable rather than permanent.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `dialog_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.website.delete_website_dialog(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    dialog_id="uuid-dialog",
)
```

---

#### `list_website_dialogs`

List popup dialogs (modals, banners, slide-ins) in a site, A to Z by name
Returns a list of all popup dialogs configured for this website app. Dialogs are used for modals, popups, banners, and slide-ins.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `page` | `str` | No |
| `page_size` | `str` | No |
| `lite` | `str` | No |
| `sort` | `str` | No |
| `search` | `str` | No |
| `name` | `str` | No |
| `created_at` | `str` | No |
| `updated_at` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.website.list_website_dialogs(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    page=1,
)
```

---

#### `create_website_dialog`

Create a popup dialog, empty or holding its markup; nothing shows it until a link opens it
Creates a new popup dialog for this website app. A dialog does not appear on its own: it opens from a button or link pointing at 'dialog:{dialogId}', using the id this call returns. `html` and `locales` create it holding its document, written as a save writes them. The markup is Liquid in which each section is an element naming its library type in `data-gc-section`, with its settings and rows written into the markup and each word written as `{{ 'key' | t }}`; `locales` is the text behind those keys. Without them it starts empty. It holds only its content: its width, close button and position are settings of the dialog section that places it on a page, and a dialog only a link opens wears that section's default frame. A document created naming a key with no words in a language the project serves is refused, and so is one that would go live printing an undefined variable, a field its data does not have, a private file or a private collection, before anything is created; each refusal is a 400 naming what it found.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `data` | `dict` | Yes |

```python
result = await gc.website.create_website_dialog(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    data={...},
)
```

---

#### `get_website_custom_domain`

Get a site's custom domain
Returns one custom domain: hostname, verification token, and whether it is verified, generated, primary and the site's home. It carries no SSL status and no DNS records.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `domain_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.website.get_website_custom_domain(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    domain_id="uuid-domain",
)
```

---

#### `list_website_custom_domains`

List a site's custom domains
Lists a site's custom domains, each with its hostname, verification token, and whether it is verified, generated, primary and the site's home. No SSL status or DNS records are returned. The primary domain comes first unless a sort is asked for.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `page` | `str` | No |
| `page_size` | `str` | No |
| `lite` | `str` | No |
| `sort` | `str` | No |
| `search` | `str` | No |
| `is_primary` | `str` | No |
| `is_verified` | `str` | No |
| `is_generated` | `str` | No |
| `created_at` | `str` | No |
| `updated_at` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.website.list_website_custom_domains(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    page=1,
)
```

---

#### `get_website_footer`

Get one website footer with its markup and copy
Returns one website footer by ID in the envelope every canvas document answers: `html` (its markup, a data-gc-id on every element and each word written as `{{ 'key' | t }}`) and `locales` (every word in every language), its ids, name, draft and timestamps, and what only its type has in `properties`. Beside it, by reference (contentType, id and name): the forms and dialogs its markup names and the collections it reads (fields and count). `style` is the site's theme.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `footer_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.website.get_website_footer(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    footer_id="uuid-footer",
)
```

---

#### `delete_website_footer`

Delete website footer
Moves a website footer component to the project trash. It stops being served at once and can be restored from the trash afterwards, so this is recoverable rather than permanent.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `footer_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.website.delete_website_footer(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    footer_id="uuid-footer",
)
```

---

#### `list_website_footers`

List a site's footers A to Z by name, each with its markup unless lite
Returns a list of all footer components for this website app. Footers are reusable layout sections displayed at the bottom of pages.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `page` | `str` | No |
| `page_size` | `str` | No |
| `lite` | `str` | No |
| `sort` | `str` | No |
| `search` | `str` | No |
| `name` | `str` | No |
| `created_at` | `str` | No |
| `updated_at` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.website.list_website_footers(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    page=1,
)
```

---

#### `create_website_footer`

Create a reusable website footer, empty or holding its markup
Creates a new footer for this website app. A page wears the footer it names, else the site's default, else its layout's. `html` and `locales` create it holding its document, written as a save writes them. The markup is Liquid in which each section is an element naming its library type in `data-gc-section`, with its settings and rows written into the markup and each word written as `{{ 'key' | t }}`; `locales` is the text behind those keys. Without them it starts empty. A document created naming a key with no words in a language the project serves is refused, and so is one that would go live printing an undefined variable, a field its data does not have, a private file or a private collection, before anything is created; each refusal is a 400 naming what it found.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `data` | `dict` | Yes |

```python
result = await gc.website.create_website_footer(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    data={...},
)
```

---

#### `get_website_header`

Get one website header with its markup and copy
Returns one website header by ID in the envelope every canvas document answers: `html` (its markup, a data-gc-id on every element and each word written as `{{ 'key' | t }}`) and `locales` (every word in every language), its ids, name, draft and timestamps, and what only its type has in `properties`. Beside it, by reference (contentType, id and name): the forms and dialogs its markup names and the collections it reads (fields and count). `style` is the site's theme.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `header_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.website.get_website_header(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    header_id="uuid-header",
)
```

---

#### `delete_website_header`

Delete website header
Moves a website header component to the project trash. It stops being served at once and can be restored from the trash afterwards, so this is recoverable rather than permanent.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `header_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.website.delete_website_header(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    header_id="uuid-header",
)
```

---

#### `list_website_headers`

List a site's headers A to Z by name, each with its markup unless lite
Returns a list of all header components for this website app. Headers are reusable navigation/branding sections displayed at the top of pages.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `page` | `str` | No |
| `page_size` | `str` | No |
| `lite` | `str` | No |
| `sort` | `str` | No |
| `search` | `str` | No |
| `name` | `str` | No |
| `created_at` | `str` | No |
| `updated_at` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.website.list_website_headers(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    page=1,
)
```

---

#### `create_website_header`

Create a reusable website header, empty or holding its markup
Creates a new header for this website app. A page wears the header it names, else the site's default, else its layout's. `html` and `locales` create it holding its document, written as a save writes them. The markup is Liquid in which each section is an element naming its library type in `data-gc-section`, with its settings and rows written into the markup and each word written as `{{ 'key' | t }}`; `locales` is the text behind those keys. Without them it starts empty. A document created naming a key with no words in a language the project serves is refused, and so is one that would go live printing an undefined variable, a field its data does not have, a private file or a private collection, before anything is created; each refusal is a 400 naming what it found.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `data` | `dict` | Yes |

```python
result = await gc.website.create_website_header(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    data={...},
)
```

---

#### `get_website_landing`

Get the one seeded page at the site root
Returns the page at the site root in the envelope every canvas document answers: `html` (its markup, a data-gc-id on every element and each word written as `{{ 'key' | t }}`) and `locales` (every word in every language), its ids, name, draft and timestamps, its page fields (its own layout, header and footer ids, slug, title, status, publish dates, SEO, listing, excerpt, tags, featured image, background and viewer sign-in), and what only its type has in `properties`. Beside it, by reference (contentType, id and name): the layout, header, footer and sidebar it is published inside, the forms and dialogs its markup names, and the collections it reads (fields and count). `style` is the site's theme.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `draft_id` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.website.get_website_landing(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
)
```

---

#### `update_website_landing_meta`

Update the website landing page's title, SEO, excerpt, tags, images and shell
Updates the page fields of the website landing page, which every page type takes under the same names: title, slug, SEO title, description, image and noindex, excerpt, tags, featured image, background colour, and the layout, header and footer it renders inside. Only the fields you send are changed. Title, excerpt and the SEO title and description each take one string or a locale-keyed map. featuredImageUrl and seo.image take a file reference (file:{uuid}), which keeps the file recorded as in use. Its slug is its address and cannot change, though sending the slug it has is accepted. Cannot change its content, status or who can read it.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `data` | `dict` | Yes |
| `draft_id` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.website.update_website_landing_meta(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    data={...},
)
```

---

#### `get_website_layout`

Get one layout with its markup and copy
Returns one layout by ID in the envelope every canvas document answers: `html` (its markup, a data-gc-id on every element and each word written as `{{ 'key' | t }}`) and `locales` (every word in every language), its ids, name, draft and timestamps, and what only its type has in `properties`. Beside it, by reference (contentType, id and name): the forms and dialogs its markup names and the collections it reads (fields and count). `style` is the site's theme.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `layout_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.website.get_website_layout(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    layout_id="uuid-layout",
)
```

---

#### `delete_website_layout`

Delete website layout
Moves a website page layout to the project trash. It stops being served at once and can be restored from the trash afterwards, so this is recoverable rather than permanent.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `layout_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.website.delete_website_layout(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    layout_id="uuid-layout",
)
```

---

#### `list_website_layouts`

List page layouts available when creating a page, A to Z by name
Returns a list of all page layouts for this website app. Layouts are the reusable frames pages and posts share.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `page` | `str` | No |
| `page_size` | `str` | No |
| `lite` | `str` | No |
| `sort` | `str` | No |
| `search` | `str` | No |
| `name` | `str` | No |
| `created_at` | `str` | No |
| `updated_at` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.website.list_website_layouts(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    page=1,
)
```

---

#### `create_website_layout`

Create a layout, empty or holding its markup; pages set layoutId to wear it
Creates a new page layout for this website app: the frame pages and posts share, applied by setting layoutId on the page or post. `html` and `locales` create it holding its document, written as a save writes them. The markup is Liquid in which each section is an element naming its library type in `data-gc-section`, with its settings and rows written into the markup and each word written as `{{ 'key' | t }}`; `locales` is the text behind those keys. Without them it starts empty, unless `forItems` starts it as a layout a collection's items are published through. A document created naming a key with no words in a language the project serves is refused, and so is one that would go live printing an undefined variable, a field its data does not have, a private file or a private collection, before anything is created; each refusal is a 400 naming what it found.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `data` | `dict` | Yes |

```python
result = await gc.website.create_website_layout(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    data={...},
)
```

---

#### `get_website_not_found_page`

Get the one seeded not found page
Returns the site's not found page in the envelope every canvas document answers: `html` (its markup, a data-gc-id on every element and each word written as `{{ 'key' | t }}`) and `locales` (every word in every language), its ids, name, draft and timestamps, its page fields (its own layout, header and footer ids, slug, title, status, publish dates, SEO, listing, excerpt, tags, featured image, background and viewer sign-in), and what only its type has in `properties`. Beside it, by reference (contentType, id and name): the layout, header, footer and sidebar it is published inside, the forms and dialogs its markup names, and the collections it reads (fields and count). `style` is the site's theme.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `draft_id` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.website.get_website_not_found_page(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
)
```

---

#### `update_website_not_found_page_meta`

Update the website not-found page's title, SEO, excerpt, tags, images and shell
Updates the page fields of the website not-found page, which every page type takes under the same names: title, slug, SEO title, description, image and noindex, excerpt, tags, featured image, background colour, and the layout, header and footer it renders inside. Only the fields you send are changed. Title, excerpt and the SEO title and description each take one string or a locale-keyed map. featuredImageUrl and seo.image take a file reference (file:{uuid}), which keeps the file recorded as in use. Its slug is its address and cannot change, though sending the slug it has is accepted. Cannot change its content, status or who can read it.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `data` | `dict` | Yes |
| `draft_id` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.website.update_website_not_found_page_meta(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    data={...},
)
```

---

#### `get_website_page`

Get one page with its markup, copy, page fields and shell
Returns one website page by ID in the envelope every canvas document answers: `html` (its markup, a data-gc-id on every element and each word written as `{{ 'key' | t }}`) and `locales` (every word in every language), its ids, name, draft and timestamps, its page fields (its own layout, header and footer ids, slug, title, status, publish dates, SEO, listing, excerpt, tags, featured image, background and viewer sign-in), and what only its type has in `properties` (its author and publish date). Beside it, by reference (contentType, id and name): the layout, header, footer and sidebar it is published inside, the forms and dialogs its markup names, and the collections it reads (fields and count). `style` is the site's theme.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `page_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.website.get_website_page(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    page_id="uuid-page",
)
```

---

#### `delete_website_page`

Delete website page
Soft-deletes a website page by moving it to the project trash. Can be restored from trash later.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `page_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.website.delete_website_page(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    page_id="uuid-page",
)
```

---

#### `update_website_page_meta`

Update a website page's title, slug, SEO, excerpt, tags, images and shell
Updates the page fields of a website page, which every page type takes under the same names: title, slug, SEO title, description, image and noindex, excerpt, tags, featured image, background colour, and the layout, header and footer it renders inside. Only the fields you send are changed. Title, excerpt and the SEO title and description each take one string or a locale-keyed map. featuredImageUrl and seo.image take a file reference (file:{uuid}), which keeps the file recorded as in use. A published page whose slug changes keeps a redirect from its old address. Cannot change its content, status or who can read it.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `page_id` | `str` | Yes |
| `data` | `dict` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.website.update_website_page_meta(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    page_id="uuid-page",
    data={...},
)
```

---

#### `list_website_pages`

List a site's pages with slug, live URL and publish status, A to Z by name
Returns a list of all pages for this website app. Each page includes its title, slug, live URL, publish status, SEO metadata, and its layout, header and footer ids.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `page` | `str` | No |
| `page_size` | `str` | No |
| `lite` | `str` | No |
| `sort` | `str` | No |
| `search` | `str` | No |
| `status` | `str` | No |
| `slug` | `str` | No |
| `is_listed` | `str` | No |
| `layout_id` | `str` | No |
| `header_id` | `str` | No |
| `footer_id` | `str` | No |
| `created_at` | `str` | No |
| `updated_at` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.website.list_website_pages(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    page=1,
)
```

---

#### `create_website_page`

Create a page, empty or holding its markup; status defaults to published, live at once
Creates a new website page. name and slug are both required: name is the page title, and the slug is the URL segment, which must be unique within the app or the call fails with a 409. `html` and `locales` create it holding its document, written as a save writes them. The markup is Liquid in which each section is an element naming its library type in `data-gc-section`, with its settings and rows written into the markup and each word written as `{{ 'key' | t }}`; `locales` is the text behind those keys. Without them it starts empty. layoutId attaches a layout, which is how a page gets a header and footer. SEO metadata and header and footer references are optional. status defaults to published, so a page created without it is live at once. A document created naming a key with no words in a language the project serves is refused, and so is one that would go live printing an undefined variable, a field its data does not have, a private file or a private collection, before anything is created; each refusal is a 400 naming what it found.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `data` | `dict` | Yes |

```python
result = await gc.website.create_website_page(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    data={...},
)
```

---

#### `get_website_post`

Get one blog post with its markup, copy, page fields and shell
Returns one blog post by ID in the envelope every canvas document answers: `html` (its markup, a data-gc-id on every element and each word written as `{{ 'key' | t }}`) and `locales` (every word in every language), its ids, name, draft and timestamps, its page fields (its own layout, header and footer ids, slug, title, status, publish dates, SEO, listing, excerpt, tags, featured image, background and viewer sign-in), and what only its type has in `properties` (its author and publish date). Beside it, by reference (contentType, id and name): the layout, header, footer and sidebar it is published inside, the forms and dialogs its markup names, and the collections it reads (fields and count). `style` is the site's theme.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `post_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.website.get_website_post(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    post_id="uuid-post",
)
```

---

#### `delete_website_post`

Delete blog post
Soft-deletes a blog post by moving it to the project trash. Can be restored from trash later.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `post_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.website.delete_website_post(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    post_id="uuid-post",
)
```

---

#### `update_website_post_meta`

Update a blog post's title, slug, SEO, excerpt, tags, images and shell
Updates the page fields of a blog post, which every page type takes under the same names: title, slug, SEO title, description, image and noindex, excerpt, tags, featured image, background colour, and the layout, header and footer it renders inside, its byline and its publish date. Only the fields you send are changed. Title, excerpt and the SEO title and description each take one string or a locale-keyed map. featuredImageUrl and seo.image take a file reference (file:{uuid}), which keeps the file recorded as in use. A published post whose slug changes keeps a redirect from its old address. Cannot change its content, status or who can read it.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `post_id` | `str` | Yes |
| `data` | `dict` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.website.update_website_post_meta(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    post_id="uuid-post",
    data={...},
)
```

---

#### `list_website_posts`

List blog posts in a site, newest first, with author, tags and status
Returns a paginated list of all blog posts for this website app. Each post includes title, slug, excerpt, publish status, author, tags, and featured image.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `page` | `str` | No |
| `page_size` | `str` | No |
| `lite` | `str` | No |
| `sort` | `str` | No |
| `search` | `str` | No |
| `status` | `str` | No |
| `slug` | `str` | No |
| `is_listed` | `str` | No |
| `author_id` | `str` | No |
| `author_name` | `str` | No |
| `publish_date` | `str` | No |
| `created_at` | `str` | No |
| `updated_at` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.website.list_website_posts(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    page=1,
)
```

---

#### `create_website_post`

Create a blog post, empty or holding its markup; status defaults to draft
Creates a new blog post. name and slug are both required: name is the title, and the slug is the URL segment, which must be unique within the app or the call fails with a 409. status defaults to draft. `html` and `locales` create it holding its document, written as a save writes them. The markup is Liquid in which each section is an element naming its library type in `data-gc-section`, with its settings and rows written into the markup and each word written as `{{ 'key' | t }}`; `locales` is the text behind those keys. Without them it starts empty. featuredImageUrl takes a file reference (file:{uuid}) rather than a resolved URL, which keeps the image tracked as in-use so it cannot be deleted out from under the post, and publishDate is what the blog orders by. layoutId, headerId and footerId bind the shell the post renders inside, and omitting them inherits the app default. Excerpt, tags, author name, featured image, publish date and SEO metadata are all optional here. A document created naming a key with no words in a language the project serves is refused, and so is one that would go live printing an undefined variable, a field its data does not have, a private file or a private collection, before anything is created; each refusal is a 400 naming what it found.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `data` | `dict` | Yes |

```python
result = await gc.website.create_website_post(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    data={...},
)
```

---

#### `get_website_sidebar`

Get one sidebar with its markup and copy
Returns one sidebar by ID in the envelope every canvas document answers: `html` (its markup, a data-gc-id on every element and each word written as `{{ 'key' | t }}`) and `locales` (every word in every language), its ids, name, draft and timestamps, and what only its type has in `properties`. Beside it, by reference (contentType, id and name): the forms and dialogs its markup names and the collections it reads (fields and count). `style` is the site's theme.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `sidebar_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.website.get_website_sidebar(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    sidebar_id="uuid-sidebar",
)
```

---

#### `delete_website_sidebar`

Delete website sidebar
Moves a website sidebar component to the project trash. It stops being served at once and can be restored from the trash afterwards, so this is recoverable rather than permanent.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `sidebar_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.website.delete_website_sidebar(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    sidebar_id="uuid-sidebar",
)
```

---

#### `list_website_sidebars`

List a site's sidebars A to Z by name, each with its markup unless lite
Returns a list of all sidebar components for this website app. Sidebars are reusable layout sections displayed alongside page content.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `page` | `str` | No |
| `page_size` | `str` | No |
| `lite` | `str` | No |
| `sort` | `str` | No |
| `search` | `str` | No |
| `name` | `str` | No |
| `created_at` | `str` | No |
| `updated_at` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.website.list_website_sidebars(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    page=1,
)
```

---

#### `create_website_sidebar`

Create a reusable sidebar, empty or holding its markup
Creates a new sidebar for this website app. A sidebar is a shared component, created once and referenced rather than rebuilt per page. `html` and `locales` create it holding its document, written as a save writes them. The markup is Liquid in which each section is an element naming its library type in `data-gc-section`, with its settings and rows written into the markup and each word written as `{{ 'key' | t }}`; `locales` is the text behind those keys. Without them it starts empty. A document created naming a key with no words in a language the project serves is refused, and so is one that would go live printing an undefined variable, a field its data does not have, a private file or a private collection, before anything is created; each refusal is a 400 naming what it found.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `data` | `dict` | Yes |

```python
result = await gc.website.create_website_sidebar(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    data={...},
)
```

---

#### `get_website_sign_in_page`

Get the one seeded sign-in page
Returns the site's sign-in page in the envelope every canvas document answers: `html` (its markup, a data-gc-id on every element and each word written as `{{ 'key' | t }}`) and `locales` (every word in every language), its ids, name, draft and timestamps, its page fields (its own layout, header and footer ids, slug, title, status, publish dates, SEO, listing, excerpt, tags, featured image, background and viewer sign-in), and what only its type has in `properties`. Beside it, by reference (contentType, id and name): the layout, header, footer and sidebar it is published inside, the forms and dialogs its markup names, and the collections it reads (fields and count). `style` is the site's theme.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `draft_id` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.website.get_website_sign_in_page(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
)
```

---

#### `update_website_sign_in_page_meta`

Update the website sign-in page's title, SEO, excerpt, tags, images and shell
Updates the page fields of the website sign-in page, which every page type takes under the same names: title, slug, SEO title, description, image and noindex, excerpt, tags, featured image, background colour, and the layout, header and footer it renders inside. Only the fields you send are changed. Title, excerpt and the SEO title and description each take one string or a locale-keyed map. featuredImageUrl and seo.image take a file reference (file:{uuid}), which keeps the file recorded as in use. Its slug is its address and cannot change, though sending the slug it has is accepted. Cannot change its content, status or who can read it.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `data` | `dict` | Yes |
| `draft_id` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.website.update_website_sign_in_page_meta(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    data={...},
)
```

---

#### `list_website_tags`

List a site's tags
Lists every tag in use across the site's pages and posts.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `page` | `str` | No |
| `page_size` | `str` | No |
| `lite` | `str` | No |
| `sort` | `str` | No |
| `search` | `str` | No |
| `tag` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.website.list_website_tags(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    page=1,
)
```

---

#### `get_website_tracking_settings`

Get a site's tracking settings
Returns the site's tracking settings: its tag manager container ID, the only one there is.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.website.get_website_tracking_settings(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
)
```

---

#### `get_website_urls`

Get existing page slugs and each page's layout, to avoid duplicate slugs
Returns existing page slugs (to avoid duplicate URLs) and per-page entries with the layout each page uses (the builder's peer-usage signal for layout selection).

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.website.get_website_urls(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
)
```

---

#### `get_website_viewer_apple`

Get a site's Apple sign-in state
Returns whether this site's readers can sign in with Apple, read from Identity Platform, so a provider removed elsewhere shows as absent. Also says whether the platform has an Apple configuration to offer at all.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.website.get_website_viewer_apple(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
)
```

---

#### `get_website_viewer_auth`

Get a site's viewer sign-in settings
Returns whether viewer sign-in is on for this site and the identity tenant that holds its viewers. The tenant ID is not a secret.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.website.get_website_viewer_auth(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
)
```

---

#### `get_website_viewer_sso`

Get a site's viewer SSO providers
Returns the SAML and OIDC providers on this site's viewer tenant, read from Identity Platform, so a stored provider that no longer resolves shows as absent. No client secret is returned; Identity Platform holds it.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.website.get_website_viewer_sso(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
)
```

---

#### `remove_website_viewer`

Remove a website viewer
Deletes the viewer's account in the site's identity tenant. The person record stays, with any contact, subscriber or lead history. A session already open keeps reading until its token expires, within the hour. Re-inviting the address creates a new account.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `uid` | `str` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.website.remove_website_viewer(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    uid="value",
)
```

---

#### `list_website_viewers`

List website viewers
Lists the site's viewers: the people who can read its sign-in-only pages and posts, each linked to their CRM person. An invitation not yet followed has hasSignedIn false. lastActivityAt spans the whole project. A site with viewer sign-in off returns an empty list.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `page` | `str` | No |
| `page_size` | `str` | No |
| `lite` | `str` | No |
| `sort` | `str` | No |
| `search` | `str` | No |
| `signed_in_at` | `str` | No |
| `invited_at` | `str` | No |

**Returns:** `dict[str, Any]`

```python
result = await gc.website.list_website_viewers(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    page=1,
)
```

---

#### `invite_website_viewer`

Invite a website viewer
Creates a viewer account and emails a sign-in link that works once, for about an hour. A viewer can read every sign-in-only page on this site and nothing else. The address becomes a CRM person at once. Refused when viewer sign-in is off or the address has asked to be forgotten.

| Parameter | Type | Required |
|-----------|------|----------|
| `organization_id` | `str` | Yes |
| `project_id` | `str` | Yes |
| `app_id` | `str` | Yes |
| `data` | `dict` | Yes |

**Returns:** `dict[str, Any]`

```python
result = await gc.website.invite_website_viewer(
    organization_id="uuid-organization",
    project_id="uuid-project",
    app_id="uuid-app",
    data={...},
)
```

<!-- API_REFERENCE_END -->

## Requirements

- Python 3.11+
- [httpx](https://www.python-httpx.org/)

## License

MIT
