import csv
import sqlite3
from datetime import datetime
from pathlib import Path

from kivy.lang import Builder
from kivy.metrics import dp
from kivymd.app import MDApp
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.button import MDButton, MDButtonText, MDIconButton
from kivymd.uix.dialog import (
    MDDialog,
    MDDialogButtonContainer,
    MDDialogContentContainer,
    MDDialogHeadlineText,
)
from kivymd.uix.label import MDLabel
from kivymd.uix.list import (
    MDList,
    MDListItem,
    MDListItemHeadlineText,
    MDListItemLeadingIcon,
    MDListItemSupportingText,
    MDListItemTertiaryText,
    MDListItemTrailingIcon,
)
from kivymd.uix.screen import MDScreen
from kivymd.uix.scrollview import MDScrollView
from kivymd.uix.selectioncontrol import MDCheckbox
from kivymd.uix.textfield import MDTextField, MDTextFieldHintText

DB_PATH = Path(__file__).with_name("tasks.db")
CSV_PATH = Path(__file__).with_name("tasks_export.csv")


class TaskDatabase:
    """SQLite persistence layer for tasks."""

    def __init__(self, db_path: Path = DB_PATH):
        self.db_path = db_path
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS tasks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    priority TEXT NOT NULL DEFAULT 'Medium',
                    tag TEXT NOT NULL DEFAULT '#general',
                    completed INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL
                )
                """
            )
            conn.commit()

    def add_task(self, title: str, priority: str, tag: str) -> int:
        created_at = datetime.now().strftime("%Y-%m-%d %H:%M")
        clean_tag = tag.strip() if tag.strip() else "#general"
        if not clean_tag.startswith("#"):
            clean_tag = f"#{clean_tag}"
        clean_priority = priority.strip().capitalize()
        if clean_priority not in ("High", "Medium", "Low"):
            clean_priority = "Medium"

        with self._connect() as conn:
            cursor = conn.execute(
                """
                INSERT INTO tasks (title, priority, tag, completed, created_at)
                VALUES (?, ?, ?, 0, ?)
                """,
                (title.strip(), clean_priority, clean_tag, created_at),
            )
            conn.commit()
            return int(cursor.lastrowid)

    def list_tasks(self, filter_mode: str = "All", search: str = "") -> list[dict]:
        query = "SELECT id, title, priority, tag, completed, created_at FROM tasks"
        conditions = []
        params: list[object] = []

        if filter_mode == "Pending":
            conditions.append("completed = 0")
        elif filter_mode == "Done":
            conditions.append("completed = 1")

        if search.strip():
            term = f"%{search.strip()}%"
            conditions.append("(title LIKE ? OR tag LIKE ? OR priority LIKE ?)")
            params.extend([term, term, term])

        if conditions:
            query += " WHERE " + " AND ".join(conditions)

        query += """
            ORDER BY completed ASC,
            CASE priority WHEN 'High' THEN 1 WHEN 'Medium' THEN 2 ELSE 3 END,
            id DESC
        """

        with self._connect() as conn:
            rows = conn.execute(query, params).fetchall()
            return [dict(row) for row in rows]

    def set_completed(self, task_id: int, completed: bool) -> None:
        with self._connect() as conn:
            conn.execute(
                "UPDATE tasks SET completed = ? WHERE id = ?",
                (1 if completed else 0, task_id),
            )
            conn.commit()

    def delete_task(self, task_id: int) -> None:
        with self._connect() as conn:
            conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
            conn.commit()

    def export_csv(self, csv_path: Path = CSV_PATH) -> Path:
        tasks = self.list_tasks(filter_mode="All")
        with open(csv_path, mode="w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(
                f,
                fieldnames=["id", "title", "priority", "tag", "completed", "created_at"],
            )
            writer.writeheader()
            writer.writerows(tasks)
        return csv_path


KV = """
MDScreen:
    md_bg_color: app.theme_cls.backgroundColor

    MDBoxLayout:
        orientation: "vertical"

        MDTopAppBar:
            type: "small"

            MDTopAppBarLeadingButtonContainer:
                MDActionTopAppBarButton:
                    icon: "theme-light-dark"
                    on_release: app.toggle_theme()

            MDTopAppBarTitle:
                text: "TaskFlow KivyMD"

            MDTopAppBarTrailingButtonContainer:
                MDActionTopAppBarButton:
                    icon: "file-export-outline"
                    on_release: app.export_tasks_csv()

        MDBoxLayout:
            orientation: "horizontal"
            adaptive_height: True
            padding: dp(12), dp(8), dp(12), dp(4)
            spacing: dp(8)

            MDTextField:
                id: search_field
                mode: "outlined"
                size_hint_x: 1
                on_text: app.refresh_tasks()

                MDTextFieldHintText:
                    text: "Search title, #tag, or priority"

            MDButton:
                style: "filled"
                pos_hint: {"center_y": 0.5}
                on_release: app.open_add_dialog()

                MDButtonText:
                    text: "Add Task"

        MDBoxLayout:
            orientation: "horizontal"
            adaptive_height: True
            padding: dp(12), dp(4), dp(12), dp(8)
            spacing: dp(8)

            MDButton:
                style: "tonal"
                on_release: app.set_filter("All")

                MDButtonText:
                    text: "All"

            MDButton:
                style: "tonal"
                on_release: app.set_filter("Pending")

                MDButtonText:
                    text: "Pending"

            MDButton:
                style: "tonal"
                on_release: app.set_filter("Done")

                MDButtonText:
                    text: "Done"

            MDLabel:
                id: status_label
                text: "0 tasks"
                halign: "right"
                pos_hint: {"center_y": 0.5}

        MDScrollView:
            MDList:
                id: task_list
