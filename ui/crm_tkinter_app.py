from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from urllib import error, parse, request
import webbrowser

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

class APIClient:
    def __init__(self, base_url: str) -> None:
        self.base_url = base_url.rstrip("/")

    def set_base_url(self, base_url: str) -> None:
        self.base_url = base_url.rstrip("/")

    def _request(self, method: str, path: str, payload: dict | None = None, params: dict | None = None):
        url = f"{self.base_url}{path}"
        if params:
            url = f"{url}?{parse.urlencode(params)}"

        data = None
        headers = {}
        if payload is not None:
            data = json.dumps(payload).encode("utf-8")
            headers["Content-Type"] = "application/json"

        req = request.Request(url=url, method=method, data=data, headers=headers)
        try:
            with request.urlopen(req, timeout=10) as response:
                body = response.read().decode("utf-8")
                if not body:
                    return {}
                return json.loads(body)
        except error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace")
            raise RuntimeError(f"HTTP {exc.code}: {body}") from exc
        except error.URLError as exc:
            raise RuntimeError(f"Ошибка соединения: {exc.reason}") from exc

    def get(self, path: str, params: dict | None = None):
        return self._request("GET", path, params=params)

    def post(self, path: str, payload: dict):
        return self._request("POST", path, payload=payload)

    def patch(self, path: str, payload: dict | None = None):
        return self._request("PATCH", path, payload=payload or {})

    def delete(self, path: str):
        return self._request("DELETE", path)


class GoogleSettingsStore:
    def __init__(self, project_root: Path) -> None:
        self.project_root = project_root
        self.settings_path = self.project_root / "ui" / "google_settings.txt"

    def default_settings(self) -> dict[str, str]:
        integration_dir = self.project_root / "integrations" / "google"
        client_secret = next(integration_dir.glob("client_secret*.json"), integration_dir / "client_secret.json")
        service_account = next(integration_dir.glob("excel-factory*.json"), integration_dir / "service_account.json")
        token_file = integration_dir / "google_oauth_token.json"
        return {
            "client_secret_file": str(client_secret),
            "token_file": str(token_file),
            "sheets_credentials_file": str(service_account),
            "drive_folder_id": "",
        }

    def load(self) -> dict[str, str]:
        settings = self.default_settings()
        if not self.settings_path.exists():
            return settings

        for line in self.settings_path.read_text(encoding="utf-8").splitlines():
            if not line.strip() or "=" not in line:
                continue
            key, value = line.split("=", 1)
            settings[key.strip()] = value.strip()
        return settings

    def save(self, settings: dict[str, str]) -> None:
        lines = [f"{key}={value}" for key, value in settings.items()]
        self.settings_path.write_text("\n".join(lines), encoding="utf-8")


