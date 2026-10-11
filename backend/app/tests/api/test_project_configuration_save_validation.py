from types import SimpleNamespace
from unittest.mock import AsyncMock, patch
from uuid import uuid4

import pytest

from app.api.v1.github import save_repository_configuration
from app.core.exceptions import AppException
from app.schemas.github_configuration import (
    ConfigurationSaveRequest,
    ConfigurationValidationResponse,
)


@pytest.mark.asyncio
async def test_save_revalidates_configuration_before_persistence():
    repository_id = uuid4()
    validation = ConfigurationValidationResponse(
        valid=False,
        repository_id=repository_id,
        configured_branch="missing",
        permissions={},
        errors=["Configured branch does not exist."],
    )

    with patch(
        "app.api.v1.github.ProjectConfigurationValidationService"
    ) as validation_service:
        validation_service.return_value.validate = AsyncMock(
            return_value=validation
        )

        with pytest.raises(AppException) as raised:
            await save_repository_configuration(
                repository_id=repository_id,
                request=ConfigurationSaveRequest(
                    repository_id=repository_id,
                    configured_branch="missing",
                    ai_analysis_enabled=True,
                    automatic_issue_analysis_enabled=False,
                    draft_pull_requests_enabled=False,
                ),
                current_user=SimpleNamespace(id=uuid4()),
                db=AsyncMock(),
            )

    assert raised.value.status_code == 422
    assert raised.value.code == "CONFIGURATION_VALIDATION_FAILED"
