# ===============
# %% Imports
# ===============
import sqlite3
from textual.app import App, ComposeResult
from textual.containers import Horizontal, Vertical, Grid
from textual.screen import ModalScreen
from textual.widgets import Header, Footer, DataTable, Input, Button, Label

# ===============
# %% Variables
# ===============
DB = "tickets.db"

# ===============
# %% Database
# ===============
def init_db():
	con = sqlite3.connect(DB)
	con.execute("""CREATE TABLE IF NOT EXISTS tickets (
		id INTEGER PRIMARY KEY AUTOINCREMENT,
		title TEXT NOT NULL,
		status TEXT DEFAULT 'open',
		project TEXT DEFAULT 'default',
		reporter TEXT DEFAULT 'STD_USER',
		assignee TEXT DEFAULT 'STD_USER',
		creation_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
	)""")
	con.commit()
	con.close()

def get_tickets():
	con = sqlite3.connect(DB)
	rows = con.execute(
		"SELECT id, title, status, project, reporter, assignee, creation_timestamp FROM tickets"
	).fetchall()
	con.close()
	return rows

def add_ticket(title, project="default", reporter="STD_USER", assignee="STD_USER"):
	con = sqlite3.connect(DB)
	con.execute(
		"INSERT INTO tickets (title, project, reporter, assignee) VALUES (?, ?, ?, ?)",
		(title, project, reporter, assignee),
	)
	con.commit()
	con.close()

def close_ticket(tid):
	con = sqlite3.connect(DB)
	con.execute("UPDATE tickets SET status='closed' WHERE id=?", (tid,))
	con.commit()
	con.close()


# ===============
# %% Create Ticket Popup
# ===============
class CreateTicketScreen(ModalScreen[dict | None]):
	"""Modal popup for creating a ticket. Dismisses with a dict of fields, or None."""

	CSS = """
	CreateTicketScreen {
		align: center middle;
	}
	#dialog {
		width: 60;
		height: auto;
		border: thick $primary;
		background: $surface;
		padding: 1 2;
	}
	#dialog Input { margin-bottom: 1; }
	#dialog .label { margin-top: 1; color: $text-muted; }
	#buttons { height: auto; align-horizontal: right; }
	#buttons Button { margin-left: 1; }
	"""

	BINDINGS = [("escape", "cancel", "Cancel")]

	def compose(self) -> ComposeResult:
		with Vertical(id="dialog"):
			yield Label("Create Ticket", classes="label")
			yield Input(placeholder="Title", id="f-title")
			yield Input(placeholder="Project (default: default)", id="f-project")
			yield Input(placeholder="Reporter (default: STD_USER)", id="f-reporter")
			yield Input(placeholder="Assignee (default: STD_USER)", id="f-assignee")
			with Horizontal(id="buttons"):
				yield Button("Cancel", id="cancel", variant="default")
				yield Button("Create", id="create", variant="primary")

	def on_mount(self) -> None:
		self.query_one("#f-title", Input).focus()

	def _collect(self) -> dict | None:
		title = self.query_one("#f-title", Input).value.strip()
		if not title:
			self.app.notify("Title is required", severity="error")
			return None
		return {
			"title": title,
			"project": self.query_one("#f-project", Input).value.strip() or "default",
			"reporter": self.query_one("#f-reporter", Input).value.strip() or "STD_USER",
			"assignee": self.query_one("#f-assignee", Input).value.strip() or "STD_USER",
		}

	def on_button_pressed(self, event: Button.Pressed) -> None:
		if event.button.id == "create":
			data = self._collect()
			if data is not None:
				self.dismiss(data)
		elif event.button.id == "cancel":
			self.dismiss(None)

	def on_input_submitted(self, event: Input.Submitted) -> None:
		# Pressing Enter in any field submits
		data = self._collect()
		if data is not None:
			self.dismiss(data)

	def action_cancel(self) -> None:
		self.dismiss(None)


# ===============
# %% Application
# ===============
class not_jira(App):
	BINDINGS = [
		("q", "quit", "Quit"),
		("c", "create_ticket", "Create ticket"),
		("x", "close_ticket", "Close ticket"),
	]

	def compose(self) -> ComposeResult:
		yield Header()
		with Vertical():
			yield DataTable(id="table", cursor_type="row")
		yield Footer()

	def on_mount(self) -> None:
		init_db()
		table = self.query_one("#table", DataTable)
		table.add_columns(
			"ID", "Title", "Status", "Project", "Reporter", "Assignee", "Created"
		)
		self.refresh_table()

	def refresh_table(self) -> None:
		table = self.query_one("#table", DataTable)
		table.clear()
		for tid, title, status, project, reporter, assignee, creation_timestamp in get_tickets():
			table.add_row(
				str(tid), title, status, project, reporter, assignee,
				creation_timestamp or "", key=str(tid),
			)

	# ===============
	# %% Actions
	# ===============
	def action_create_ticket(self) -> None:
		def handle_result(data: dict | None) -> None:
			if data:
				add_ticket(
					data["title"],
					project=data["project"],
					reporter=data["reporter"],
					assignee=data["assignee"],
				)
				self.refresh_table()

		self.push_screen(CreateTicketScreen(), handle_result)

	def action_close_ticket(self) -> None:
		table = self.query_one("#table", DataTable)
		if table.row_count == 0 or table.cursor_row is None:
			return
		key = table.coordinate_to_cell_key((table.cursor_row, 0))
		close_ticket(int(key.row_key.value))
		self.refresh_table()


if __name__ == "__main__":
	not_jira().run()