from __future__ import annotations

import threading
from pathlib import Path
from tkinter import filedialog, messagebox

import customtkinter as ctk

from riot_login import theme as t
from riot_login.config import Profile, detect_riot_client_path, load_config, save_config
from riot_login.credentials import delete_password, get_password, set_password
from riot_login.elevate import is_admin, relaunch_as_admin
from riot_login.riot import Cancelled, run_login_flow
from riot_login.window_icon import apply_window_icon

_ICON_FONTS = ("Segoe Fluent Icons", "Segoe MDL2 Assets", "Segoe UI Symbol")
ICON_EDIT = "\ue70f"
ICON_DELETE = "\ue74d"
ICON_SUN = "\ue706"
ICON_MOON = "\ue708"


def _icon_font(size: int = 14) -> ctk.CTkFont:
    for family in _ICON_FONTS:
        try:
            return ctk.CTkFont(family=family, size=size)
        except Exception:  # noqa: BLE001
            continue
    return t.font(size)


class ProfileDialog(ctk.CTkToplevel):
    def __init__(
        self,
        master: ctk.CTk,
        *,
        title: str,
        profile: Profile | None = None,
        password: str = "",
    ) -> None:
        super().__init__(master)
        palette = t.current()
        self.configure(fg_color=palette.canvas)
        self.title(title)
        self.geometry("420x420")
        self.minsize(420, 420)
        self.resizable(False, False)
        self.transient(master)
        self.grab_set()

        self.result: tuple[Profile, str] | None = None
        self._profile = profile

        frame = ctk.CTkFrame(
            self,
            fg_color=palette.elevated,
            corner_radius=t.RADIUS_MD,
            border_width=1,
            border_color=palette.hairline,
        )
        frame.pack(fill="both", expand=True, padx=20, pady=20)
        frame.grid_columnconfigure(0, weight=1)
        frame.grid_rowconfigure(4, weight=1)

        ctk.CTkLabel(
            frame, text=title, font=t.font(16, "bold"), text_color=palette.ink
        ).grid(row=0, column=0, sticky="w", padx=20, pady=(20, 12))

        self.name_entry = self._field(frame, 1, "Name", "Main")
        self.username_entry = self._field(frame, 2, "Username", "Riot username")
        self.password_entry = self._password_field(frame, 3)

        if profile:
            self.name_entry.insert(0, profile.name)
            self.username_entry.insert(0, profile.username)
        if password:
            self.password_entry.insert(0, password)

        actions = ctk.CTkFrame(frame, fg_color="transparent")
        actions.grid(row=5, column=0, sticky="ew", padx=20, pady=(12, 20))

        ctk.CTkButton(
            actions,
            text="Cancel",
            font=t.font(13),
            fg_color=palette.elevated,
            hover_color=palette.hover,
            text_color=palette.ink,
            border_width=1,
            border_color=palette.hairline,
            corner_radius=t.RADIUS_SM,
            height=36,
            width=96,
            command=self.destroy,
        ).pack(side="right", padx=(8, 0))

        ctk.CTkButton(
            actions,
            text="Save",
            font=t.font(13),
            fg_color=palette.primary,
            hover_color=palette.ink,
            text_color=palette.on_primary,
            corner_radius=t.RADIUS_SM,
            height=36,
            width=96,
            command=self._on_save,
        ).pack(side="right")

        self.after(40, self.name_entry.focus_set)
        self.bind("<Escape>", lambda _e: self.destroy())
        self.bind("<Return>", lambda _e: self._on_save())

    def _field(
        self,
        parent: ctk.CTkFrame,
        row: int,
        label: str,
        placeholder: str,
    ) -> ctk.CTkEntry:
        palette = t.current()
        block = ctk.CTkFrame(parent, fg_color="transparent")
        block.grid(row=row, column=0, sticky="ew", padx=20, pady=(0, 10))
        block.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(block, text=label, font=t.font(12), text_color=palette.mute).grid(
            row=0, column=0, sticky="w", pady=(0, 4)
        )
        entry = ctk.CTkEntry(
            block,
            placeholder_text=placeholder,
            font=t.font(13),
            fg_color=palette.elevated,
            text_color=palette.ink,
            border_color=palette.hairline,
            border_width=1,
            corner_radius=t.RADIUS_SM,
            height=36,
        )
        entry.grid(row=1, column=0, sticky="ew")
        return entry

    def _password_field(self, parent: ctk.CTkFrame, row: int) -> ctk.CTkEntry:
        palette = t.current()
        block = ctk.CTkFrame(parent, fg_color="transparent")
        block.grid(row=row, column=0, sticky="ew", padx=20, pady=(0, 10))
        block.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(block, text="Password", font=t.font(12), text_color=palette.mute).grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 4)
        )

        entry = ctk.CTkEntry(
            block,
            placeholder_text="Hold Show to reveal",
            font=t.font(13),
            fg_color=palette.elevated,
            text_color=palette.ink,
            border_color=palette.hairline,
            border_width=1,
            corner_radius=t.RADIUS_SM,
            height=36,
            show="•",
        )
        entry.grid(row=1, column=0, sticky="ew", padx=(0, 8))

        show_btn = ctk.CTkButton(
            block,
            text="Show",
            font=t.font(12),
            fg_color=palette.elevated,
            hover_color=palette.hover,
            text_color=palette.body,
            border_width=1,
            border_color=palette.hairline,
            corner_radius=t.RADIUS_SM,
            height=36,
            width=72,
        )
        show_btn.grid(row=1, column=1, sticky="e")
        show_btn.bind("<ButtonPress-1>", lambda _e: entry.configure(show=""))
        show_btn.bind("<ButtonRelease-1>", lambda _e: entry.configure(show="•"))
        show_btn.bind("<Leave>", lambda _e: entry.configure(show="•"))
        return entry

    def _on_save(self) -> None:
        name = self.name_entry.get().strip()
        username = self.username_entry.get().strip()
        password = self.password_entry.get()
        if not name or not username or not password:
            messagebox.showerror(
                "Missing fields",
                "Name, username, and password are required.",
                parent=self,
            )
            return

        if self._profile:
            profile = Profile(id=self._profile.id, name=name, username=username)
        else:
            profile = Profile.create(name=name, username=username)

        self.result = (profile, password)
        self.destroy()


