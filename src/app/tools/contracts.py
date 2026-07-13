from dataclasses import dataclass


@dataclass(frozen=True)
class ToolContractMetadata:
    name: str
    description: str
    input_schema: dict
    output_schema: dict
    error_behavior: str
    auth_requirement: str
    ownership_boundary: str