class GoogleSettingsDialog(tk.Toplevel):
    def __init__(self, parent: tk.Widget, settings_store: GoogleSettingsStore) -> None:
        super().__init__(parent)
        self.title("Настройки Google интеграции")
        self.resizable(False, False)
        self.store = settings_store
        self.result: dict[str, str] | None = None

        self.values = self.store.load()

        self.client_secret_var = tk.StringVar(value=self.values.get("client_secret_file", ""))
        self.token_var = tk.StringVar(value=self.values.get("token_file", ""))
        self.sheets_credentials_var = tk.StringVar(value=self.values.get("sheets_credentials_file", ""))
        self.folder_id_var = tk.StringVar(value=self.values.get("drive_folder_id", ""))

        self._build_ui()
        self.transient(parent)
        self.grab_set()

    def _build_ui(self) -> None:
        frame = ttk.Frame(self, padding=10)
        frame.pack(fill="both", expand=True)

        ttk.Label(frame, text="Путь к файлу сервисного аккаунта (JSON):").grid(row=0, column=0, sticky="w", pady=4)
        ttk.Entry(frame, textvariable=self.sheets_credentials_var, width=56).grid(row=1, column=0, sticky="ew")
        ttk.Button(frame, text="О", command=lambda: self._pick_json(self.sheets_credentials_var)).grid(
            row=1, column=1, padx=6
        )

        ttk.Label(frame, text="Путь к client_secret файлу (JSON):").grid(row=2, column=0, sticky="w", pady=4)
        ttk.Entry(frame, textvariable=self.client_secret_var, width=56).grid(row=3, column=0, sticky="ew")
        ttk.Button(frame, text="Выбрать JSON", command=lambda: self._pick_json(self.client_secret_var)).grid(
            row=3, column=1, padx=6
        )

        ttk.Label(frame, text="ID папки в Google Drive (опционально):").grid(row=4, column=0, sticky="w", pady=4)
        ttk.Entry(frame, textvariable=self.folder_id_var, width=56).grid(row=5, column=0, sticky="ew")
        ttk.Button(frame, text="Вставить", command=self._paste_folder_id).grid(row=5, column=1, padx=6)

        info_text = (
            "Для работы экспорта отчетов необходимо:\n\n"
            "1. Создать сервисный аккаунт в Google Cloud Console\n"
            "2. Скачать JSON ключ сервисного аккаунта\n"
            "3. Создать OAuth2 клиент и скачать client_secret.json\n"
            "4. При первом использовании будет открыт браузер для авторизации\n"
            "5. (Опционально) Указать ID папки в Google Drive для сохранения отчетов"
        )
        info_box = tk.Text(frame, height=8, width=76)
        info_box.grid(row=6, column=0, columnspan=2, sticky="ew", pady=(10, 0))
        info_box.insert("1.0", info_text)
        info_box.configure(state="disabled")

        btns = ttk.Frame(frame)
        btns.grid(row=7, column=0, columnspan=2, sticky="e", pady=(10, 0))
        ttk.Button(btns, text="Отмена", command=self.destroy).pack(side="right", padx=4)
        ttk.Button(btns, text="Сохранить", command=self._save).pack(side="right", padx=4)

    def _pick_json(self, target: tk.StringVar) -> None:
        selected = filedialog.askopenfilename(
            title="Выберите JSON файл",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")],
        )
        if selected:
            target.set(selected)

    def _paste_folder_id(self) -> None:
        try:
            clipboard = self.clipboard_get().strip()
            self.folder_id_var.set(clipboard)
        except tk.TclError:
            messagebox.showwarning("Буфер обмена", "Не удалось прочитать буфер обмена.", parent=self)

    def _save(self) -> None:
        current = self.store.load()
        settings = {
            "client_secret_file": self.client_secret_var.get().strip(),
            "token_file": current.get("token_file", self.token_var.get().strip()),
            "sheets_credentials_file": self.sheets_credentials_var.get().strip(),
            "drive_folder_id": self.folder_id_var.get().strip(),
        }
        self.store.save(settings)
        self.result = settings
        self.destroy()


class GoogleExporter:
    def __init__(self, project_root: Path) -> None:
        self.settings_store = GoogleSettingsStore(project_root)

    def load_settings(self) -> dict[str, str]:
        return self.settings_store.load()

    def export_report(self, report_name: str, headers: list[str], rows: list[list[str]]) -> dict[str, str]:
        from integrations.google.google_drive_crud import GoogleDriveCRUD
        from integrations.google.google_sheets_crud import GoogleSheetsCRUD

        settings = self.settings_store.load()

        folder_id = settings["drive_folder_id"]
        if not folder_id:
            raise RuntimeError("Укажите ID папки Google Drive в настройках интеграции.")

        drive_client = GoogleDriveCRUD(
            client_secret_file=settings["client_secret_file"],
            token_file=settings["token_file"],
        )
        created = drive_client.create_google_sheet(name=report_name, folder_id=folder_id)
        spreadsheet_id = str(created["id"])

        sheets_client = GoogleSheetsCRUD(
            credentials_file=settings["sheets_credentials_file"],
            spreadsheet_id=spreadsheet_id,
        )
        first_sheet_title = sheets_client.get_first_sheet_title()

        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        body: list[list[str]] = [headers]
        body.extend(rows)
        body.extend(
            [
                [""],
                ["Сводка", ""],
                ["Количество строк", str(len(rows))],
                ["Дата выгрузки", timestamp],
            ]
        )
        sheets_client.update(range_name=f"'{first_sheet_title}'!A1", values=body)

        return {
            "spreadsheet_id": spreadsheet_id,
            "url": f"https://docs.google.com/spreadsheets/d/{spreadsheet_id}",
        }


