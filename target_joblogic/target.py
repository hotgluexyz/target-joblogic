"""Joblogic target class."""

from __future__ import annotations

from hotglue_singer_sdk import typing as th
from hotglue_singer_sdk.target_sdk.target import TargetHotglue

from target_joblogic.auth import JoblogicAuthenticator
from target_joblogic.sinks import (
    CustomersSink,
    InvoicePaymentsSink,
    NominalCodesSink,
    SuppliersSink,
    TaxCodesSink,
)

DEFAULT_TOKEN_URL = "https://staging-identityservice.joblogic.com/connect/token"


class TargetJoblogic(TargetHotglue):
    """Target for Joblogic."""

    name = "target-joblogic"
    # Reference data and accounts before the payments that depend on them.
    SINK_TYPES = [TaxCodesSink, NominalCodesSink, CustomersSink, SuppliersSink, InvoicePaymentsSink]

    config_jsonschema = th.PropertiesList(
        th.Property("client_id", th.StringType, required=True),
        th.Property("client_secret", th.StringType, required=True),
        th.Property("tenant_id", th.StringType, required=True, description="Joblogic tenant GUID"),
        th.Property("api_url", th.StringType, default="https://staging-api.joblogic.com"),
        th.Property("token_url", th.StringType, default=DEFAULT_TOKEN_URL),
        th.Property(
            "ppm_payment_user_id",
            th.IntegerType,
            default=1,
            description="Joblogic user recorded as adding PPM invoice payments",
        ),
    ).to_dict()

    @classmethod
    def access_token_support(cls, connector=None):
        token_url = DEFAULT_TOKEN_URL
        if connector is not None and getattr(connector, "config", None):
            token_url = connector.config.get("token_url") or DEFAULT_TOKEN_URL
        return JoblogicAuthenticator, token_url


if __name__ == "__main__":
    TargetJoblogic.cli()
