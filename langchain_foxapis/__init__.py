"""langchain-foxapis: FoxAPIs people and company intelligence as LangChain tools.

Three tools: enrich a person, find a work email, search the United Kingdom company register.
They call https://api.foxapis.com with your key (Authorization: Bearer). Credits are the same balance as the REST API and MCP;
the price of every call is on https://foxapis.com/pricing. Get a key with free starting credits: https://foxapis.com/trial

    from langchain_foxapis import FoxAPIsToolkit
    tools = FoxAPIsToolkit(api_key="...").get_tools()
"""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, List, Optional, Type

from langchain_core.tools import BaseTool
from pydantic import BaseModel, Field

__all__ = ["FoxAPIsToolkit", "FoxAPIsEnrichPerson", "FoxAPIsFindEmail", "FoxAPIsUKCompanySearch", "FoxAPIsError"]
__version__ = "1.0.0"
DEFAULT_BASE_URL = "https://api.foxapis.com"


class FoxAPIsError(RuntimeError):
    pass


def _call(api_key: Optional[str], base_url: str, method: str, path: str, body: Optional[dict] = None, query: Optional[dict] = None, timeout: int = 120) -> Any:
    key = api_key or os.environ.get("FOXAPIS_API_KEY")
    if not key:
        raise FoxAPIsError("Set FOXAPIS_API_KEY or pass api_key. Get a key with free starting credits: https://foxapis.com/trial")
    qs = ""
    if query:
        qs = "?" + urllib.parse.urlencode({k: str(v) for k, v in query.items() if v not in (None, "")})
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(
        base_url.rstrip("/") + path + qs,
        data=data,
        method=method,
        headers={"Authorization": "Bearer " + key, "Content-Type": "application/json", "User-Agent": "langchain-foxapis/" + __version__},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            text = r.read().decode("utf-8")
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", "replace")[:200]
        raise FoxAPIsError(f"FoxAPIs {e.code}: {detail}") from None
    try:
        return json.loads(text) if text else None
    except ValueError:
        return {"raw": text}


class _Base(BaseTool):
    api_key: Optional[str] = None
    base_url: str = DEFAULT_BASE_URL

    def _run(self, *args: Any, **kwargs: Any) -> Any:  # pragma: no cover - overridden
        raise NotImplementedError


class EnrichPersonInput(BaseModel):
    name: str = Field(description="Full name of the person")
    company: Optional[str] = Field(default=None, description="Their company, if known")
    title: Optional[str] = Field(default=None, description="Their job title, if known")
    linkedin_url: Optional[str] = Field(default=None, description="LinkedIn profile address, if known")
    domain: Optional[str] = Field(default=None, description="Company web domain, if known")


class FoxAPIsEnrichPerson(_Base):
    name: str = "foxapis_enrich_person"
    description: str = "Use when the user needs verified contact details and identity for a named person (and optionally their company, title, LinkedIn URL or domain). Returns sourced fields; light mode answers at once."
    args_schema: Type[BaseModel] = EnrichPersonInput

    def _run(self, name: str, company: Optional[str] = None, title: Optional[str] = None, linkedin_url: Optional[str] = None, domain: Optional[str] = None, **_: Any) -> Any:
        body = {k: v for k, v in {"name": name, "company": company, "title": title, "linkedin_url": linkedin_url, "domain": domain, "mode": "light"}.items() if v is not None}
        return _call(self.api_key, self.base_url, "POST", "/v1/enrich_person", body=body)


class FindEmailInput(BaseModel):
    website: str = Field(description="The company website or domain, for example example.com")
    name: Optional[str] = Field(default=None, description="The person's full name, when known")


class FoxAPIsFindEmail(_Base):
    name: str = "foxapis_find_email"
    description: str = "Use when the user needs a work email address for a person at a company website. Charged only when an address is found."
    args_schema: Type[BaseModel] = FindEmailInput

    def _run(self, website: str, name: Optional[str] = None, **_: Any) -> Any:
        body = {"website": website}
        if name:
            body["name"] = name
        return _call(self.api_key, self.base_url, "POST", "/v1/find_email", body=body)


class UKCompanySearchInput(BaseModel):
    q: Optional[str] = Field(default=None, description="Company name prefix, matched from the start of the name")
    company_number: Optional[str] = Field(default=None, description="Exact company number")


class FoxAPIsUKCompanySearch(_Base):
    name: str = "foxapis_uk_company_search"
    description: str = "Use when the user needs to look up a company on the United Kingdom company register by name prefix or exact company number. No results, no charge."
    args_schema: Type[BaseModel] = UKCompanySearchInput

    def _run(self, q: Optional[str] = None, company_number: Optional[str] = None, **_: Any) -> Any:
        return _call(self.api_key, self.base_url, "GET", "/v1/companies/search", query={"q": q, "company_number": company_number})


class FoxAPIsToolkit:
    """The three FoxAPIs tools, ready to hand to an agent."""

    def __init__(self, api_key: Optional[str] = None, base_url: str = DEFAULT_BASE_URL):
        self.api_key = api_key
        self.base_url = base_url

    def get_tools(self) -> List[BaseTool]:
        return [
            FoxAPIsEnrichPerson(api_key=self.api_key, base_url=self.base_url),
            FoxAPIsFindEmail(api_key=self.api_key, base_url=self.base_url),
            FoxAPIsUKCompanySearch(api_key=self.api_key, base_url=self.base_url),
        ]
