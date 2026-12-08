"""OpenAPI contracts for the existing sanitized application error responses."""
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class ApiErrorDetailDto(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: str
    message: str
    request_id: UUID


class ApiErrorResponseDto(BaseModel):
    error: ApiErrorDetailDto


class ApiValidationFieldDto(BaseModel):
    field: str
    code: str


class ApiValidationErrorDetailDto(ApiErrorDetailDto):
    code: Literal["VALIDATION_ERROR"]
    fields: list[ApiValidationFieldDto]


class ApiValidationErrorResponseDto(BaseModel):
    error: ApiValidationErrorDetailDto


def error_responses(*statuses: int) -> dict:
    """Describe application errors without changing handlers or authentication."""
    descriptions = {
        401: "Valid identity required (UNAUTHENTICATED).",
        403: "Permission denied or untrusted identity claims.",
        404: "Resource not found or outside the authorized scope.",
        409: "Duplicate, busy or conflicting resource state.",
        413: "Document size, ZIP expansion or PDF raster limit exceeded.",
        422: "Invalid request, scenario, record or document. Field codes are included for request validation errors.",
        503: "Persistence or required dependency unavailable.",
    }
    return {
        status: {
            "description": descriptions[status],
            "model": (ApiValidationErrorResponseDto | ApiErrorResponseDto
                      if status == 422 else ApiErrorResponseDto),
            "headers": {"X-Request-ID": {"schema": {"type": "string", "format": "uuid"}}},
        }
        for status in statuses
    }
