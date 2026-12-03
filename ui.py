import tkinter as tk
from tkinter import ttk, messagebox
import db


def run_ui():
    root = tk.Tk()
    root.title("Fast Food Ordering System")
    root.geometry("1000x580")
    root.configure(bg="#f4f4f4")

    cart = {}

    # --- HEADER ---
    header_frame = tk.Frame(root, bg="#d32f2f", pady=12)
    header_frame.pack(fill="x")

    tk.Label(
        header_frame,
        text="FAST FOOD ORDERING SYSTEM",
        font=("Arial", 20, "bold"),
        bg="#d32f2f",
        fg="white"
    ).pack()

    # --- MAIN CONTAINER ---
    main_frame = tk.Frame(root, bg="#f4f4f4", padx=15, pady=15)
    main_frame.pack(fill="both", expand=True)

    # ================= LEFT PANEL: MENU =================
    menu_frame = tk.LabelFrame(
        main_frame, text="Menu Items", font=("Arial", 12, "bold"),
        bg="white", padx=10, pady=10
    )
    menu_frame.pack(side="left", fill="both", expand=True, padx=(0, 10))

    filter_frame = tk.Frame(menu_frame, bg="white")
    filter_frame.pack(fill="x", pady=(0, 10))

    tk.Label(filter_frame, text="Filter Category:", font=("Arial", 10, "bold"), bg="white").pack(side="left")
    category_var = tk.StringVar(value="All")
    category_combo = ttk.Combobox(
        filter_frame,
        textvariable=category_var,
        values=["All", "Burgers", "Chicken", "Sides", "Drinks", "Desserts"],
        state="readonly",
        width=15
    )
    category_combo.pack(side="left", padx=8)

    menu_columns = ("id", "name", "price", "category")
    menu_table = ttk.Treeview(menu_frame, columns=menu_columns, show="headings", height=13)
    menu_table.heading("id", text="ID")
    menu_table.heading("name", text="Food Name")
    menu_table.heading("price", text="Price (₱)")
    menu_table.heading("category", text="Category")

    menu_table.column("id", width=40, anchor="center")
    menu_table.column("name", width=200)
    menu_table.column("price", width=90, anchor="e")
    menu_table.column("category", width=100, anchor="center")
    menu_table.pack(fill="both", expand=True)

    add_controls = tk.Frame(menu_frame, bg="white", pady=10)
    add_controls.pack(fill="x")

    tk.Label(add_controls, text="Qty:", font=("Arial", 11, "bold"), bg="white").pack(side="left")
    qty_spinbox = tk.Spinbox(add_controls, from_=1, to=50, width=5, font=("Arial", 11))
    qty_spinbox.pack(side="left", padx=8)

    # ================= RIGHT PANEL: ORDER CART =================
    cart_frame = tk.LabelFrame(
        main_frame, text="Current Order", font=("Arial", 12, "bold"),
        bg="white", padx=10, pady=10
    )
    cart_frame.pack(side="right", fill="both", expand=True)

    cart_columns = ("id", "name", "qty", "price", "subtotal")
    cart_table = ttk.Treeview(cart_frame, columns=cart_columns, show="headings", height=13)
    cart_table.heading("id", text="ID")
    cart_table.heading("name", text="Item")
    cart_table.heading("qty", text="Qty")
    cart_table.heading("price", text="Price")
    cart_table.heading("subtotal", text="Subtotal")

    cart_table.column("id", width=35, anchor="center")
    cart_table.column("name", width=165)
    cart_table.column("qty", width=45, anchor="center")
    cart_table.column("price", width=75, anchor="e")
    cart_table.column("subtotal", width=85, anchor="e")
    cart_table.pack(fill="both", expand=True)

    cart_actions = tk.Frame(cart_frame, bg="white", pady=8)
    cart_actions.pack(fill="x")

    total_label = tk.Label(
        cart_frame,
        text="Total: ₱0.00",
        font=("Arial", 18, "bold"),
        bg="white",
        fg="#2e7d32"
    )
    total_label.pack(pady=5, anchor="e")

    # ================= EVENT HANDLERS =================
    def load_menu(*args):
        for row in menu_table.get_children():
            menu_table.delete(row)

        for item in db.get_menu_items(category_var.get()):
            menu_table.insert("", "end", values=(item[0], item[1], f"{float(item[2]):.2f}", item[3]))

    def update_cart_display():
        for row in cart_table.get_children():
            cart_table.delete(row)

        grand_total = 0.0
        for item_id, details in cart.items():
            subtotal = details["price"] * details["qty"]
            grand_total += subtotal
            cart_table.insert("", "end", values=(
                item_id,
                details["name"],
                details["qty"],
                f"{details['price']:.2f}",
                f"{subtotal:.2f}"
            ))

        total_label.config(text=f"Total: ₱{grand_total:,.2f}")
        return grand_total

    def add_to_cart():
        selected = menu_table.focus()
        if not selected:
            messagebox.showwarning("No Selection", "Please select a food item from the menu.")
            return

        values = menu_table.item(selected, "values")
        item_id, name, price = int(values[0]), values[1], float(values[2])

        try:
            qty = int(qty_spinbox.get())
            if qty <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Invalid Quantity", "Please enter a valid quantity (1 or more).")
            return

        if item_id in cart:
            cart[item_id]["qty"] += qty
        else:
            cart[item_id] = {"name": name, "price": price, "qty": qty}

        qty_spinbox.delete(0, "end")
        qty_spinbox.insert(0, "1")
        update_cart_display()

    def remove_selected_item():
        selected = cart_table.focus()
        if not selected:
            messagebox.showwarning("No Selection", "Select an item in the cart to remove.")
            return

        item_id = int(cart_table.item(selected, "values")[0])
        del cart[item_id]
        update_cart_display()

    def clear_cart():
        if cart and messagebox.askyesno("Clear Order", "Are you sure you want to clear the current order?"):
            cart.clear()
            update_cart_display()

    def checkout():
        if not cart:
            messagebox.showwarning("Empty Order", "Please add items to the cart before checking out.")
            return

        grand_total = update_cart_display()
        order_id = db.save_order(cart, grand_total)

        if order_id:
            receipt_lines = [f"Order #{order_id} Confirmed!\n", "-" * 30]
            for details in cart.values():
                receipt_lines.append(f"{details['qty']}x {details['name']} - ₱{details['price'] * details['qty']:.2f}")
            receipt_lines.append("-" * 30)
            receipt_lines.append(f"TOTAL PAID: ₱{grand_total:,.2f}")

            messagebox.showinfo("Order Successful", "\n".join(receipt_lines))
            cart.clear()
            update_cart_display()
        else:
            messagebox.showerror("Database Error", "Could not save order. Check your MySQL connection.")

    category_combo.bind("<<ComboboxSelected>>", load_menu)
    menu_table.bind("<Double-1>", lambda e: add_to_cart())

    tk.Button(
        add_controls, text="Add to Order", font=("Arial", 11, "bold"),
        bg="#1976d2", fg="white", padx=15, pady=4, command=add_to_cart
    ).pack(side="right")

    tk.Button(
        cart_actions, text="Remove Item", font=("Arial", 10),
        bg="#e53935", fg="white", padx=10, command=remove_selected_item
    ).pack(side="left")

    tk.Button(
        cart_actions, text="Clear All", font=("Arial", 10),
        bg="#757575", fg="white", padx=10, command=clear_cart
    ).pack(side="left", padx=8)

    tk.Button(
        cart_frame, text="PLACE ORDER & CHECKOUT", font=("Arial", 12, "bold"),
        bg="#2e7d32", fg="white", pady=8, command=checkout
    ).pack(fill="x", pady=(5, 0))

    load_menu()
    root.mainloop()