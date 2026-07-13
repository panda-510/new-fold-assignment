import json
import sys
from collections.abc import Callable

from app.tools.catalog import SearchFilmCatalogTool
from app.tools.subscription import GetCustomerStreamingSubscriptionTool


class PagilaSupportMcpServer:
    """Minimal local MCP-style stdio server for DB-backed tools."""

    def __init__(
        self,
        catalog_tool: SearchFilmCatalogTool,
        subscription_tool: GetCustomerStreamingSubscriptionTool,
    ) -> None:
        self._catalog_tool = catalog_tool
        self._subscription_tool = subscription_tool
        self._handlers: dict[str, Callable[[dict], dict]] = {
            "tools/list": self._list_tools,
            "tools/call": self._call_tool,
        }

    def serve(self) -> None:
        for line in sys.stdin:
            request = json.loads(line)
            handler = self._handlers[request["method"]]
            response = {"id": request.get("id"), "result": handler(request.get("params", {}))}
            sys.stdout.write(json.dumps(response) + "\n")
            sys.stdout.flush()

    def _list_tools(self, _: dict) -> dict:
        return {
            "server_name": "pagila-support-mcp",
            "tools": [
                self._catalog_tool.metadata.__dict__,
                self._subscription_tool.metadata.__dict__,
            ],
        }

    def _call_tool(self, params: dict) -> dict:
        name = params["name"]
        arguments = params["arguments"]
        conversation_id = params.get("conversation_id", "mcp")
        if name == self._catalog_tool.metadata.name:
            output, trace = self._catalog_tool.run(
                conversation_id, self._catalog_tool.input_model(**arguments)
            )
            return {"trace": trace.model_dump(), "output": output.model_dump()}
        if name == self._subscription_tool.metadata.name:
            output, trace = self._subscription_tool.run(
                conversation_id, self._subscription_tool.input_model(**arguments)
            )
            return {"trace": trace.model_dump(), "output": output.model_dump()}
        raise ValueError(f"Unsupported tool: {name}")