class ProfileCard(ctk.CTkFrame):
    def __init__(
        self,
        master: ctk.CTkScrollableFrame,
        profile: Profile,
        *,
        on_login,
        on_edit,
        on_delete,
        busy: bool,
    ) -> None:
        palette = t.current()
        super().__init__(
            master,
            fg_color=palette.elevated,
            corner_radius=t.RADIUS_MD,
            border_width=1,
            border_color=palette.hairline,
            width=220,
            height=120,
            cursor="hand2",
        )
        self._palette = palette
        self._busy = busy
        self._on_login = on_login
        self._profile = profile
        self.grid_propagate(False)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        body = ctk.CTkFrame(self, fg_color="transparent", cursor="hand2")
        body.grid(row=0, column=0, sticky="nsew", padx=14, pady=14)
        body.grid_columnconfigure(0, weight=1)
        body.grid_rowconfigure(1, weight=1)

        name = profile.name if len(profile.name) <= 18 else profile.name[:17] + "…"
        user = profile.username if len(profile.username) <= 22 else profile.username[:21] + "…"

        title = ctk.CTkLabel(
            body,
            text=name,
            font=t.font(14, "bold"),
            text_color=palette.ink,
            anchor="w",
            cursor="hand2",
        )
        title.grid(row=0, column=0, sticky="ew")
        subtitle = ctk.CTkLabel(
            body,
            text=user,
            font=t.font(12),
            text_color=palette.mute,
            anchor="w",
            cursor="hand2",
        )
        subtitle.grid(row=1, column=0, sticky="new", pady=(2, 0))

        actions = ctk.CTkFrame(body, fg_color="transparent")
        actions.grid(row=2, column=0, sticky="w", pady=(10, 0))

        edit_btn = ctk.CTkButton(
            actions,
            text=ICON_EDIT,
            font=_icon_font(15),
            fg_color=palette.hairline_soft,
            hover_color=palette.hover,
            text_color=palette.body,
            width=32,
            height=32,
            corner_radius=t.RADIUS_SM,
            command=lambda: on_edit(profile),
        )
        edit_btn.grid(row=0, column=0, padx=(0, 6))

        delete_btn = ctk.CTkButton(
            actions,
            text=ICON_DELETE,
            font=_icon_font(15),
            fg_color=palette.hairline_soft,
            hover_color="#3a1515" if palette is t.DARK else "#fdecec",
            text_color=palette.error,
            width=32,
            height=32,
            corner_radius=t.RADIUS_SM,
            command=lambda: on_delete(profile),
        )
        delete_btn.grid(row=0, column=1)

        # Card click = login. Edit/delete keep their own button commands.
        for widget in (self, body, title, subtitle):
            widget.bind("<Button-1>", self._handle_card_click)
            widget.bind("<Enter>", self._on_enter)
            widget.bind("<Leave>", self._on_leave)

    def _handle_card_click(self, _event=None) -> None:
        if self._busy:
            return
        self._on_login(self._profile)

    def _on_enter(self, _event=None) -> None:
        self.configure(
            fg_color=self._palette.card_hover,
            border_color=self._palette.card_border_hover,
        )

    def _on_leave(self, _event=None) -> None:
        # Ignore leave events that are just moving onto a child.
        try:
            x, y = self.winfo_pointerxy()
            widget = self.winfo_containing(x, y)
            if widget is not None and str(widget).startswith(str(self)):
                return
        except Exception:  # noqa: BLE001
            pass
        self.configure(
            fg_color=self._palette.elevated,
            border_color=self._palette.hairline,
        )


