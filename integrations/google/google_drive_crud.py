import os
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaInMemoryUpload
from google_auth_oauthlib.flow import InstalledAppFlow
from google.oauth2.credentials import Credentials


class GoogleDriveCRUD:
    """Reusable OOP wrapper for basic CRUD operations in Google Drive via OAuth2."""

    SCOPES = ["https://www.googleapis.com/auth/drive"]

    def __init__(self, client_secret_file: str, token_file: str = "google_oauth_token.json") -> None:
        self.client_secret_file = Path(client_secret_file)
        self.token_file = Path(token_file)
        self.service = self._build_service()

    def _build_service(self):
        if not self.client_secret_file.exists():
            raise FileNotFoundError(f"OAuth client secret file not found: {self.client_secret_file}")

        credentials: Credentials | None = None

        if self.token_file.exists():
            credentials = Credentials.from_authorized_user_file(str(self.token_file), self.SCOPES)

        if not credentials or not credentials.valid:
            if credentials and credentials.expired and credentials.refresh_token:
                credentials.refresh(Request())
            else:
                flow = InstalledAppFlow.from_client_secrets_file(
                    str(self.client_secret_file),
                    self.SCOPES,
                )
                credentials = flow.run_local_server(port=0)

            self.token_file.write_text(credentials.to_json(), encoding="utf-8")

        return build("drive", "v3", credentials=credentials)

    @staticmethod
    def _build_list_query(folder_id: str | None = None) -> str:
        if folder_id:
            return f"'{folder_id}' in parents and trashed = false"
        # Service account "My Drive" root
        return "'root' in parents and trashed = false"

    def read(self, folder_id: str | None = None, page_size: int = 100) -> list[dict[str, Any]]:
        """Read file list from a folder (READ). By default uses Drive root."""
        query = self._build_list_query(folder_id)
        response = (
            self.service.files()
            .list(
                q=query,
                pageSize=page_size,
                fields="files(id,name,mimeType,parents,modifiedTime)",
                orderBy="name",
            )
            .execute()
        )
        return response.get("files", [])

    def list_files(self, folder_id: str, page_size: int = 100) -> list[dict[str, Any]]:
        """Read file list from an explicit folder."""
        return self.read(folder_id=folder_id, page_size=page_size)

    def create(
        self,
        name: str,
        mime_type: str = "application/vnd.google-apps.document",
        folder_id: str | None = None,
        content: bytes | None = None,
        content_mime_type: str = "text/plain",
    ) -> dict[str, Any]:
        """
        Create file in Google Drive (CREATE).

        If `content` is provided, binary upload is used.
        For Google-native mime types, metadata-only creation is enough.
        """
        metadata: dict[str, Any] = {
            "name": name,
            "mimeType": mime_type,
        }
        if folder_id:
            metadata["parents"] = [folder_id]

        media_body = None
        if content is not None:
            media_body = MediaInMemoryUpload(content, mimetype=content_mime_type, resumable=False)

        return (
            self.service.files()
            .create(
                body=metadata,
                media_body=media_body,
                fields="id,name,mimeType,parents",
            )
            .execute()
        )

    def create_google_doc(self, name: str, folder_id: str) -> dict[str, Any]:
        """Create a Google Docs document in a specific folder."""
        return self.create(
            name=name,
            mime_type="application/vnd.google-apps.document",
            folder_id=folder_id,
        )

    def create_google_sheet(self, name: str, folder_id: str) -> dict[str, Any]:
        """Create a Google Sheets spreadsheet in a specific folder."""
        return self.create(
            name=name,
            mime_type="application/vnd.google-apps.spreadsheet",
            folder_id=folder_id,
        )

    def delete(self, file_id: str) -> None:
        """Delete file from Google Drive (DELETE)."""
        self.service.files().delete(fileId=file_id).execute()


if __name__ == "__main__":
    load_dotenv()

    client_secret_path = os.getenv(
        "GOOGLE_OAUTH_CLIENT_SECRET_FILE",
        "client_secret_86852057908-g3hnrr3760a8d21tj5vjvb11uecop91q.apps.googleusercontent.com.json",
    )
    token_path = os.getenv("GOOGLE_OAUTH_TOKEN_FILE", "google_oauth_token.json")
    folder_id = os.getenv(
        "GOOGLE_DRIVE_FOLDER_ID",
        "10-E5UDC_KZBQ6g1jVkbnkNuoNGcnLIy0",
    ).strip()

    try:
        drive_client = GoogleDriveCRUD(
            client_secret_file=client_secret_path,
            token_file=token_path,
        )
        files = drive_client.list_files(folder_id=folder_id)

        scope_label = folder_id if folder_id else "root"
        if not files:
            print(f"No files found in Drive folder: {scope_label}")
        else:
            print(f"Found {len(files)} file(s) in Drive folder: {scope_label}")
            for item in files:
                print(f"- {item.get('name')} | {item.get('id')} | {item.get('mimeType')}")

    except HttpError as api_error:
        print(f"Google Drive API error: {api_error}")
    except Exception as error:
        print(f"Unexpected error: {error}")
