"""Authentication for Joblogic (client-credentials grant)."""

from hotglue_singer_sdk.target_sdk.auth import OAuthAuthenticator


class JoblogicAuthenticator(OAuthAuthenticator):
    """Gets client-credentials tokens from the Joblogic identity server."""

    @property
    def oauth_request_body(self) -> dict:
        return {
            "grant_type": "client_credentials",
            "client_id": self._config["client_id"],
            "client_secret": self._config["client_secret"],
            "scope": "JL.Api",
        }
