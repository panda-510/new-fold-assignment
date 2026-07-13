import logging
from time import perf_counter

from pydantic import BaseModel

from app.schemas.common import ToolCallTrace
from app.tools.contracts import ToolContractMetadata


class BaseTool[InputModel: BaseModel, OutputModel: BaseModel]:
    metadata: ToolContractMetadata

    def __init__(self, logger: logging.Logger) -> None:
        self._logger = logger

    def run(self, conversation_id: str, payload: InputModel) -> tuple[OutputModel, ToolCallTrace]:
        started = perf_counter()
        try:
            result = self._execute(payload)
            trace = ToolCallTrace(
                tool_name=self.metadata.name,
                status="success",
                latency_ms=int((perf_counter() - started) * 1000),
            )
            self._logger.info(
                "tool_call_completed",
                extra={
                    "conversation_id": conversation_id,
                    "tool_name": self.metadata.name,
                    "status": trace.status,
                    "latency_ms": trace.latency_ms,
                },
            )
            return result, trace
        except Exception as exc:
            trace = ToolCallTrace(
                tool_name=self.metadata.name,
                status="error",
                latency_ms=int((perf_counter() - started) * 1000),
                error=str(exc),
            )
            self._logger.exception(
                "tool_call_failed",
                extra={
                    "conversation_id": conversation_id,
                    "tool_name": self.metadata.name,
                    "status": trace.status,
                    "latency_ms": trace.latency_ms,
                },
            )
            raise

    def _execute(self, payload: InputModel) -> OutputModel:
        raise NotImplementedError
