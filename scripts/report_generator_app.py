import os
import random
from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import Decimal
import tkinter as tk
from tkinter import ttk, messagebox

from dotenv import load_dotenv

from google_sheets_crud import GoogleSheetsCRUD


@dataclass
class ReportParams:
    date_from: datetime
    date_to: datetime
    department: str
    manager: str
    report_type: str
    rows_count: int
    target_sheet: str


class RandomReportApp:
    DEPARTMENTS = ("Продажи", "Маркетинг", "Поддержка", "Логистика", "Финансы")
    REPORT_TYPES = ("Ежедневный", "Еженедельный", "Ежемесячный")
    STATUSES = ("Оплачен", "Ожидает", "Просрочен")
    CLIENTS = (
        "Нова Групп",
        "Блю Скай LLC",
        "Альто Трейд",
        "Ритмо Лаб",
        "Норт Пойнт",
        "Сигма Стор",
        "Фреш Карго",
    )
    CITIES = (
        "Москва",
        "Санкт-Петербург",
        "Казань",
        "Екатеринбург",
        "Новосибирск",
        "Нижний Новгород",
        "Самара",
    )

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Генератор отчетов Google Sheets")
        self.root.geometry("500x410")
        self.root.resizable(False, False)

        self._build_ui()

    def _build_ui(self) -> None:
        padding = {"padx": 12, "pady": 6}
        frame = ttk.Frame(self.root)
        frame.pack(fill="both", expand=True, padx=12, pady=12)

        ttk.Label(frame, text="Дата с (дд/мм/гггг):").grid(row=0, column=0, sticky="w", **padding)
        self.date_from_var = tk.StringVar(value=datetime.now().strftime("01/%m/%Y"))
        ttk.Entry(frame, textvariable=self.date_from_var, width=28).grid(row=0, column=1, **padding)

        ttk.Label(frame, text="Дата по (дд/мм/гггг):").grid(row=1, column=0, sticky="w", **padding)
        self.date_to_var = tk.StringVar(value=datetime.now().strftime("%d/%m/%Y"))
        ttk.Entry(frame, textvariable=self.date_to_var, width=28).grid(row=1, column=1, **padding)

        ttk.Label(frame, text="Отдел:").grid(row=2, column=0, sticky="w", **padding)
        self.department_var = tk.StringVar(value=self.DEPARTMENTS[0])
        ttk.Combobox(
            frame,
            textvariable=self.department_var,
            values=self.DEPARTMENTS,
            state="readonly",
            width=25,
        ).grid(row=2, column=1, **padding)

        ttk.Label(frame, text="Менеджер:").grid(row=3, column=0, sticky="w", **padding)
        self.manager_var = tk.StringVar(value="Роман")
        ttk.Entry(frame, textvariable=self.manager_var, width=28).grid(row=3, column=1, **padding)

        ttk.Label(frame, text="Тип отчета:").grid(row=4, column=0, sticky="w", **padding)
        self.report_type_var = tk.StringVar(value=self.REPORT_TYPES[2])
        ttk.Combobox(
            frame,
            textvariable=self.report_type_var,
            values=self.REPORT_TYPES,
            state="readonly",
            width=25,
        ).grid(row=4, column=1, **padding)

        ttk.Label(frame, text="Количество строк:").grid(row=5, column=0, sticky="w", **padding)
        self.rows_count_var = tk.StringVar(value="12")
        ttk.Spinbox(frame, from_=5, to=200, textvariable=self.rows_count_var, width=26).grid(row=5, column=1, **padding)

        ttk.Label(frame, text="Лист назначения:").grid(row=6, column=0, sticky="w", **padding)
        self.sheet_name_var = tk.StringVar(value="Сгенерированные отчеты")
        ttk.Entry(frame, textvariable=self.sheet_name_var, width=28).grid(row=6, column=1, **padding)

        ttk.Separator(frame).grid(row=7, column=0, columnspan=2, sticky="ew", pady=10)
        ttk.Button(frame, text="Сгенерировать и загрузить отчет", command=self.on_generate).grid(
            row=8, column=0, columnspan=2, pady=10
        )

    def _collect_params(self) -> ReportParams:
        try:
            date_from = datetime.strptime(self.date_from_var.get().strip(), "%d/%m/%Y")
            date_to = datetime.strptime(self.date_to_var.get().strip(), "%d/%m/%Y")
        except ValueError as exc:
            raise ValueError("Дата должна быть в формате дд/мм/гггг.") from exc

        if date_from > date_to:
            raise ValueError("Дата 'с' не может быть позже даты 'по'.")

        manager = self.manager_var.get().strip()
        if not manager:
            raise ValueError("Поле 'Менеджер' не должно быть пустым.")

        target_sheet = self.sheet_name_var.get().strip()
        if not target_sheet:
            raise ValueError("Поле 'Лист назначения' не должно быть пустым.")

        rows_count = int(self.rows_count_var.get())
        if rows_count < 1:
            raise ValueError("Количество строк должно быть больше нуля.")

        return ReportParams(
            date_from=date_from,
            date_to=date_to,
            department=self.department_var.get().strip(),
            manager=manager,
            report_type=self.report_type_var.get().strip(),
            rows_count=rows_count,
            target_sheet=target_sheet,
        )

    @staticmethod
    def _random_date(date_from: datetime, date_to: datetime) -> datetime:
        days = (date_to - date_from).days
        return date_from + timedelta(days=random.randint(0, max(days, 0)))

    def _generate_report_rows(self, params: ReportParams) -> list[list[str]]:
        rows: list[list[str]] = []
        for index in range(1, params.rows_count + 1):
            report_date = self._random_date(params.date_from, params.date_to).strftime("%d/%m/%Y")
            amount = Decimal(random.randint(5000, 120000)) / Decimal("100")
            status = random.choices(self.STATUSES, weights=[0.65, 0.25, 0.10], k=1)[0]
            rows.append(
                [
                    str(index),
                    report_date,
                    f"СД-{random.randint(10000, 99999)}",
                    random.choice(self.CLIENTS),
                    random.choice(self.CITIES),
                    f"{amount:.2f}",
                    status,
                    random.choice(("Новый заказ", "Доп. продажа", "Продление", "Промо-кампания")),
                ]
            )
        rows.sort(key=lambda row: datetime.strptime(row[1], "%d/%m/%Y"))
        return rows

    @staticmethod
    def _compute_totals(rows: list[list[str]]) -> tuple[Decimal, int]:
        total = sum((Decimal(row[5]) for row in rows), Decimal("0"))
        paid_count = sum(1 for row in rows if row[6] == "Оплачен")
        return total, paid_count

    def _ensure_sheet_exists(self, sheets_client: GoogleSheetsCRUD, sheet_title: str) -> int:
        try:
            return sheets_client.get_sheet_id_by_title(sheet_title)
        except ValueError:
            response = (
                sheets_client.service.spreadsheets()
                .batchUpdate(
                    spreadsheetId=sheets_client.spreadsheet_id,
                    body={"requests": [{"addSheet": {"properties": {"title": sheet_title}}}]},
                )
                .execute()
            )
            return response["replies"][0]["addSheet"]["properties"]["sheetId"]

    def _format_sheet(
        self,
        sheets_client: GoogleSheetsCRUD,
        sheet_id: int,
        data_rows_count: int,
    ) -> None:
        table_start_row = 5
        table_end_row = table_start_row + 1 + data_rows_count

        requests = [
            {
                "mergeCells": {
                    "range": {
                        "sheetId": sheet_id,
                        "startRowIndex": 0,
                        "endRowIndex": 1,
                        "startColumnIndex": 0,
                        "endColumnIndex": 8,
                    },
                    "mergeType": "MERGE_ALL",
                }
            },
            {
                "mergeCells": {
                    "range": {
                        "sheetId": sheet_id,
                        "startRowIndex": 1,
                        "endRowIndex": 2,
                        "startColumnIndex": 0,
                        "endColumnIndex": 8,
                    },
                    "mergeType": "MERGE_ALL",
                }
            },
            {
                "mergeCells": {
                    "range": {
                        "sheetId": sheet_id,
                        "startRowIndex": 2,
                        "endRowIndex": 3,
                        "startColumnIndex": 0,
                        "endColumnIndex": 8,
                    },
                    "mergeType": "MERGE_ALL",
                }
            },
            {
                "updateSheetProperties": {
                    "properties": {
                        "sheetId": sheet_id,
                        "gridProperties": {"frozenRowCount": table_start_row + 1},
                    },
                    "fields": "gridProperties.frozenRowCount",
                }
            },
            {
                "updateDimensionProperties": {
                    "range": {
                        "sheetId": sheet_id,
                        "dimension": "ROWS",
                        "startIndex": 0,
                        "endIndex": 1,
                    },
                    "properties": {"pixelSize": 42},
                    "fields": "pixelSize",
                }
            },
            {
                "updateDimensionProperties": {
                    "range": {
                        "sheetId": sheet_id,
                        "dimension": "ROWS",
                        "startIndex": 1,
                        "endIndex": 4,
                    },
                    "properties": {"pixelSize": 30},
                    "fields": "pixelSize",
                }
            },
            {
                "updateDimensionProperties": {
                    "range": {
                        "sheetId": sheet_id,
                        "dimension": "ROWS",
                        "startIndex": table_start_row,
                        "endIndex": table_start_row + 1,
                    },
                    "properties": {"pixelSize": 34},
                    "fields": "pixelSize",
                }
            },
            {
                "updateDimensionProperties": {
                    "range": {
                        "sheetId": sheet_id,
                        "dimension": "COLUMNS",
                        "startIndex": 0,
                        "endIndex": 1,
                    },
                    "properties": {"pixelSize": 48},
                    "fields": "pixelSize",
                }
            },
            {
                "updateDimensionProperties": {
                    "range": {
                        "sheetId": sheet_id,
                        "dimension": "COLUMNS",
                        "startIndex": 1,
                        "endIndex": 2,
                    },
                    "properties": {"pixelSize": 110},
                    "fields": "pixelSize",
                }
            },
            {
                "updateDimensionProperties": {
                    "range": {
                        "sheetId": sheet_id,
                        "dimension": "COLUMNS",
                        "startIndex": 2,
                        "endIndex": 3,
                    },
                    "properties": {"pixelSize": 130},
                    "fields": "pixelSize",
                }
            },
            {
                "updateDimensionProperties": {
                    "range": {
                        "sheetId": sheet_id,
                        "dimension": "COLUMNS",
                        "startIndex": 3,
                        "endIndex": 4,
                    },
                    "properties": {"pixelSize": 170},
                    "fields": "pixelSize",
                }
            },
            {
                "updateDimensionProperties": {
                    "range": {
                        "sheetId": sheet_id,
                        "dimension": "COLUMNS",
                        "startIndex": 4,
                        "endIndex": 5,
                    },
                    "properties": {"pixelSize": 130},
                    "fields": "pixelSize",
                }
            },
            {
                "updateDimensionProperties": {
                    "range": {
                        "sheetId": sheet_id,
                        "dimension": "COLUMNS",
                        "startIndex": 5,
                        "endIndex": 6,
                    },
                    "properties": {"pixelSize": 110},
                    "fields": "pixelSize",
                }
            },
            {
                "updateDimensionProperties": {
                    "range": {
                        "sheetId": sheet_id,
                        "dimension": "COLUMNS",
                        "startIndex": 6,
                        "endIndex": 7,
                    },
                    "properties": {"pixelSize": 110},
                    "fields": "pixelSize",
                }
            },
            {
                "updateDimensionProperties": {
                    "range": {
                        "sheetId": sheet_id,
                        "dimension": "COLUMNS",
                        "startIndex": 7,
                        "endIndex": 8,
                    },
                    "properties": {"pixelSize": 220},
                    "fields": "pixelSize",
                }
            },
            {
                "repeatCell": {
                    "range": {
                        "sheetId": sheet_id,
                        "startRowIndex": 0,
                        "endRowIndex": 1,
                        "startColumnIndex": 0,
                        "endColumnIndex": 8,
                    },
                    "cell": {
                        "userEnteredFormat": {
                            "backgroundColor": {"red": 0.12, "green": 0.36, "blue": 0.68},
                            "horizontalAlignment": "CENTER",
                            "verticalAlignment": "MIDDLE",
                            "textFormat": {
                                "fontFamily": "Arial",
                                "fontSize": 16,
                                "bold": True,
                                "foregroundColor": {"red": 1, "green": 1, "blue": 1},
                            },
                        }
                    },
                    "fields": "userEnteredFormat(backgroundColor,horizontalAlignment,verticalAlignment,textFormat)",
                }
            },
            {
                "repeatCell": {
                    "range": {
                        "sheetId": sheet_id,
                        "startRowIndex": 1,
                        "endRowIndex": 3,
                        "startColumnIndex": 0,
                        "endColumnIndex": 8,
                    },
                    "cell": {
                        "userEnteredFormat": {
                            "backgroundColor": {"red": 0.93, "green": 0.96, "blue": 0.99},
                            "horizontalAlignment": "LEFT",
                            "verticalAlignment": "MIDDLE",
                            "textFormat": {"fontFamily": "Arial", "fontSize": 11, "bold": True},
                        }
                    },
                    "fields": "userEnteredFormat(backgroundColor,horizontalAlignment,verticalAlignment,textFormat)",
                }
            },
            {
                "repeatCell": {
                    "range": {
                        "sheetId": sheet_id,
                        "startRowIndex": 3,
                        "endRowIndex": 4,
                        "startColumnIndex": 0,
                        "endColumnIndex": 3,
                    },
                    "cell": {
                        "userEnteredFormat": {
                            "backgroundColor": {"red": 1.0, "green": 0.96, "blue": 0.84},
                            "horizontalAlignment": "LEFT",
                            "verticalAlignment": "MIDDLE",
                            "textFormat": {"fontFamily": "Arial", "fontSize": 11, "bold": True},
                        }
                    },
                    "fields": "userEnteredFormat(backgroundColor,horizontalAlignment,verticalAlignment,textFormat)",
                }
            },
            {
                "repeatCell": {
                    "range": {
                        "sheetId": sheet_id,
                        "startRowIndex": table_start_row,
                        "endRowIndex": table_start_row + 1,
                        "startColumnIndex": 0,
                        "endColumnIndex": 8,
                    },
                    "cell": {
                        "userEnteredFormat": {
                            "backgroundColor": {"red": 0.21, "green": 0.53, "blue": 0.82},
                            "textFormat": {"bold": True},
                            "horizontalAlignment": "CENTER",
                            "verticalAlignment": "MIDDLE",
                            "textFormat": {
                                "fontFamily": "Arial",
                                "fontSize": 11,
                                "bold": True,
                                "foregroundColor": {"red": 1, "green": 1, "blue": 1},
                            },
                        }
                    },
                    "fields": "userEnteredFormat(backgroundColor,horizontalAlignment,verticalAlignment,textFormat)",
                }
            },
            {
                "repeatCell": {
                    "range": {
                        "sheetId": sheet_id,
                        "startRowIndex": table_start_row + 1,
                        "endRowIndex": table_end_row,
                        "startColumnIndex": 0,
                        "endColumnIndex": 8,
                    },
                    "cell": {
                        "userEnteredFormat": {
                            "backgroundColor": {"red": 0.98, "green": 0.99, "blue": 1.0},
                            "verticalAlignment": "MIDDLE",
                            "textFormat": {"fontFamily": "Arial", "fontSize": 10},
                        }
                    },
                    "fields": "userEnteredFormat(backgroundColor,verticalAlignment,textFormat)",
                }
            },
            {
                "repeatCell": {
                    "range": {
                        "sheetId": sheet_id,
                        "startRowIndex": table_start_row,
                        "endRowIndex": table_end_row,
                        "startColumnIndex": 0,
                        "endColumnIndex": 8,
                    },
                    "cell": {
                        "userEnteredFormat": {
                            "borders": {
                                "top": {"style": "SOLID", "color": {"red": 0.75, "green": 0.8, "blue": 0.86}},
                                "bottom": {"style": "SOLID", "color": {"red": 0.75, "green": 0.8, "blue": 0.86}},
                                "left": {"style": "SOLID", "color": {"red": 0.75, "green": 0.8, "blue": 0.86}},
                                "right": {"style": "SOLID", "color": {"red": 0.75, "green": 0.8, "blue": 0.86}},
                            }
                        }
                    },
                    "fields": "userEnteredFormat.borders",
                }
            },
            {
                "repeatCell": {
                    "range": {
                        "sheetId": sheet_id,
                        "startRowIndex": table_start_row + 1,
                        "endRowIndex": table_end_row,
                        "startColumnIndex": 5,
                        "endColumnIndex": 6,
                    },
                    "cell": {
                        "userEnteredFormat": {
                            "numberFormat": {"type": "NUMBER", "pattern": "#,##0.00"},
                            "horizontalAlignment": "RIGHT",
                            "textFormat": {"bold": True},
                        }
                    },
                    "fields": "userEnteredFormat(numberFormat,horizontalAlignment,textFormat)",
                }
            },
            {
                "repeatCell": {
                    "range": {
                        "sheetId": sheet_id,
                        "startRowIndex": table_start_row + 1,
                        "endRowIndex": table_end_row,
                        "startColumnIndex": 0,
                        "endColumnIndex": 8,
                    },
                    "cell": {"userEnteredFormat": {"wrapStrategy": "WRAP"}},
                    "fields": "userEnteredFormat.wrapStrategy",
                }
            },
        ]

        (
            sheets_client.service.spreadsheets()
            .batchUpdate(spreadsheetId=sheets_client.spreadsheet_id, body={"requests": requests})
            .execute()
        )

    def _write_report(self, params: ReportParams) -> int:
        load_dotenv()
        credentials_path = os.getenv("GOOGLE_SERVICE_ACCOUNT_FILE", "excel-factory-488716-39bf9fc212fe.json")
        spreadsheet_id = os.getenv("GOOGLE_SPREADSHEET_ID", "").strip()
        if not spreadsheet_id:
            raise ValueError("Перед загрузкой задайте GOOGLE_SPREADSHEET_ID в .env.")

        sheets_client = GoogleSheetsCRUD(credentials_file=credentials_path, spreadsheet_id=spreadsheet_id)
        sheet_id = self._ensure_sheet_exists(sheets_client, params.target_sheet)
        rows = self._generate_report_rows(params)
        total_amount, paid_count = self._compute_totals(rows)

        title = f"{params.report_type} отчет: {params.department}"
        metadata_rows = [
            [title, "", "", "", "", "", "", ""],
            [f"Период: {params.date_from:%d/%m/%Y} - {params.date_to:%d/%m/%Y}", "", "", "", "", "", "", ""],
            [f"Менеджер: {params.manager}", "", "", "", "", "", "", ""],
            [f"Строк: {len(rows)}", f"Оплачено: {paid_count}", f"Сумма итого: {total_amount:.2f}", "", "", "", "", ""],
            ["", "", "", "", "", "", "", ""],
            ["№", "Дата", "Транзакция", "Клиент", "Город", "Сумма", "Статус", "Комментарий"],
        ]
        all_values = metadata_rows + rows

        sheet_range = f"'{params.target_sheet}'!A1:H{len(all_values)}"
        sheets_client.delete(f"'{params.target_sheet}'!A:Z")
        sheets_client.update(sheet_range, all_values)
        self._format_sheet(sheets_client, sheet_id, len(rows))
        return len(rows)

    def on_generate(self) -> None:
        try:
            params = self._collect_params()
            created_rows = self._write_report(params)
        except Exception as exc:
            messagebox.showerror("Ошибка", str(exc))
            return

        messagebox.showinfo(
            "Готово",
            f"Отчет загружен в Google Sheets.\nСгенерировано строк: {created_rows}\nЛист: {params.target_sheet}",
        )


def main() -> None:
    root = tk.Tk()
    style = ttk.Style(root)
    if "clam" in style.theme_names():
        style.theme_use("clam")
    RandomReportApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
