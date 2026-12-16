# target-joblogic

Singer target for the [Joblogic public API](https://apidocs.joblogic.com/), built with the Hotglue Singer SDK.

## Config

| Key | Required | Description |
|---|---|---|
| `client_id`, `client_secret` | Yes | Joblogic API client credentials |
| `tenant_id` | Yes | Joblogic tenant GUID |
| `api_url` | No | Default `https://staging-api.joblogic.com` |
| `token_url` | No | Default `https://staging-identityservice.joblogic.com/connect/token` |
| `ppm_payment_user_id` | No | Joblogic user recorded on PPM invoice payments. Default 1 |

Joblogic only accepts requests from allowlisted IPs.

## Sinks

Records use Joblogic's field names. A record whose `externalId` this flow wrote before updates the same Joblogic record (SDK snapshots). Otherwise the sink looks for an existing record before creating one, so a first sync does not duplicate.

| Sink | Create / update | First-sync match |
|---|---|---|
| `TaxCodes` | `POST`/`PUT /api/v1/taxcode` | `Code` |
| `NominalCodes` | `POST`/`PUT /api/v1/nominalcode` | `Code` |
| `Customers` | `POST`/`PUT /api/v1/Customer` | `ExternalId` (set from `externalId`), then `AccountNumber`, then `ReferenceNumber` |
| `Suppliers` | `POST`/`PUT /api/v1/Supplier` | `ExternalId` (set from `externalId`), then `AccountNumber`, then `ReferenceNumber` |
| `InvoicePayments` | Create only, per invoice type (job/SOR, grouped, PPM) | Skips when the invoice already has a payment tagged `[externalId]` in its notes |

`InvoicePayments` fields: `InvoiceUniqueId`, `InvoiceType` (Joblogic invoice `Type`), `Date`, `Amount`, optional `PaymentType` (default 1, BACS) and `Notes`, and `externalId`.
