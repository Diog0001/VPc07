"""Графический интерфейс мини-системы бронирования на tkinter."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

import backend


class BookingApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Мини-система бронирования")
        self.geometry("980x640")
        self.minsize(860, 560)

        notebook = ttk.Notebook(self)
        notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        self.users_tab = ttk.Frame(notebook)
        self.tables_tab = ttk.Frame(notebook)
        self.bookings_tab = ttk.Frame(notebook)
        notebook.add(self.users_tab, text="Пользователи")
        notebook.add(self.tables_tab, text="Столы")
        notebook.add(self.bookings_tab, text="Бронирования")

        self._build_users_tab()
        self._build_tables_tab()
        self._build_bookings_tab()
        self.refresh_all()

    def refresh_all(self) -> None:
        self.refresh_users()
        self.refresh_tables()
        self.refresh_bookings()
        self._reload_booking_choices()

    # --- Users ----------------------------------------------------------------

    def _build_users_tab(self) -> None:
        form = ttk.LabelFrame(self.users_tab, text="Пользователь")
        form.pack(fill=tk.X, padx=8, pady=8)

        self.user_id = tk.StringVar()
        self.user_name = tk.StringVar()
        self.user_last_name = tk.StringVar()
        self.user_email = tk.StringVar()
        self.user_role = tk.StringVar(value="user")
        self.user_status = tk.StringVar(value="active")

        fields = [
            ("ID", self.user_id),
            ("Имя", self.user_name),
            ("Фамилия", self.user_last_name),
            ("Email", self.user_email),
            ("Роль", self.user_role),
            ("Статус", self.user_status),
        ]
        for index, (label, variable) in enumerate(fields):
            ttk.Label(form, text=label).grid(row=0, column=index, padx=4, pady=4, sticky="w")
            ttk.Entry(form, textvariable=variable, width=16).grid(
                row=1, column=index, padx=4, pady=4
            )

        buttons = ttk.Frame(self.users_tab)
        buttons.pack(fill=tk.X, padx=8)
        ttk.Button(buttons, text="Сохранить", command=self.save_user).pack(side=tk.LEFT, padx=4)
        ttk.Button(buttons, text="Обновить", command=self.update_user).pack(side=tk.LEFT, padx=4)
        ttk.Button(buttons, text="Удалить", command=self.delete_user).pack(side=tk.LEFT, padx=4)
        ttk.Button(buttons, text="Обновить список", command=self.refresh_users).pack(
            side=tk.LEFT, padx=4
        )

        self.users_tree = self._make_tree(
            self.users_tab,
            ("id", "name", "last_name", "email", "role", "status", "created_at"),
            ("ID", "Имя", "Фамилия", "Email", "Роль", "Статус", "Создан"),
        )
        self.users_tree.bind("<<TreeviewSelect>>", self._on_user_select)

    def save_user(self) -> None:
        try:
            backend.create_user(
                self.user_name.get().strip(),
                self.user_email.get().strip(),
                self.user_last_name.get().strip(),
                self.user_role.get().strip() or "user",
                self.user_status.get().strip() or "active",
            )
            self.refresh_all()
        except Exception as error:
            messagebox.showerror("Ошибка", str(error))

    def update_user(self) -> None:
        try:
            backend.update_user(
                int(self.user_id.get()),
                name=self.user_name.get().strip(),
                last_name=self.user_last_name.get().strip(),
                email=self.user_email.get().strip(),
                role=self.user_role.get().strip(),
                status=self.user_status.get().strip(),
            )
            self.refresh_all()
        except Exception as error:
            messagebox.showerror("Ошибка", str(error))

    def delete_user(self) -> None:
        try:
            backend.delete_user(int(self.user_id.get()))
            self.refresh_all()
        except Exception as error:
            messagebox.showerror("Ошибка", str(error))

    def refresh_users(self) -> None:
        self._fill_tree(self.users_tree, backend.get_all_users())

    def _on_user_select(self, _event=None) -> None:
        row = self._selected(self.users_tree)
        if not row:
            return
        self.user_id.set(row[0])
        self.user_name.set(row[1])
        self.user_last_name.set(row[2])
        self.user_email.set(row[3])
        self.user_role.set(row[4])
        self.user_status.set(row[5])

    # --- Tables ---------------------------------------------------------------

    def _build_tables_tab(self) -> None:
        form = ttk.LabelFrame(self.tables_tab, text="Стол")
        form.pack(fill=tk.X, padx=8, pady=8)

        self.table_id = tk.StringVar()
        self.table_number = tk.StringVar()
        self.table_seats = tk.StringVar()
        self.table_location = tk.StringVar(value="зал")
        self.table_status = tk.StringVar(value="available")

        fields = [
            ("ID", self.table_id),
            ("Номер", self.table_number),
            ("Мест", self.table_seats),
            ("Расположение", self.table_location),
            ("Статус", self.table_status),
        ]
        for index, (label, variable) in enumerate(fields):
            ttk.Label(form, text=label).grid(row=0, column=index, padx=4, pady=4, sticky="w")
            ttk.Entry(form, textvariable=variable, width=16).grid(
                row=1, column=index, padx=4, pady=4
            )

        buttons = ttk.Frame(self.tables_tab)
        buttons.pack(fill=tk.X, padx=8)
        ttk.Button(buttons, text="Сохранить", command=self.save_table).pack(side=tk.LEFT, padx=4)
        ttk.Button(buttons, text="Обновить", command=self.update_table).pack(side=tk.LEFT, padx=4)
        ttk.Button(buttons, text="Удалить", command=self.delete_table).pack(side=tk.LEFT, padx=4)
        ttk.Button(buttons, text="Обновить список", command=self.refresh_tables).pack(
            side=tk.LEFT, padx=4
        )

        self.tables_tree = self._make_tree(
            self.tables_tab,
            ("id", "number", "seats", "location", "status"),
            ("ID", "Номер", "Мест", "Расположение", "Статус"),
        )
        self.tables_tree.bind("<<TreeviewSelect>>", self._on_table_select)

    def save_table(self) -> None:
        try:
            backend.create_table(
                int(self.table_number.get()),
                int(self.table_seats.get()),
                self.table_location.get().strip() or "зал",
                self.table_status.get().strip() or "available",
            )
            self.refresh_all()
        except Exception as error:
            messagebox.showerror("Ошибка", str(error))

    def update_table(self) -> None:
        try:
            backend.update_table(
                int(self.table_id.get()),
                number=int(self.table_number.get()),
                seats=int(self.table_seats.get()),
                location=self.table_location.get().strip(),
                status=self.table_status.get().strip(),
            )
            self.refresh_all()
        except Exception as error:
            messagebox.showerror("Ошибка", str(error))

    def delete_table(self) -> None:
        try:
            backend.delete_table(int(self.table_id.get()))
            self.refresh_all()
        except Exception as error:
            messagebox.showerror("Ошибка", str(error))

    def refresh_tables(self) -> None:
        self._fill_tree(self.tables_tree, backend.get_all_tables())

    def _on_table_select(self, _event=None) -> None:
        row = self._selected(self.tables_tree)
        if not row:
            return
        self.table_id.set(row[0])
        self.table_number.set(row[1])
        self.table_seats.set(row[2])
        self.table_location.set(row[3])
        self.table_status.set(row[4])

    # --- Bookings -------------------------------------------------------------

    def _build_bookings_tab(self) -> None:
        form = ttk.LabelFrame(self.bookings_tab, text="Бронирование")
        form.pack(fill=tk.X, padx=8, pady=8)

        self.booking_id = tk.StringVar()
        self.booking_user = tk.StringVar()
        self.booking_table = tk.StringVar()
        self.booking_date = tk.StringVar(value="2026-12-20")
        self.booking_start = tk.StringVar(value="18:00")
        self.booking_end = tk.StringVar(value="20:00")
        self.booking_guests = tk.StringVar(value="2")
        self.booking_status = tk.StringVar(value="active")

        ttk.Label(form, text="ID").grid(row=0, column=0, padx=4, pady=4, sticky="w")
        ttk.Entry(form, textvariable=self.booking_id, width=8).grid(row=1, column=0, padx=4)

        ttk.Label(form, text="Пользователь").grid(row=0, column=1, padx=4, pady=4, sticky="w")
        self.user_combo = ttk.Combobox(form, textvariable=self.booking_user, width=24, state="readonly")
        self.user_combo.grid(row=1, column=1, padx=4)

        ttk.Label(form, text="Стол").grid(row=0, column=2, padx=4, pady=4, sticky="w")
        self.table_combo = ttk.Combobox(form, textvariable=self.booking_table, width=18, state="readonly")
        self.table_combo.grid(row=1, column=2, padx=4)

        ttk.Label(form, text="Дата").grid(row=0, column=3, padx=4, pady=4, sticky="w")
        ttk.Entry(form, textvariable=self.booking_date, width=12).grid(row=1, column=3, padx=4)

        ttk.Label(form, text="Начало").grid(row=0, column=4, padx=4, pady=4, sticky="w")
        ttk.Entry(form, textvariable=self.booking_start, width=8).grid(row=1, column=4, padx=4)

        ttk.Label(form, text="Конец").grid(row=0, column=5, padx=4, pady=4, sticky="w")
        ttk.Entry(form, textvariable=self.booking_end, width=8).grid(row=1, column=5, padx=4)

        ttk.Label(form, text="Гости").grid(row=0, column=6, padx=4, pady=4, sticky="w")
        ttk.Entry(form, textvariable=self.booking_guests, width=6).grid(row=1, column=6, padx=4)

        ttk.Label(form, text="Статус").grid(row=0, column=7, padx=4, pady=4, sticky="w")
        ttk.Entry(form, textvariable=self.booking_status, width=10).grid(row=1, column=7, padx=4)

        buttons = ttk.Frame(self.bookings_tab)
        buttons.pack(fill=tk.X, padx=8, pady=4)
        ttk.Button(buttons, text="Проверить доступность", command=self.check_availability).pack(
            side=tk.LEFT, padx=4
        )
        ttk.Button(buttons, text="Сохранить", command=self.save_booking).pack(side=tk.LEFT, padx=4)
        ttk.Button(buttons, text="Обновить", command=self.update_booking).pack(side=tk.LEFT, padx=4)
        ttk.Button(buttons, text="Удалить", command=self.delete_booking).pack(side=tk.LEFT, padx=4)
        ttk.Button(buttons, text="Обновить список", command=self.refresh_bookings).pack(
            side=tk.LEFT, padx=4
        )

        self.bookings_tree = self._make_tree(
            self.bookings_tab,
            (
                "id",
                "user_name",
                "table_number",
                "booking_date",
                "start_time",
                "end_time",
                "guests",
                "status",
            ),
            ("ID", "Гость", "Стол", "Дата", "Начало", "Конец", "Гости", "Статус"),
        )
        self.bookings_tree.bind("<<TreeviewSelect>>", self._on_booking_select)

        self._user_map: dict[str, int] = {}
        self._table_map: dict[str, int] = {}

    def _reload_booking_choices(self) -> None:
        users = backend.get_all_users()
        tables = backend.get_all_tables()
        self._user_map = {
            f"{user['id']}: {user['name']} {user.get('last_name') or ''}".strip(): user["id"]
            for user in users
        }
        self._table_map = {
            f"{table['id']}: стол {table['number']} ({table['seats']} мест)": table["id"]
            for table in tables
        }
        self.user_combo["values"] = list(self._user_map)
        self.table_combo["values"] = list(self._table_map)

    def _selected_user_id(self) -> int:
        return self._user_map[self.booking_user.get()]

    def _selected_table_id(self) -> int:
        return self._table_map[self.booking_table.get()]

    def check_availability(self) -> None:
        try:
            available = backend.check_table_availability(
                self._selected_table_id(),
                self.booking_date.get().strip(),
                self.booking_start.get().strip(),
                self.booking_end.get().strip(),
                exclude_booking_id=int(self.booking_id.get()) if self.booking_id.get() else None,
            )
            if available:
                messagebox.showinfo("Доступность", "Стол свободен на выбранное время")
            else:
                messagebox.showwarning("Доступность", "Стол уже занят на выбранное время")
        except Exception as error:
            messagebox.showerror("Ошибка", str(error))

    def save_booking(self) -> None:
        try:
            backend.create_booking(
                self._selected_user_id(),
                self._selected_table_id(),
                self.booking_date.get().strip(),
                self.booking_start.get().strip(),
                self.booking_end.get().strip(),
                int(self.booking_guests.get()),
                self.booking_status.get().strip() or "active",
            )
            self.refresh_all()
        except Exception as error:
            messagebox.showerror("Ошибка", str(error))

    def update_booking(self) -> None:
        try:
            backend.update_booking(
                int(self.booking_id.get()),
                user_id=self._selected_user_id(),
                table_id=self._selected_table_id(),
                booking_date=self.booking_date.get().strip(),
                start_time=self.booking_start.get().strip(),
                end_time=self.booking_end.get().strip(),
                guests=int(self.booking_guests.get()),
                status=self.booking_status.get().strip(),
            )
            self.refresh_all()
        except Exception as error:
            messagebox.showerror("Ошибка", str(error))

    def delete_booking(self) -> None:
        try:
            backend.delete_booking(int(self.booking_id.get()))
            self.refresh_all()
        except Exception as error:
            messagebox.showerror("Ошибка", str(error))

    def refresh_bookings(self) -> None:
        self._fill_tree(self.bookings_tree, backend.get_all_bookings())

    def _on_booking_select(self, _event=None) -> None:
        selected = self.bookings_tree.selection()
        if not selected:
            return
        item = self.bookings_tree.item(selected[0], "values")
        booking = backend.get_booking_by_id(int(item[0]))
        if not booking:
            return
        self.booking_id.set(booking["id"])
        self.booking_date.set(str(booking["booking_date"]))
        self.booking_start.set(str(booking["start_time"])[:5])
        self.booking_end.set(str(booking["end_time"])[:5])
        self.booking_guests.set(booking["guests"])
        self.booking_status.set(booking["status"])
        for label, user_id in self._user_map.items():
            if user_id == booking["user_id"]:
                self.booking_user.set(label)
                break
        for label, table_id in self._table_map.items():
            if table_id == booking["table_id"]:
                self.booking_table.set(label)
                break

    # --- Helpers --------------------------------------------------------------

    def _make_tree(self, parent, columns, headings) -> ttk.Treeview:
        frame = ttk.Frame(parent)
        frame.pack(fill=tk.BOTH, expand=True, padx=8, pady=8)
        tree = ttk.Treeview(frame, columns=columns, show="headings")
        for column, heading in zip(columns, headings):
            tree.heading(column, text=heading)
            tree.column(column, width=110, anchor="center")
        scroll = ttk.Scrollbar(frame, orient=tk.VERTICAL, command=tree.yview)
        tree.configure(yscrollcommand=scroll.set)
        tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scroll.pack(side=tk.RIGHT, fill=tk.Y)
        return tree

    def _fill_tree(self, tree: ttk.Treeview, rows: list[dict]) -> None:
        tree.delete(*tree.get_children())
        columns = tree["columns"]
        for row in rows:
            tree.insert("", tk.END, values=[row.get(column, "") for column in columns])

    @staticmethod
    def _selected(tree: ttk.Treeview) -> tuple | None:
        selected = tree.selection()
        if not selected:
            return None
        return tree.item(selected[0], "values")


def main() -> None:
    backend.create_tables()
    app = BookingApp()
    app.mainloop()


if __name__ == "__main__":
    main()
