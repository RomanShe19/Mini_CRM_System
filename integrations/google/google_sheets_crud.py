import os
from pathlib import Path
from typing import Any, Iterable

from google.oauth2.service_account import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from dotenv import load_dotenv


class GoogleSheetsCRUD:
    """Reusable OOP wrapper for CRUD operations in Google Sheets."""

    SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]

    def __init__(self, credentials_file: str, spreadsheet_id: str, default_range: str = "Sheet1") -> None:
        self.credentials_file = Path(credentials_file)
        self.spreadsheet_id = spreadsheet_id
        self.default_range = default_range
        self.service = self._build_service()

    def _build_service(self):
        if not self.credentials_file.exists():
            raise FileNotFoundError(f"Credentials file not found: {self.credentials_file}")

        credentials = Credentials.from_service_account_file(
            str(self.credentials_file),
            scopes=self.SCOPES,
        )
        return build("sheets", "v4", credentials=credentials)

    @staticmethod
    def _quote_sheet_title(sheet_title: str) -> str:
        escaped = sheet_title.replace("'", "''")
        return f"'{escaped}'"

    def _normalize_range(self, range_name: str | None) -> str:
        """
        Convert short forms into A1 notation.
        Examples:
        - "Sheet1" -> "'Sheet1'!A:Z"
        - "Лист 1" -> "'Лист 1'!A:Z"
        - "Sheet1!A:C" -> "Sheet1!A:C"
        """
        raw = (range_name or self.default_range).strip()
        if "!" in raw:
            return raw
        return f"{self._quote_sheet_title(raw)}!A:Z"

    @staticmethod
    def _sanitize_nbsp(value: Any) -> Any:
        """
        Remove non-breaking spaces from cell text.
        Useful for monetary formats where thousands separator is NBSP.
        """
        if isinstance(value, str):
            return value.replace("\xa0", "").replace("\u202f", "")
        return value

    def read(self, range_name: str | None = None, ignore_nbsp: bool = True) -> list[list[Any]]:
        """Read cell values from a range. If omitted, uses default range."""
        target_range = self._normalize_range(range_name)
        response = (
            self.service.spreadsheets()
            .values()
            .get(spreadsheetId=self.spreadsheet_id, range=target_range)
            .execute()
        )
        rows = response.get("values", [])
        if not ignore_nbsp:
            return rows
        return [
            [self._sanitize_nbsp(cell) for cell in row]
            for row in rows
        ]

    def create(
        self,
        values: Iterable[Iterable[Any]],
        range_name: str | None = None,
        value_input_option: str = "USER_ENTERED",
        insert_data_option: str = "INSERT_ROWS",
    ) -> dict[str, Any]:
        """Append rows to a range (CREATE)."""
        target_range = range_name or self.default_range
        body = {"values": [list(row) for row in values]}
        return (
            self.service.spreadsheets()
            .values()
            .append(
                spreadsheetId=self.spreadsheet_id,
                range=target_range,
                valueInputOption=value_input_option,
                insertDataOption=insert_data_option,
                body=body,
            )
            .execute()
        )

    def update(
        self,
        range_name: str,
        values: Iterable[Iterable[Any]],
        value_input_option: str = "USER_ENTERED",
    ) -> dict[str, Any]:
        """Update cells in a specific range (UPDATE)."""
        body = {"values": [list(row) for row in values]}
        return (
            self.service.spreadsheets()
            .values()
            .update(
                spreadsheetId=self.spreadsheet_id,
                range=range_name,
                valueInputOption=value_input_option,
                body=body,
            )
            .execute()
        )

    def delete(self, range_name: str) -> dict[str, Any]:
        """Clear cell values in a range (DELETE)."""
        return (
            self.service.spreadsheets()
            .values()
            .clear(
                spreadsheetId=self.spreadsheet_id,
                range=range_name,
                body={},
            )
            .execute()
        )

    def get_sheet_id_by_title(self, sheet_title: str) -> int:
        """Find numeric sheetId by tab title."""
        metadata = (
            self.service.spreadsheets()
            .get(spreadsheetId=self.spreadsheet_id)
            .execute()
        )
        for sheet in metadata.get("sheets", []):
            props = sheet.get("properties", {})
            if props.get("title") == sheet_title:
                return int(props["sheetId"])
        raise ValueError(f"Sheet with title '{sheet_title}' was not found.")

    def get_first_sheet_title(self) -> str:
        """Return title of the first tab in the spreadsheet."""
        metadata = (
            self.service.spreadsheets()
            .get(spreadsheetId=self.spreadsheet_id)
            .execute()
        )
        sheets = metadata.get("sheets", [])
        if not sheets:
            raise ValueError("Spreadsheet has no sheets.")
        return sheets[0].get("properties", {}).get("title", "")

    def delete_rows(self, sheet_id: int, start_index: int, end_index: int) -> dict[str, Any]:
        """
        Delete rows physically from the sheet.
        Indices are zero-based, end_index is exclusive.
        """
        if start_index < 0 or end_index <= start_index:
            raise ValueError("Invalid row indices for deletion.")

        request_body = {
            "requests": [
                {
                    "deleteDimension": {
                        "range": {
                            "sheetId": sheet_id,
                            "dimension": "ROWS",
                            "startIndex": start_index,
                            "endIndex": end_index,
                        }
                    }
                }
            ]
        }
        return (
            self.service.spreadsheets()
            .batchUpdate(
                spreadsheetId=self.spreadsheet_id,
                body=request_body,
            )
            .execute()
        )


if __name__ == "__main__":
    load_dotenv()

    credentials_path = os.getenv(
        "GOOGLE_SERVICE_ACCOUNT_FILE",
        "excel-factory-488716-39bf9fc212fe.json",
    )
    spreadsheet_id = os.getenv("GOOGLE_SPREADSHEET_ID", "").strip()
    read_range = os.getenv("GOOGLE_READ_RANGE", "").strip()

    if not spreadsheet_id:
        raise SystemExit(
            "Set GOOGLE_SPREADSHEET_ID in environment before running this module."
        )

    try:
        sheets_client = GoogleSheetsCRUD(
            credentials_file=credentials_path,
            spreadsheet_id=spreadsheet_id,
        )

        if not read_range:
            first_sheet = sheets_client.get_first_sheet_title()
            read_range = f"'{first_sheet}'!A:Z"

        rows = sheets_client.read(read_range)

        if not rows:
            print("No data found.")
        else:
            print(f"Read {len(rows)} row(s) from '{read_range}':")
            for row in rows:
                print(row)

    except HttpError as api_error:
        print(f"Google Sheets API error: {api_error}")
    except Exception as error:
        print(f"Unexpected error: {error}")
