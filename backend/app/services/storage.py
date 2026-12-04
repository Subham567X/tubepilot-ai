from __future__ import annotations

import shutil
from pathlib import Path
from typing import BinaryIO

import boto3

from ..config import get_settings


class StorageService:
    """Manages local processed-asset storage and optional S3-compatible cloud mirroring."""

    def __init__(self) -> None:
        self.settings = get_settings()
        self.root = Path(self.settings.local_storage_dir).resolve()
        self.root.mkdir(parents=True, exist_ok=True)

    def path_for(self, category: str, filename: str) -> Path:
        safe_name = Path(filename).name
        target_dir = (self.root / category).resolve()
        target_dir.mkdir(parents=True, exist_ok=True)
        return target_dir / safe_name

    def save_stream(self, category: str, filename: str, stream: BinaryIO) -> tuple[Path, str]:
        dest = self.path_for(category, filename)
        with dest.open("wb") as out:
            shutil.copyfileobj(stream, out)
        return dest, self.public_url_for(dest)

    def save_bytes(self, category: str, filename: str, data: bytes) -> tuple[Path, str]:
        dest = self.path_for(category, filename)
        dest.write_bytes(data)
        return dest, self.public_url_for(dest)

    def public_url_for(self, local_path: Path | str) -> str:
        p = Path(local_path).resolve()
        try:
            rel = p.relative_to(self.root).as_posix()
        except ValueError:
            rel = p.name
        return f"/storage/{rel}"

    def maybe_upload_s3(self, local_path: Path, key_prefix: str = "tubepilot") -> str | None:
        if self.settings.storage_backend != "s3" or not self.settings.s3_bucket:
            return None
        client_kwargs: dict[str, str] = {"region_name": self.settings.s3_region}
        if self.settings.s3_endpoint_url:
            client_kwargs["endpoint_url"] = self.settings.s3_endpoint_url
        if self.settings.s3_access_key_id and self.settings.s3_secret_access_key:
            client_kwargs["aws_access_key_id"] = self.settings.s3_access_key_id
            client_kwargs["aws_secret_access_key"] = self.settings.s3_secret_access_key

        client = boto3.client("s3", **client_kwargs)
        key = f"{key_prefix}/{local_path.parent.name}/{local_path.name}"
        client.upload_file(str(local_path), self.settings.s3_bucket, key)
        if self.settings.s3_endpoint_url:
            return f"{self.settings.s3_endpoint_url.rstrip('/')}/{self.settings.s3_bucket}/{key}"
        return f"s3://{self.settings.s3_bucket}/{key}"
