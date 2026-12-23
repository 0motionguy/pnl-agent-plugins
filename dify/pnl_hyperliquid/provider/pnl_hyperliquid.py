from typing import Any

from dify_plugin import ToolProvider
from dify_plugin.errors.tool import ToolProviderCredentialValidationError

from tools import pnl_hyperliquid as pnl


class PnlHyperliquidProvider(ToolProvider):
    def _validate_credentials(self, credentials: dict[str, Any]) -> None:
        try:
            pnl.market_days("7d", key=(credentials.get("pnl_key") or "").strip() or None)
        except pnl.PnlError as error:
            raise ToolProviderCredentialValidationError(str(error)) from None