class App(ctk.CTk):
    def __init__(self) -> None:
        super().__init__()
        ctk.set_default_color_theme("blue")

        self.config_data = load_config()
        self._busy = False
        self._cancel = threading.Event()
        self._palette = t.set_mode(self.config_data.theme)

        self.title("Account Launcher")
        self.minsize(640, 480)
        self.configure(fg_color=self._palette.canvas)
        apply_window_icon(self)
        self._place_on_primary_monitor()

        self._build_ui()
        self._refresh_profiles()
        self._warn_if_missing_client()
        self.bind("<Configure>", self._on_resize)

    def _place_on_primary_monitor(self) -> None:
        """Avoid opening on a disconnected monitor (negative/off-screen coords)."""
        self.update_idletasks()
        width, height = 760, 560
        screen_w = int(self.winfo_screenwidth())
        screen_h = int(self.winfo_screenheight())
        x = max(40, (screen_w - width) // 2)
        y = max(40, (screen_h - height) // 2)
        self.geometry(f"{width}x{height}+{x}+{y}")

    def _build_ui(self) -> None:
        palette = self._palette
        self.root = ctk.CTkFrame(self, fg_color="transparent")
        self.root.pack(fill="both", expand=True, padx=28, pady=28)
        self.root.grid_columnconfigure(0, weight=1)
        self.root.grid_rowconfigure(1, weight=1)

        header = ctk.CTkFrame(self.root, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", pady=(0, 16))
        header.grid_columnconfigure(0, weight=1)

        title_row = ctk.CTkFrame(header, fg_color="transparent")
        title_row.grid(row=0, column=0, sticky="w")

        self.title_label = ctk.CTkLabel(
            title_row,
            text="Riot Login",
            font=t.font(22, "bold"),
            text_color=palette.ink,
            anchor="w",
        )
        self.title_label.pack(side="left")

        self.admin_var = ctk.BooleanVar(value=self.config_data.run_as_admin)
        self.admin_check = ctk.CTkCheckBox(
            title_row,
            text="Run as administrator",
            font=t.font(12),
            text_color=palette.body,
            fg_color=palette.primary,
            hover_color=palette.ink,
            border_color=palette.hairline,
            checkmark_color=palette.on_primary,
            corner_radius=3,
            border_width=1,
            checkbox_width=14,
            checkbox_height=14,
            variable=self.admin_var,
            command=self._on_admin_toggle,
        )
        self.admin_check.pack(side="left", padx=(16, 0))

        header_actions = ctk.CTkFrame(header, fg_color="transparent")
        header_actions.grid(row=0, column=1, sticky="e")

        self.theme_btn = ctk.CTkButton(
            header_actions,
            text=ICON_SUN if self.config_data.theme == "dark" else ICON_MOON,
            font=_icon_font(15),
            fg_color=palette.elevated,
            hover_color=palette.hover,
            text_color=palette.ink,
            border_width=1,
            border_color=palette.hairline,
            corner_radius=t.RADIUS_SM,
            height=32,
            width=36,
            command=self._toggle_theme,
        )
        self.theme_btn.pack(side="left", padx=(0, 8))

        self.add_btn = ctk.CTkButton(
            header_actions,
            text="Add",
            font=t.font(13),
            fg_color=palette.elevated,
            hover_color=palette.hover,
            text_color=palette.ink,
            border_width=1,
            border_color=palette.hairline,
            corner_radius=t.RADIUS_SM,
            height=32,
            width=72,
            command=self._add_profile,
        )
        self.add_btn.pack(side="left")

        # Explicit canvas color — "transparent" lets CTk's inner Canvas fall
        # back to white after appearance-mode changes and breaks dark theme.
        self.list_frame = ctk.CTkScrollableFrame(
            self.root,
            fg_color=palette.canvas,
            scrollbar_fg_color=palette.canvas,
            scrollbar_button_color=palette.hairline,
            scrollbar_button_hover_color=palette.mute,
        )
        self.list_frame.grid(row=1, column=0, sticky="nsew")
        self._sync_scrollable_canvas(palette.canvas)

        footer = ctk.CTkFrame(self.root, fg_color="transparent")
        footer.grid(row=2, column=0, sticky="ew", pady=(16, 0))
        footer.grid_columnconfigure(0, weight=1)

        status_row = ctk.CTkFrame(footer, fg_color="transparent")
        status_row.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        status_row.grid_columnconfigure(0, weight=1)

        self.status_label = ctk.CTkLabel(
            status_row,
            text="",
            font=t.font(12),
            text_color=palette.mute,
            anchor="w",
        )
        self.status_label.grid(row=0, column=0, sticky="ew", padx=(0, 8))

        self.cancel_btn = ctk.CTkButton(
            status_row,
            text="Cancel",
            font=t.font(12),
            fg_color="transparent",
            hover_color="transparent",
            text_color=palette.mute,
            border_width=0,
            corner_radius=0,
            height=24,
            width=56,
            command=self._cancel_login,
        )
        self.cancel_btn.bind(
            "<Enter>",
            lambda _e: self.cancel_btn.configure(text_color=self._palette.link),
        )
        self.cancel_btn.bind(
            "<Leave>",
            lambda _e: self.cancel_btn.configure(text_color=self._palette.mute),
        )
        # Hidden until a login is running.
        self.cancel_btn.grid_remove()

        self.path_label = ctk.CTkLabel(
            footer, text="Riot Client path", font=t.font(12), text_color=palette.mute
        )
        self.path_label.grid(row=1, column=0, sticky="w", pady=(0, 6))

        path_row = ctk.CTkFrame(footer, fg_color="transparent")
        path_row.grid(row=2, column=0, sticky="ew")
        path_row.grid_columnconfigure(0, weight=1)

        self.path_entry = ctk.CTkEntry(
            path_row,
            font=t.font(12),
            fg_color=palette.elevated,
            text_color=palette.body,
            border_color=palette.hairline,
            border_width=1,
            corner_radius=t.RADIUS_SM,
            height=34,
        )
        self.path_entry.grid(row=0, column=0, sticky="ew", padx=(0, 8))
        self.path_entry.insert(0, self.config_data.riot_client_path)
        self.path_entry.bind("<FocusOut>", lambda _e: self._save_path())

        self.browse_btn = ctk.CTkButton(
            path_row,
            text="Browse",
            font=t.font(12),
            fg_color=palette.elevated,
            hover_color=palette.hover,
            text_color=palette.ink,
            border_width=1,
            border_color=palette.hairline,
            corner_radius=t.RADIUS_SM,
            height=34,
            width=84,
            command=self._browse_client,
        )
        self.browse_btn.grid(row=0, column=1, sticky="e")

    def _toggle_theme(self) -> None:
        self.config_data.theme = "light" if self.config_data.theme == "dark" else "dark"
        save_config(self.config_data)
        self._palette = t.set_mode(self.config_data.theme)
        self._apply_theme()

    def _apply_theme(self) -> None:
        palette = self._palette
        self.configure(fg_color=palette.canvas)
        self.title_label.configure(text_color=palette.ink)
        self.status_label.configure(
            text_color=palette.error
            if self.status_label.cget("text_color") == t.DARK.error
            or self.status_label.cget("text_color") == t.LIGHT.error
            else palette.mute
        )
        # Simpler: just reset status color to mute unless message looks like error handled elsewhere
        self.path_label.configure(text_color=palette.mute)
        self.path_entry.configure(
            fg_color=palette.elevated,
            text_color=palette.body,
            border_color=palette.hairline,
        )
        self.theme_btn.configure(
            text=ICON_SUN if self.config_data.theme == "dark" else ICON_MOON,
            fg_color=palette.elevated,
            hover_color=palette.hover,
            text_color=palette.ink,
            border_color=palette.hairline,
        )
        self.add_btn.configure(
            fg_color=palette.elevated,
            hover_color=palette.hover,
            text_color=palette.ink,
            border_color=palette.hairline,
        )
        self.browse_btn.configure(
            fg_color=palette.elevated,
            hover_color=palette.hover,
            text_color=palette.ink,
            border_color=palette.hairline,
        )
        self.cancel_btn.configure(
            fg_color="transparent",
            hover_color="transparent",
            text_color=palette.mute,
        )
        self.admin_check.configure(
            text_color=palette.body,
            fg_color=palette.primary,
            hover_color=palette.ink,
            border_color=palette.hairline,
            checkmark_color=palette.on_primary,
        )
        self.list_frame.configure(
            fg_color=palette.canvas,
            scrollbar_fg_color=palette.canvas,
            scrollbar_button_color=palette.hairline,
            scrollbar_button_hover_color=palette.mute,
        )
        self._sync_scrollable_canvas(palette.canvas)
        self._refresh_profiles()

    def _sync_scrollable_canvas(self, color: str) -> None:
        """Force CTkScrollableFrame's inner tk Canvas/Frame to our palette."""
        frame = self.list_frame
        try:
            frame._parent_canvas.configure(bg=color)  # noqa: SLF001
            frame.configure(bg=color)
        except Exception:  # noqa: BLE001
            pass
        try:
            frame._parent_frame.configure(fg_color=color)  # noqa: SLF001
        except Exception:  # noqa: BLE001
            pass

    def _columns_for_width(self) -> int:
        width = max(self.winfo_width(), 640)
        if width >= 900:
            return 4
        if width >= 720:
            return 3
        return 2

    def _on_resize(self, _event=None) -> None:
        columns = self._columns_for_width()
        if columns == getattr(self, "_grid_columns", None):
            return
        self._grid_columns = columns
        if getattr(self, "_resize_job", None) is not None:
            self.after_cancel(self._resize_job)
        self._resize_job = self.after(120, self._refresh_profiles)

    def _set_status(self, message: str, *, error: bool = False) -> None:
        palette = t.current()

        def apply() -> None:
            self.status_label.configure(
                text=message,
                text_color=palette.error if error else palette.mute,
            )

        self.after(0, apply)

    def _save_path(self) -> None:
        path = self.path_entry.get().strip()
        if path == self.config_data.riot_client_path:
            return
        self.config_data.riot_client_path = path
        save_config(self.config_data)
        self._set_status("Saved client path.")

    def _browse_client(self) -> None:
        initial = self.path_entry.get().strip()
        initial_dir = str(Path(initial).parent) if initial else None
        chosen = filedialog.askopenfilename(
            title="Select RiotClientServices.exe",
            initialdir=initial_dir,
            filetypes=[
                ("Riot Client", "RiotClientServices.exe"),
                ("Executable", "*.exe"),
                ("All files", "*.*"),
            ],
        )
        if not chosen:
            return
        self.path_entry.delete(0, "end")
        self.path_entry.insert(0, chosen)
        self.config_data.riot_client_path = chosen
        save_config(self.config_data)
        self._set_status("Saved client path.")

    def _warn_if_missing_client(self) -> None:
        path = self.config_data.riot_client_path.strip()
        if path and Path(path).is_file():
            return
        detected = detect_riot_client_path()
        if detected:
            self.config_data.riot_client_path = detected
            self.path_entry.delete(0, "end")
            self.path_entry.insert(0, detected)
            save_config(self.config_data)
            return
        self._set_status(
            "Riot Client not found — use Browse to select RiotClientServices.exe.",
            error=True,
        )

    def _refresh_profiles(self) -> None:
        for child in self.list_frame.winfo_children():
            child.destroy()

        columns = getattr(self, "_grid_columns", None) or self._columns_for_width()
        self._grid_columns = columns
        palette = t.current()

        for col in range(columns):
            self.list_frame.grid_columnconfigure(col, weight=1, uniform="cards")

        if not self.config_data.profiles:
            empty = ctk.CTkFrame(
                self.list_frame,
                fg_color=palette.elevated,
                corner_radius=t.RADIUS_MD,
                border_width=1,
                border_color=palette.hairline,
                height=140,
            )
            empty.grid(row=0, column=0, columnspan=columns, sticky="ew", pady=4)
            empty.grid_propagate(False)
            ctk.CTkLabel(
                empty,
                text="No profiles yet",
                font=t.font(14, "bold"),
                text_color=palette.ink,
            ).pack(pady=(48, 2))
            ctk.CTkLabel(
                empty,
                text="Add one to get started.",
                font=t.font(12),
                text_color=palette.mute,
            ).pack()
            return

        for index, profile in enumerate(self.config_data.profiles):
            row, col = divmod(index, columns)
            card = ProfileCard(
                self.list_frame,
                profile,
                on_login=self._login,
                on_edit=self._edit_profile,
                on_delete=self._delete_profile,
                busy=self._busy,
            )
            card.grid(row=row, column=col, sticky="nsew", padx=6, pady=6)

    def _add_profile(self) -> None:
        dialog = ProfileDialog(self, title="Add profile")
        self.wait_window(dialog)
        if not dialog.result:
            return
        profile, password = dialog.result
        self.config_data.upsert_profile(profile)
        set_password(profile.id, password)
        save_config(self.config_data)
        self._refresh_profiles()
        self._set_status(f"Added {profile.name}.")

    def _edit_profile(self, profile: Profile) -> None:
        dialog = ProfileDialog(
            self,
            title="Edit profile",
            profile=profile,
            password=get_password(profile.id) or "",
        )
        self.wait_window(dialog)
        if not dialog.result:
            return
        updated, password = dialog.result
        self.config_data.upsert_profile(updated)
        set_password(updated.id, password)
        save_config(self.config_data)
        self._refresh_profiles()
        self._set_status(f"Updated {updated.name}.")

    def _delete_profile(self, profile: Profile) -> None:
        if not messagebox.askyesno("Delete profile", f"Delete {profile.name}?"):
            return
        self.config_data.remove_profile(profile.id)
        delete_password(profile.id)
        save_config(self.config_data)
        self._refresh_profiles()
        self._set_status(f"Deleted {profile.name}.")

    def _on_admin_toggle(self) -> None:
        want = bool(self.admin_var.get())
        self.config_data.run_as_admin = want
        save_config(self.config_data)
        if want:
            if is_admin():
                self._set_status("Admin mode on.")
            else:
                self._set_status("Relaunching as administrator…")
                relaunch_as_admin()
            return
        if is_admin():
            self._set_status("Admin mode off — close and reopen to drop elevation.")
        else:
            self._set_status("Admin mode off.")

    def _cancel_login(self) -> None:
        if not self._busy:
            return
        self._cancel.set()
        self._set_status("Cancelling…")
        self.cancel_btn.grid_remove()

    def _set_busy_ui(self, busy: bool) -> None:
        self._busy = busy
        if busy:
            self.cancel_btn.grid(row=0, column=1, sticky="e")
        else:
            self.cancel_btn.grid_remove()
        self._refresh_profiles()

    def _login(self, profile: Profile) -> None:
        if self._busy:
            return

        password = get_password(profile.id)
        if not password:
            messagebox.showerror(
                "Missing password",
                "No password found for this profile. Edit it and save again.",
            )
            return

        self.config_data.riot_client_path = self.path_entry.get().strip()
        save_config(self.config_data)

        exe = self.config_data.riot_client_path
        if not exe or not Path(exe).is_file():
            messagebox.showerror(
                "Riot Client missing",
                "RiotClientServices.exe was not found.\n\n"
                "Use Browse and select the Riot Client executable, then try again.",
            )
            return

        self._cancel.clear()
        self._set_busy_ui(True)
        self._set_status(f"Starting… signing in as {profile.name}")

        def worker() -> None:
            try:
                run_login_flow(
                    exe_path=self.config_data.riot_client_path,
                    args=self.config_data.riot_args,
                    username=profile.username,
                    password=password,
                    status=lambda msg: self._set_status(msg),
                    cancel=self._cancel,
                )
                self._set_status(f"Signed in as {profile.name}.")
            except Cancelled:
                self._set_status("Cancelled.")
            except Exception as exc:  # noqa: BLE001
                err = str(exc)
                self._set_status(err, error=True)
                self.after(0, lambda e=err: messagebox.showerror("Login failed", e))
            finally:
                self.after(0, lambda: self._set_busy_ui(False))

        threading.Thread(target=worker, daemon=True).start()


def main() -> None:
    import sys
    import traceback

    from riot_login.config import load_config
    from riot_login.elevate import ensure_admin_if_enabled
    from riot_login.launch_log import log
    from riot_login.single_instance import warn_if_already_running
    from riot_login.window_icon import _set_app_user_model_id

    try:
        log(f"main start argv={sys.argv!r}")
        _set_app_user_model_id()
        config = load_config()
        ensure_admin_if_enabled(config.run_as_admin)
        # Don't block startup on single-instance checks; they caused missing UI.
        try:
            warn_if_already_running()
        except Exception as exc:  # noqa: BLE001
            log(f"warn_if_already_running ignored: {exc}")
        sys.argv = [arg for arg in sys.argv if arg != "--elevated"]
        log("creating App()")
        app = App()
        log(f"App geometry={app.geometry()}")

        def _force_front() -> None:
            try:
                app._place_on_primary_monitor()
                app.deiconify()
                app.state("normal")
                app.lift()
                app.focus_force()
                app.attributes("-topmost", True)
                app.after(300, lambda: app.attributes("-topmost", False))
            except Exception as exc:  # noqa: BLE001
                log(f"force_front failed: {exc}")

        app.after(100, _force_front)
        app.after(600, _force_front)
        log("entering mainloop")
        app.mainloop()
        log("mainloop exited")
    except SystemExit:
        raise
    except Exception as exc:  # noqa: BLE001
        details = traceback.format_exc()
        log(f"FATAL: {details}")
        try:
            import ctypes

            ctypes.windll.user32.MessageBoxW(
                None,
                (
                    "Account Launcher failed to start:\n\n"
                    f"{exc}\n\n"
                    "See %APPDATA%\\riot-login\\launch.log"
                ),
                "Account Launcher",
                0x10,
            )
        except Exception:  # noqa: BLE001
            pass
        raise SystemExit(1) from exc


if __name__ == "__main__":
    main()
