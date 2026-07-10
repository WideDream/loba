import json
from pathlib import Path
import tkinter as tk
from tkinter import ttk, messagebox

DATA_FILE = Path(__file__).with_name('data.json')
DEFAULT_DATA = {
    'salary': 0.0,
    'incomes': [],
    'expenses': []
}


def load_data():
    if not DATA_FILE.exists():
        save_data(DEFAULT_DATA)
    with open(DATA_FILE, 'r', encoding='utf-8') as file:
        return json.load(file)


def save_data(data):
    with open(DATA_FILE, 'w', encoding='utf-8') as file:
        json.dump(data, file, indent=2)


class SalaryManagerApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title('Salary & Expense Manager')
        self.geometry('920x700')
        self.resizable(False, False)

        self.data = load_data()
        self.edit_index = None
        self.edit_type = tk.StringVar(value='income')
        self.salary_var = tk.StringVar(value=f"{self.data['salary']:.2f}")
        self.type_var = tk.StringVar(value='income')
        self.description_var = tk.StringVar()
        self.amount_var = tk.StringVar()
        self.status_var = tk.StringVar(value='Ready to add a new entry.')

        self._create_widgets()
        self._refresh()

    def _create_widgets(self):
        header = ttk.Label(self, text='Salary & Expense Manager', font=('Segoe UI', 18, 'bold'))
        header.pack(pady=(14, 0))

        subtitle = ttk.Label(self, text='Manage salary, incomes, and expenses in a single Windows app.', font=('Segoe UI', 10))
        subtitle.pack(pady=(0, 16))

        top_frame = ttk.Frame(self)
        top_frame.pack(fill='x', padx=20)

        salary_frame = ttk.LabelFrame(top_frame, text='Base Salary', padding=16)
        salary_frame.pack(side='left', fill='x', expand=True)

        ttk.Label(salary_frame, text='Monthly salary').grid(row=0, column=0, sticky='w')
        self.salary_entry = ttk.Entry(salary_frame, textvariable=self.salary_var, width=20)
        self.salary_entry.grid(row=1, column=0, sticky='w', pady=8)

        self.save_salary_button = ttk.Button(salary_frame, text='Save Salary', command=self._save_salary)
        self.save_salary_button.grid(row=1, column=1, padx=(12, 0))

        summary_frame = ttk.LabelFrame(top_frame, text='Summary', padding=16)
        summary_frame.pack(side='right', fill='x', expand=True, padx=(16, 0))

        self.total_income_label = ttk.Label(summary_frame, text='Total income: $0.00', font=('Segoe UI', 10, 'bold'))
        self.total_income_label.pack(anchor='w')

        self.total_expense_label = ttk.Label(summary_frame, text='Total expenses: $0.00', font=('Segoe UI', 10, 'bold'))
        self.total_expense_label.pack(anchor='w', pady=(8, 0))

        self.balance_label = ttk.Label(summary_frame, text='Balance: $0.00', font=('Segoe UI', 12, 'bold'))
        self.balance_label.pack(anchor='w', pady=(12, 0))

        form_frame = ttk.LabelFrame(self, text='Add or Edit Entry', padding=16)
        form_frame.pack(fill='x', padx=20, pady=16)

        ttk.Label(form_frame, text='Type').grid(row=0, column=0, sticky='w')
        self.type_select = ttk.Combobox(form_frame, textvariable=self.type_var, values=['income', 'expense'], state='readonly', width=18)
        self.type_select.grid(row=1, column=0, sticky='w')

        ttk.Label(form_frame, text='Description').grid(row=0, column=1, sticky='w', padx=(16, 0))
        self.desc_entry = ttk.Entry(form_frame, textvariable=self.description_var, width=36)
        self.desc_entry.grid(row=1, column=1, sticky='w', padx=(16, 0))

        ttk.Label(form_frame, text='Amount').grid(row=0, column=2, sticky='w', padx=(16, 0))
        self.amount_entry = ttk.Entry(form_frame, textvariable=self.amount_var, width=18)
        self.amount_entry.grid(row=1, column=2, sticky='w', padx=(16, 0))

        button_frame = ttk.Frame(form_frame)
        button_frame.grid(row=1, column=3, sticky='w', padx=(16, 0))

        self.add_button = ttk.Button(button_frame, text='Add Entry', command=self._add_entry)
        self.add_button.grid(row=0, column=0, padx=(0, 8))

        self.update_button = ttk.Button(button_frame, text='Update Selected', command=self._update_entry)
        self.update_button.grid(row=0, column=1, padx=(0, 8))

        self.delete_button = ttk.Button(button_frame, text='Delete Selected', command=self._delete_entry)
        self.delete_button.grid(row=0, column=2)

        self.status_label = ttk.Label(self, textvariable=self.status_var, foreground='#334155')
        self.status_label.pack(fill='x', padx=20)

        table_frame = ttk.Frame(self)
        table_frame.pack(fill='both', expand=True, padx=20, pady=(12, 20))

        income_panel = ttk.LabelFrame(table_frame, text='Incomes', padding=12)
        income_panel.pack(side='left', fill='both', expand=True)

        self.income_tree = ttk.Treeview(income_panel, columns=('description', 'amount'), show='headings', height=12)
        self.income_tree.heading('description', text='Description')
        self.income_tree.heading('amount', text='Amount')
        self.income_tree.column('description', width=260)
        self.income_tree.column('amount', width=100, anchor='e')
        self.income_tree.pack(fill='both', expand=True)
        self.income_tree.bind('<<TreeviewSelect>>', lambda event: self._select_entry('income'))

        expense_panel = ttk.LabelFrame(table_frame, text='Expenses', padding=12)
        expense_panel.pack(side='right', fill='both', expand=True, padx=(16, 0))

        self.expense_tree = ttk.Treeview(expense_panel, columns=('description', 'amount'), show='headings', height=12)
        self.expense_tree.heading('description', text='Description')
        self.expense_tree.heading('amount', text='Amount')
        self.expense_tree.column('description', width=260)
        self.expense_tree.column('amount', width=100, anchor='e')
        self.expense_tree.pack(fill='both', expand=True)
        self.expense_tree.bind('<<TreeviewSelect>>', lambda event: self._select_entry('expense'))

    def _refresh(self):
        self.data = load_data()
        self._refresh_summary()
        self._refresh_tables()

    def _refresh_summary(self):
        total_income = sum(item['amount'] for item in self.data['incomes'])
        total_expense = sum(item['amount'] for item in self.data['expenses'])
        balance = self.data['salary'] + total_income - total_expense

        self.total_income_label.config(text=f'Total income: ${total_income:,.2f}')
        self.total_expense_label.config(text=f'Total expenses: ${total_expense:,.2f}')
        self.balance_label.config(text=f'Balance: ${balance:,.2f}')

    def _refresh_tables(self):
        for tree in (self.income_tree, self.expense_tree):
            for item in tree.get_children():
                tree.delete(item)

        for index, item in enumerate(self.data['incomes']):
            self.income_tree.insert('', 'end', iid=str(index), values=(item['description'], f'${item["amount"]:,.2f}'))

        for index, item in enumerate(self.data['expenses']):
            self.expense_tree.insert('', 'end', iid=str(index), values=(item['description'], f'${item["amount"]:,.2f}'))

    def _save_salary(self):
        try:
            salary = float(self.salary_var.get())
        except ValueError:
            messagebox.showerror('Invalid value', 'Please enter a valid salary amount.')
            return

        self.data['salary'] = salary
        save_data(self.data)
        self.status_var.set('Salary saved successfully.')
        self._refresh_summary()

    def _add_entry(self):
        description = self.description_var.get().strip()
        if not description:
            messagebox.showwarning('Missing description', 'Enter a description for the entry.')
            return

        try:
            amount = float(self.amount_var.get())
        except ValueError:
            messagebox.showerror('Invalid value', 'Please enter a valid numeric amount.')
            return

        entry = {'description': description, 'amount': amount}
        entry_type = self.type_var.get()
        if entry_type == 'income':
            self.data['incomes'].append(entry)
        else:
            self.data['expenses'].append(entry)

        save_data(self.data)
        self.status_var.set(f'Added {entry_type} entry.')
        self._clear_form()
        self._refresh()

    def _select_entry(self, entry_type):
        tree = self.income_tree if entry_type == 'income' else self.expense_tree
        selection = tree.selection()
        if not selection:
            return

        index = int(selection[0])
        entry = self.data['incomes' if entry_type == 'income' else 'expenses'][index]
        self.edit_type.set(entry_type)
        self.edit_index = index
        self.type_var.set(entry_type)
        self.description_var.set(entry['description'])
        self.amount_var.set(f'{entry["amount"]:.2f}')
        self.status_var.set(f'Selected {entry_type} item #{index + 1} for edit.')

        if entry_type == 'income':
            self.expense_tree.selection_remove(self.expense_tree.selection())
        else:
            self.income_tree.selection_remove(self.income_tree.selection())

    def _update_entry(self):
        if self.edit_index is None:
            messagebox.showinfo('Select entry', 'Choose an income or expense from the list first.')
            return

        description = self.description_var.get().strip()
        if not description:
            messagebox.showwarning('Missing description', 'Enter a description for the entry.')
            return

        try:
            amount = float(self.amount_var.get())
        except ValueError:
            messagebox.showerror('Invalid value', 'Please enter a valid numeric amount.')
            return

        entry_type = self.edit_type.get()
        collection = self.data['incomes'] if entry_type == 'income' else self.data['expenses']
        if self.edit_index < 0 or self.edit_index >= len(collection):
            messagebox.showerror('Selection error', 'Selected entry is no longer available.')
            return

        collection[self.edit_index] = {'description': description, 'amount': amount}
        save_data(self.data)
        self.status_var.set(f'Updated selected {entry_type} entry.')
        self._refresh()
        self._clear_form()

    def _delete_entry(self):
        if self.edit_index is None:
            messagebox.showinfo('Select entry', 'Choose an income or expense from the list first.')
            return

        entry_type = self.edit_type.get()
        collection = self.data['incomes'] if entry_type == 'income' else self.data['expenses']
        if self.edit_index < 0 or self.edit_index >= len(collection):
            messagebox.showerror('Selection error', 'Selected entry is no longer available.')
            return

        confirmed = messagebox.askyesno('Confirm delete', 'Delete the selected entry?')
        if not confirmed:
            return

        collection.pop(self.edit_index)
        save_data(self.data)
        self.status_var.set(f'Deleted selected {entry_type} entry.')
        self._refresh()
        self._clear_form()

    def _clear_form(self):
        self.description_var.set('')
        self.amount_var.set('')
        self.edit_index = None
        self.edit_type.set('income')
        self.status_var.set('Ready to add a new entry.')


if __name__ == '__main__':
    app = SalaryManagerApp()
    app.mainloop()
