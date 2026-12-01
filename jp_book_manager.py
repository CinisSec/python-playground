import csv
from pathlib import Path
from textual.app import App, ComposeResult
from textual.containers import Vertical
from textual.widgets import DataTable, Footer, Header, Input
from textual.screen import ModalScreen

CSV = Path("本・漫画-Table 1.csv")

# Screens #
class Edit(ModalScreen):
    def __init__(self, value):
        super().__init__()
        self.value = value

    def compose(self):
        yield Input(value=self.value, id="i")

    def on_input_submitted(self, e):
        self.dismiss(e.value)

    def on_mount(self):
        self.query_one("#i").focus()
        
class Search(ModalScreen):
    def compose(self):
        yield Input(placeholder="", id="s")
    def on_input_submitted(self, e):
        self.dismiss(e.value)        
    def on_mount(self):
        self.query_one("#s").focus()

# App #
class App_(App):
    BINDINGS = [
        ("ctrl+q","quit","Quit"),
        ("e", "edit", "Edit"),
        ("c","clean_cell","Clean Cell"),
        ("/","search","Search"),
        (".", "set_status('🌕')", "🌕 Finished"),
        ("<", "set_status('💀')", "💀 Dropped"),
        (",", "set_status('⛔')", "⛔ Blocked"),
        (">", "set_status('🌓')", "🌓 In progress"),
    ]

    def compose(self):
        yield Header()
        yield DataTable()
        yield Footer()

    def on_mount(self):
        with open(CSV, encoding="utf-8") as f:
            r = csv.reader(f, delimiter=";")
            self.headers = next(r)
            self.rows = [(x + [""] * len(self.headers))[: len(self.headers)] for x in r]
        t = self.query_one(DataTable)
        t.add_columns(*self.headers)
        for i, x in enumerate(self.rows):
            t.add_row(*x, key=str(i))
        t.focus()
    
    def _save(self):
        with open(CSV, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f, delimiter=";")
            w.writerow(self.headers)
            w.writerows(self.rows)

    def action_edit(self):
        t = self.query_one(DataTable)
        r, c = t.cursor_coordinate
        if r < 0 or c < 0:
            return

        def done(v):
            if v is None:
                return
            self.rows[r][c] = v
            t.update_cell_at((r, c), v)
            self._save()
        
        self.push_screen(Edit(self.rows[r][c]), done)

# Actions #
    def action_search(self):
        t = self.query_one(DataTable)
        def done(v):
            if not v:
                return
            needle = v.lower()
            start_r, start_c = t.cursor_coordinate
            n = len(self.rows)
            m = len(self.headers)
            if n == 0 or m == 0:
                return
            # start from the cell after the cursor, wrapping around
            start = start_r * m + start_c + 1
            for k in range(n * m):
                idx = (start + k) % (n * m)
                r, c = divmod(idx, m)
                if needle in self.rows[r][c].lower():
                    t.move_cursor(row=r, column=c)
                    return
        self.push_screen(Search(), done)
    
    def action_clean_cell(self):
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
        col = 1
        self.rows[r][col] = emoji
        t.update_cell_at((r, col), emoji)
        self._save()

    def action_quit(self):
        self.exit()


App_().run()