class RecordDialog(tk.Toplevel):
    def __init__(self, parent: tk.Widget, title: str, fields: list[dict], initial: dict | None = None) -> None:
        super().__init__(parent)
        self.title(title)
        self.resizable(False, False)
        self.result: dict | None = None
        self._fields = fields
        self._widgets: dict[str, tk.Widget] = {}
        self._initial = initial or {}

        self.columnconfigure(1, weight=1)

        for row, field in enumerate(fields):
            ttk.Label(self, text=field["label"]).grid(row=row, column=0, padx=8, pady=6, sticky="w")
            name = field["name"]
            options = field.get("options")
            value = self._initial.get(name)

            if options:
                widget = ttk.Combobox(self, values=options, state="readonly")
                widget.set("" if value is None else str(value))
            else:
                widget = ttk.Entry(self, width=40)
                widget.insert(0, "" if value is None else str(value))

            widget.grid(row=row, column=1, padx=8, pady=6, sticky="ew")
            self._widgets[name] = widget

        button_row = len(fields)
        btn_frame = ttk.Frame(self)
        btn_frame.grid(row=button_row, column=0, columnspan=2, padx=8, pady=10, sticky="e")
        ttk.Button(btn_frame, text="Отмена", command=self.destroy).pack(side="right", padx=4)
        ttk.Button(btn_frame, text="Сохранить", command=self._on_save).pack(side="right", padx=4)

        self.transient(parent)
        self.grab_set()

    def _parse_value(self, raw_value: str, field: dict):
        if raw_value == "":
            if field.get("required", False):
                raise ValueError(f"Поле '{field['label']}' обязательно")
            return None

        value_type = field.get("type", "str")
        if value_type == "int":
            return int(raw_value)
        if value_type == "float":
            return float(raw_value)
        return raw_value

    def _on_save(self) -> None:
        data: dict = {}
        try:
            for field in self._fields:
                name = field["name"]
                widget = self._widgets[name]
                raw = widget.get().strip()  # type: ignore[attr-defined]
                data[name] = self._parse_value(raw, field)
        except ValueError as exc:
            messagebox.showerror("Ошибка валидации", str(exc), parent=self)
            return

        self.result = data
        self.destroy()


