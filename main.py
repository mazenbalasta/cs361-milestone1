import json
import csv
import tkinter as tk
from io import StringIO
from pathlib import Path
from tkinter import messagebox


class LeadApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Lead Distribution Tool")
        self.root.geometry("1020x680")
        self.root.minsize(920, 620)

        self.agents = []
        self.leads = []
        self.undo_stack = []

        self.agent_flags = {}
        self.show_details = tk.BooleanVar(value=False)
        self.import_mode = tk.StringVar(value="replace")

        self.preview_plan = None
        self.committed_plan = None

        self.data_file = Path("lead_data.json")
        self.export_file = Path("assignments.txt")
        self.status_var = tk.StringVar(value="Ready.")

        self.app = tk.Frame(self.root)
        self.app.pack(fill="both", expand=True)

        self.sidebar = tk.Frame(self.app, width=220, padx=10, pady=10, bd=1, relief="solid")
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        self.screen = tk.Frame(self.app, padx=14, pady=14)
        self.screen.pack(side="left", fill="both", expand=True)

        self.status_bar = tk.Label(
            self.root,
            textvariable=self.status_var,
            anchor="w",
            padx=10,
            pady=6,
            bd=1,
            relief="sunken",
        )
        self.status_bar.pack(fill="x", side="bottom")

        self.nav_buttons = {}
        self.current_view = "home"
        self.build_sidebar()
        self.set_view("home")

    def build_sidebar(self):
        tk.Label(self.sidebar, text="MAIN MENU", font=("Arial", 13, "bold")).pack(
            anchor="w", pady=(0, 8)
        )

        nav_items = [
            ("Home", "home"),
            ("Import Leads", "import"),
            ("Manage Agents", "agents"),
            ("Manage Leads", "leads"),
            ("Distribute Leads", "distribute"),
            ("Usage Guide", "heuristics"),
        ]
        for text, view_name in nav_items:
            btn = tk.Button(
                self.sidebar,
                text=text,
                width=19,
                anchor="w",
                command=lambda v=view_name: self.set_view(v),
            )
            btn.pack(fill="x", pady=2)
            self.nav_buttons[view_name] = btn

        tk.Button(
            self.sidebar, text="Quit", width=19, anchor="w", command=self.root.destroy
        ).pack(fill="x", pady=(10, 2))

    def set_view(self, view_name: str):
        self.current_view = view_name
        for name, btn in self.nav_buttons.items():
            if name == view_name:
                btn.config(relief="sunken", bg="#dfeaff")
            else:
                btn.config(relief="raised", bg="SystemButtonFace")

        self.clear_screen()

        if view_name == "home":
            self.show_home()
        elif view_name == "import":
            self.show_import()
        elif view_name == "agents":
            self.show_agents()
        elif view_name == "leads":
            self.show_leads()
        elif view_name == "distribute":
            self.show_distribute()
        elif view_name == "heuristics":
            self.show_heuristics_map()

    def clear_screen(self):
        for child in self.screen.winfo_children():
            child.destroy()

    def make_header(self, title: str, desc: str):
        tk.Label(self.screen, text=title, font=("Arial", 17, "bold")).pack(anchor="w")
        tk.Label(self.screen, text=desc, justify="left", wraplength=740).pack(
            anchor="w", pady=(4, 12)
        )

    def set_status(self, text: str):
        self.status_var.set(text)

    def push_undo(self, action_label: str):
        snap = {
            "label": action_label,
            "agents": list(self.agents),
            "leads": list(self.leads),
        }
        self.undo_stack.append(snap)
        if len(self.undo_stack) > 20:
            self.undo_stack.pop(0)

    def undo_last(self):
        if not self.undo_stack:
            self.set_status("Nothing to undo.")
            return
        snap = self.undo_stack.pop()
        self.agents = list(snap["agents"])
        self.leads = list(snap["leads"])
        self.invalidate_preview()
        self.refresh_agents_listbox()
        self.refresh_leads_listbox()
        self.set_status(f"Undid: {snap['label']}")

    def invalidate_preview(self):
        self.preview_plan = None
        self.committed_plan = None

    def show_home(self):
        self.make_header(
            "Home",
            "This tool helps you import leads, manage agents, and safely distribute leads with preview before commit.",
        )

        top = tk.Frame(self.screen)
        top.pack(fill="x")

        progress = tk.LabelFrame(top, text="Workflow Path", padx=10, pady=8)
        progress.pack(side="left", fill="both", expand=True, padx=(0, 10))
        tk.Label(
            progress,
            justify="left",
            text=(
                "Step 1: Import Leads\n"
                "Step 2: Manage Agents / Leads\n"
                "Step 3: Preview Distribution\n"
                "Step 4: Commit + Export"
            ),
        ).pack(anchor="w")

        stats = tk.LabelFrame(top, text="Quick Status", padx=10, pady=8)
        stats.pack(side="left", fill="both", expand=True)
        tk.Label(
            stats,
            justify="left",
            text=(
                f"Agents: {len(self.agents)}\n"
                f"Leads: {len(self.leads)}\n"
                f"Preview ready: {'Yes' if self.preview_plan else 'No'}\n"
                f"Committed: {'Yes' if self.committed_plan else 'No'}"
            ),
        ).pack(anchor="w")

    def show_import(self):
        self.make_header(
            "Import Leads",
            "Paste CSV data with headers: name,number. You can replace existing leads or append to them.",
        )

        tk.Label(self.screen, text="Paste CSV Here (must include header row):").pack(anchor="w")
        self.import_box = tk.Text(self.screen, height=16)
        self.import_box.pack(fill="both", expand=True)

        mode = tk.Frame(self.screen)
        mode.pack(anchor="w", pady=(8, 0))
        tk.Label(mode, text="Upload mode:").pack(side="left")
        tk.Radiobutton(mode, text="Replace existing leads", variable=self.import_mode, value="replace").pack(
            side="left", padx=(8, 0)
        )
        tk.Radiobutton(mode, text="Append to existing leads", variable=self.import_mode, value="append").pack(
            side="left", padx=(8, 0)
        )

        btns = tk.Frame(self.screen)
        btns.pack(anchor="w", pady=(8, 0))
        tk.Button(btns, text="Upload", width=12, command=self.upload_leads).pack(side="left")
        tk.Button(btns, text="Clear Text", width=12, command=lambda: self.import_box.delete("1.0", tk.END)).pack(
            side="left", padx=(8, 0)
        )
        tk.Button(btns, text="Back", width=12, command=lambda: self.set_view("home")).pack(
            side="left", padx=(8, 0)
        )

        tk.Label(
            self.screen,
            justify="left",
            text=(
                "Note: Replacing leads will overwrite your current lead list.\n"
                "Tip: Try both import modes (replace or append) based on your workflow.\n"
                "Example:\nname,number\nAlex Cruz,555-1001"
            ),
        ).pack(anchor="w", pady=(8, 0))

    def show_agents(self):
        self.make_header(
            "Manage Agents",
            "Add, delete, or clear agents. Undo is available if you make a mistake.",
        )

        frame = tk.Frame(self.screen)
        frame.pack(fill="both", expand=True)

        self.agents_listbox = tk.Listbox(frame, selectmode=tk.EXTENDED, height=14)
        self.agents_listbox.pack(side="left", fill="both", expand=True)
        scroll = tk.Scrollbar(frame, command=self.agents_listbox.yview)
        scroll.pack(side="left", fill="y")
        self.agents_listbox.config(yscrollcommand=scroll.set)
        self.refresh_agents_listbox()

        input_row = tk.Frame(self.screen)
        input_row.pack(fill="x", pady=(8, 0))
        self.agent_entry = tk.Entry(input_row)
        self.agent_entry.pack(side="left", fill="x", expand=True)
        tk.Button(input_row, text="Add Agent", width=12, command=self.add_agent).pack(
            side="left", padx=(8, 0)
        )

        btns = tk.Frame(self.screen)
        btns.pack(anchor="w", pady=(8, 0))
        tk.Button(btns, text="Delete Selected", width=14, command=self.delete_selected_agents).pack(
            side="left"
        )
        tk.Button(btns, text="Clear All", width=12, command=self.clear_agents).pack(side="left", padx=(8, 0))
        tk.Button(btns, text="Undo", width=10, command=self.undo_last).pack(side="left", padx=(8, 0))
        tk.Button(btns, text="Back", width=10, command=lambda: self.set_view("home")).pack(
            side="left", padx=(8, 0)
        )

    def refresh_agents_listbox(self):
        if not hasattr(self, "agents_listbox"):
            return
        self.agents_listbox.delete(0, tk.END)
        for name in self.agents:
            self.agents_listbox.insert(tk.END, name)

    def add_agent(self):
        name = self.agent_entry.get().strip()
        if not name:
            self.set_status("Type an agent name first.")
            return
        if name in self.agents:
            self.set_status("Agent name already exists.")
            return
        ok = messagebox.askyesno("Confirm", f"Add agent '{name}'?")
        if not ok:
            return
        self.push_undo("add agent")
        self.agents.append(name)
        self.agent_entry.delete(0, tk.END)
        self.invalidate_preview()
        self.refresh_agents_listbox()
        self.set_status("Agent added.")

    def delete_selected_agents(self):
        picks = self.agents_listbox.curselection()
        if not picks:
            self.set_status("Select one or more agents to delete.")
            return
        ok = messagebox.askyesno("Confirm", "Delete selected agent(s)?")
        if not ok:
            return
        self.push_undo("delete selected agents")
        for idx in reversed(picks):
            self.agents.pop(idx)
        self.invalidate_preview()
        self.refresh_agents_listbox()
        self.set_status("Selected agent(s) removed.")

    def clear_agents(self):
        if not self.agents:
            self.set_status("Agent list is already empty.")
            return
        ok = messagebox.askyesno("Confirm", "Clear all agents?")
        if not ok:
            return
        self.push_undo("clear agents")
        self.agents.clear()
        self.invalidate_preview()
        self.refresh_agents_listbox()
        self.set_status("All agents cleared.")

    def show_leads(self):
        self.make_header(
            "Manage Leads",
            "Add, delete, or clear lead lines. Undo is available for quick backtracking.",
        )

        frame = tk.Frame(self.screen)
        frame.pack(fill="both", expand=True)

        self.leads_listbox = tk.Listbox(frame, selectmode=tk.EXTENDED, height=14)
        self.leads_listbox.pack(side="left", fill="both", expand=True)
        scroll = tk.Scrollbar(frame, command=self.leads_listbox.yview)
        scroll.pack(side="left", fill="y")
        self.leads_listbox.config(yscrollcommand=scroll.set)
        self.refresh_leads_listbox()

        input_row = tk.Frame(self.screen)
        input_row.pack(fill="x", pady=(8, 0))
        self.lead_entry = tk.Entry(input_row)
        self.lead_entry.pack(side="left", fill="x", expand=True)
        tk.Button(input_row, text="Add Lead", width=12, command=self.add_lead).pack(
            side="left", padx=(8, 0)
        )

        btns = tk.Frame(self.screen)
        btns.pack(anchor="w", pady=(8, 0))
        tk.Button(btns, text="Delete Selected", width=14, command=self.delete_selected_leads).pack(
            side="left"
        )
        tk.Button(btns, text="Clear All", width=12, command=self.clear_leads).pack(side="left", padx=(8, 0))
        tk.Button(btns, text="Undo", width=10, command=self.undo_last).pack(side="left", padx=(8, 0))
        tk.Button(btns, text="Back", width=10, command=lambda: self.set_view("home")).pack(
            side="left", padx=(8, 0)
        )

    def refresh_leads_listbox(self):
        if not hasattr(self, "leads_listbox"):
            return
        self.leads_listbox.delete(0, tk.END)
        for lead in self.leads:
            self.leads_listbox.insert(tk.END, lead)

    def add_lead(self):
        text = self.lead_entry.get().strip()
        if not text:
            self.set_status("Type a lead first.")
            return
        ok = messagebox.askyesno("Confirm", f"Add lead '{text}'?")
        if not ok:
            return
        self.push_undo("add lead")
        self.leads.append(text)
        self.lead_entry.delete(0, tk.END)
        self.invalidate_preview()
        self.refresh_leads_listbox()
        self.set_status("Lead added.")

    def delete_selected_leads(self):
        picks = self.leads_listbox.curselection()
        if not picks:
            self.set_status("Select one or more leads to delete.")
            return
        ok = messagebox.askyesno("Confirm", "Delete selected lead(s)?")
        if not ok:
            return
        self.push_undo("delete selected leads")
        for idx in reversed(picks):
            self.leads.pop(idx)
        self.invalidate_preview()
        self.refresh_leads_listbox()
        self.set_status("Selected lead(s) removed.")

    def clear_leads(self):
        if not self.leads:
            self.set_status("Lead list is already empty.")
            return
        ok = messagebox.askyesno("Confirm", "Clear all leads?")
        if not ok:
            return
        self.push_undo("clear leads")
        self.leads.clear()
        self.invalidate_preview()
        self.refresh_leads_listbox()
        self.set_status("All leads cleared.")

    def show_distribute(self):
        self.make_header(
            "Distribute Leads",
            "Pick active agents, preview the outcome, then commit only if it looks right.",
        )

        body = tk.Frame(self.screen)
        body.pack(fill="both", expand=True)

        left = tk.LabelFrame(body, text="Active Agents For This Run", padx=8, pady=8)
        left.pack(side="left", fill="y")

        self.agent_flags = {}
        for name in self.agents:
            checked = True
            if self.preview_plan is not None:
                checked = name in self.preview_plan
            flag = tk.BooleanVar(value=checked)
            self.agent_flags[name] = flag
            tk.Checkbutton(left, text=name, variable=flag, command=self.on_selection_change).pack(
                anchor="w"
            )

        if not self.agents:
            tk.Label(left, text="No agents yet. Add agents first.").pack(anchor="w")

        right = tk.Frame(body)
        right.pack(side="left", fill="both", expand=True, padx=(12, 0))

        top = tk.Frame(right)
        top.pack(fill="x")
        tk.Button(top, text="Preview Distribution", width=18, command=self.preview_distribution).pack(
            side="left"
        )
        self.commit_btn = tk.Button(
            top,
            text="Commit Distribution",
            width=18,
            state="disabled",
            command=self.commit_distribution,
        )
        self.commit_btn.pack(side="left", padx=(8, 0))
        tk.Button(top, text="Export assignments.txt", width=18, command=self.export_assignments).pack(
            side="left", padx=(8, 0)
        )

        tk.Checkbutton(
            right, text="Show details", variable=self.show_details, command=self.render_distribution
        ).pack(anchor="w", pady=(8, 4))

        tk.Label(
            right,
            justify="left",
            text=(
                "Start with summary counts, then turn on details if needed.\n"
                "You can change selected agents and preview again before commit."
            ),
        ).pack(anchor="w")

        self.output_box = tk.Text(right, height=20)
        self.output_box.pack(fill="both", expand=True, pady=(6, 0))
        self.render_distribution()

        if self.preview_plan is not None:
            self.commit_btn.config(state="normal")

    def on_selection_change(self):
        if self.preview_plan is not None:
            self.preview_plan = None
            self.committed_plan = None
            if hasattr(self, "commit_btn"):
                self.commit_btn.config(state="disabled")
            self.render_distribution()
            self.set_status("Selection changed. Run preview again.")

    def selected_agents(self):
        picked = []
        for name in self.agents:
            flag = self.agent_flags.get(name)
            if flag and flag.get():
                picked.append(name)
        return picked

    def build_plan(self, chosen):
        plan = {name: [] for name in chosen}
        if not chosen:
            return plan
        for i, lead in enumerate(self.leads):
            who = chosen[i % len(chosen)]
            plan[who].append(lead)
        return plan

    def preview_distribution(self):
        chosen = self.selected_agents()
        if not chosen:
            messagebox.showwarning("Warning", "No agents selected. Please add agents first.")
            return
        if not self.leads:
            messagebox.showwarning("Warning", "No leads available to distribute.")
            return
        self.preview_plan = self.build_plan(chosen)
        self.committed_plan = None
        self.commit_btn.config(state="normal")
        self.render_distribution()
        self.set_status("Preview ready.")

    def commit_distribution(self):
        if self.preview_plan is None:
            self.set_status("Preview first, then commit.")
            return
        ok = messagebox.askyesno(
            "Confirm",
            "Commit this distribution now?\n\nCost: this freezes this run's assignments.",
        )
        if not ok:
            return
        self.committed_plan = {k: list(v) for k, v in self.preview_plan.items()}
        self.render_distribution()
        self.set_status("Leads distributed successfully.")
        messagebox.showinfo("Done", "Leads distributed successfully.")

    def render_distribution(self):
        if not hasattr(self, "output_box"):
            return
        self.output_box.delete("1.0", tk.END)

        if self.preview_plan is None and self.committed_plan is None:
            self.output_box.insert(
                tk.END,
                "No preview yet.\n\nSelect active agents and click Preview Distribution.",
            )
            return

        if self.preview_plan is not None:
            self.output_box.insert(tk.END, "Preview (not committed)\n")
            self.output_box.insert(tk.END, "-" * 34 + "\n")
            self.write_plan(self.preview_plan)
            self.output_box.insert(tk.END, "\n")

        if self.committed_plan is not None:
            self.output_box.insert(tk.END, "Assignments (committed)\n")
            self.output_box.insert(tk.END, "-" * 34 + "\n")
            self.write_plan(self.committed_plan)

    def write_plan(self, plan):
        details = self.show_details.get()
        for name, lead_list in plan.items():
            self.output_box.insert(tk.END, f"{name}: {len(lead_list)} lead(s)\n")
            if details:
                for lead in lead_list:
                    self.output_box.insert(tk.END, f"  - {lead}\n")

    def show_heuristics_map(self):
        self.make_header(
            "Usage Guide",
            "Quick reference for using the app safely and efficiently.",
        )

        text = (
            "Recommended workflow:\n"
            "1) Import leads with CSV headers: name,number.\n"
            "2) Review and edit agents/leads as needed.\n"
            "3) Preview distribution before commit.\n"
            "4) Commit and export assignments when satisfied.\n\n"
            "Tips:\n"
            "- Replace mode overwrites existing leads.\n"
            "- Append mode keeps current leads and adds new rows.\n"
            "- Undo reverses the most recent data change.\n"
            "- Show details expands assignment lists in preview and committed output."
        )
        tk.Label(self.screen, text=text, justify="left", wraplength=760).pack(anchor="w")

        tk.Button(self.screen, text="Back to Home", command=lambda: self.set_view("home")).pack(
            anchor="w", pady=(10, 0)
        )

    def upload_leads(self):
        raw = self.import_box.get("1.0", tk.END).strip()
        if not raw:
            self.set_status("No leads detected. Please paste at least one lead.")
            return

        parsed, error = self.parse_csv_leads(raw)
        if error:
            self.set_status(error)
            return

        if not parsed:
            self.set_status("No leads detected. Please paste at least one lead.")
            return

        mode = self.import_mode.get()
        import_count = len(parsed)
        if mode == "replace":
            msg = (
                f"Import {import_count} lead(s) using REPLACE mode?\n\n"
                "This will overwrite current leads."
            )
            ok = messagebox.askyesno("Confirm Import", msg)
            if not ok:
                return
            self.push_undo("replace leads import")
            self.leads = list(parsed)
        else:
            msg = f"Import {import_count} lead(s) using APPEND mode?"
            ok = messagebox.askyesno("Confirm Import", msg)
            if not ok:
                return
            self.push_undo("append leads import")
            self.leads.extend(parsed)

        self.invalidate_preview()
        self.refresh_leads_listbox()
        self.set_status(f"{len(parsed)} leads imported successfully.")
        messagebox.showinfo("Success", f"{len(parsed)} leads imported successfully.")

    def parse_csv_leads(self, raw: str):
        try:
            reader = csv.DictReader(StringIO(raw))
        except Exception:
            return [], "Invalid CSV format."

        if not reader.fieldnames:
            return [], "Missing CSV headers. Use: name,number"

        headers = [h.strip().lower() for h in reader.fieldnames if h is not None]
        if "name" not in headers or "number" not in headers:
            return [], "Headers must be exactly: name,number"

        parsed = []
        row_num = 1
        for row in reader:
            row_num += 1
            name = (row.get("name") or row.get("Name") or "").strip()
            number = (row.get("number") or row.get("Number") or "").strip()
            if not name or not number:
                return [], f"Invalid row {row_num}: both name and number are required."
            if not any(ch.isdigit() for ch in number):
                return [], f"Invalid row {row_num}: number must contain digits."
            parsed.append(f"{name} - {number}")
        return parsed, None

    def save_json(self):
        payload = {"agents": self.agents, "leads": self.leads}
        self.data_file.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        self.set_status(f"Saved to {self.data_file}")

    def load_json(self):
        if not self.data_file.exists():
            self.set_status(f"{self.data_file} not found.")
            return
        try:
            payload = json.loads(self.data_file.read_text(encoding="utf-8"))
            self.push_undo("load json")
            self.agents = list(payload.get("agents", []))
            self.leads = list(payload.get("leads", []))
            self.invalidate_preview()
            self.refresh_agents_listbox()
            self.refresh_leads_listbox()
            self.set_status(f"Loaded from {self.data_file}")
        except Exception as err:
            self.set_status(f"Could not load JSON: {err}")

    def export_assignments(self):
        if self.committed_plan is None:
            self.set_status("Commit distribution first, then export.")
            return
        lines = ["Assignments (committed)", "=" * 24]
        for name, lead_list in self.committed_plan.items():
            lines.append(f"{name}: {len(lead_list)} lead(s)")
            for lead in lead_list:
                lines.append(f"  - {lead}")
        self.export_file.write_text("\n".join(lines), encoding="utf-8")
        self.set_status(f"Exported assignments to {self.export_file}")
        messagebox.showinfo("Saved", f"Exported to {self.export_file}")

    def clear_all_data(self):
        if not self.agents and not self.leads:
            self.set_status("Everything is already empty.")
            return
        ok = messagebox.askyesno(
            "Confirm",
            "Clear ALL agents and leads?\n\nCost: this removes all in-memory data.",
        )
        if not ok:
            return
        self.push_undo("clear all data")
        self.agents.clear()
        self.leads.clear()
        self.invalidate_preview()
        self.refresh_agents_listbox()
        self.refresh_leads_listbox()
        self.set_status("All data cleared.")


def main():
    root = tk.Tk()
    LeadApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
