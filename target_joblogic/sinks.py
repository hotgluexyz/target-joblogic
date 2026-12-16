"""Joblogic sinks."""

from __future__ import annotations

from target_joblogic.client import JoblogicSink


class CustomersSink(JoblogicSink):
    """Customers. Matches on ExternalId, then account number, then custom reference."""

    name = "Customers"
    endpoint = "/api/v1/Customer"
    search_path = "/api/v1/Customer/GetAll"
    search_body = {"IncludeInactive": True}
    match_keys = (
        ("externalId", "ExternalId"),
        ("AccountNumber", "AccountNumber"),
        ("ReferenceNumber", "CustomReference"),
    )

    def preprocess_record(self, record: dict, context: dict) -> dict:
        record.setdefault("ExternalId", record.get("externalId"))
        # Create takes the account number under AdditionalDetails.
        details = dict(record.get("AdditionalDetails") or {})
        if record.get("AccountNumber"):
            details.setdefault("AccountNumber", record["AccountNumber"])
        if details:
            record["AdditionalDetails"] = details
        return record

    def create(self, payload: dict) -> str:
        return self.request_api("POST", request_data=payload, params={}, headers={}).json()["Id"]

    def update(self, joblogic_id: str, payload: dict) -> None:
        self.request_api("PUT", request_data={**payload, "Id": joblogic_id}, params={}, headers={})


class SuppliersSink(JoblogicSink):
    """Suppliers. Matches on ExternalId, then account number, then custom reference."""

    name = "Suppliers"
    endpoint = "/api/v1/Supplier"
    search_path = "/api/v1/Supplier/GetAll"
    search_body = {"IncludeInactive": True}
    match_keys = (
        ("externalId", "ExternalId"),
        ("AccountNumber", "AccountNumber"),
        ("ReferenceNumber", "CustomReference"),
    )
    id_field = "Id"

    def preprocess_record(self, record: dict, context: dict) -> dict:
        record.setdefault("ExternalId", record.get("externalId"))
        return record

    def create(self, payload: dict) -> str:
        params = {"tenantId": self.tenant_id}
        return self.request_api("POST", request_data=payload, params=params, headers={}).json()[
            "Id"
        ]

    def update(self, joblogic_id: str, payload: dict) -> None:
        params = {"tenantId": self.tenant_id, "id": joblogic_id}
        self.request_api(
            "PUT", request_data={**payload, "Id": joblogic_id}, params=params, headers={}
        )


class CodeSink(JoblogicSink):
    """Tax and nominal codes, matched on Code."""

    search_body = {"IncludeInactive": True}
    match_keys = (("Code", "Code"),)

    def create(self, payload: dict) -> str:
        response = self.request_api("POST", request_data=payload, params={}, headers={})
        return response.json()["UniqueId"]

    def update(self, joblogic_id: str, payload: dict) -> None:
        self.request_api(
            "PUT", request_data={**payload, "UniqueId": joblogic_id}, params={}, headers={}
        )


class TaxCodesSink(CodeSink):
    name = "TaxCodes"
    endpoint = "/api/v1/taxcode"
    search_path = "/api/v1/taxcode/GetAll"


class NominalCodesSink(CodeSink):
    name = "NominalCodes"
    endpoint = "/api/v1/nominalcode"
    search_path = "/api/v1/nominalcode/GetAll"


# Invoice search-row Type -> payment endpoints (create, list, list ID param).
STANDARD_PAYMENTS = ("/api/v1/invoicepayment", "/api/v1/invoicepayment/getall", "InvoiceUniqueid")
PAYMENT_ENDPOINTS = {
    0: STANDARD_PAYMENTS,
    3: STANDARD_PAYMENTS,
    2: (
        "/api/v1/invoicepayment/CGroup",
        "/api/v1/invoicepayment/CGroup/GetAll",
        "cGroupInvoiceUniqueId",
    ),
    1: ("/api/v1/PPMInvoice/payment", "/api/v1/PPMInvoice/payment/getAll", "PPMInvoiceId"),
}


class InvoicePaymentsSink(JoblogicSink):
    """Payments against Joblogic invoices, one per Sage receipt allocation.

    Payments cannot be updated. Each payment's notes carry its externalId, and
    an invoice that already has a payment with that tag is skipped, so a rerun
    never pays an invoice twice even without target state.

    Expected fields: InvoiceUniqueId, InvoiceType (Joblogic search-row Type),
    Date, Amount, optional PaymentType (default BACS) and Notes, and externalId.
    """

    name = "InvoicePayments"
    endpoint = "/api/v1/invoicepayment"

    def upsert_record(self, record: dict, context: dict):
        external_id = record.get("externalId")
        if not external_id:
            raise ValueError("InvoicePayments records need an externalId")
        invoice_type = int(record.get("InvoiceType") or 0)
        if invoice_type not in PAYMENT_ENDPOINTS:
            raise ValueError(f"Unsupported invoice type {invoice_type}")
        create_path, list_path, list_param = PAYMENT_ENDPOINTS[invoice_type]
        invoice_id = record["InvoiceUniqueId"]
        tag = f"[{external_id}]"

        existing = self.get_json(list_path, {list_param: invoice_id})
        for payment in existing.get("Items") or existing.get("Data") or []:
            if tag in (payment.get("Notes") or ""):
                return payment.get("UniqueId") or payment.get("Id"), True, {"existing": True}

        notes = " ".join(filter(None, [record.get("Notes"), tag]))
        payload = {
            "TenantId": self.tenant_id,
            "Date": record["Date"],
            "Amount": record["Amount"],
            "PaymentType": record.get("PaymentType", 1),
            "Notes": notes,
        }
        if invoice_type == 1:
            payload["PPMInvoiceId"] = invoice_id
            payload["AddedByUserId"] = self.config.get("ppm_payment_user_id", 1)
        else:
            payload["InvoiceUniqueId"] = invoice_id
        response = self.request_api(
            "POST", create_path, request_data=payload, params={}, headers={}
        ).json()
        return response.get("UniqueId") or response.get("Id"), True, {}