class EntityTab(ttk.Frame):
    def __init__(
        self,
        parent: tk.Widget,
        api: APIClient,
        title: str,
        list_path: str,
        create_path: str,
        update_path_template: str,
        delete_path_template: str,
        columns: list[str],
        fields: list[dict],
        export_callback,
        search_path: str | None = None,
    ) -> None:
        super().__init__(parent)
        self.api = api
        self.title = title
        self.list_path = list_path
        self.create_path = create_path
        self.update_path_template = update_path_template
        self.delete_path_template = delete_path_template
        self.search_path = search_path
        self.columns = columns
        self.fields = fields
        self.export_callback = export_callback

        self.search_var = tk.StringVar()
        self._build_ui()
        self.refresh()

    def _build_ui(self) -> None:
        top = ttk.Frame(self)
        top.pack(fill="x", padx=8, pady=6)

        if self.search_path:
            ttk.Label(top, text="Поиск:").pack(side="left")
            entry = ttk.Entry(top, textvariable=self.search_var, width=40)
            entry.pack(side="left", padx=6)
            entry.bind("<Return>", lambda _event: self.search())
            ttk.Button(top, text="Найти", command=self.search).pack(side="left", padx=4)

        ttk.Button(top, text="Обновить", command=self.refresh).pack(side="right", padx=4)
        ttk.Button(top, text="Удалить", command=self.delete_selected).pack(side="right", padx=4)
        ttk.Button(top, text="Изменить", command=self.edit_selected).pack(side="right", padx=4)
        ttk.Button(top, text="Создать", command=self.create_record).pack(side="right", padx=4)
        ttk.Button(top, text="Выгрузить отчет", command=self.export_report).pack(side="right", padx=4)

        table_frame = ttk.Frame(self)
        table_frame.pack(fill="both", expand=True, padx=8, pady=8)

        self.tree = ttk.Treeview(table_frame, columns=self.columns, show="headings")
        self.tree.pack(side="left", fill="both", expand=True)

        vsb = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        vsb.pack(side="right", fill="y")
        self.tree.configure(yscrollcommand=vsb.set)

        for col in self.columns:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=130, anchor="w")

    def _extract_selected(self) -> dict | None:
        selected = self.tree.selection()
        if not selected:
            return None
        item = self.tree.item(selected[0])
        values = item.get("values", [])
        return dict(zip(self.columns, values))

    def _load_data(self, rows: list[dict]) -> None:
        for item in self.tree.get_children():
            self.tree.delete(item)

        for row in rows:
            values = [row.get(col) for col in self.columns]
            self.tree.insert("", "end", values=values)

    def _collect_table_rows(self) -> list[list[str]]:
        result: list[list[str]] = []
        for item_id in self.tree.get_children():
            row_values = self.tree.item(item_id).get("values", [])
            result.append(["" if value is None else str(value) for value in row_values])
        return result

    def refresh(self) -> None:
        try:
            rows = self.api.get(self.list_path)
            self._load_data(rows)
        except Exception as exc:  # noqa: BLE001
            messagebox.showerror(self.title, str(exc), parent=self)

    def search(self) -> None:
        query = self.search_var.get().strip()
        if not self.search_path:
            return
        if not query:
            self.refresh()
            return
        try:
            rows = self.api.get(self.search_path, params={"q": query})
            self._load_data(rows)
        except Exception as exc:  # noqa: BLE001
            messagebox.showerror(self.title, str(exc), parent=self)

    def export_report(self) -> None:
        rows = self._collect_table_rows()
        if not rows:
            if not messagebox.askyesno(self.title, "Таблица пустая. Все равно выгрузить пустой отчет?", parent=self):
                return
        self.export_callback(self.title, self.columns, rows)

    def create_record(self) -> None:
        dialog = RecordDialog(self, f"Создать: {self.title}", self.fields)
        self.wait_window(dialog)
        if not dialog.result:
            return

        try:
            self.api.post(self.create_path, dialog.result)
            self.refresh()
        except Exception as exc:  # noqa: BLE001
            messagebox.showerror(self.title, str(exc), parent=self)

    def edit_selected(self) -> None:
        selected = self._extract_selected()
        if not selected:
            messagebox.showwarning(self.title, "Сначала выберите строку.", parent=self)
            return

        record_id = selected.get("id")
        if record_id is None:
            messagebox.showwarning(self.title, "В выбранной строке нет id.", parent=self)
            return

        initial = {field["name"]: selected.get(field["name"]) for field in self.fields}
        dialog = RecordDialog(self, f"Изменить: {self.title}", self.fields, initial=initial)
        self.wait_window(dialog)
        if not dialog.result:
            return

        try:
            path = self.update_path_template.format(id=record_id)
            self.api.patch(path, dialog.result)
            self.refresh()
        except Exception as exc:  # noqa: BLE001
            messagebox.showerror(self.title, str(exc), parent=self)

    def delete_selected(self) -> None:
        selected = self._extract_selected()
        if not selected:
            messagebox.showwarning(self.title, "Сначала выберите строку.", parent=self)
            return

        record_id = selected.get("id")
        if record_id is None:
            messagebox.showwarning(self.title, "В выбранной строке нет id.", parent=self)
            return

        if not messagebox.askyesno(self.title, f"Удалить запись id={record_id}?", parent=self):
            return

        try:
            path = self.delete_path_template.format(id=record_id)
            self.api.delete(path)
            self.refresh()
        except Exception as exc:  # noqa: BLE001
            messagebox.showerror(self.title, str(exc), parent=self)


class ClientsTab(EntityTab):
    def __init__(self, parent: tk.Widget, api: APIClient, export_callback) -> None:
        fields = [
            {"name": "name", "label": "Имя", "required": True},
            {"name": "email", "label": "Email"},
            {"name": "phone", "label": "Телефон"},
            {"name": "status", "label": "Статус", "options": ["active", "archived", "deleted"], "required": True},
            {"name": "notes", "label": "Заметки"},
        ]
        super().__init__(
            parent=parent,
            api=api,
            title="Клиенты",
            list_path="/clients",
            create_path="/clients",
            update_path_template="/clients/{id}",
            delete_path_template="/clients/{id}",
            columns=["id", "name", "email", "phone", "status", "notes", "created_at", "updated_at"],
            fields=fields,
            export_callback=export_callback,
            search_path="/clients/search",
        )

        button = ttk.Button(self, text="Архивировать выбранного", command=self.archive_selected)
        button.pack(anchor="e", padx=8, pady=(0, 8))

    def create_record(self) -> None:
        create_fields = [f for f in self.fields if f["name"] != "status"]
        dialog = RecordDialog(self, "Создать клиента", create_fields)
        self.wait_window(dialog)
        if not dialog.result:
            return
        try:
            self.api.post("/clients", dialog.result)
            self.refresh()
        except Exception as exc:  # noqa: BLE001
            messagebox.showerror("Клиенты", str(exc), parent=self)

    def archive_selected(self) -> None:
        selected = self._extract_selected()
        if not selected:
            messagebox.showwarning("Клиенты", "Сначала выберите строку.", parent=self)
            return
        try:
            self.api.patch(f"/clients/{selected['id']}/archive")
            self.refresh()
        except Exception as exc:  # noqa: BLE001
            messagebox.showerror("Клиенты", str(exc), parent=self)


