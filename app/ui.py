"""Tkinter desktop GUI for the IC-ECASA 2027 WhatsApp Invitation Manager."""

from __future__ import annotations

import ctypes
from pathlib import Path
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from typing import Callable

from app.config_manager import ConfigError, ConfigManager
from app.excel_manager import (
    ExcelImportError,
    create_sample_excel,
    import_contacts,
)
from app.message_generator import (
    DEFAULT_BILINGUAL_TEMPLATE,
    LanguageMode,
    MessageGenerator,
    TemplateError,
)
from app.models import ContactRecord, EventConfig, InvitationStatus
from app.status_manager import StatusManager, StatusPersistenceError
from app.whatsapp_client import (
    WhatsAppLaunchError,
    build_whatsapp_url,
    open_whatsapp_chat,
)

# Color palette (clean academic navy + WhatsApp emerald accents)
BG_APP = "#F4F6F9"
BG_CARD = "#FFFFFF"
BG_HEADER = "#1B365D"
FG_HEADER = "#FFFFFF"
FG_SUBHEADER = "#CBD5E1"
ACCENT_PRIMARY = "#0F766E"
ACCENT_WHATSAPP = "#128C7E"
ACCENT_WHATSAPP_HOVER = "#0E7266"
BORDER_COLOR = "#D8E0EA"
TEXT_PRIMARY = "#1E293B"
TEXT_MUTED = "#64748B"

STATUS_ROW_COLORS = {
    InvitationStatus.PENDING: "#FFFFFF",
    InvitationStatus.SENT: "#ECFDF5",
    InvitationStatus.SKIPPED: "#F8FAFC",
    InvitationStatus.INVALID: "#FEF2F2",
}


def enable_windows_dpi_awareness() -> None:
    """Enable high-DPI rendering on Windows 10/11 when supported."""
    if sys.platform != "win32":
        return
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:  # noqa: BLE001 - safe fallback on older builds
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:  # noqa: BLE001
            pass


