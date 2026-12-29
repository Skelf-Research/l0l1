from uuid import UUID

import pytest

from l0l1.api.models import WorkspaceCreate, WorkspaceUpdate
from l0l1.core.config import settings
from l0l1.services.workspace_service import WorkspaceService


@pytest.fixture
def workspace_service(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "workspace_data_dir", str(tmp_path))
    return WorkspaceService()


@pytest.mark.asyncio
async def test_create_workspace_returns_uuid_and_creates_directory(
    workspace_service, tmp_path
):
    workspace = await workspace_service.create_workspace(
        WorkspaceCreate(name="Research", description="Queries", tenant_id="t1")
    )

    assert str(UUID(workspace.id)) == workspace.id
    assert workspace.created_at == workspace.updated_at
    assert (tmp_path / workspace.id).is_dir()


@pytest.mark.asyncio
async def test_list_workspaces_isolated_by_tenant(workspace_service):
    tenant_one = await workspace_service.create_workspace(
        WorkspaceCreate(name="One", tenant_id="t1")
    )
    await workspace_service.create_workspace(
        WorkspaceCreate(name="Two", tenant_id="t2")
    )
    tenant_one_second = await workspace_service.create_workspace(
        WorkspaceCreate(name="Three", tenant_id="t1")
    )

    workspaces = await workspace_service.list_workspaces("t1")

    assert {workspace.id for workspace in workspaces} == {
        tenant_one.id,
        tenant_one_second.id,
    }


@pytest.mark.asyncio
async def test_update_workspace_changes_only_set_fields_and_updates_timestamp(
    workspace_service,
):
    workspace = await workspace_service.create_workspace(
        WorkspaceCreate(name="Before", description="Keep this", tenant_id="t1")
    )
    old_updated_at = workspace.updated_at

    updated = await workspace_service.update_workspace(
        workspace.id, WorkspaceUpdate(name="After")
    )

    assert updated is not None
    assert updated.name == "After"
    assert updated.description == "Keep this"
    assert updated.tenant_id == "t1"
    assert updated.created_at == workspace.created_at
    assert updated.updated_at > old_updated_at


@pytest.mark.asyncio
async def test_update_unknown_workspace_returns_none(workspace_service):
    updated = await workspace_service.update_workspace(
        "unknown", WorkspaceUpdate(name="After")
    )

    assert updated is None


@pytest.mark.asyncio
async def test_delete_workspace_removes_directory_and_is_idempotent(
    workspace_service, tmp_path
):
    workspace = await workspace_service.create_workspace(
        WorkspaceCreate(name="Delete me", tenant_id="t1")
    )
    workspace_dir = tmp_path / workspace.id
    assert workspace_dir.is_dir()

    assert await workspace_service.delete_workspace(workspace.id) is True
    assert not workspace_dir.exists()
    assert await workspace_service.delete_workspace(workspace.id) is False