class DealsTab(EntityTab):
    def __init__(self, parent: tk.Widget, api: APIClient, export_callback) -> None:
        fields = [
            {"name": "title", "label": "Название", "required": True},
            {"name": "description", "label": "Описание"},
            {"name": "amount", "label": "Сумма", "type": "float", "required": True},
            {"name": "status", "label": "Статус", "options": ["new", "in_progress", "won", "lost", "archived"], "required": True},
            {"name": "client_id", "label": "ID клиента", "type": "int"},
        ]
        super().__init__(
            parent=parent,
            api=api,
            title="Сделки",
            list_path="/deals",
            create_path="/deals",
            update_path_template="/deals/{id}",
            delete_path_template="/deals/{id}",
            columns=["id", "title", "description", "amount", "status", "client_id", "created_at", "updated_at"],
            fields=fields,
            export_callback=export_callback,
            search_path="/deals/search",
        )


class OrdersTab(EntityTab):
    def __init__(self, parent: tk.Widget, api: APIClient, export_callback) -> None:
        fields = [
            {"name": "order_number", "label": "Номер заказа", "required": True},
            {"name": "description", "label": "Описание"},
            {"name": "total_amount", "label": "Итоговая сумма", "type": "float", "required": True},
            {"name": "status", "label": "Статус", "options": ["new", "paid", "shipped", "completed", "canceled"], "required": True},
            {"name": "client_id", "label": "ID клиента", "type": "int"},
            {"name": "deal_id", "label": "ID сделки", "type": "int"},
        ]
        super().__init__(
            parent=parent,
            api=api,
            title="Заказы",
            list_path="/orders",
            create_path="/orders",
            update_path_template="/orders/{id}",
            delete_path_template="/orders/{id}",
            columns=["id", "order_number", "description", "total_amount", "status", "client_id", "deal_id", "created_at", "updated_at"],
            fields=fields,
            export_callback=export_callback,
        )


class TasksTab(EntityTab):
    def __init__(self, parent: tk.Widget, api: APIClient, export_callback) -> None:
        fields = [
            {"name": "title", "label": "Название", "required": True},
            {"name": "description", "label": "Описание"},
            {"name": "status", "label": "Статус", "options": ["todo", "done"], "required": True},
            {"name": "due_date", "label": "Срок (ISO или текст)"},
            {"name": "client_id", "label": "ID клиента", "type": "int"},
            {"name": "deal_id", "label": "ID сделки", "type": "int"},
        ]
        super().__init__(
            parent=parent,
            api=api,
            title="Задачи",
            list_path="/tasks",
            create_path="/tasks",
            update_path_template="/tasks/{id}",
            delete_path_template="/tasks/{id}",
            columns=["id", "title", "description", "status", "due_date", "client_id", "deal_id", "created_at", "updated_at"],
            fields=fields,
            export_callback=export_callback,
        )

        button = ttk.Button(self, text="Переключить done/todo", command=self.toggle_done)
        button.pack(anchor="e", padx=8, pady=(0, 8))

    def toggle_done(self) -> None:
        selected = self._extract_selected()
        if not selected:
            messagebox.showwarning("Задачи", "Сначала выберите строку.", parent=self)
            return

        task_id = selected["id"]
        done_now = str(selected.get("status", "")).lower() == "done"
        try:
            self.api.patch(f"/tasks/{task_id}/done", {"done": not done_now})
            self.refresh()
        except Exception as exc:  # noqa: BLE001
            messagebox.showerror("Задачи", str(exc), parent=self)


class ManagementWindow(tk.Toplevel):
    def __init__(self, parent: tk.Widget, title: str, tab_factory) -> None:
        super().__init__(parent)
        self.title(title)
        self.geometry("1200x700")
        self.minsize(980, 560)
        tab = tab_factory(self)
        tab.pack(fill="both", expand=True)


class CRMDesktopApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Mini CRM System")
        self.geometry("640x560")
        self.minsize(620, 540)

        self.project_root = Path(__file__).resolve().parents[1]
        self.google_exporter = GoogleExporter(self.project_root)

        self.base_url_var = tk.StringVar(value="http://localhost:8000")
        self.api = APIClient(self.base_url_var.get())

        self._build_start_screen()

    def _build_start_screen(self) -> None:
        container = ttk.Frame(self, padding=20)
        container.pack(fill="both", expand=True)

        ttk.Label(container, text="Mini CRM System", font=("Segoe UI", 20, "bold")).pack(pady=(40, 26))

        buttons_frame = ttk.Frame(container)
        buttons_frame.pack()

        ttk.Button(
            buttons_frame,
            text="Управление клиентами",
            width=28,
            command=self.open_clients_window,
        ).pack(pady=8)
        ttk.Button(
            buttons_frame,
            text="Управление сделками",
            width=28,
            command=self.open_deals_window,
        ).pack(pady=8)
        ttk.Button(
            buttons_frame,
            text="Управление задачами",
            width=28,
            command=self.open_tasks_window,
        ).pack(pady=8)
        ttk.Button(
            buttons_frame,
            text="Управление заказами",
            width=28,
            command=self.open_orders_window,
        ).pack(pady=8)

        ttk.Separator(container).pack(fill="x", pady=20)

        footer = ttk.Frame(container)
        footer.pack()
        ttk.Button(footer, text="Настройки Google", command=self.open_google_settings).pack(pady=8)
        ttk.Button(footer, text="Проверить подключение", command=self.check_health).pack(pady=6)
        ttk.Label(footer, text=f"Подключение к {self.base_url_var.get()}").pack(pady=6)

    def open_clients_window(self) -> None:
        ManagementWindow(self, "Управление клиентами", lambda parent: ClientsTab(parent, self.api, self.export_to_google))

    def open_deals_window(self) -> None:
        ManagementWindow(self, "Управление сделками", lambda parent: DealsTab(parent, self.api, self.export_to_google))

    def open_orders_window(self) -> None:
        ManagementWindow(self, "Управление заказами", lambda parent: OrdersTab(parent, self.api, self.export_to_google))

    def open_tasks_window(self) -> None:
        ManagementWindow(self, "Управление задачами", lambda parent: TasksTab(parent, self.api, self.export_to_google))

    def open_google_settings(self) -> None:
        dialog = GoogleSettingsDialog(self, self.google_exporter.settings_store)
        self.wait_window(dialog)
        if dialog.result:
            messagebox.showinfo("Google", "Настройки Google сохранены в текстовый файл.", parent=self)

    def check_health(self) -> None:
        try:
            response = self.api.get("/health")
            messagebox.showinfo("Бэкенд", f"Сервис доступен: {response}", parent=self)
        except Exception as exc:  # noqa: BLE001
            messagebox.showerror("Бэкенд", str(exc), parent=self)

    def export_to_google(self, tab_title: str, headers: list[str], rows: list[list[str]]) -> None:
        report_name = f"Отчет_{tab_title}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        try:
            result = self.google_exporter.export_report(report_name=report_name, headers=headers, rows=rows)
            self._show_export_success_dialog(result["url"])
        except Exception as exc:  # noqa: BLE001
            messagebox.showerror("Ошибка экспорта", str(exc), parent=self)

    def _show_export_success_dialog(self, url: str) -> None:
        dialog = tk.Toplevel(self)
        dialog.title("Экспорт завершен")
        dialog.resizable(False, False)
        dialog.transient(self)
        dialog.grab_set()

        frame = ttk.Frame(dialog, padding=12)
        frame.pack(fill="both", expand=True)

        ttk.Label(frame, text="Таблица успешно создана в Google Sheets.").pack(anchor="w", pady=(0, 8))
        ttk.Label(frame, text="Ссылка:").pack(anchor="w")
        link_entry = ttk.Entry(frame, width=70)
        link_entry.insert(0, url)
        link_entry.configure(state="readonly")
        link_entry.pack(fill="x", pady=(2, 10))

        btns = ttk.Frame(frame)
        btns.pack(anchor="e")

        def open_link() -> None:
            webbrowser.open(url)

        ttk.Button(btns, text="Открыть", command=open_link).pack(side="right", padx=4)
        ttk.Button(btns, text="Закрыть", command=dialog.destroy).pack(side="right", padx=4)


def main() -> None:
    app = CRMDesktopApp()
    app.mainloop()


if __name__ == "__main__":
    main()
