"""Business logic for accepting and preparing client project requests."""

import uuid

from app.schemas.request import AnalyzeRequestData, AnalyzeRequestResponse


def receive_project_request(project_request: str) -> AnalyzeRequestResponse:
    """Generate a unique request ID and return the structured intake response."""
    request_id = str(uuid.uuid4())
    data = AnalyzeRequestData(
        request_id=request_id,
        original_request=project_request,
        status="received",
    )
    return AnalyzeRequestResponse(
        success=True,
        message="Project request received successfully",
        data=data,
    )
