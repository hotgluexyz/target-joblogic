"""HTTP client and sink base class for Joblogic."""

from __future__ import annotations

from typing import Any

from hotglue_singer_sdk.target_sdk.client import HotglueSink

DEFAULT_API_URL = "https://staging-api.joblogic.com"
PAGE_SIZE = 50  # Joblogic's maximum page size


class JoblogicSink(HotglueSink):
    """Record sink with create/update by Joblogic ID and first-sync matching.

    The SDK sets ``record["id"]`` from snapshots for records this flow created
    before. For anything else, ``match_keys`` find an existing Joblogic record
    (for example a customer whose account number equals the Sage reference),
    so a first sync never duplicates records that already exist.
    """

    # GetAll search path and body used to index existing records.
    search_path: str = ""
    search_body: dict = {}
    # (record field, Joblogic search-row field) pairs tried in order.
    match_keys: tuple[tuple[str, str], ...] = ()
    # Field holding the Joblogic ID in search rows and create responses.
    id_field = "UniqueId"

    # Per-run index of existing records, shared across sink instances.
    _indexes: dict[str, dict[tuple[str, str], str]] = {}

    @property
    def allows_externalid(self) -> list[str]:
        # Keep externalId on the record: customers and suppliers store it as
        # Joblogic's ExternalId, and payments tag their notes with it.
        return [self.name]

    @property
    def base_url(self) -> str:
        return self.config.get("api_url", DEFAULT_API_URL).rstrip("/")

    @property
    def http_headers(self) -> dict:
        return {"Accept": "application/json"}

    @property
    def authenticator(self) -> Any:
        target = self._target
        if getattr(target, "_joblogic_auth", None) is None:
            authenticator_cls, auth_endpoint = target.access_token_support(target)
            target._joblogic_auth = authenticator_cls(target, {}, auth_endpoint)
        return target._joblogic_auth

    @property
    def tenant_id(self) -> str:
        return self.config["tenant_id"]

    def get_json(self, endpoint: str, params: dict | None = None) -> Any:
        params = {"tenantId": self.tenant_id, **(params or {})}
        return self.request_api("GET", endpoint, params=params, headers={}).json()

    def search_all(self, path: str, body: dict) -> list[dict]:
        """Read every page of a Joblogic GetAll search."""
        rows: list[dict] = []
        page = 1
        while True:
            payload = {"TenantId": self.tenant_id, "PageIndex": page, "PageSize": PAGE_SIZE, **body}
            data = self.request_api(
                "POST", path, params={}, request_data=payload, headers={}
            ).json()
            items = data.get("Items") or []
            rows.extend(items)
            if not items or page * PAGE_SIZE >= (data.get("TotalCount") or 0):
                return rows
            page += 1

    def existing_index(self) -> dict[tuple[str, str], str]:
        if self.name not in self._indexes:
            index: dict[tuple[str, str], str] = {}
            for row in self.search_all(self.search_path, self.search_body):
                for _, row_field in self.match_keys:
                    value = row.get(row_field)
                    if value not in (None, ""):
                        index.setdefault(
                            (row_field, str(value).strip().lower()), row[self.id_field]
                        )
            self._indexes[self.name] = index
        return self._indexes[self.name]

    def find_existing(self, record: dict) -> str | None:
        index = self.existing_index()
        for record_field, row_field in self.match_keys:
            value = record.get(record_field)
            if value not in (None, ""):
                found = index.get((row_field, str(value).strip().lower()))
                if found:
                    return found
        return None

    def remember(self, record: dict, joblogic_id: str) -> None:
        """Index a created record so a repeat in the same run updates it."""
        index = self.existing_index()
        for record_field, row_field in self.match_keys:
            value = record.get(record_field)
            if value not in (None, ""):
                index[(row_field, str(value).strip().lower())] = joblogic_id

    def preprocess_record(self, record: dict, context: dict) -> dict:
        return record

    def create(self, payload: dict) -> str:
        raise NotImplementedError

    def update(self, joblogic_id: str, payload: dict) -> None:
        raise NotImplementedError

    def upsert_record(self, record: dict, context: dict):
        joblogic_id = record.pop("id", None) or self.find_existing(record)
        payload = {k: v for k, v in record.items() if k != "externalId"}
        payload["TenantId"] = self.tenant_id
        if joblogic_id:
            self.update(joblogic_id, payload)
            return joblogic_id, True, {"is_updated": True}
        joblogic_id = self.create(payload)
        self.remember(record, joblogic_id)
        return joblogic_id, True, {}
