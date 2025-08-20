import tkinter as tk
from tkinter import messagebox, ttk
from datetime import datetime, timedelta
import json
import os

# Classe para representar uma compra/parcela
class Purchase:
    def __init__(self, amount, installments, purchase_date, description=""):
        self.amount = amount  # Valor total da compra
        self.installments = installments  # Número de parcelas
        self.purchase_date = purchase_date  # Data da compra
        self.description = description  # Descrição opcional
        self.installment_value = amount / installments  # Valor de cada parcela

    def to_dict(self):
        return {
            "amount": self.amount,
            "installments": self.installments,
            "purchase_date": self.purchase_date.strftime("%Y-%m-%d"),
            "description": self.description
        }

    @classmethod
    def from_dict(cls, data):
        return cls(
            data["amount"],
            data["installments"],
            datetime.strptime(data["purchase_date"], "%Y-%m-%d"),
            data["description"]
        )

# Classe para representar um cartão de crédito
class CreditCard:
    def __init__(self, name, due_day, limit=0):
        self.name = name  # Nome do cartão (ex: Bradesco)
        self.due_day = due_day  # Dia de vencimento (ex: 10 para todo dia 10)
        self.limit = limit  # Limite do cartão (opcional)
        self.purchases = []  # Lista de compras

    def add_purchase(self, purchase):
        self.purchases.append(purchase)

    def get_installments_due(self, reference_date):
        installments = []
        for purchase in self.purchases:
            for i in range(1, purchase.installments + 1):
                due_date = self.calculate_due_date(purchase.purchase_date, i)
                if due_date >= reference_date:
                    installments.append({
                        "purchase": purchase,
                        "installment_number": i,
                        "due_date": due_date,
                        "value": purchase.installment_value
                    })
        return sorted(installments, key=lambda x: x["due_date"])

    def calculate_due_date(self, purchase_date, installment_number):
        # Calcula a data de vencimento da parcela
        # Assume que a primeira parcela vence no próximo vencimento após a compra
        month = purchase_date.month + installment_number - 1
        year = purchase_date.year + (month - 1) // 12
        month = (month - 1) % 12 + 1
        due_date = datetime(year, month, self.due_day)
        if due_date < purchase_date + timedelta(days=(installment_number - 1) * 30):
            due_date = datetime(year, month + 1, self.due_day)
        return due_date

    def to_dict(self):
        return {
            "name": self.name,
            "due_day": self.due_day,
            "limit": self.limit,
            "purchases": [p.to_dict() for p in self.purchases]
        }

    @classmethod
    def from_dict(cls, data):
        card = cls(data["name"], data["due_day"], data["limit"])
        card.purchases = [Purchase.from_dict(p) for p in data["purchases"]]
        return card

