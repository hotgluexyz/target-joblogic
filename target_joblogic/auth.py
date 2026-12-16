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

    def update_access_token(self) -> None:
        # Client credentials have no refresh token for Hotglue to manage, and
        # Hotglue's token API only serves linked connectors, not this target.
        self._update_access_token_locally()
