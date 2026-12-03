# ===============
# %% Imports
# ===============
import csv
from pathlib import Path
from textual.app import App, ComposeResult
from textual.containers import Vertical
from textual.widgets import DataTable, Footer, Header, Input
from textual.screen import ModalScreen
from prompt_toolkit.shortcuts import PromptSession

# ===============
# %% Input
# ===============
CSV = Path("本・漫画-Table 1.csv")

# ===============
# %% Screens
# ===============
class Edit(ModalScreen):
    def __init__(self, value):
        super().__init__()
        self.value = value

    def compose(self):
        yield Input(value=self.value, id="i")

    def on_input_submitted(self, e):
        self.dismiss(e.value)

    def on_mount(self):
        self._clipboard: str = ""
        self._clipboard_has_data: bool = False
        self.query_one("#i").focus()
        
    def key_escape(self):
        self.dismiss(None)
        
class Search(ModalScreen):
    """Live-filter search: type to filter, Enter to jump, Esc to cancel."""
    SKIP_HEADERS = {"series"}
    
    def __init__(self, rows, headers):
        super().__init__()
        self.rows = rows
        self.headers = headers
        self.matches = []  # list of (row_idx, col_idx)
    
    def compose(self):
        yield Vertical(
            Input(placeholder="Type to filter…  (Enter = jump, Esc = cancel)", id="s"),
            DataTable(id="results"),
        )
    
    def on_mount(self):
        t = self.query_one("#results", DataTable)
        t.cursor_type = "row"
        t.add_columns("Row", "Column", "Value")
        self.query_one("#s").focus()
        
    def _refresh(self, needle: str):
        t = self.query_one("#results", DataTable)
        t.clear()
        self.matches = []
        if not needle:
            return
        needle = needle.lower()
        for r, row in enumerate(self.rows):
            for c, cell in enumerate(row):
                if self.headers[c].lower() in self.SKIP_HEADERS:
                    continue
                if needle in str(cell).lower():
                    self.matches.append((r, c))
                    # Truncate long values for the preview
                    preview = str(cell)
                    if len(preview) > 60:
                        preview = preview[:57] + "…"
                    t.add_row(str(r + 1), self.headers[c], preview,
                              key=f"{r}:{c}")
        
    def on_input_changed(self, e):
        self._refresh(e.value)
        
    def on_input_submitted(self, e):
        t = self.query_one("#results", DataTable)
        if t.row_count == 0:
            return
        r, _ = t.cursor_coordinate
        if 0 <= r < len(self.matches):
            self.dismiss(self.matches[r])  # (row_idx, col_idx)
    
    def on_data_table_row_selected(self, e):
        # Enter while focused on the results table
        r = e.cursor_row
        if 0 <= r < len(self.matches):
            self.dismiss(self.matches[r])
        
    def key_escape(self):
        self.dismiss(None)

# ===============
# %% App
# ===============
class Bookmanager(App):
    BINDINGS = [
        ("ctrl+q","quit","Quit"),
        ("e", "edit", "Edit"),
        ("D","empty_cell","Empty Cell"),
        ("c","copy_cell","Copy Cell"),
        ("v","paste_cell","Paste Cell"),
        ("/","search","Search"),
        ("f", "set_status('🌕')", "🌕 Finished"),
        ("a", "set_status('💀')", "💀 Abandoned"),
        ("b", "set_status('⛔')", "⛔ Blocked"),
        ("o", "set_status('🌓')", "🌓 Ongoing"),
        ("p", "set_status('⏸️')", "⏸️ Paused"),
        ("I", "insert_above", "Insert Above"),
        ("i", "insert_below", "Insert Below"),
    ]

    # Setup main window
    def compose(self):
        yield Header()
        yield DataTable()
        yield Footer()

    # Imports data from CSV
    def on_mount(self):
        self._clipboard_has_data = False
        with open(CSV, encoding="utf-8") as f:
            r = csv.reader(f, delimiter=";")
            self.headers = next(r)
            self.rows = [(x + [""] * len(self.headers))[: len(self.headers)] for x in r]
        t = self.query_one(DataTable)
        t.add_columns(*self.headers)
        for i, x in enumerate(self.rows):
            t.add_row(*x, key=str(i))
        t.focus()
    
    # Saves data to CSV
    def _save(self):
        with open(CSV, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f, delimiter=";")
            w.writerow(self.headers)
            w.writerows(self.rows)
            
    def _rebuild_table(self, focus_row: int | None = None):
        """Rebuild the DataTable from self.rows (keys = row index)."""
        t = self.query_one(DataTable)
        # Clear all rows but keep columns
        t.clear(columns=False)
        for i, row in enumerate(self.rows):
            t.add_row(*row, key=str(i))
        if focus_row is not None and 0 <= focus_row < len(self.rows):
            t.move_cursor(row=focus_row, column=0)

# ===============
# %% App Actions
# ===============
    async def action_edit(self):
        t = self.query_one(DataTable)
        r, c = t.cursor_coordinate
        if r < 0 or c < 0:
            return
        current_value = self.rows[r][c]

        with self.suspend():
            try:
                session = PromptSession()
                new_value = await session.prompt_async("Edit: ", default=current_value)
            except (EOFError, KeyboardInterrupt):
                return
                        
        self.rows[r][c] = new_value
        t.update_cell_at((r, c), new_value)
        self._save()
        
    def action_search(self):
        t = self.query_one(DataTable)
        
        def done(result):
            if not result:
                return
            r, c = result
            t.move_cursor(row=r, column=c)
        
        self.push_screen(Search(self.rows, self.headers), done)
        
    def action_insert_above(self):
        t = self.query_one(DataTable)
        r, _ = t.cursor_coordinate
        if r < 0:
            return
        self.rows.insert(r, [""] * len(self.headers))
        self._save()
        self._rebuild_table(focus_row=r)
    
    def action_insert_below(self):
        t = self.query_one(DataTable)
        r, _ = t.cursor_coordinate
        if r < 0:
            return
        self.rows.insert(r + 1, [""] * len(self.headers))
        self._save()
        self._rebuild_table(focus_row=r + 1)
    
    def action_empty_cell(self):
        t = self.query_one(DataTable)
        r, c = t.cursor_coordinate
        if r < 0 or c < 0:
            return
        self.rows[r][c] = ""
        t.update_cell_at((r, c), "")
        self._save()
    
    def action_set_status(self, emoji: str):
        t = self.query_one(DataTable)
        r, _ = t.cursor_coordinate
        if r < 0:
            return
        col = self.headers.index("Status")
        self.rows[r][col] = emoji
        t.update_cell_at((r, col), emoji)
        self._save()
    
    def action_copy_cell(self):
        t = self.query_one(DataTable)
        r, c = t.cursor_coordinate
        if r < 0 or c < 0:
            return
        self._clipboard = self.rows[r][c]
        self._clipboard_has_data = True
        self.notify(f"Copied: {self._clipboard!r}")
        
    def action_paste_cell(self):
        t = self.query_one(DataTable)
        r, c = t.cursor_coordinate
        if r < 0 or c < 0:
            return
        if not self._clipboard_has_data:
            self.notify("Clipboard is empty", severity="warning")
            return
        self.rows[r][c] = self._clipboard
        t.update_cell_at((r, c), self._clipboard)
        self._save()
        self.notify(f"Pasted: {self._clipboard!r}")

    def action_quit(self):
        self.exit()


Bookmanager().run()