"""


class TodoKivyMDApp(MDApp):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.db = TaskDatabase()
        self.current_filter = "All"
        self._dialog: MDDialog | None = None

    def build(self):
        self.theme_cls.theme_style = "Light"
        self.theme_cls.primary_palette = "Teal"
        return Builder.load_string(KV)

    def on_start(self):
        if not self.db.list_tasks():
            self.db.add_task("Design SQLite schema & indexes", "High", "#backend")
            self.db.add_task("Write unit tests for TaskDatabase", "Medium", "#qa")
            self.db.add_task("Review pull request notes", "Low", "#team")
        self.refresh_tasks()

    def toggle_theme(self):
        self.theme_cls.theme_style = (
            "Dark" if self.theme_cls.theme_style == "Light" else "Light"
        )

    def set_filter(self, filter_mode: str):
        self.current_filter = filter_mode
        self.refresh_tasks()

    def _priority_icon(self, priority: str, completed: bool) -> str:
        if completed:
            return "check-circle"
        return {
            "High": "alert-circle",
            "Medium": "clock-outline",
            "Low": "arrow-down-circle-outline",
        }.get(priority, "checkbox-blank-circle-outline")

    def refresh_tasks(self):
        task_list: MDList = self.root.ids.task_list
        search_text = self.root.ids.search_field.text
        tasks = self.db.list_tasks(filter_mode=self.current_filter, search=search_text)

        task_list.clear_widgets()
        pending_count = sum(1 for t in tasks if not t["completed"])
        self.root.ids.status_label.text = (
            f"{self.current_filter}: {len(tasks)} ({pending_count} pending)"
        )

        if not tasks:
            empty_item = MDListItem(
                MDListItemHeadlineText(text="No matching tasks"),
                MDListItemSupportingText(
                    text="Tap 'Add Task' or clear your search/filter."
                ),
            )
            task_list.add_widget(empty_item)
            return

        for task in tasks:
            is_done = bool(task["completed"])
            task_id = int(task["id"])
            headline_text = (
                f"[s]{task['title']}[/s]" if is_done else task["title"]
            )

            checkbox = MDCheckbox(
                active=is_done,
                pos_hint={"center_y": 0.5},
            )
            checkbox.bind(
                active=lambda cb, value, tid=task_id: self._on_checkbox_toggle(tid, value)
            )

            delete_btn = MDIconButton(
                icon="trash-can-outline",
                pos_hint={"center_y": 0.5},
                on_release=lambda btn, tid=task_id: self._on_delete_task(tid),
            )

            item = MDListItem(
                MDListItemLeadingIcon(
                    icon=self._priority_icon(task["priority"], is_done)
                ),
                MDListItemHeadlineText(
                    text=headline_text,
                    markup=True,
                ),
                MDListItemSupportingText(
                    text=f"Priority: {task['priority']}  •  Tag: {task['tag']}"
                ),
                MDListItemTertiaryText(
                    text=f"Created: {task['created_at']}"
                ),
                checkbox,
                MDListItemTrailingIcon(),
                on_release=lambda inst, tid=task_id, cur=is_done: self._on_checkbox_toggle(
                    tid, not cur
                ),
            )
            # Attach delete_btn cleanly to the trailing container
            item.add_widget(delete_btn)
            task_list.add_widget(item)

    def _on_checkbox_toggle(self, task_id: int, completed: bool):
        self.db.set_completed(task_id, completed)
        self.refresh_tasks()

    def _on_delete_task(self, task_id: int):
        self.db.delete_task(task_id)
        self.refresh_tasks()

    def open_add_dialog(self):
        title_input = MDTextField(mode="outlined")
        title_input.add_widget(MDTextFieldHintText(text="Task title"))

        priority_input = MDTextField(text="Medium", mode="outlined")
        priority_input.add_widget(
            MDTextFieldHintText(text="Priority (High, Medium, Low)")
        )

        tag_input = MDTextField(text="#general", mode="outlined")
        tag_input.add_widget(MDTextFieldHintText(text="Tag (e.g. #work)"))

        form_box = MDBoxLayout(
            orientation="vertical",
            spacing=dp(12),
            size_hint_y=None,
            height=dp(190),
        )
        form_box.add_widget(title_input)
        form_box.add_widget(priority_input)
        form_box.add_widget(tag_input)

        def submit_task(*_args):
            if title_input.text.strip():
                self.db.add_task(
                    title=title_input.text,
                    priority=priority_input.text,
                    tag=tag_input.text,
                )
                self.dismiss_dialog()
                self.refresh_tasks()
            else:
                title_input.error = True

        self._dialog = MDDialog(
            MDDialogHeadlineText(text="New Task"),
            MDDialogContentContainer(form_box),
            MDDialogButtonContainer(
                MDButton(
                    MDButtonText(text="Cancel"),
                    style="text",
                    on_release=lambda *_: self.dismiss_dialog(),
                ),
                MDButton(
                    MDButtonText(text="Save"),
                    style="filled",
                    on_release=submit_task,
                ),
            ),
        )
        self._dialog.open()

    def dismiss_dialog(self):
        if self._dialog:
            self._dialog.dismiss()
            self._dialog = None

    def export_tasks_csv(self):
        out_path = self.db.export_csv()
        self.root.ids.status_label.text = f"Exported -> {out_path.name}"


if __name__ == "__main__":
    TodoKivyMDApp().run()