class InvitationManagerApp:
    """Main Tkinter desktop controller for IC-ECASA 2027 invitations."""

    def __init__(
        self,
        root: tk.Tk,
        base_dir: Path | str | None = None,
        open_chat_fn: Callable[[str, str], str] = open_whatsapp_chat,
    ) -> None:
        self.root = root
        self.base_dir = Path(base_dir) if base_dir else Path(__file__).resolve().parent.parent
        self.open_chat_fn = open_chat_fn

        self.data_dir = self.base_dir / "data"
        self.templates_dir = self.base_dir / "templates"
        self.reports_dir = self.base_dir / "reports"

        self.config_manager = ConfigManager(self.data_dir / "event_config.json")
        self.message_generator = MessageGenerator(self.templates_dir / "invitation.txt")
        self.status_manager = StatusManager(self.data_dir / "sent_log.csv")

        self.event_config = self._load_initial_config()
        self.contacts: list[ContactRecord] = []
        self.filtered_contacts: list[ContactRecord] = []
        self.selected_contact: ContactRecord | None = None
        self.current_file_path: Path | None = None

        self._configure_window()
        self._configure_styles()
        self._init_variables()
        self._build_layout()
        self._refresh_summary_counts()
        self._update_action_states()

    def _load_initial_config(self) -> EventConfig:
        try:
            return self.config_manager.load()
        except ConfigError:
            return EventConfig()

    def _configure_window(self) -> None:
        self.root.title("IC-ECASA 2027 — WhatsApp Invitation Manager")
        self.root.geometry("1280x820")
        self.root.minsize(1060, 680)
        self.root.configure(bg=BG_APP)

    def _configure_styles(self) -> None:
        style = ttk.Style(self.root)
        if "clam" in style.theme_names():
            style.theme_use("clam")

        base_font = ("Segoe UI", 9)
        bold_font = ("Segoe UI", 9, "bold")

        style.configure(".", font=base_font, background=BG_APP, foreground=TEXT_PRIMARY)
        style.configure("Card.TFrame", background=BG_CARD, relief="flat")
        style.configure(
            "Card.TLabelframe",
            background=BG_CARD,
            bordercolor=BORDER_COLOR,
            borderwidth=1,
        )
        style.configure(
            "Card.TLabelframe.Label",
            background=BG_CARD,
            foreground=BG_HEADER,
            font=("Segoe UI", 10, "bold"),
        )
        style.configure("CardLabel.TLabel", background=BG_CARD, foreground=TEXT_PRIMARY)
        style.configure("Muted.TLabel", background=BG_CARD, foreground=TEXT_MUTED)

        style.configure(
            "Primary.TButton",
            font=bold_font,
            background=ACCENT_PRIMARY,
            foreground="#FFFFFF",
            padding=(12, 7),
        )
        style.map(
            "Primary.TButton",
            background=[("active", "#0D635C"), ("disabled", "#CBD5E1")],
            foreground=[("disabled", "#64748B")],
        )

        style.configure(
            "WhatsApp.TButton",
            font=("Segoe UI", 10, "bold"),
            background=ACCENT_WHATSAPP,
            foreground="#FFFFFF",
            padding=(14, 9),
        )
        style.map(
            "WhatsApp.TButton",
            background=[("active", ACCENT_WHATSAPP_HOVER), ("disabled", "#CBD5E1")],
            foreground=[("disabled", "#64748B")],
        )

        style.configure("Action.TButton", font=bold_font, padding=(10, 6))
        style.configure(
            "Treeview",
            background="#FFFFFF",
            fieldbackground="#FFFFFF",
            rowheight=26,
            font=("Nirmala UI", 9),
        )
        style.configure(
            "Treeview.Heading",
            font=bold_font,
            background="#E8EEF5",
            foreground=BG_HEADER,
            padding=(6, 5),
        )

    def _init_variables(self) -> None:
        self.var_event_name = tk.StringVar(value=self.event_config.event_name)
        self.var_event_date = tk.StringVar(value=self.event_config.event_date)
        self.var_venue = tk.StringVar(value=self.event_config.venue)
        self.var_theme = tk.StringVar(value=self.event_config.theme)
        self.var_sender_info = tk.StringVar(value=self.event_config.sender_info)
        self.var_form_url = tk.StringVar(value=self.event_config.form_url)

        self.var_search = tk.StringVar()
        self.var_filter = tk.StringVar(value="All Contacts")
        self.var_language = tk.StringVar(value=LanguageMode.BILINGUAL.value)
        self.var_wa_url = tk.StringVar(value="")
        self.var_status_bar = tk.StringVar(
            value="Ready. Configure event details or click 'Import Excel Contacts' to begin."
        )
        self.var_contact_detail = tk.StringVar(
            value="No recipient selected."
        )

        self.var_search.trace_add("write", lambda *_: self.apply_filters())

    def _build_layout(self) -> None:
        self._build_header()
        self._build_event_config_section()
        self._build_status_bar()

        body = ttk.PanedWindow(self.root, orient=tk.HORIZONTAL)
        body.pack(fill=tk.BOTH, expand=True, padx=12, pady=(0, 8))

        left_pane = ttk.Frame(body)
        right_pane = ttk.Frame(body)
        body.add(left_pane, weight=3)
        body.add(right_pane, weight=2)

        self._build_contacts_section(left_pane)
        self._build_preview_and_actions_section(right_pane)

    def _build_header(self) -> None:
        header = tk.Frame(self.root, bg=BG_HEADER, padx=16, pady=10)
        header.pack(fill=tk.X)

        title_frame = tk.Frame(header, bg=BG_HEADER)
        title_frame.pack(side=tk.LEFT, fill=tk.Y)

        tk.Label(
            title_frame,
            text="IC-ECASA 2027 WhatsApp Invitation Manager",
            font=("Segoe UI", 14, "bold"),
            bg=BG_HEADER,
            fg=FG_HEADER,
        ).pack(anchor="w")
        tk.Label(
            title_frame,
            text="Consent-based bilingual invitation workflow • Manual WhatsApp Web confirmation",
            font=("Segoe UI", 9),
            bg=BG_HEADER,
            fg=FG_SUBHEADER,
        ).pack(anchor="w")

        self.stats_frame = tk.Frame(header, bg=BG_HEADER)
        self.stats_frame.pack(side=tk.RIGHT)
        self.stat_labels: dict[str, tk.Label] = {}
        stat_specs = [
            ("total", "Total", "#334155"),
            ("eligible", "Eligible", "#0F766E"),
            ("pending", "Pending", "#1D4ED8"),
            ("sent", "Sent", "#15803D"),
            ("skipped", "Skipped", "#64748B"),
            ("invalid", "Invalid", "#B91C1C"),
        ]
        for key, label_text, pill_bg in stat_specs:
            pill = tk.Frame(self.stats_frame, bg=pill_bg, padx=10, pady=4)
            pill.pack(side=tk.LEFT, padx=4)
            lbl = tk.Label(
                pill,
                text=f"{label_text}: 0",
                font=("Segoe UI", 9, "bold"),
                bg=pill_bg,
                fg="#FFFFFF",
            )
            lbl.pack()
            self.stat_labels[key] = lbl

    def _build_event_config_section(self) -> None:
        section = ttk.LabelFrame(
            self.root,
            text=" Event Configuration ",
            style="Card.TLabelframe",
            padding=(12, 8),
        )
        section.pack(fill=tk.X, padx=12, pady=8)

        section.columnconfigure(1, weight=2)
        section.columnconfigure(3, weight=1)
        section.columnconfigure(5, weight=2)

        fields = [
            ("Event Name:", self.var_event_name, 0, 0),
            ("Event Date:", self.var_event_date, 0, 2),
            ("Venue:", self.var_venue, 0, 4),
            ("Conference Theme:", self.var_theme, 1, 0),
            ("Sender Info:", self.var_sender_info, 1, 2),
            ("Form / Link URL:", self.var_form_url, 1, 4),
        ]

        for label_text, var, row, col in fields:
            ttk.Label(section, text=label_text, style="CardLabel.TLabel").grid(
                row=row, column=col, sticky="w", padx=(0, 6), pady=3
            )
            entry = ttk.Entry(section, textvariable=var)
            entry.grid(row=row, column=col + 1, sticky="ew", padx=(0, 12), pady=3)
            entry.bind("<FocusOut>", lambda _e: self.refresh_preview())

        btn_save = ttk.Button(
            section,
            text="Save Config & Refresh Preview",
            style="Action.TButton",
            command=self.on_save_config,
        )
        btn_save.grid(row=0, column=6, rowspan=2, sticky="ns", padx=(4, 0), pady=3)

    def _build_contacts_section(self, parent: ttk.Frame) -> None:
        card = ttk.LabelFrame(
            parent,
            text=" Contact Management ",
            style="Card.TLabelframe",
            padding=(10, 8),
        )
        card.pack(fill=tk.BOTH, expand=True)

        # Top toolbar: import & sample buttons, plus search & filter row
        toolbar = ttk.Frame(card, style="Card.TFrame")
        toolbar.pack(fill=tk.X, pady=(0, 6))

        ttk.Button(
            toolbar,
            text="Import Excel Contacts",
            style="Primary.TButton",
            command=self.on_import_excel,
        ).pack(side=tk.LEFT, padx=(0, 6))

        ttk.Button(
            toolbar,
            text="Download Sample Excel",
            style="Action.TButton",
            command=self.on_download_sample,
        ).pack(side=tk.LEFT)

        filter_bar = ttk.Frame(card, style="Card.TFrame")
        filter_bar.pack(fill=tk.X, pady=(0, 8))

        ttk.Label(filter_bar, text="Search:", style="CardLabel.TLabel").pack(
            side=tk.LEFT, padx=(0, 6)
        )
        search_entry = ttk.Entry(filter_bar, textvariable=self.var_search)
        search_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 12))

        ttk.Label(filter_bar, text="Filter:", style="CardLabel.TLabel").pack(
            side=tk.LEFT, padx=(0, 6)
        )
        filter_combo = ttk.Combobox(
            filter_bar,
            textvariable=self.var_filter,
            state="readonly",
            width=15,
            values=[
                "All Contacts",
                "Eligible Only",
                "Pending",
                "Sent",
                "Skipped",
                "Invalid",
            ],
        )
        filter_combo.pack(side=tk.LEFT)
        filter_combo.bind("<<ComboboxSelected>>", lambda _e: self.apply_filters())

        # Treeview + scrollbars
        tree_frame = ttk.Frame(card, style="Card.TFrame")
        tree_frame.pack(fill=tk.BOTH, expand=True)

        columns = (
            "row",
            "name",
            "phone",
            "organization",
            "consent",
            "eligibility",
            "status",
            "updated_at",
        )
        self.tree = ttk.Treeview(
            tree_frame,
            columns=columns,
            show="headings",
            selectmode="browse",
        )

        headings = {
            "row": ("#", 42, "center"),
            "name": ("Name", 170, "w"),
            "phone": ("Phone (Normalized)", 135, "w"),
            "organization": ("Organization", 160, "w"),
            "consent": ("Consent", 70, "center"),
            "eligibility": ("Eligibility", 95, "center"),
            "status": ("Status", 80, "center"),
            "updated_at": ("Updated At", 135, "center"),
        }
        for col_id, (title, width, anchor) in headings.items():
            self.tree.heading(col_id, text=title)
            self.tree.column(col_id, width=width, minwidth=40, anchor=anchor)

        for status, color in STATUS_ROW_COLORS.items():
            self.tree.tag_configure(status.value, background=color)

        vsb = ttk.Scrollbar(tree_frame, orient="vertical", command=self.tree.yview)
        hsb = ttk.Scrollbar(tree_frame, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)

        self.tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")
        tree_frame.rowconfigure(0, weight=1)
        tree_frame.columnconfigure(0, weight=1)

        self.tree.bind("<<TreeviewSelect>>", self.on_select_contact)

        detail_lbl = ttk.Label(
            card,
            textvariable=self.var_contact_detail,
            style="Muted.TLabel",
            wraplength=680,
        )
        detail_lbl.pack(fill=tk.X, pady=(6, 0))

    def _build_preview_and_actions_section(self, parent: ttk.Frame) -> None:
        # Pack Action Controls at the bottom first so buttons never clip off-screen
        actions_card = ttk.LabelFrame(
            parent,
            text=" Action Controls ",
            style="Card.TLabelframe",
            padding=(10, 8),
        )
        actions_card.pack(side=tk.BOTTOM, fill=tk.X)

        self.btn_open_whatsapp = ttk.Button(
            actions_card,
            text="Open Selected WhatsApp Chat",
            style="WhatsApp.TButton",
            command=self.on_open_whatsapp,
        )
        self.btn_open_whatsapp.pack(fill=tk.X, pady=(0, 8))

        status_row = ttk.Frame(actions_card, style="Card.TFrame")
        status_row.pack(fill=tk.X, pady=(0, 8))
        status_row.columnconfigure((0, 1, 2), weight=1)

        self.btn_mark_sent = ttk.Button(
            status_row,
            text="Mark as Sent",
            style="Action.TButton",
            command=lambda: self.on_set_status(InvitationStatus.SENT),
        )
        self.btn_mark_sent.grid(row=0, column=0, sticky="ew", padx=(0, 4))

        self.btn_mark_skipped = ttk.Button(
            status_row,
            text="Mark as Skipped",
            style="Action.TButton",
            command=lambda: self.on_set_status(InvitationStatus.SKIPPED),
        )
        self.btn_mark_skipped.grid(row=0, column=1, sticky="ew", padx=4)

        self.btn_mark_pending = ttk.Button(
            status_row,
            text="Mark Pending",
            style="Action.TButton",
            command=lambda: self.on_set_status(InvitationStatus.PENDING),
        )
        self.btn_mark_pending.grid(row=0, column=2, sticky="ew", padx=(4, 0))

        self.btn_export_report = ttk.Button(
            actions_card,
            text="Export Campaign Report",
            style="Primary.TButton",
            command=self.on_export_report,
        )
        self.btn_export_report.pack(fill=tk.X)

        preview_card = ttk.LabelFrame(
            parent,
            text=" Message Preview (Nepali & English) ",
            style="Card.TLabelframe",
            padding=(10, 8),
        )
        preview_card.pack(fill=tk.BOTH, expand=True, pady=(0, 8))

        top_bar = ttk.Frame(preview_card, style="Card.TFrame")
        top_bar.pack(fill=tk.X, pady=(0, 6))

        ttk.Label(top_bar, text="Language:", style="CardLabel.TLabel").pack(
            side=tk.LEFT, padx=(0, 6)
        )
        lang_combo = ttk.Combobox(
            top_bar,
            textvariable=self.var_language,
            state="readonly",
            width=26,
            values=[mode.value for mode in LanguageMode],
        )
        lang_combo.pack(side=tk.LEFT)
        lang_combo.bind("<<ComboboxSelected>>", lambda _e: self.refresh_preview())

        ttk.Button(
            top_bar,
            text="Edit Template...",
            style="Action.TButton",
            command=self.on_edit_template,
        ).pack(side=tk.RIGHT)

        ttk.Button(
            top_bar,
            text="Reset Preview",
            style="Action.TButton",
            command=self.refresh_preview,
        ).pack(side=tk.RIGHT, padx=(0, 6))

        # URL preview bar packed at bottom of preview_card before text area
        url_frame = ttk.Frame(preview_card, style="Card.TFrame")
        url_frame.pack(side=tk.BOTTOM, fill=tk.X, pady=(6, 0))
        ttk.Label(url_frame, text="WhatsApp URL:", style="Muted.TLabel").pack(
            side=tk.LEFT, padx=(0, 6)
        )
        url_entry = ttk.Entry(url_frame, textvariable=self.var_wa_url, state="readonly")
        url_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 6))
        self.btn_copy_url = ttk.Button(
            url_frame,
            text="Copy URL",
            style="Action.TButton",
            command=self.on_copy_url,
        )
        self.btn_copy_url.pack(side=tk.RIGHT)

        text_frame = ttk.Frame(preview_card, style="Card.TFrame")
        text_frame.pack(fill=tk.BOTH, expand=True)

        self.preview_text = tk.Text(
            text_frame,
            wrap=tk.WORD,
            height=10,
            font=("Nirmala UI", 10),
            bg="#FAFBFD",
            fg=TEXT_PRIMARY,
            relief="solid",
            borderwidth=1,
            padx=10,
            pady=8,
        )
        preview_vsb = ttk.Scrollbar(
            text_frame, orient="vertical", command=self.preview_text.yview
        )
        self.preview_text.configure(yscrollcommand=preview_vsb.set)
        self.preview_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        preview_vsb.pack(side=tk.RIGHT, fill=tk.Y)
        self.preview_text.bind("<KeyRelease>", lambda _e: self._refresh_wa_url_preview())

    def _build_status_bar(self) -> None:
        bar = tk.Frame(self.root, bg="#E2E8F0", padx=12, pady=5)
        bar.pack(fill=tk.X, side=tk.BOTTOM)
        tk.Label(
            bar,
            textvariable=self.var_status_bar,
            bg="#E2E8F0",
            fg=TEXT_PRIMARY,
            font=("Segoe UI", 9),
            anchor="w",
        ).pack(fill=tk.X)

    def _current_event_config(self) -> EventConfig:
        return EventConfig(
            event_name=self.var_event_name.get().strip() or EventConfig().event_name,
            event_date=self.var_event_date.get().strip() or EventConfig().event_date,
            venue=self.var_venue.get().strip() or EventConfig().venue,
            theme=self.var_theme.get().strip() or EventConfig().theme,
            sender_info=self.var_sender_info.get().strip() or EventConfig().sender_info,
            form_url=self.var_form_url.get().strip() or EventConfig().form_url,
        )

    def on_save_config(self) -> None:
        config = self._current_event_config()
        try:
            self.config_manager.save(config)
            self.event_config = config
            self.refresh_preview()
            self.var_status_bar.set("Event configuration saved.")
        except ConfigError as exc:
            messagebox.showerror("Configuration Error", str(exc))

    def load_contacts_from_path(self, file_path: Path | str) -> bool:
        """Load contacts from an Excel file, merge CSV log history, and refresh UI."""
        try:
            contacts = import_contacts(file_path)
            self.status_manager.merge_saved_statuses(contacts)
            self.status_manager.save_log(contacts)
        except (ExcelImportError, StatusPersistenceError) as exc:
            messagebox.showerror("Import Error", str(exc))
            self.var_status_bar.set(f"Import failed: {exc}")
            return False

        self.contacts = contacts
        self.current_file_path = Path(file_path)
        self.selected_contact = None
        self.apply_filters()
        self._refresh_summary_counts()

        eligible_count = sum(1 for c in contacts if c.eligible)
        invalid_count = sum(1 for c in contacts if c.status == InvitationStatus.INVALID)
        self.var_status_bar.set(
            f"Loaded {len(contacts)} contact(s) from '{Path(file_path).name}' — "
            f"{eligible_count} eligible, {invalid_count} invalid."
        )
        return True

    def on_import_excel(self) -> None:
        initial_dir = self.data_dir if self.data_dir.exists() else self.base_dir
        chosen = filedialog.askopenfilename(
            title="Select Excel Contact Workbook",
            initialdir=str(initial_dir),
            filetypes=[("Excel Workbooks", "*.xlsx *.xls"), ("All Files", "*.*")],
        )
        if not chosen:
            return
        self.load_contacts_from_path(chosen)

    def on_download_sample(self) -> None:
        self.data_dir.mkdir(parents=True, exist_ok=True)
        chosen = filedialog.asksaveasfilename(
            title="Save Sample Excel Contacts",
            initialdir=str(self.data_dir),
            initialfile="sample_contacts.xlsx",
            defaultextension=".xlsx",
            filetypes=[("Excel Workbook", "*.xlsx")],
        )
        if not chosen:
            return
        try:
            saved = create_sample_excel(chosen)
            self.var_status_bar.set(f"Sample Excel saved to '{saved}'.")
            messagebox.showinfo(
                "Sample Created",
                f"Sample Excel workbook saved to:\n{saved}",
            )
        except ExcelImportError as exc:
            messagebox.showerror("Save Sample Error", str(exc))

    def apply_filters(self) -> None:
        query = self.var_search.get().strip().lower()
        mode = self.var_filter.get()

        filtered: list[ContactRecord] = []
        for contact in self.contacts:
            if mode == "Eligible Only" and not contact.eligible:
                continue
            elif mode in {"Pending", "Sent", "Skipped", "Invalid"}:
                if contact.status.value != mode:
                    continue

            if query:
                haystack = " ".join(
                    [
                        contact.name.lower(),
                        contact.display_phone.lower(),
                        contact.organization.lower(),
                    ]
                )
                if query not in haystack:
                    continue

            filtered.append(contact)

        self.filtered_contacts = filtered
        self._populate_tree()

    def _populate_tree(self) -> None:
        selected_row_idx = (
            self.selected_contact.row_index if self.selected_contact else None
        )
        for item_id in self.tree.get_children():
            self.tree.delete(item_id)

        item_to_reselect = None
        for idx, contact in enumerate(self.filtered_contacts):
            iid = str(idx)
            self.tree.insert(
                "",
                "end",
                iid=iid,
                values=(
                    contact.row_index,
                    contact.name or "(Missing Name)",
                    contact.display_phone or "(Missing)",
                    contact.organization,
                    contact.consent_display,
                    contact.eligibility_display,
                    contact.status.value,
                    contact.updated_at,
                ),
                tags=(contact.status.value,),
            )
            if selected_row_idx is not None and contact.row_index == selected_row_idx:
                item_to_reselect = iid

        if item_to_reselect is not None:
            self.tree.selection_set(item_to_reselect)
            self.tree.see(item_to_reselect)
        elif self.filtered_contacts:
            self.tree.selection_set("0")
            self.on_select_contact()
        else:
            self.selected_contact = None
            self.refresh_preview()
            self._update_action_states()

    def on_select_contact(self, _event: tk.Event | None = None) -> None:
        selection = self.tree.selection()
        if not selection:
            self.selected_contact = None
            self.var_contact_detail.set("No recipient selected.")
            self.refresh_preview()
            self._update_action_states()
            return

        idx = int(selection[0])
        if 0 <= idx < len(self.filtered_contacts):
            self.selected_contact = self.filtered_contacts[idx]
        else:
            self.selected_contact = None

        if self.selected_contact:
            c = self.selected_contact
            if c.eligible:
                self.var_contact_detail.set(
                    f"Selected: {c.name} ({c.normalized_phone}) — Eligible | Status: {c.status.value}"
                )
            else:
                reason = c.validation_note or "Not eligible"
                self.var_contact_detail.set(
                    f"Selected: {c.name or '(Missing Name)'} — Not Eligible ({reason})"
                )

        self.refresh_preview()
        self._update_action_states()

    def refresh_preview(self) -> None:
        self.preview_text.delete("1.0", tk.END)
        if not self.selected_contact:
            self.preview_text.insert(
                "1.0",
                "Select an eligible recipient from the contact list to preview the personalized Nepali & English invitation.",
            )
            self.var_wa_url.set("")
            return

        if not self.selected_contact.eligible:
            reason = self.selected_contact.validation_note or "Consent not granted"
            self.preview_text.insert(
                "1.0",
                f"Invitation cannot be prepared for this recipient.\nReason: {reason}",
            )
            self.var_wa_url.set("")
            return

        lang_mode = LanguageMode(self.var_language.get())
        try:
            message = self.message_generator.generate(
                self.selected_contact,
                self._current_event_config(),
                mode=lang_mode,
            )
        except TemplateError as exc:
            messagebox.showerror("Template Error", str(exc))
            return

        self.preview_text.insert("1.0", message)
        self._refresh_wa_url_preview()

    def _get_preview_message(self) -> str:
        return self.preview_text.get("1.0", tk.END).strip()

    def _refresh_wa_url_preview(self) -> None:
        if not self.selected_contact or not self.selected_contact.eligible:
            self.var_wa_url.set("")
            return
        message = self._get_preview_message()
        if not message:
            self.var_wa_url.set("")
            return
        try:
            url = build_whatsapp_url(self.selected_contact.normalized_phone, message)
            self.var_wa_url.set(url)
        except WhatsAppLaunchError:
            self.var_wa_url.set("")
        self.btn_copy_url.configure(
            state=tk.NORMAL if self.var_wa_url.get().strip() else tk.DISABLED
        )

    def on_copy_url(self) -> None:
        url = self.var_wa_url.get().strip()
        if not url:
            return
        self.root.clipboard_clear()
        self.root.clipboard_append(url)
        self.var_status_bar.set("WhatsApp Click-to-Chat URL copied to clipboard.")

    def on_open_whatsapp(self) -> None:
        if not self.selected_contact or not self.selected_contact.eligible:
            messagebox.showwarning(
                "Ineligible Recipient",
                "Only valid recipients with Consent = Yes can open a WhatsApp chat.",
            )
            return

        message = self._get_preview_message()
        if not message:
            messagebox.showwarning(
                "Empty Message",
                "Invitation message preview is empty. Please reset or enter message text.",
            )
            return

        try:
            url = self.open_chat_fn(self.selected_contact.normalized_phone, message)
            self.var_wa_url.set(url)
            self.var_status_bar.set(
                f"Opened WhatsApp chat for {self.selected_contact.name}. "
                "Review & press Send in WhatsApp Web, then click 'Mark as Sent'."
            )
        except WhatsAppLaunchError as exc:
            messagebox.showerror("WhatsApp Launch Error", str(exc))
            self.var_status_bar.set(f"Browser launch failed: {exc}")

    def on_set_status(self, new_status: InvitationStatus) -> None:
        if not self.selected_contact or not self.selected_contact.eligible:
            return

        target = self.selected_contact
        try:
            self.status_manager.update_status(self.contacts, target, new_status)
        except StatusPersistenceError as exc:
            messagebox.showerror("Status Log Error", str(exc))
            return

        self._refresh_summary_counts()
        self.apply_filters()

        if new_status in {InvitationStatus.SENT, InvitationStatus.SKIPPED}:
            self._select_next_pending()

        self.var_status_bar.set(
            f"Updated '{target.name}' to {new_status.value} and saved to sent_log.csv."
        )

    def _select_next_pending(self) -> None:
        for idx, contact in enumerate(self.filtered_contacts):
            if contact.eligible and contact.status == InvitationStatus.PENDING:
                iid = str(idx)
                self.tree.selection_set(iid)
                self.tree.see(iid)
                self.on_select_contact()
                return

    def on_export_report(self) -> None:
        if not self.contacts:
            messagebox.showwarning(
                "No Contacts",
                "Please import an Excel contact list before exporting a campaign report.",
            )
            return

        self.reports_dir.mkdir(parents=True, exist_ok=True)
        chosen = filedialog.asksaveasfilename(
            title="Export Campaign Report CSV",
            initialdir=str(self.reports_dir),
            initialfile="campaign_report.csv",
            defaultextension=".csv",
            filetypes=[("CSV Files", "*.csv")],
        )
        if not chosen:
            return

        try:
            saved = self.status_manager.export_campaign_report(self.contacts, chosen)
            self.var_status_bar.set(f"Campaign report exported to '{saved}'.")
            messagebox.showinfo(
                "Export Complete",
                f"Campaign report exported successfully to:\n{saved}",
            )
        except StatusPersistenceError as exc:
            messagebox.showerror("Report Export Error", str(exc))

    def on_edit_template(self) -> None:
        try:
            current_template = self.message_generator.load_template()
        except TemplateError as exc:
            messagebox.showerror("Template Error", str(exc))
            return

        dialog = tk.Toplevel(self.root)
        dialog.title("Edit Invitation Template (templates/invitation.txt)")
        dialog.geometry("760x560")
        dialog.transient(self.root)
        dialog.grab_set()

        ttk.Label(
            dialog,
            text=(
                "Placeholders: {recipient_name}, {organization_nepali_line}, "
                "{organization_english_line}, {event_name}, {event_date}, {venue}, "
                "{theme}, {sender_info}, {form_url}"
            ),
            wraplength=720,
        ).pack(fill=tk.X, padx=12, pady=(10, 6))

        editor = tk.Text(dialog, wrap=tk.WORD, font=("Nirmala UI", 10), padx=8, pady=8)
        editor.pack(fill=tk.BOTH, expand=True, padx=12, pady=(0, 8))
        editor.insert("1.0", current_template)

        btn_bar = ttk.Frame(dialog)
        btn_bar.pack(fill=tk.X, padx=12, pady=(0, 10))

        def restore_defaults() -> None:
            editor.delete("1.0", tk.END)
            editor.insert("1.0", DEFAULT_BILINGUAL_TEMPLATE)

        def save_changes() -> None:
            new_text = editor.get("1.0", tk.END).strip()
            if not new_text:
                messagebox.showwarning("Empty Template", "Template cannot be empty.", parent=dialog)
                return
            try:
                self.message_generator.save_template(new_text)
                self.refresh_preview()
                self.var_status_bar.set("Invitation template updated.")
                dialog.destroy()
            except TemplateError as exc:
                messagebox.showerror("Save Error", str(exc), parent=dialog)

        ttk.Button(btn_bar, text="Restore Default", command=restore_defaults).pack(
            side=tk.LEFT
        )
        ttk.Button(btn_bar, text="Cancel", command=dialog.destroy).pack(
            side=tk.RIGHT, padx=(6, 0)
        )
        ttk.Button(
            btn_bar, text="Save Template", style="Primary.TButton", command=save_changes
        ).pack(side=tk.RIGHT)

    def _refresh_summary_counts(self) -> None:
        total = len(self.contacts)
        eligible = sum(1 for c in self.contacts if c.eligible)
        pending = sum(1 for c in self.contacts if c.status == InvitationStatus.PENDING)
        sent = sum(1 for c in self.contacts if c.status == InvitationStatus.SENT)
        skipped = sum(1 for c in self.contacts if c.status == InvitationStatus.SKIPPED)
        invalid = sum(1 for c in self.contacts if c.status == InvitationStatus.INVALID)

        counts = {
            "total": ("Total", total),
            "eligible": ("Eligible", eligible),
            "pending": ("Pending", pending),
            "sent": ("Sent", sent),
            "skipped": ("Skipped", skipped),
            "invalid": ("Invalid", invalid),
        }
        for key, (label, val) in counts.items():
            self.stat_labels[key].configure(text=f"{label}: {val}")

    def _update_action_states(self) -> None:
        has_eligible = bool(self.selected_contact and self.selected_contact.eligible)
        eligible_state = tk.NORMAL if has_eligible else tk.DISABLED

        self.btn_open_whatsapp.configure(state=eligible_state)
        self.btn_mark_sent.configure(state=eligible_state)
        self.btn_mark_skipped.configure(state=eligible_state)
        self.btn_mark_pending.configure(state=eligible_state)
        self.btn_copy_url.configure(
            state=tk.NORMAL if self.var_wa_url.get().strip() else tk.DISABLED
        )
        self.btn_export_report.configure(
            state=tk.NORMAL if self.contacts else tk.DISABLED
        )


def run_app(base_dir: Path | str | None = None) -> None:
    """Launch the IC-ECASA 2027 WhatsApp Invitation Manager GUI."""
    enable_windows_dpi_awareness()
    root = tk.Tk()
    InvitationManagerApp(root=root, base_dir=base_dir)
    root.mainloop()
