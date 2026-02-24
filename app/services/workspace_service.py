"""Workspace service for managing task file storage."""

import os
import shutil
import uuid
from pathlib import Path

import aiofiles

from app.config import settings


class WorkspaceService:
    """Service for managing workspace directories and files."""

    def __init__(self):
        """Initialize workspace service."""
        self.base_dir = Path(settings.workspace_base_dir)
        self.base_dir.mkdir(parents=True, exist_ok=True)

    def create_workspace(self) -> str:
        """Create a new workspace and return its ID."""
        workspace_id = str(uuid.uuid4())
        workspace_path = self.base_dir / workspace_id
        workspace_path.mkdir(parents=True, exist_ok=True)
        return workspace_id

    def workspace_exists(self, workspace_id: str) -> bool:
        """Check if a workspace exists."""
        workspace_path = self.base_dir / workspace_id
        return workspace_path.exists() and workspace_path.is_dir()

    async def save_file(self, workspace_id: str, filename: str, content: bytes) -> str:
        """Save a file to a workspace and return the file path."""
        workspace_path = self.base_dir / workspace_id
        if not workspace_path.exists():
            raise ValueError(f"Workspace {workspace_id} does not exist")

        file_path = workspace_path / filename
        async with aiofiles.open(file_path, "wb") as f:
            await f.write(content)

        return str(file_path)

    def list_files(self, workspace_id: str) -> list[dict]:
        """List all files in a workspace."""
        workspace_path = self.base_dir / workspace_id
        if not workspace_path.exists():
            return []

        files = []
        for file_path in workspace_path.iterdir():
            if file_path.is_file():
                files.append({
                    "filename": file_path.name,
                    "size": file_path.stat().st_size,
                })

        return files

    def get_workspace_path(self, workspace_id: str) -> Path:
        """Get the absolute path to a workspace directory."""
        return self.base_dir / workspace_id

    def cleanup_workspace(self, workspace_id: str) -> bool:
        """Remove a workspace and all its files."""
        workspace_path = self.base_dir / workspace_id
        if not workspace_path.exists():
            return False

        shutil.rmtree(workspace_path)
        return True


# Global workspace service instance
workspace_service = WorkspaceService()