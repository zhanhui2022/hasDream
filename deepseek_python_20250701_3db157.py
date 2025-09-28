import tempfile
import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
import os
from datetime import datetime

class MedicineManagementApp:
    def __init__(self, root):
        self.root = root
        self.root.title("药材管理系统")
        self.root.geometry("1000x700")
        self.root.configure(bg="#f0f8ff")
        
        # 创建数据库
        self.create_database()
        
        # 创建主界面
        self.create_widgets()
        
        # 加载数据
        self.load_medicines()
        self.load_prescriptions()
    
    def create_database(self):
        # 确保数据库文件存在
        if not os.path.exists("medicine.db"):
            conn = sqlite3.connect("medicine.db")
            c = conn.cursor()
            
            # 创建药材表
            c.execute('''CREATE TABLE medicines (
                         id INTEGER PRIMARY KEY AUTOINCREMENT,
                         name TEXT NOT NULL UNIQUE,
                         price_per_gram REAL NOT NULL,
                         stock REAL NOT NULL)''')
            
            # 创建药方表
            c.execute('''CREATE TABLE prescriptions (
                         id INTEGER PRIMARY KEY AUTOINCREMENT,
                         name TEXT NOT NULL,
                         description TEXT,
                         created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')
            
            # 创建药方明细表
            c.execute('''CREATE TABLE prescription_details (
                         id INTEGER PRIMARY KEY AUTOINCREMENT,
                         prescription_id INTEGER NOT NULL,
                         medicine_id INTEGER NOT NULL,
                         dosage REAL NOT NULL,
                         FOREIGN KEY(prescription_id) REFERENCES prescriptions(id),
                         FOREIGN KEY(medicine_id) REFERENCES medicines(id))''')
            
            # 添加示例数据
            sample_medicines = [
                ("黄芪", 0.25, 5000),
                ("当归", 0.35, 3000),
                ("人参", 2.50, 1000),
                ("枸杞", 0.15, 8000),
                ("甘草", 0.10, 6000),
                ("白术", 0.20, 4000),
                ("茯苓", 0.18, 4500),
                ("熟地黄", 0.30, 3500)
            ]
            
            c.executemany("INSERT INTO medicines (name, price_per_gram, stock) VALUES (?, ?, ?)", sample_medicines)
            
            conn.commit()
            conn.close()
    
    def create_widgets(self):
        # 创建标签页
        self.tab_control = ttk.Notebook(self.root)
        
        # 药材管理标签页
        self.medicine_tab = ttk.Frame(self.tab_control)
        self.tab_control.add(self.medicine_tab, text='药材管理')
        self.setup_medicine_tab()
        
        # 药方管理标签页
        self.prescription_tab = ttk.Frame(self.tab_control)
        self.tab_control.add(self.prescription_tab, text='药方管理')
        self.setup_prescription_tab()
        
        # 药方明细标签页
        self.prescription_detail_tab = ttk.Frame(self.tab_control)
        self.tab_control.add(self.prescription_detail_tab, text='药方明细')
        self.setup_prescription_detail_tab()
        
        self.tab_control.pack(expand=1, fill="both", padx=10, pady=10)
        
        # 状态栏
        self.status_bar = tk.Label(self.root, text="就绪", bd=1, relief=tk.SUNKEN, anchor=tk.W)
        self.status_bar.pack(side=tk.BOTTOM, fill=tk.X)
    
    def setup_medicine_tab(self):
        # 搜索区域
        search_frame = tk.Frame(self.medicine_tab, bg="#f0f8ff")
        search_frame.pack(fill=tk.X, padx=10, pady=5)
        
        tk.Label(search_frame, text="搜索药材:", bg="#f0f8ff").pack(side=tk.LEFT, padx=5)
        self.medicine_search = tk.Entry(search_frame, width=30)
        self.medicine_search.pack(side=tk.LEFT, padx=5)
        self.medicine_search.bind("<KeyRelease>", self.search_medicines)
        
        # 药材表格
        columns = ("id", "name", "price", "stock")
        self.medicine_tree = ttk.Treeview(self.medicine_tab, columns=columns, show="headings")
        
        self.medicine_tree.heading("id", text="ID")
        self.medicine_tree.heading("name", text="药材名称")
        self.medicine_tree.heading("price", text="价格(元/克)")
        self.medicine_tree.heading("stock", text="库存(克)")
        
        self.medicine_tree.column("id", width=50, anchor="center")
        self.medicine_tree.column("name", width=150, anchor="w")
        self.medicine_tree.column("price", width=100, anchor="e")
        self.medicine_tree.column("stock", width=100, anchor="e")
        
        scrollbar = ttk.Scrollbar(self.medicine_tab, orient="vertical", command=self.medicine_tree.yview)
        self.medicine_tree.configure(yscrollcommand=scrollbar.set)
        
        self.medicine_tree.pack(side=tk.TOP, fill=tk.BOTH, expand=True, padx=10, pady=5)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # 按钮区域
        button_frame = tk.Frame(self.medicine_tab, bg="#f0f8ff")
        button_frame.pack(fill=tk.X, padx=10, pady=5)
        
        tk.Button(button_frame, text="添加药材", command=self.add_medicine, bg="#4CAF50", fg="white").pack(side=tk.LEFT, padx=5)
        tk.Button(button_frame, text="编辑药材", command=self.edit_medicine, bg="#2196F3", fg="white").pack(side=tk.LEFT, padx=5)
        tk.Button(button_frame, text="删除药材", command=self.delete_medicine, bg="#f44336", fg="white").pack(side=tk.LEFT, padx=5)
        tk.Button(button_frame, text="刷新列表", command=self.load_medicines, bg="#FF9800", fg="white").pack(side=tk.LEFT, padx=5)
    
    def setup_prescription_tab(self):
        # 药方列表区域
        list_frame = tk.Frame(self.prescription_tab, bg="#f0f8ff")
        list_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        columns = ("id", "name", "description", "created_at")
        self.prescription_tree = ttk.Treeview(list_frame, columns=columns, show="headings")
        
        self.prescription_tree.heading("id", text="ID")
        self.prescription_tree.heading("name", text="药方名称")
        self.prescription_tree.heading("description", text="描述")
        self.prescription_tree.heading("created_at", text="创建时间")
        
        self.prescription_tree.column("id", width=50, anchor="center")
        self.prescription_tree.column("name", width=150, anchor="w")
        self.prescription_tree.column("description", width=250, anchor="w")
        self.prescription_tree.column("created_at", width=150, anchor="w")
        
        scrollbar = ttk.Scrollbar(list_frame, orient="vertical", command=self.prescription_tree.yview)
        self.prescription_tree.configure(yscrollcommand=scrollbar.set)
        
        self.prescription_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # 按钮区域
        button_frame = tk.Frame(self.prescription_tab, bg="#f0f8ff")
        button_frame.pack(fill=tk.X, padx=10, pady=5)
        
        tk.Button(button_frame, text="添加药方", command=self.add_prescription, bg="#4CAF50", fg="white").pack(side=tk.LEFT, padx=5)
        tk.Button(button_frame, text="编辑药方", command=self.edit_prescription, bg="#2196F3", fg="white").pack(side=tk.LEFT, padx=5)
        tk.Button(button_frame, text="删除药方", command=self.delete_prescription, bg="#f44336", fg="white").pack(side=tk.LEFT, padx=5)
        tk.Button(button_frame, text="查看明细", command=self.view_prescription_details, bg="#9C27B0", fg="white").pack(side=tk.LEFT, padx=5)
        tk.Button(button_frame, text="刷新列表", command=self.load_prescriptions, bg="#FF9800", fg="white").pack(side=tk.LEFT, padx=5)
    
    def setup_prescription_detail_tab(self):
        # 药方选择区域
        selection_frame = tk.Frame(self.prescription_detail_tab, bg="#f0f8ff")
        selection_frame.pack(fill=tk.X, padx=10, pady=5)
        
        tk.Label(selection_frame, text="选择药方:", bg="#f0f8ff").pack(side=tk.LEFT, padx=5)
        self.prescription_combobox = ttk.Combobox(selection_frame, width=30, state="readonly")
        self.prescription_combobox.pack(side=tk.LEFT, padx=5)
        self.prescription_combobox.bind("<<ComboboxSelected>>", self.load_prescription_details)
        
        # 明细表格
        columns = ("medicine", "dosage", "price", "subtotal")
        self.detail_tree = ttk.Treeview(self.prescription_detail_tab, columns=columns, show="headings")
        
        self.detail_tree.heading("medicine", text="药材名称")
        self.detail_tree.heading("dosage", text="用量(克)")
        self.detail_tree.heading("price", text="单价(元/克)")
        self.detail_tree.heading("subtotal", text="小计(元)")
        
        self.detail_tree.column("medicine", width=150, anchor="w")
        self.detail_tree.column("dosage", width=100, anchor="e")
        self.detail_tree.column("price", width=100, anchor="e")
        self.detail_tree.column("subtotal", width=100, anchor="e")
        
        scrollbar = ttk.Scrollbar(self.prescription_detail_tab, orient="vertical", command=self.detail_tree.yview)
        self.detail_tree.configure(yscrollcommand=scrollbar.set)
        
        self.detail_tree.pack(side=tk.TOP, fill=tk.BOTH, expand=True, padx=10, pady=5)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # 总计区域
        total_frame = tk.Frame(self.prescription_detail_tab, bg="#f0f8ff")
        total_frame.pack(fill=tk.X, padx=10, pady=5)
        
        tk.Label(total_frame, text="药方总价:", bg="#f0f8ff", font=("Arial", 12, "bold")).pack(side=tk.LEFT, padx=5)
        self.total_label = tk.Label(total_frame, text="0.00 元", bg="#f0f8ff", font=("Arial", 12, "bold"), fg="red")
        self.total_label.pack(side=tk.LEFT, padx=5)
        
        # 按钮区域
        button_frame = tk.Frame(self.prescription_detail_tab, bg="#f0f8ff")
        button_frame.pack(fill=tk.X, padx=10, pady=5)
        
        tk.Button(button_frame, text="添加药材", command=self.add_medicine_to_prescription, bg="#4CAF50", fg="white").pack(side=tk.LEFT, padx=5)
        tk.Button(button_frame, text="删除药材", command=self.remove_medicine_from_prescription, bg="#f44336", fg="white").pack(side=tk.LEFT, padx=5)
        tk.Button(button_frame, text="打印药方", command=self.print_prescription, bg="#607D8B", fg="white").pack(side=tk.LEFT, padx=5)
    
    def load_medicines(self):
        # 清空现有数据
        for item in self.medicine_tree.get_children():
            self.medicine_tree.delete(item)
        
        # 从数据库加载数据
        conn = sqlite3.connect("medicine.db")
        c = conn.cursor()
        c.execute("SELECT id, name, price_per_gram, stock FROM medicines")
        medicines = c.fetchall()
        conn.close()
        
        # 添加到表格
        for medicine in medicines:
            self.medicine_tree.insert("", "end", values=medicine)
    
    def load_prescriptions(self):
        # 清空现有数据
        for item in self.prescription_tree.get_children():
            self.prescription_tree.delete(item)
        
        # 更新药方选择框
        self.prescription_combobox.set("")
        self.prescription_combobox["values"] = []
        
        # 从数据库加载数据
        conn = sqlite3.connect("medicine.db")
        c = conn.cursor()
        c.execute("SELECT id, name, description, created_at FROM prescriptions ORDER BY created_at DESC")
        prescriptions = c.fetchall()
        conn.close()
        
        # 添加到表格和选择框
        prescription_names = []
        for prescription in prescriptions:
            self.prescription_tree.insert("", "end", values=prescription)
            prescription_names.append(f"{prescription[0]} - {prescription[1]}")
        
        self.prescription_combobox["values"] = prescription_names
    
    def search_medicines(self, event=None):
        search_term = self.medicine_search.get().strip()
        
        # 清空现有数据
        for item in self.medicine_tree.get_children():
            self.medicine_tree.delete(item)
        
        # 从数据库搜索数据
        conn = sqlite3.connect("medicine.db")
        c = conn.cursor()
        
        if search_term:
            c.execute("SELECT id, name, price_per_gram, stock FROM medicines WHERE name LIKE ?", 
                      (f"%{search_term}%",))
        else:
            c.execute("SELECT id, name, price_per_gram, stock FROM medicines")
            
        medicines = c.fetchall()
        conn.close()
        
        # 添加到表格
        for medicine in medicines:
            self.medicine_tree.insert("", "end", values=medicine)
    
    def add_medicine(self):
        self.medicine_dialog("添加药材")
    
    def edit_medicine(self):
        selected = self.medicine_tree.selection()
        if not selected:
            messagebox.showwarning("警告", "请先选择一种药材")
            return
        
        item = self.medicine_tree.item(selected[0])
        medicine_id = item["values"][0]
        self.medicine_dialog("编辑药材", medicine_id)
    
    def medicine_dialog(self, title, medicine_id=None):
        dialog = tk.Toplevel(self.root)
        dialog.title(title)
        dialog.geometry("400x300")
        dialog.transient(self.root)
        dialog.grab_set()
        
        # 表单框架
        form_frame = tk.Frame(dialog, padx=20, pady=20)
        form_frame.pack(fill=tk.BOTH, expand=True)
        
        tk.Label(form_frame, text="药材名称:").grid(row=0, column=0, sticky="e", pady=5)
        name_entry = tk.Entry(form_frame, width=30)
        name_entry.grid(row=0, column=1, pady=5, padx=5)
        
        tk.Label(form_frame, text="价格(元/克):").grid(row=1, column=0, sticky="e", pady=5)
        price_entry = tk.Entry(form_frame, width=30)
        price_entry.grid(row=1, column=1, pady=5, padx=5)
        
        tk.Label(form_frame, text="库存(克):").grid(row=2, column=0, sticky="e", pady=5)
        stock_entry = tk.Entry(form_frame, width=30)
        stock_entry.grid(row=2, column=1, pady=5, padx=5)
        
        # 如果是编辑模式，填充数据
        if medicine_id:
            conn = sqlite3.connect("medicine.db")
            c = conn.cursor()
            c.execute("SELECT name, price_per_gram, stock FROM medicines WHERE id=?", (medicine_id,))
            medicine = c.fetchone()
            conn.close()
            
            if medicine:
                name_entry.insert(0, medicine[0])
                price_entry.insert(0, str(medicine[1]))
                stock_entry.insert(0, str(medicine[2]))
        
        # 按钮区域
        button_frame = tk.Frame(dialog, pady=10)
        button_frame.pack(side=tk.BOTTOM)
        
        def save_medicine():
            name = name_entry.get().strip()
            price = price_entry.get().strip()
            stock = stock_entry.get().strip()
            
            if not name or not price or not stock:
                messagebox.showwarning("警告", "所有字段都必须填写")
                return
            
            try:
                price = float(price)
                stock = float(stock)
            except ValueError:
                messagebox.showwarning("警告", "价格和库存必须是数字")
                return
            
            conn = sqlite3.connect("medicine.db")
            c = conn.cursor()
            
            try:
                if medicine_id:
                    # 更新药材
                    c.execute("UPDATE medicines SET name=?, price_per_gram=?, stock=? WHERE id=?", 
                              (name, price, stock, medicine_id))
                else:
                    # 添加新药材
                    c.execute("INSERT INTO medicines (name, price_per_gram, stock) VALUES (?, ?, ?)", 
                              (name, price, stock))
                
                conn.commit()
                self.status_bar.config(text="药材保存成功")
                self.load_medicines()
                dialog.destroy()
            except sqlite3.IntegrityError:
                messagebox.showerror("错误", "药材名称已存在")
            finally:
                conn.close()
        
        tk.Button(button_frame, text="保存", command=save_medicine, width=10, bg="#4CAF50", fg="white").pack(side=tk.LEFT, padx=10)
        tk.Button(button_frame, text="取消", command=dialog.destroy, width=10, bg="#f44336", fg="white").pack(side=tk.LEFT, padx=10)
    
    def delete_medicine(self):
        selected = self.medicine_tree.selection()
        if not selected:
            messagebox.showwarning("警告", "请先选择一种药材")
            return
        
        item = self.medicine_tree.item(selected[0])
        medicine_id = item["values"][0]
        medicine_name = item["values"][1]
        
        if messagebox.askyesno("确认", f"确定要删除药材 '{medicine_name}' 吗？"):
            conn = sqlite3.connect("medicine.db")
            c = conn.cursor()
            c.execute("DELETE FROM medicines WHERE id=?", (medicine_id,))
            conn.commit()
            conn.close()
            
            self.status_bar.config(text=f"已删除药材: {medicine_name}")
            self.load_medicines()
    
    def add_prescription(self):
        self.prescription_dialog("添加药方")
    
    def edit_prescription(self):
        selected = self.prescription_tree.selection()
        if not selected:
            messagebox.showwarning("警告", "请先选择一个药方")
            return
        
        item = self.prescription_tree.item(selected[0])
        prescription_id = item["values"][0]
        self.prescription_dialog("编辑药方", prescription_id)
    
    def prescription_dialog(self, title, prescription_id=None):
        dialog = tk.Toplevel(self.root)
        dialog.title(title)
        dialog.geometry("500x400")
        dialog.transient(self.root)
        dialog.grab_set()
        
        # 表单框架
        form_frame = tk.Frame(dialog, padx=20, pady=20)
        form_frame.pack(fill=tk.BOTH, expand=True)
        
        tk.Label(form_frame, text="药方名称:").grid(row=0, column=0, sticky="e", pady=5)
        name_entry = tk.Entry(form_frame, width=40)
        name_entry.grid(row=0, column=1, pady=5, padx=5)
        
        tk.Label(form_frame, text="描述:").grid(row=1, column=0, sticky="ne", pady=5)
        desc_text = tk.Text(form_frame, width=40, height=8)
        desc_text.grid(row=1, column=1, pady=5, padx=5)
        
        # 如果是编辑模式，填充数据
        if prescription_id:
            conn = sqlite3.connect("medicine.db")
            c = conn.cursor()
            c.execute("SELECT name, description FROM prescriptions WHERE id=?", (prescription_id,))
            prescription = c.fetchone()
            conn.close()
            
            if prescription:
                name_entry.insert(0, prescription[0])
                desc_text.insert("1.0", prescription[1] if prescription[1] else "")
        
        # 按钮区域
        button_frame = tk.Frame(dialog, pady=10)
        button_frame.pack(side=tk.BOTTOM)
        
        def save_prescription(prescription_id=None):
            name = name_entry.get().strip()
            description = desc_text.get("1.0", "end-1c").strip()
            
            if not name:
                messagebox.showwarning("警告", "药方名称必须填写")
                return
            
            conn = sqlite3.connect("medicine.db")
            c = conn.cursor()
            
            try:
                if prescription_id:
                    # 更新药方
                    c.execute("UPDATE prescriptions SET name=?, description=? WHERE id=?", 
                              (name, description, prescription_id))
                else:
                    # 添加新药方
                    c.execute("INSERT INTO prescriptions (name, description) VALUES (?, ?)", 
                              (name, description))
                    prescription_id = c.lastrowid
                
                conn.commit()
                self.status_bar.config(text="药方保存成功")
                self.load_prescriptions()
                
                # 切换到药方明细标签页
                self.tab_control.select(self.prescription_detail_tab)
                self.load_prescription_details(prescription_id)
                
                dialog.destroy()
            except sqlite3.IntegrityError:
                messagebox.showerror("错误", "药方名称已存在")
            finally:
                conn.close()
        
        tk.Button(button_frame, text="保存", command=save_prescription, width=10, bg="#4CAF50", fg="white").pack(side=tk.LEFT, padx=10)
        tk.Button(button_frame, text="取消", command=dialog.destroy, width=10, bg="#f44336", fg="white").pack(side=tk.LEFT, padx=10)
    
    def delete_prescription(self):
        selected = self.prescription_tree.selection()
        if not selected:
            messagebox.showwarning("警告", "请先选择一个药方")
            return
        
        item = self.prescription_tree.item(selected[0])
        prescription_id = item["values"][0]
        prescription_name = item["values"][1]
        
        if messagebox.askyesno("确认", f"确定要删除药方 '{prescription_name}' 吗？"):
            conn = sqlite3.connect("medicine.db")
            c = conn.cursor()
            
            # 删除关联的明细
            c.execute("DELETE FROM prescription_details WHERE prescription_id=?", (prescription_id,))
            # 删除药方
            c.execute("DELETE FROM prescriptions WHERE id=?", (prescription_id,))
            
            conn.commit()
            conn.close()
            
            self.status_bar.config(text=f"已删除药方: {prescription_name}")
            self.load_prescriptions()
            self.load_prescription_details()  # 刷新明细视图
    
    def view_prescription_details(self):
        selected = self.prescription_tree.selection()
        if not selected:
            messagebox.showwarning("警告", "请先选择一个药方")
            return
        
        item = self.prescription_tree.item(selected[0])
        prescription_id = item["values"][0]
        
        # 切换到药方明细标签页
        self.tab_control.select(self.prescription_detail_tab)
        self.load_prescription_details(prescription_id)
    
    def load_prescription_details(self, event=None, prescription_id=None):
        # 清空现有数据
        for item in self.detail_tree.get_children():
            self.detail_tree.delete(item)
        self.total_label.config(text="0.00 元")
        
        # 获取当前选择的药方
        if not prescription_id:
            selected = self.prescription_combobox.get()
            if not selected:
                return
            prescription_id = selected.split(" - ")[0]
        
        # 设置下拉框选中项
        self.prescription_combobox.set(f"{prescription_id} - ...")
        
        # 从数据库加载数据
        conn = sqlite3.connect("medicine.db")
        c = conn.cursor()
        
        # 获取药方基本信息
        c.execute("SELECT name, description FROM prescriptions WHERE id=?", (prescription_id,))
        prescription = c.fetchone()
        
        # 更新下拉框显示
        if prescription:
            self.prescription_combobox.set(f"{prescription_id} - {prescription[0]}")
        
        # 获取药方明细
        c.execute('''SELECT m.name, pd.dosage, m.price_per_gram 
                     FROM prescription_details pd
                     JOIN medicines m ON pd.medicine_id = m.id
                     WHERE pd.prescription_id=?''', (prescription_id,))
        details = c.fetchall()
        
        conn.close()
        
        # 计算总价并添加到表格
        total_price = 0.0
        for detail in details:
            medicine_name, dosage, price_per_gram = detail
            subtotal = dosage * price_per_gram
            total_price += subtotal
            
            self.detail_tree.insert("", "end", values=(
                medicine_name, 
                f"{dosage:.2f}", 
                f"{price_per_gram:.2f}", 
                f"{subtotal:.2f}"
            ))
        
        self.total_label.config(text=f"{total_price:.2f} 元")
    
    def add_medicine_to_prescription(self):
        # 获取当前选择的药方
        selected = self.prescription_combobox.get()
        if not selected:
            messagebox.showwarning("警告", "请先选择一个药方")
            return
        
        prescription_id = selected.split(" - ")[0]
        
        # 创建药材选择对话框
        dialog = tk.Toplevel(self.root)
        dialog.title("添加药材到药方")
        dialog.geometry("500x400")
        dialog.transient(self.root)
        dialog.grab_set()
        
        # 药材选择框架
        select_frame = tk.Frame(dialog, padx=20, pady=10)
        select_frame.pack(fill=tk.BOTH, expand=True)
        
        tk.Label(select_frame, text="选择药材:").grid(row=0, column=0, sticky="w", pady=5)
        
        # 药材选择下拉框
        medicine_combobox = ttk.Combobox(select_frame, width=30, state="readonly")
        medicine_combobox.grid(row=0, column=1, pady=5, padx=5)
        
        # 从数据库加载药材
        conn = sqlite3.connect("medicine.db")
        c = conn.cursor()
        c.execute("SELECT id, name FROM medicines")
        medicines = c.fetchall()
        conn.close()
        
        medicine_dict = {f"{name} ({id})": id for id, name in medicines}
        medicine_combobox["values"] = list(medicine_dict.keys())
        
        tk.Label(select_frame, text="用量(克):").grid(row=1, column=0, sticky="w", pady=5)
        dosage_entry = tk.Entry(select_frame, width=30)
        dosage_entry.grid(row=1, column=1, pady=5, padx=5)
        
        # 按钮区域
        button_frame = tk.Frame(dialog, pady=10)
        button_frame.pack(side=tk.BOTTOM)
        
        def save_medicine_to_prescription():
            medicine_selected = medicine_combobox.get()
            dosage = dosage_entry.get().strip()
            
            if not medicine_selected or not dosage:
                messagebox.showwarning("警告", "请选择药材并填写用量")
                return
            
            try:
                dosage = float(dosage)
                if dosage <= 0:
                    raise ValueError
            except ValueError:
                messagebox.showwarning("警告", "用量必须是大于0的数字")
                return
            
            medicine_id = medicine_dict[medicine_selected]
            
            conn = sqlite3.connect("medicine.db")
            c = conn.cursor()
            
            # 检查是否已存在
            c.execute('''SELECT COUNT(*) FROM prescription_details 
                        WHERE prescription_id=? AND medicine_id=?''', 
                     (prescription_id, medicine_id))
            if c.fetchone()[0] > 0:
                messagebox.showwarning("警告", "该药材已在此药方中存在")
                conn.close()
                return
            
            # 添加药材到药方
            c.execute('''INSERT INTO prescription_details (prescription_id, medicine_id, dosage) 
                         VALUES (?, ?, ?)''', 
                     (prescription_id, medicine_id, dosage))
            
            conn.commit()
            conn.close()
            
            self.status_bar.config(text="已添加药材到药方")
            self.load_prescription_details(prescription_id=prescription_id)
            dialog.destroy()
        
        tk.Button(button_frame, text="添加", command=save_medicine_to_prescription, width=10, bg="#4CAF50", fg="white").pack(side=tk.LEFT, padx=10)
        tk.Button(button_frame, text="取消", command=dialog.destroy, width=10, bg="#f44336", fg="white").pack(side=tk.LEFT, padx=10)
    
    def remove_medicine_from_prescription(self):
        # 获取当前选择的药方
        selected = self.prescription_combobox.get()
        if not selected:
            messagebox.showwarning("警告", "请先选择一个药方")
            return
        
        prescription_id = selected.split(" - ")[0]
        
        # 获取选择的药材
        selected_medicine = self.detail_tree.selection()
        if not selected_medicine:
            messagebox.showwarning("警告", "请先选择一种药材")
            return
        
        item = self.detail_tree.item(selected_medicine[0])
        medicine_name = item["values"][0]
        
        if messagebox.askyesno("确认", f"确定要从药方中移除 '{medicine_name}' 吗？"):
            conn = sqlite3.connect("medicine.db")
            c = conn.cursor()
            
            # 获取药材ID
            c.execute("SELECT id FROM medicines WHERE name=?", (medicine_name,))
            medicine_id = c.fetchone()
            
            if medicine_id:
                medicine_id = medicine_id[0]
                # 删除关联
                c.execute('''DELETE FROM prescription_details 
                            WHERE prescription_id=? AND medicine_id=?''', 
                         (prescription_id, medicine_id))
                
                conn.commit()
                self.status_bar.config(text=f"已从药方中移除: {medicine_name}")
                self.load_prescription_details(prescription_id=prescription_id)
            
            conn.close()

    def print_prescription(self):
        # 获取当前选择的药方
        selected = self.prescription_combobox.get()
        if not selected:
            messagebox.showwarning("警告", "请先选择一个药方")
            return

        prescription_id = selected.split(" - ")[0]

        # 从数据库获取药方详情
        conn = sqlite3.connect("medicine.db")
        c = conn.cursor()

        # 获取药方基本信息
        c.execute("SELECT name, description, created_at FROM prescriptions WHERE id=?", (prescription_id,))
        prescription_info = c.fetchone()
        if not prescription_info:
            messagebox.showerror("错误", "未找到药方信息")
            conn.close()
            return

        prescription_name, description, created_at = prescription_info

        # 获取药方明细
        c.execute('''SELECT m.name, pd.dosage, m.price_per_gram 
                     FROM prescription_details pd
                     JOIN medicines m ON pd.medicine_id = m.id
                     WHERE pd.prescription_id=?''', (prescription_id,))
        details = c.fetchall()
        conn.close()

        # 计算总价
        total_price = 0.0
        for detail in details:
            _, dosage, price_per_gram = detail
            total_price += dosage * price_per_gram

        # 创建打印窗口
        print_window = tk.Toplevel(self.root)
        print_window.title("打印预览 - " + prescription_name)
        print_window.geometry("700x900")  # 增大窗口以适应新格式
        print_window.transient(self.root)
        print_window.grab_set()

        # 创建文本区域
        text_frame = tk.Frame(print_window)
        text_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)

        # 添加滚动条
        scrollbar = ttk.Scrollbar(text_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # 创建文本显示区域
        print_text = tk.Text(text_frame, wrap=tk.WORD, yscrollcommand=scrollbar.set,
                             font=("宋体", 12), padx=20, pady=10)
        print_text.pack(fill=tk.BOTH, expand=True)
        scrollbar.config(command=print_text.yview)

        # 设置文本标签样式
        print_text.tag_configure("header", font=("黑体", 16, "bold"), justify="center")
        print_text.tag_configure("subheader", font=("黑体", 14), justify="center")
        print_text.tag_configure("title", font=("宋体", 12, "bold"))
        print_text.tag_configure("content", font=("宋体", 12))
        print_text.tag_configure("total", font=("宋体", 14, "bold"))
        print_text.tag_configure("footer", font=("楷体", 10), justify="center")

        # 新增药材名称和克数的标签样式
        print_text.tag_configure("medicine_name", font=("黑体", 12))  # 药材名称大号黑体
        print_text.tag_configure("medicine_dosage", font=("黑体", 12))  # 克数小三号黑体
        print_text.tag_configure("center", justify="center")  # 居中对齐

        # 添加药方内容
        #print_text.insert(tk.END, "\n\n某某中医院\n", "header")
        #print_text.insert(tk.END, "处方笺\n\n", "subheader")

        print_text.insert(tk.END, "名称：", "title")
        print_text.insert(tk.END, f"{prescription_name}\n", "content")

        #print_text.insert(tk.END, "处方描述：", "title")
        #print_text.insert(tk.END, f"{description}\n\n" if description else "\n\n", "content")

        print_text.insert(tk.END, "日期：", "title")
        print_text.insert(tk.END, f"{created_at}\n\n", "content")

        # 添加药材明细标题
        #print_text.insert(tk.END, "药材明细：\n\n", "title")

        # 每三样药材一组显示
        for i in range(0, len(details), 3):
            group = details[i:i + 3]

            # 创建药材名称行
            name_line = ""
            for med in group:
                name_line += f"{med[0]}　　　　"  # 使用全角空格增加间距

            # 插入药材名称行（居中对齐）
            print_text.insert(tk.END, name_line + "\n", "medicine_name")

            # 创建克数行（右下对齐）
            dosage_line = ""
            for med in group:
                # 使用全角空格实现右下对齐效果
                dosage_line += f"　　{med[1]:.2f}g  "

            # 插入克数行
            print_text.insert(tk.END, dosage_line + "\n\n", "medicine_dosage")

        # 添加药材总价
        print_text.insert(tk.END, f"{'药材总价:':<20}{total_price:>30.2f}元\n\n", "total")

        # 添加医生信息和日期
        #print_text.insert(tk.END, f"开方医生：鞠清武\n", "content")
        #print_text.insert(tk.END, f"开方日期：{created_at}\n\n", "content")

        # 添加备注信息
        #print_text.insert(tk.END, "备注：水煎服，每日一剂，早晚分服\n\n", "content")

        # 添加页脚
        #print_text.insert(tk.END, "----------------------------------------\n", "footer")
        #print_text.insert(tk.END, "某某中医院 地址：某某市某某路123号\n", "footer")
        #print_text.insert(tk.END, "电话：123-4567890 急诊电话：123-4567891\n", "footer")

        # 添加打印按钮
        button_frame = tk.Frame(print_window)
        button_frame.pack(fill=tk.X, padx=20, pady=10)

        def send_to_printer():
            try:
                # 获取当前选择的药方
                selected = self.prescription_combobox.get()
                if not selected:
                    messagebox.showwarning("警告", "请先选择一个药方")
                    return

                prescription_id = selected.split(" - ")[0]

                # 从数据库获取药方详情
                conn = sqlite3.connect("medicine.db")
                c = conn.cursor()

                # 获取药方基本信息
                c.execute("SELECT name, description, created_at FROM prescriptions WHERE id=?", (prescription_id,))
                prescription_info = c.fetchone()
                if not prescription_info:
                    messagebox.showerror("错误", "未找到药方信息")
                    conn.close()
                    return

                prescription_name, description, created_at = prescription_info

                # 获取药方明细
                c.execute('''SELECT m.name, pd.dosage, m.price_per_gram 
                             FROM prescription_details pd
                             JOIN medicines m ON pd.medicine_id = m.id
                             WHERE pd.prescription_id=?''', (prescription_id,))
                details = c.fetchall()
                conn.close()

                # 计算总价
                total_price = 0.0
                for detail in details:
                    _, dosage, price_per_gram = detail
                    total_price += dosage * price_per_gram

                # 构建打印内容
                print_content = f"名称: {prescription_name}\n"
                print_content += f"\n"
                print_content += f"日期: {created_at}\n\n"
                print_content += "\n\n"

                # 每三样药材一行
                for i in range(0, len(details), 3):
                    group = details[i:i + 3]
                    # 药材名称行
                    name_line = ""
                    for med in group:
                        name_line += f"{med[0]:<20}"  # 每个药材名称占20字符宽度
                    print_content += name_line + "\n"

                    # 克数行（右下对齐）
                    dosage_line = ""
                    for med in group:
                        dosage_line += f"{med[1]:>15.2f}g "  # 右对齐显示克数，保留2位小数
                    print_content += dosage_line + "\n\n"

                # 药材总价
                print_content += f"{'药材总价:':<20}{total_price:>30.2f}元\n\n"

                # 创建临时文件
                with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False, encoding="utf-8") as tmpfile:
                    tmpfile.write(print_content)
                    tmp_path = tmpfile.name

                # 打印文件
                try:
                    # 使用 Windows 命令行打印
                    os.system(f'notepad /p "{tmp_path}"')
                    messagebox.showinfo("打印", "已发送打印任务到默认打印机")
                except Exception as e:
                    messagebox.showerror("打印错误", f"打印过程中发生错误:\n{str(e)}")

                # 延迟删除临时文件
                self.root.after(3000, lambda: os.remove(tmp_path))

                # 关闭打印预览窗口
                print_window.destroy()

            except Exception as e:
                messagebox.showerror("打印错误", f"打印过程中发生错误:\n{str(e)}")

        tk.Button(button_frame, text="打印", command=send_to_printer, bg="#2196F3", fg="white", width=10).pack(
            side=tk.LEFT, padx=10)
        tk.Button(button_frame, text="关闭", command=print_window.destroy, bg="#f44336", fg="white", width=10).pack(
            side=tk.RIGHT, padx=10)


if __name__ == "__main__":
    root = tk.Tk()
    app = MedicineManagementApp(root)
    root.mainloop()