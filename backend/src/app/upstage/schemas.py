from typing import Any

EXTRACT_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "employer_name": {"type": "string", "description": "사용자(고용주) 이름"},
        "employee_name": {"type": "string", "description": "근로자 이름"},
    },
    "required": ["employer_name", "employee_name"],
}
