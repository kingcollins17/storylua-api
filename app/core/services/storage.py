"""Cloudflare R2 S3-compatible object storage service."""

from __future__ import annotations

import uuid
from dataclasses import dataclass

import aioboto3
from botocore.exceptions import BotoCoreError, ClientError

from app.core.config import Settings, get_settings


class StorageError(RuntimeError):
    """Raised when an R2 storage operation fails or is misconfigured."""


@dataclass(frozen=True, slots=True)
class UploadedObject:
    """Metadata returned after uploading an object to R2."""

    key: str
    bucket: str
    content_type: str
    size_bytes: int
    public_url: str | None = None


class StorageService:
    """Async object storage client backed by Cloudflare R2."""

    def __init__(self, settings: Settings | None = None) -> None:
        self._settings = settings or get_settings()

    def _validate_config(self) -> tuple[str, str, str, str]:
        account_id = self._settings.cloudflare_account_id.strip()
        access_key = self._settings.r2_access_key_id.strip()
        secret_key = self._settings.r2_secret_access_key.strip()
        bucket = self._settings.r2_bucket_name.strip()
        if not (account_id and access_key and secret_key and bucket):
            raise StorageError(
                "Cloudflare R2 credentials are not configured "
                "(CLOUDFLARE_ACCOUNT_ID, R2_ACCESS_KEY_ID, R2_SECRET_ACCESS_KEY, "
                "and R2_BUCKET_NAME are required)."
            )
        return account_id, access_key, secret_key, bucket

    def _endpoint_url(self, account_id: str) -> str:
        return f"https://{account_id}.r2.cloudflarestorage.com"

    def get_public_url(self, key: str) -> str | None:
        """Return the public URL for *key* if R2_PUBLIC_BASE_URL is configured."""
        base = self._settings.r2_public_base_url.strip().rstrip("/")
        if not base:
            return None
        return f"{base}/{key.lstrip('/')}"

    async def upload_bytes(
        self,
        data: bytes,
        *,
        key: str,
        content_type: str = "application/octet-stream",
    ) -> UploadedObject:
        """Upload raw bytes to Cloudflare R2 under *key*."""
        if not data:
            raise ValueError("Cannot upload empty payload.")
        cleaned_key = key.strip().lstrip("/")
        if not cleaned_key:
            raise ValueError("Object key must not be empty.")

        account_id, access_key, secret_key, bucket = self._validate_config()
        session = aioboto3.Session()

        try:
            async with session.client(
                service_name="s3",
                endpoint_url=self._endpoint_url(account_id),
                aws_access_key_id=access_key,
                aws_secret_access_key=secret_key,
                region_name="auto",
            ) as r2:
                await r2.put_object(
                    Bucket=bucket,
                    Key=cleaned_key,
                    Body=data,
                    ContentType=content_type,
                )
        except (BotoCoreError, ClientError, OSError) as exc:
            raise StorageError(f"Failed to upload object '{cleaned_key}' to R2: {exc}") from exc

        return UploadedObject(
            key=cleaned_key,
            bucket=bucket,
            content_type=content_type,
            size_bytes=len(data),
            public_url=self.get_public_url(cleaned_key),
        )

    async def upload_generated_image(
        self,
        data: bytes,
        *,
        prefix: str = "generated",
        extension: str = "jpg",
        content_type: str = "image/jpeg",
    ) -> UploadedObject:
        """Upload generated image bytes under a unique UUID key."""
        clean_prefix = prefix.strip().strip("/")
        clean_ext = extension.strip().lstrip(".") or "jpg"
        key = f"{clean_prefix}/{uuid.uuid4()}.{clean_ext}" if clean_prefix else f"{uuid.uuid4()}.{clean_ext}"
        return await self.upload_bytes(data, key=key, content_type=content_type)

    async def download_bytes(self, key: str) -> bytes:
        """Download raw object bytes from Cloudflare R2 under *key*."""
        cleaned_key = key.strip().lstrip("/")
        if not cleaned_key:
            raise ValueError("Object key must not be empty.")

        account_id, access_key, secret_key, bucket = self._validate_config()
        session = aioboto3.Session()

        try:
            async with session.client(
                service_name="s3",
                endpoint_url=self._endpoint_url(account_id),
                aws_access_key_id=access_key,
                aws_secret_access_key=secret_key,
                region_name="auto",
            ) as r2:
                response = await r2.get_object(Bucket=bucket, Key=cleaned_key)
                async with response["Body"] as stream:
                    return await stream.read()
        except (BotoCoreError, ClientError, OSError) as exc:
            raise StorageError(f"Failed to download object '{cleaned_key}' from R2: {exc}") from exc

    async def delete_object(self, key: str) -> None:
        """Delete an object from Cloudflare R2."""
        cleaned_key = key.strip().lstrip("/")
        if not cleaned_key:
            raise ValueError("Object key must not be empty.")

        account_id, access_key, secret_key, bucket = self._validate_config()
        session = aioboto3.Session()

        try:
            async with session.client(
                service_name="s3",
                endpoint_url=self._endpoint_url(account_id),
                aws_access_key_id=access_key,
                aws_secret_access_key=secret_key,
                region_name="auto",
            ) as r2:
                await r2.delete_object(Bucket=bucket, Key=cleaned_key)
        except (BotoCoreError, ClientError, OSError) as exc:
            raise StorageError(f"Failed to delete object '{cleaned_key}' from R2: {exc}") from exc

    async def get_presigned_url(self, key: str, *, expires_in: int = 3600) -> str:
        """Generate a temporary presigned GET URL for a private R2 object."""
        cleaned_key = key.strip().lstrip("/")
        if not cleaned_key:
            raise ValueError("Object key must not be empty.")
        if expires_in <= 0:
            raise ValueError("expires_in must be positive.")

        account_id, access_key, secret_key, bucket = self._validate_config()
        session = aioboto3.Session()

        try:
            async with session.client(
                service_name="s3",
                endpoint_url=self._endpoint_url(account_id),
                aws_access_key_id=access_key,
                aws_secret_access_key=secret_key,
                region_name="auto",
            ) as r2:
                return await r2.generate_presigned_url(
                    "get_object",
                    Params={"Bucket": bucket, "Key": cleaned_key},
                    ExpiresIn=expires_in,
                )
        except (BotoCoreError, ClientError, OSError) as exc:
            raise StorageError(f"Failed to presign object '{cleaned_key}' in R2: {exc}") from exc