# Classe principal do aplicativo
class CreditCardManager:
    def __init__(self, root):
        self.root = root
        self.root.title("Gerenciador de Cartões de Crédito")
        self.cards = self.load_data()  # Carrega dados salvos

        # Interface principal
        self.main_frame = tk.Frame(root)
        self.main_frame.pack(pady=20)

        tk.Label(self.main_frame, text="Cartões de Crédito").pack()

        self.card_listbox = tk.Listbox(self.main_frame, height=10, width=50)
        self.card_listbox.pack()
        self.card_listbox.bind("<<ListboxSelect>>", self.show_card_details)

        self.update_card_list()

        # Botões
        button_frame = tk.Frame(self.main_frame)
        button_frame.pack(pady=10)

        tk.Button(button_frame, text="Adicionar Cartão", command=self.add_card).pack(side=tk.LEFT, padx=5)
        tk.Button(button_frame, text="Remover Cartão", command=self.remove_card).pack(side=tk.LEFT, padx=5)
        tk.Button(button_frame, text="Sair", command=self.quit_app).pack(side=tk.LEFT, padx=5)

        # Frame para detalhes do cartão
        self.details_frame = tk.Frame(root)
        self.details_frame.pack(pady=20)

        self.details_label = tk.Label(self.details_frame, text="")
        self.details_label.pack()

        self.installments_tree = ttk.Treeview(self.details_frame, columns=("Parcela", "Valor", "Vencimento", "Descrição"), show="headings")
        self.installments_tree.heading("Parcela", text="Parcela")
        self.installments_tree.heading("Valor", text="Valor")
        self.installments_tree.heading("Vencimento", text="Vencimento")
        self.installments_tree.heading("Descrição", text="Descrição")
        self.installments_tree.pack()

        tk.Button(self.details_frame, text="Adicionar Compra", command=self.add_purchase).pack(pady=10)

    def update_card_list(self):
        self.card_listbox.delete(0, tk.END)
        for card in self.cards:
            self.card_listbox.insert(tk.END, card.name)

    def add_card(self):
        add_window = tk.Toplevel(self.root)
        add_window.title("Adicionar Cartão")

        tk.Label(add_window, text="Nome do Cartão:").pack()
        name_entry = tk.Entry(add_window)
        name_entry.pack()

        tk.Label(add_window, text="Dia de Vencimento (1-31):").pack()
        due_day_entry = tk.Entry(add_window)
        due_day_entry.pack()

        tk.Label(add_window, text="Limite (opcional):").pack()
        limit_entry = tk.Entry(add_window)
        limit_entry.pack()

        def save_card():
            name = name_entry.get()
            try:
                due_day = int(due_day_entry.get())
                limit = float(limit_entry.get() or 0)
                if due_day < 1 or due_day > 31:
                    raise ValueError
            except ValueError:
                messagebox.showerror("Erro", "Dia de vencimento deve ser entre 1 e 31.")
                return
            if name:
                self.cards.append(CreditCard(name, due_day, limit))
                self.update_card_list()
                self.save_data()
                add_window.destroy()
            else:
                messagebox.showerror("Erro", "Nome do cartão é obrigatório.")

        tk.Button(add_window, text="Salvar", command=save_card).pack(pady=10)

    def remove_card(self):
        selected = self.card_listbox.curselection()
        if selected:
            del self.cards[selected[0]]
            self.update_card_list()
            self.save_data()
            self.clear_details()
        else:
            messagebox.showerror("Erro", "Selecione um cartão para remover.")

    def show_card_details(self, event):
        selected = self.card_listbox.curselection()
        if selected:
            card = self.cards[selected[0]]
            self.details_label.config(text=f"Detalhes do Cartão: {card.name} (Vencimento: dia {card.due_day}, Limite: R${card.limit:.2f})")
            self.update_installments(card)
        else:
            self.clear_details()

    def update_installments(self, card):
        for item in self.installments_tree.get_children():
            self.installments_tree.delete(item)
        reference_date = datetime.now()
        installments = card.get_installments_due(reference_date)
        for inst in installments:
            purchase = inst["purchase"]
            self.installments_tree.insert("", "end", values=(
                f"{inst['installment_number']}/{purchase.installments}",
                f"R${inst['value']:.2f}",
                inst["due_date"].strftime("%Y-%m-%d"),
                purchase.description
            ))

    def clear_details(self):
        self.details_label.config(text="")
        for item in self.installments_tree.get_children():
            self.installments_tree.delete(item)

    def add_purchase(self):
        selected = self.card_listbox.curselection()
        if not selected:
            messagebox.showerror("Erro", "Selecione um cartão primeiro.")
            return

        card = self.cards[selected[0]]

        add_window = tk.Toplevel(self.root)
        add_window.title("Adicionar Compra")

        tk.Label(add_window, text="Valor Total (R$):").pack()
        amount_entry = tk.Entry(add_window)
        amount_entry.pack()

        tk.Label(add_window, text="Número de Parcelas:").pack()
        installments_entry = tk.Entry(add_window)
        installments_entry.pack()

        tk.Label(add_window, text="Data da Compra (YYYY-MM-DD):").pack()
        date_entry = tk.Entry(add_window)
        date_entry.pack()

        tk.Label(add_window, text="Descrição (opcional):").pack()
        desc_entry = tk.Entry(add_window)
        desc_entry.pack()

        def save_purchase():
            try:
                amount = float(amount_entry.get())
                installments = int(installments_entry.get())
                purchase_date = datetime.strptime(date_entry.get(), "%Y-%m-%d")
                description = desc_entry.get()
                if installments < 1:
                    raise ValueError
            except ValueError:
                messagebox.showerror("Erro", "Dados inválidos. Verifique os campos.")
                return
            purchase = Purchase(amount, installments, purchase_date, description)
            card.add_purchase(purchase)
            self.save_data()
            self.update_installments(card)
            add_window.destroy()

        tk.Button(add_window, text="Salvar", command=save_purchase).pack(pady=10)

    def save_data(self):
        with open("credit_cards.json", "w") as f:
            json.dump([card.to_dict() for card in self.cards], f)

    def load_data(self):
        if os.path.exists("credit_cards.json"):
            with open("credit_cards.json", "r") as f:
                data = json.load(f)
                return [CreditCard.from_dict(d) for d in data]
        return []

    def quit_app(self):
        self.save_data()
        self.root.quit()

# Iniciar o aplicativo
if __name__ == "__main__":
    root = tk.Tk()
    app = CreditCardManager(root)
    root.mainloop()