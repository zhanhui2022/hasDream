import tempfile
import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext, filedialog
import sqlite3
import os
from datetime import datetime

class MedicineManagementApp:
    def __init__(self, root):
        self.root = root
        self.root.title("药材管理系统 - 医生助理版")
        self.root.geometry("1200x800")
        self.root.configure(bg="#f0f8ff")
        
        # 创建数据库
        self.create_database()
        
        # 创建主界面
        self.create_widgets()
        
        # 加载数据
        self.load_medicines()
        self.load_patients()
        
        # 设置初始标签页
        self.tab_control.select(2)

        # 默认选择张三
        self.select_default_patient("张三")
    
    def create_database(self):
        """创建数据库和表格结构，如果不存在则创建"""
        conn = sqlite3.connect("medicine.db")
        c = conn.cursor()
        
        # 创建药材表（如果不存在）
        c.execute('''CREATE TABLE IF NOT EXISTS medicines (
                     id INTEGER PRIMARY KEY AUTOINCREMENT,
                     name TEXT NOT NULL UNIQUE,
                     price_per_gram REAL NOT NULL,
                     stock REAL NOT NULL)''')
        
        # 创建病人信息表
        c.execute('''CREATE TABLE IF NOT EXISTS patients (
                     id INTEGER PRIMARY KEY AUTOINCREMENT,
                     name TEXT NOT NULL,
                     gender TEXT,
                     age INTEGER,
                     contact TEXT,
                     diagnosis TEXT,
                     created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')
        
        # 创建药方表（关联病人）
        c.execute('''CREATE TABLE IF NOT EXISTS prescriptions (
                     id INTEGER PRIMARY KEY AUTOINCREMENT,
                     patient_id INTEGER NOT NULL,
                     name TEXT NOT NULL,
                     description TEXT,
                     created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                     FOREIGN KEY(patient_id) REFERENCES patients(id))''')
        
        # 创建药方明细表
        c.execute('''CREATE TABLE IF NOT EXISTS prescription_details (
                     id INTEGER PRIMARY KEY AUTOINCREMENT,
                     prescription_id INTEGER NOT NULL,
                     medicine_id INTEGER NOT NULL,
                     dosage REAL NOT NULL,
                     FOREIGN KEY(prescription_id) REFERENCES prescriptions(id),
                     FOREIGN KEY(medicine_id) REFERENCES medicines(id))''')
        
        # 检查是否有示例数据
        c.execute("SELECT COUNT(*) FROM medicines")
        if c.fetchone()[0] == 0:
            # 添加示例药材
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
            
        # 检查是否有示例病人
        c.execute("SELECT COUNT(*) FROM patients")
        if c.fetchone()[0] == 0:
            # 添加示例病人
            sample_patients = [
                ("张三", "男", 45, "13800138000", "慢性胃炎"),
                ("李四", "女", 62, "13900139000", "风湿性关节炎"),
                ("王五", "男", 35, "13700137000", "失眠症")
            ]
            c.executemany("INSERT INTO patients (name, gender, age, contact, diagnosis) VALUES (?, ?, ?, ?, ?)", sample_patients)
            
            # 为示例病人添加药方
            c.execute("SELECT id FROM patients WHERE name=?", ("张三",))
            patient_id = c.fetchone()[0]
            c.execute("INSERT INTO prescriptions (patient_id, name, description) VALUES (?, ?, ?)", 
                      (patient_id, "胃炎方剂", "用于治疗慢性胃炎的方剂"))
            
            # 添加药方明细
            c.execute("SELECT id FROM medicines WHERE name=?", ("黄芪",))
            medicine_id = c.fetchone()[0]
            c.execute("INSERT INTO prescription_details (prescription_id, medicine_id, dosage) VALUES (?, ?, ?)", 
                      (1, medicine_id, 30))
            
            c.execute("SELECT id FROM medicines WHERE name=?", ("白术",))
            medicine_id = c.fetchone()[0]
            c.execute("INSERT INTO prescription_details (prescription_id, medicine_id, dosage) VALUES (?, ?, ?)", 
                      (1, medicine_id, 20))
        
        conn.commit()
        conn.close()
        # 设置初始标签页

    def select_default_patient(self, patient_name):
        """默认选择指定病人"""
        # 查找名为"张三"的病人
        for i, patient in enumerate(self.patient_tree.get_children()):
            values = self.patient_tree.item(patient)["values"]
            if values and len(values) > 1 and values[1] == patient_name:
                # 选中该病人
                self.patient_tree.selection_set(patient)
                self.patient_tree.focus(patient)

                # 设置病人选择框
                patient_id = values[0]
                self.patient_combobox.set(f"{patient_id} - {patient_name}")

                # 加载该病人的药方
                self.on_patient_selected()

                # 如果药方明细标签页有药方，选择第一个
                if self.prescription_combobox["values"]:
                    self.prescription_combobox.set(self.prescription_combobox["values"][0])
                    self.load_prescription_details()
                break

    def create_widgets(self):
        """创建主界面控件"""
        # 创建标签页
        self.tab_control = ttk.Notebook(self.root)
        
        # 药材管理标签页
        self.medicine_tab = ttk.Frame(self.tab_control)
        self.tab_control.add(self.medicine_tab, text='药材管理')
        self.setup_medicine_tab()
        
        # 病人信息管理标签页
        self.patient_tab = ttk.Frame(self.tab_control)
        self.tab_control.add(self.patient_tab, text='病人信息管理')
        self.setup_patient_tab()
        
        # 药方明细标签页
        self.prescription_detail_tab = ttk.Frame(self.tab_control)
        self.tab_control.add(self.prescription_detail_tab, text='药方明细')
        self.setup_prescription_detail_tab()
        
        self.tab_control.pack(expand=1, fill="both", padx=10, pady=10)
        
        # 状态栏
        self.status_bar = tk.Label(self.root, text="就绪", bd=1, relief=tk.SUNKEN, anchor=tk.W)
        self.status_bar.pack(side=tk.BOTTOM, fill=tk.X)
    
    def setup_medicine_tab(self):
        """设置药材管理标签页"""
        # 搜索区域
        search_frame = tk.Frame(self.medicine_tab, bg="#f0f8ff")
        search_frame.pack(fill=tk.X, padx=10, pady=5)
        
        tk.Label(search_frame, text="搜索药材:", bg="#f0f8ff").pack(side=tk.LEFT, padx=5)
        self.medicine_search = tk.Entry(search_frame, width=30)
        self.medicine_search.pack(side=tk.LEFT, padx=5)
        self.medicine_search.bind("<KeyRelease>", self.search_medicines)
        
        # 药材表格
        columns = ("id", "name", "price", "stock")
        self.medicine_tree = ttk.Treeview(self.medicine_tab, columns=columns, show="headings", selectmode="browse")
        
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
    
    def setup_patient_tab(self):
        """设置病人信息管理标签页"""
        # 病人列表区域
        list_frame = tk.Frame(self.patient_tab, bg="#f0f8ff")
        list_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        columns = ("id", "name", "gender", "age", "contact", "diagnosis", "created_at")
        self.patient_tree = ttk.Treeview(list_frame, columns=columns, show="headings", selectmode="browse")
        
        self.patient_tree.heading("id", text="ID")
        self.patient_tree.heading("name", text="姓名")
        self.patient_tree.heading("gender", text="性别")
        self.patient_tree.heading("age", text="年龄")
        self.patient_tree.heading("contact", text="联系方式")
        self.patient_tree.heading("diagnosis", text="诊断")
        self.patient_tree.heading("created_at", text="创建时间")
        
        self.patient_tree.column("id", width=50, anchor="center")
        self.patient_tree.column("name", width=100, anchor="w")
        self.patient_tree.column("gender", width=50, anchor="center")
        self.patient_tree.column("age", width=50, anchor="center")
        self.patient_tree.column("contact", width=120, anchor="w")
        self.patient_tree.column("diagnosis", width=250, anchor="w")
        self.patient_tree.column("created_at", width=150, anchor="w")
        
        scrollbar = ttk.Scrollbar(list_frame, orient="vertical", command=self.patient_tree.yview)
        self.patient_tree.configure(yscrollcommand=scrollbar.set)
        
        self.patient_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # 按钮区域
        button_frame = tk.Frame(self.patient_tab, bg="#f0f8ff")
        button_frame.pack(fill=tk.X, padx=10, pady=5)
        
        tk.Button(button_frame, text="添加病人", command=self.add_patient, bg="#4CAF50", fg="white").pack(side=tk.LEFT, padx=5)
        tk.Button(button_frame, text="编辑病人", command=self.edit_patient, bg="#2196F3", fg="white").pack(side=tk.LEFT, padx=5)
        tk.Button(button_frame, text="删除病人", command=self.delete_patient, bg="#f44336", fg="white").pack(side=tk.LEFT, padx=5)
        tk.Button(button_frame, text="管理药方", command=self.view_patient_prescriptions, bg="#9C27B0", fg="white").pack(side=tk.LEFT, padx=5)
        tk.Button(button_frame, text="刷新列表", command=self.load_patients, bg="#FF9800", fg="white").pack(side=tk.LEFT, padx=5)
    
    def setup_prescription_detail_tab(self):
        """设置药方明细标签页 - 直接编辑模式"""
        # 病人选择区域
        patient_frame = tk.Frame(self.prescription_detail_tab, bg="#f0f8ff")
        patient_frame.pack(fill=tk.X, padx=10, pady=5)
        
        tk.Label(patient_frame, text="选择病人:", bg="#f0f8ff").pack(side=tk.LEFT, padx=5)
        self.patient_combobox = ttk.Combobox(patient_frame, width=40, state="readonly")
        self.patient_combobox.pack(side=tk.LEFT, padx=5)
        self.patient_combobox.bind("<<ComboboxSelected>>", self.on_patient_selected)
        
        # 药方选择区域
        prescription_frame = tk.Frame(self.prescription_detail_tab, bg="#f0f8ff")
        prescription_frame.pack(fill=tk.X, padx=10, pady=5)
        
        tk.Label(prescription_frame, text="选择药方:", bg="#f0f8ff").pack(side=tk.LEFT, padx=5)
        self.prescription_combobox = ttk.Combobox(prescription_frame, width=40, state="readonly")
        self.prescription_combobox.pack(side=tk.LEFT, padx=5)
        self.prescription_combobox.bind("<<ComboboxSelected>>", self.load_prescription_details)

        # 电话号码区域
        phone_frame = tk.Frame(self.prescription_detail_tab, bg="#f0f8ff")
        phone_frame.pack(fill=tk.X, padx=10, pady=5)

        tk.Label(phone_frame, text="联系电话:", bg="#f0f8ff").pack(side=tk.LEFT, padx=5)
        self.phone_var = tk.StringVar()
        phone_entry = tk.Entry(phone_frame, textvariable=self.phone_var, width=30,
                               font=("宋体", 12), relief=tk.SOLID, bd=1)
        phone_entry.pack(side=tk.LEFT, padx=5)

        # 添加手写说明标签
        tk.Label(phone_frame, text="(可手写输入)", bg="#f0f8ff", fg="#666", font=("宋体", 10)).pack(side=tk.LEFT,
                                                                                                    padx=5)

        # 药方信息区域
        info_frame = tk.Frame(self.prescription_detail_tab, bg="#f0f8ff")
        info_frame.pack(fill=tk.X, padx=10, pady=5)
        
        tk.Label(info_frame, text="药方名称:", bg="#f0f8ff").pack(side=tk.LEFT, padx=5)
        self.prescription_name_var = tk.StringVar()
        tk.Label(info_frame, textvariable=self.prescription_name_var, bg="#f0f8ff").pack(side=tk.LEFT, padx=5)
        
        tk.Label(info_frame, text="创建时间:", bg="#f0f8ff").pack(side=tk.LEFT, padx=5)
        self.prescription_date_var = tk.StringVar()
        tk.Label(info_frame, textvariable=self.prescription_date_var, bg="#f0f8ff").pack(side=tk.LEFT, padx=5)
        
        # 明细表格标题
        header_frame = tk.Frame(self.prescription_detail_tab, bg="#f0f8ff")
        header_frame.pack(fill=tk.X, padx=10, pady=5)
        
        tk.Label(header_frame, text="药材名称", bg="#f0f8ff", width=15).pack(side=tk.LEFT, padx=5)
        tk.Label(header_frame, text="用量(克)", bg="#f0f8ff", width=10).pack(side=tk.LEFT, padx=5)
        tk.Label(header_frame, text="单价(元/克)", bg="#f0f8ff", width=15).pack(side=tk.LEFT, padx=5)
        tk.Label(header_frame, text="小计(元)", bg="#f0f8ff", width=15).pack(side=tk.LEFT, padx=5)
        tk.Label(header_frame, text="操作", bg="#f0f8ff", width=10).pack(side=tk.LEFT, padx=5)
        
        # 可编辑的明细表格框架
        table_frame = tk.Frame(self.prescription_detail_tab)
        table_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        # 添加滚动条
        scrollbar = ttk.Scrollbar(table_frame, orient="vertical")
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # 创建Canvas作为容器
        self.detail_canvas = tk.Canvas(table_frame, yscrollcommand=scrollbar.set, bg="white")
        self.detail_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.config(command=self.detail_canvas.yview)
        
        # 在Canvas上添加Frame作为表格容器
        self.detail_table_frame = tk.Frame(self.detail_canvas, bg="white")
        self.detail_canvas_frame = self.detail_canvas.create_window(
            (0, 0), window=self.detail_table_frame, anchor="nw")
        
        # 绑定Canvas大小变化事件
        self.detail_table_frame.bind("<Configure>", self.on_table_frame_configure)
        self.detail_canvas.bind("<Configure>", self.on_canvas_configure)
        
        # 初始化表格行列表
        self.detail_rows = []

        # 总计区域
        total_frame = tk.Frame(self.prescription_detail_tab, bg="#f0f8ff")
        total_frame.pack(fill=tk.X, padx=10, pady=5)
        
        tk.Label(total_frame, text="药方总价:", bg="#f0f8ff", font=("Arial", 12, "bold")).pack(side=tk.LEFT, padx=5)
        self.total_label = tk.Label(total_frame, text="0.00 元", bg="#f0f8ff", font=("Arial", 12, "bold"), fg="red")
        self.total_label.pack(side=tk.LEFT, padx=5)
        
        # 按钮区域
        button_frame = tk.Frame(self.prescription_detail_tab, bg="#f0f8ff")
        button_frame.pack(fill=tk.X, padx=10, pady=10)
        
        tk.Button(button_frame, text="添加新行", command=self.add_medicine_row, bg="#4CAF50", fg="white").pack(side=tk.LEFT, padx=5)
        tk.Button(button_frame, text="保存明细", command=self.save_prescription_details, bg="#2196F3", fg="white").pack(side=tk.LEFT, padx=5)
        tk.Button(button_frame, text="添加新药方", command=self.add_new_prescription, bg="#9C27B0", fg="white").pack(side=tk.LEFT, padx=5)
        tk.Button(button_frame, text="打印药方", command=self.print_prescription, bg="#607D8B", fg="white").pack(side=tk.LEFT, padx=5)
    
    def on_table_frame_configure(self, event=None):
        """更新Canvas滚动区域"""
        self.detail_canvas.configure(scrollregion=self.detail_canvas.bbox("all"))
    
    def on_canvas_configure(self, event=None):
        """更新内部Frame的宽度"""
        self.detail_canvas.itemconfig(self.detail_canvas_frame, width=event.width)
    
    def add_medicine_row(self, medicine_name="", dosage="", price="", subtotal=""):
        """添加一行可编辑的药材明细"""
        row_frame = tk.Frame(self.detail_table_frame, bg="white")
        row_frame.pack(fill=tk.X, pady=2)
        
        # 药材名称下拉框
        medicine_var = tk.StringVar(value=medicine_name)
        medicine_cb = ttk.Combobox(row_frame, textvariable=medicine_var, width=18)
        medicine_cb['values'] = [med[1] for med in self.get_all_medicines()]
        medicine_cb.pack(side=tk.LEFT, padx=5)
        
        # 用量输入框
        dosage_var = tk.StringVar(value=dosage)
        dosage_entry = tk.Entry(row_frame, textvariable=dosage_var, width=10)
        dosage_entry.pack(side=tk.LEFT, padx=5)
        
        # 单价显示
        price_var = tk.StringVar(value=price)
        price_label = tk.Label(row_frame, textvariable=price_var, width=15, anchor="e")
        price_label.pack(side=tk.LEFT, padx=5)
        
        # 小计显示
        subtotal_var = tk.StringVar(value=subtotal)
        subtotal_label = tk.Label(row_frame, textvariable=subtotal_var, width=15, anchor="e")
        subtotal_label.pack(side=tk.LEFT, padx=5)
        
        # 删除按钮
        delete_btn = tk.Button(row_frame, text="删除", width=8, 
                              command=lambda f=row_frame: self.delete_medicine_row(f))
        delete_btn.pack(side=tk.LEFT, padx=5)
        
        # 绑定事件
        medicine_cb.bind("<<ComboboxSelected>>", lambda e, p=price_var: self.on_medicine_selected(e, p))
        dosage_entry.bind("<KeyRelease>", lambda e, m=medicine_var, d=dosage_var, p=price_var, s=subtotal_var: 
                         self.calculate_subtotal(m, d, p, s))
        
        # 保存行数据
        row_data = {
            'frame': row_frame,
            'medicine': medicine_var,
            'dosage': dosage_var,
            'price': price_var,
            'subtotal': subtotal_var
        }
        self.detail_rows.append(row_data)
        
        # 更新滚动区域
        self.on_table_frame_configure()
    
    def delete_medicine_row(self, row_frame):
        """删除一行药材明细"""
        # 从列表中移除
        for i, row in enumerate(self.detail_rows):
            if row['frame'] == row_frame:
                self.detail_rows.pop(i)
                break
        
        # 销毁UI组件
        row_frame.destroy()
        
        # 重新计算总价
        self.calculate_total_price()
        
        # 更新滚动区域
        self.on_table_frame_configure()
    
    def get_all_medicines(self):
        """获取所有药材列表"""
        conn = sqlite3.connect("medicine.db")
        c = conn.cursor()
        c.execute("SELECT id, name, price_per_gram FROM medicines")
        medicines = c.fetchall()
        conn.close()
        return medicines
    
    def on_medicine_selected(self, event, price_var):
        """当选择药材时更新价格"""
        medicine_name = event.widget.get()
        conn = sqlite3.connect("medicine.db")
        c = conn.cursor()
        c.execute("SELECT price_per_gram FROM medicines WHERE name=?", (medicine_name,))
        result = c.fetchone()
        conn.close()
        
        if result:
            price = result[0]
            price_var.set(f"{price:.2f}")
    
    def calculate_subtotal(self, medicine_var, dosage_var, price_var, subtotal_var):
        """计算小计"""
        try:
            medicine_name = medicine_var.get()
            dosage = float(dosage_var.get()) if dosage_var.get() else 0
            price = float(price_var.get()) if price_var.get() else 0
            
            if medicine_name and dosage > 0:
                subtotal = dosage * price
                subtotal_var.set(f"{subtotal:.2f}")
            else:
                subtotal_var.set("0.00")
            
            # 重新计算总价
            self.calculate_total_price()
        except ValueError:
            subtotal_var.set("0.00")
    
    def calculate_total_price(self):
        """计算药方总价"""
        total = 0.0
        for row in self.detail_rows:
            subtotal = row['subtotal'].get()
            try:
                if subtotal:
                    total += float(subtotal)
            except ValueError:
                pass
        
        self.total_label.config(text=f"{total:.2f} 元")
    
    def load_medicines(self):
        """加载药材数据"""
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
    
    def load_patients(self):
        """加载病人数据"""
        # 清空现有数据
        for item in self.patient_tree.get_children():
            self.patient_tree.delete(item)
        
        # 更新病人选择框
        self.patient_combobox.set("")
        self.patient_combobox["values"] = []
        
        # 从数据库加载数据
        conn = sqlite3.connect("medicine.db")
        c = conn.cursor()
        c.execute("SELECT id, name, gender, age, contact, diagnosis, created_at FROM patients ORDER BY created_at DESC")
        patients = c.fetchall()
        conn.close()
        
        # 添加到表格和选择框
        patient_names = []
        for patient in patients:
            self.patient_tree.insert("", "end", values=patient)
            patient_names.append(f"{patient[0]} - {patient[1]}")
        
        self.patient_combobox["values"] = patient_names
    
    def on_patient_selected(self, event=None):
        """当选择病人时加载其药方"""
        selected = self.patient_combobox.get()
        if not selected:
            return
        
        patient_id = selected.split(" - ")[0]
        
        # 更新药方选择框
        self.prescription_combobox.set("")
        self.prescription_combobox["values"] = []
        
        # 从数据库加载该病人的药方
        conn = sqlite3.connect("medicine.db")
        c = conn.cursor()
        c.execute("SELECT id, name FROM prescriptions WHERE patient_id=?", (patient_id,))
        prescriptions = c.fetchall()
        conn.close()
        
        # 添加到药方选择框
        prescription_names = []
        for prescription in prescriptions:
            prescription_names.append(f"{prescription[0]} - {prescription[1]}")
        
        self.prescription_combobox["values"] = prescription_names
    
    def search_medicines(self, event=None):
        """搜索药材"""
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
        """添加药材对话框"""
        self.medicine_dialog("添加药材")
    
    def edit_medicine(self):
        """编辑药材对话框"""
        selected = self.medicine_tree.selection()
        if not selected:
            messagebox.showwarning("警告", "请先选择一种药材")
            return
        
        item = self.medicine_tree.item(selected[0])
        medicine_id = item["values"][0]
        self.medicine_dialog("编辑药材", medicine_id)
    
    def medicine_dialog(self, title, medicine_id=None):
        """药材编辑对话框"""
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
        """删除药材"""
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
    
    def add_patient(self):
        """添加病人对话框"""
        self.patient_dialog("添加病人")
    
    def edit_patient(self):
        """编辑病人对话框"""
        selected = self.patient_tree.selection()
        if not selected:
            messagebox.showwarning("警告", "请先选择一个病人")
            return
        
        item = self.patient_tree.item(selected[0])
        patient_id = item["values"][0]
        self.patient_dialog("编辑病人", patient_id)
    
    def patient_dialog(self, title, patient_id=None):
        """病人编辑对话框"""
        dialog = tk.Toplevel(self.root)
        dialog.title(title)
        dialog.geometry("500x400")
        dialog.transient(self.root)
        dialog.grab_set()
        
        # 表单框架
        form_frame = tk.Frame(dialog, padx=20, pady=20)
        form_frame.pack(fill=tk.BOTH, expand=True)
        
        tk.Label(form_frame, text="姓名:").grid(row=0, column=0, sticky="e", pady=5)
        name_entry = tk.Entry(form_frame, width=30)
        name_entry.grid(row=0, column=1, pady=5, padx=5)
        
        tk.Label(form_frame, text="性别:").grid(row=1, column=0, sticky="e", pady=5)
        gender_combobox = ttk.Combobox(form_frame, width=27, values=["男", "女", "其他"])
        gender_combobox.grid(row=1, column=1, pady=5, padx=5)
        
        tk.Label(form_frame, text="年龄:").grid(row=2, column=0, sticky="e", pady=5)
        age_entry = tk.Entry(form_frame, width=30)
        age_entry.grid(row=2, column=1, pady=5, padx=5)
        
        tk.Label(form_frame, text="联系方式:").grid(row=3, column=0, sticky="e", pady=5)
        contact_entry = tk.Entry(form_frame, width=30)
        contact_entry.grid(row=3, column=1, pady=5, padx=5)
        
        tk.Label(form_frame, text="诊断:").grid(row=4, column=0, sticky="ne", pady=5)
        diagnosis_text = tk.Text(form_frame, width=30, height=5)
        diagnosis_text.grid(row=4, column=1, pady=5, padx=5)
        
        # 如果是编辑模式，填充数据
        if patient_id:
            conn = sqlite3.connect("medicine.db")
            c = conn.cursor()
            c.execute("SELECT name, gender, age, contact, diagnosis FROM patients WHERE id=?", (patient_id,))
            patient = c.fetchone()
            conn.close()
            
            if patient:
                name_entry.insert(0, patient[0])
                gender_combobox.set(patient[1])
                age_entry.insert(0, str(patient[2]))
                contact_entry.insert(0, patient[3])
                diagnosis_text.insert("1.0", patient[4] if patient[4] else "")
        
        # 按钮区域
        button_frame = tk.Frame(dialog, pady=10)
        button_frame.pack(side=tk.BOTTOM)
        
        def save_patient():
            name = name_entry.get().strip()
            gender = gender_combobox.get().strip()
            age = age_entry.get().strip()
            contact = contact_entry.get().strip()
            diagnosis = diagnosis_text.get("1.0", "end-1c").strip()
            
            if not name:
                messagebox.showwarning("警告", "姓名必须填写")
                return
            
            try:
                if age:  # 年龄可以为空
                    age = int(age)
            except ValueError:
                messagebox.showwarning("警告", "年龄必须是整数")
                return
            
            conn = sqlite3.connect("medicine.db")
            c = conn.cursor()
            
            try:
                if patient_id:
                    # 更新病人
                    c.execute("UPDATE patients SET name=?, gender=?, age=?, contact=?, diagnosis=? WHERE id=?", 
                              (name, gender, age, contact, diagnosis, patient_id))
                else:
                    # 添加新病人
                    c.execute("INSERT INTO patients (name, gender, age, contact, diagnosis) VALUES (?, ?, ?, ?, ?)", 
                              (name, gender, age, contact, diagnosis))
                
                conn.commit()
                self.status_bar.config(text="病人信息保存成功")
                self.load_patients()
                dialog.destroy()
            except sqlite3.IntegrityError:
                messagebox.showerror("错误", "保存病人信息时出错")
            finally:
                conn.close()
        
        tk.Button(button_frame, text="保存", command=save_patient, width=10, bg="#4CAF50", fg="white").pack(side=tk.LEFT, padx=10)
        tk.Button(button_frame, text="取消", command=dialog.destroy, width=10, bg="#f44336", fg="white").pack(side=tk.LEFT, padx=10)
    
    def delete_patient(self):
        """删除病人及其相关数据"""
        selected = self.patient_tree.selection()
        if not selected:
            messagebox.showwarning("警告", "请先选择一个病人")
            return
        
        item = self.patient_tree.item(selected[0])
        patient_id = item["values"][0]
        patient_name = item["values"][1]
        
        if messagebox.askyesno("确认", f"确定要删除病人 '{patient_name}' 及其所有药方吗？"):
            conn = sqlite3.connect("medicine.db")
            c = conn.cursor()
            
            try:
                # 先删除该病人的所有药方明细
                c.execute("DELETE FROM prescription_details WHERE prescription_id IN (SELECT id FROM prescriptions WHERE patient_id=?)", (patient_id,))
                # 再删除该病人的所有药方
                c.execute("DELETE FROM prescriptions WHERE patient_id=?", (patient_id,))
                # 最后删除病人
                c.execute("DELETE FROM patients WHERE id=?", (patient_id,))
                
                conn.commit()
                self.status_bar.config(text=f"已删除病人: {patient_name}")
                self.load_patients()
                self.load_prescription_details()  # 刷新药方明细视图
            except Exception as e:
                messagebox.showerror("错误", f"删除病人时出错: {str(e)}")
            finally:
                conn.close()
    
    def view_patient_prescriptions(self):
        """查看病人的药方"""
        selected = self.patient_tree.selection()
        if not selected:
            messagebox.showwarning("警告", "请先选择一个病人")
            return
        
        item = self.patient_tree.item(selected[0])
        patient_id = item["values"][0]
        patient_name = item["values"][1]
        
        # 切换到药方明细标签页
        self.tab_control.select(2)
        
        # 设置病人选择框
        self.patient_combobox.set(f"{patient_id} - {patient_name}")
        self.on_patient_selected()  # 加载该病人的药方
    
    def add_new_prescription(self):
        """为当前病人添加新药方"""
        selected_patient = self.patient_combobox.get()
        if not selected_patient:
            messagebox.showwarning("警告", "请先选择一个病人")
            return
        
        patient_id = selected_patient.split(" - ")[0]
        self.prescription_dialog("添加新药方", patient_id)
    
    def prescription_dialog(self, title, patient_id=None):
        """药方编辑对话框"""
        dialog = tk.Toplevel(self.root)
        dialog.title(title)
        dialog.geometry("500x300")
        dialog.transient(self.root)
        dialog.grab_set()
        
        # 表单框架
        form_frame = tk.Frame(dialog, padx=20, pady=20)
        form_frame.pack(fill=tk.BOTH, expand=True)
        
        tk.Label(form_frame, text="药方名称:").grid(row=0, column=0, sticky="e", pady=5)
        name_entry = tk.Entry(form_frame, width=40)
        name_entry.grid(row=0, column=1, pady=5, padx=5)
        
        tk.Label(form_frame, text="描述:").grid(row=1, column=0, sticky="ne", pady=5)
        desc_text = tk.Text(form_frame, width=40, height=5)
        desc_text.grid(row=1, column=1, pady=5, padx=5)
        
        # 按钮区域
        button_frame = tk.Frame(dialog, pady=10)
        button_frame.pack(side=tk.BOTTOM)
        
        def save_prescription():
            name = name_entry.get().strip()
            description = desc_text.get("1.0", "end-1c").strip()
            
            if not name:
                messagebox.showwarning("警告", "药方名称必须填写")
                return
            
            conn = sqlite3.connect("medicine.db")
            c = conn.cursor()
            
            try:
                # 添加新药方（关联病人）
                c.execute("INSERT INTO prescriptions (patient_id, name, description) VALUES (?, ?, ?)", 
                          (patient_id, name, description))
                prescription_id = c.lastrowid
                
                conn.commit()
                self.status_bar.config(text="药方保存成功")
                
                # 刷新药方列表
                self.on_patient_selected()
                
                # 设置新添加的药方为选中状态
                self.prescription_combobox.set(f"{prescription_id} - {name}")
                self.load_prescription_details()
                
                dialog.destroy()
            except sqlite3.IntegrityError:
                messagebox.showerror("错误", "药方名称已存在")
            finally:
                conn.close()
        
        tk.Button(button_frame, text="保存", command=save_prescription, width=10, bg="#4CAF50", fg="white").pack(side=tk.LEFT, padx=10)
        tk.Button(button_frame, text="取消", command=dialog.destroy, width=10, bg="#f44336", fg="white").pack(side=tk.LEFT, padx=10)
    
    def load_prescription_details(self, event=None):
        """加载药方明细到可编辑表格"""
        # 清空现有数据
        for row in self.detail_rows:
            row['frame'].destroy()
        self.detail_rows = []
        
        # 重置药方信息
        self.prescription_name_var.set("")
        self.prescription_date_var.set("")
        self.total_label.config(text="0.00 元")
        
        # 获取当前选择的药方
        selected = self.prescription_combobox.get()
        if not selected:
            return
        prescription_id = selected.split(" - ")[0]
        
        # 从数据库加载数据
        conn = sqlite3.connect("medicine.db")
        c = conn.cursor()
        
        # 获取药方基本信息
        c.execute("SELECT name, description, created_at FROM prescriptions WHERE id=?", (prescription_id,))
        prescription = c.fetchone()
        
        if prescription:
            self.prescription_name_var.set(prescription[0])
            self.prescription_date_var.set(prescription[2])
        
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
            
            # 添加一行
            self.add_medicine_row(
                medicine_name=medicine_name,
                dosage=f"{dosage:.2f}",
                price=f"{price_per_gram:.2f}",
                subtotal=f"{subtotal:.2f}"
            )
        
        self.total_label.config(text=f"{total_price:.2f} 元")
    
    def save_prescription_details(self):
        """保存药方明细到数据库"""
        # 获取当前选择的药方
        selected_prescription = self.prescription_combobox.get()
        if not selected_prescription:
            messagebox.showwarning("警告", "请先选择一个药方")
            return
        
        prescription_id = selected_prescription.split(" - ")[0]
        
        # 获取所有药材明细
        details = []
        for row in self.detail_rows:
            medicine_name = row['medicine'].get()
            dosage_str = row['dosage'].get()
            
            if not medicine_name or not dosage_str:
                continue
                
            try:
                dosage = float(dosage_str)
            except ValueError:
                messagebox.showwarning("警告", f"用量格式错误: {dosage_str}")
                return
            
            details.append((medicine_name, dosage))
        
        if not details:
            messagebox.showwarning("警告", "药方明细不能为空")
            return
        
        conn = sqlite3.connect("medicine.db")
        c = conn.cursor()
        
        try:
            # 删除原有的药方明细
            c.execute("DELETE FROM prescription_details WHERE prescription_id=?", (prescription_id,))
            
            # 添加新的药方明细
            for medicine_name, dosage in details:
                # 获取药材ID
                c.execute("SELECT id FROM medicines WHERE name=?", (medicine_name,))
                result = c.fetchone()
                
                if result:
                    medicine_id = result[0]
                    c.execute('''INSERT INTO prescription_details (prescription_id, medicine_id, dosage) 
                                 VALUES (?, ?, ?)''', 
                             (prescription_id, medicine_id, dosage))
            
            conn.commit()
            self.status_bar.config(text="药方明细保存成功")
            
            # 重新加载明细以更新价格和小计
            self.load_prescription_details()
            
        except Exception as e:
            messagebox.showerror("错误", f"保存药方明细时出错: {str(e)}")
        finally:
            conn.close()

    def print_prescription(self):
        """打印药方"""
        # 获取当前选择的药方
        selected_prescription = self.prescription_combobox.get()
        if not selected_prescription:
            messagebox.showwarning("警告", "请先选择一个药方")
            return

        prescription_id = selected_prescription.split(" - ")[0]

        # 获取当前选择的病人
        selected_patient = self.patient_combobox.get()
        if not selected_patient:
            messagebox.showwarning("警告", "请先选择一个病人")
            return
        patient_id = selected_patient.split(" - ")[0]

        # 从数据库获取药方详情
        conn = sqlite3.connect("medicine.db")
        c = conn.cursor()

        # 获取病人基本信息
        c.execute("SELECT name, gender, age, diagnosis, contact FROM patients WHERE id=?", (patient_id,))
        patient_info = c.fetchone()
        if not patient_info:
            messagebox.showerror("错误", "未找到病人信息")
            conn.close()
            return

        patient_name, gender, age, diagnosis, contact = patient_info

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

        # 创建打印预览窗口
        print_window = tk.Toplevel(self.root)
        print_window.title("药方打印预览 - " + patient_name)
        print_window.geometry("800x900")
        print_window.transient(self.root)
        print_window.grab_set()
        # 获取电话号码
        phone_number = self.phone_var.get().strip()
        # 创建文本区域
        text_frame = tk.Frame(print_window)
        text_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)

        # 添加滚动条
        scrollbar = ttk.Scrollbar(text_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # 创建文本显示区域
        print_text = scrolledtext.ScrolledText(text_frame, wrap=tk.WORD,
                                             font=("宋体", 12), padx=20, pady=10)
        print_text.pack(fill=tk.BOTH, expand=True)

        # 设置文本标签样式
        print_text.tag_configure("header", font=("黑体", 18, "bold"), justify="center")
        print_text.tag_configure("subheader", font=("黑体", 14), justify="center")
        print_text.tag_configure("title", font=("宋体", 12, "bold"))
        print_text.tag_configure("content", font=("宋体", 12, "bold"))
        print_text.tag_configure("total", font=("宋体", 14, "bold"))
        print_text.tag_configure("footer", font=("楷体", 10), justify="center")
        print_text.tag_configure("medicine_name", font=("黑体", 12))
        print_text.tag_configure("medicine_dosage", font=("黑体", 12))
        print_text.tag_configure("center", justify="center")

        # 添加药方内容
        print_text.insert(tk.END, "\n\n\n", "header")
        print_text.insert(tk.END, "\n\n", "subheader")

        # 添加病人信息
        print_text.insert(tk.END, "联系电话：", "title")
        print_text.insert(tk.END, f"{phone_number}\n\n", "content")
        print_text.insert(tk.END, "日期：", "title")
        print_text.insert(tk.END, f"{created_at}\n\n", "content")

        # 添加药材明细
        print_text.insert(tk.END, "----------------------------------------\n\n", "title")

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
        print_text.insert(tk.END, f"\n{'药材总价:':<20}{total_price:>30.2f}元\n\n", "total")

        # 添加医生信息和日期
        print_text.insert(tk.END, f"----------------------------------------\n\n\n", "content")
        #print_text.insert(tk.END, f"开方日期：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n", "content")

        # 添加备注信息
        #print_text.insert(tk.END, "备注：水煎服，每日一剂，早晚分服\n\n", "content")

        # 添加页脚
        #print_text.insert(tk.END, "----------------------------------------\n", "footer")
        #print_text.insert(tk.END, "某某中医院 地址：某某市某某路123号\n", "footer")
        #print_text.insert(tk.END, "电话：123-4567890 急诊电话：123-4567891\n", "footer")

        # 设置为只读
        print_text.configure(state="disabled")

        # 添加打印按钮
        button_frame = tk.Frame(print_window)
        button_frame.pack(fill=tk.X, padx=20, pady=10)

        def capture_screenshot():
            """将药方预览保存为图片"""
            try:
                # 确保窗口完全渲染
                print_window.update_idletasks()

                # 获取文本框架的坐标
                x = text_frame.winfo_rootx()
                y = text_frame.winfo_rooty()
                width = text_frame.winfo_width()
                height = text_frame.winfo_height()

                # 使用PIL截取屏幕区域
                from PIL import ImageGrab
                screenshot = ImageGrab.grab(bbox=(x, y, x + width, y + height))

                # 弹出保存文件对话框
                file_path = filedialog.asksaveasfilename(
                    defaultextension=".png",
                    filetypes=[("PNG 图片", "*.png"), ("JPEG 图片", "*.jpg"), ("所有文件", "*.*")],
                    title="保存药方截图"
                )

                if file_path:
                    screenshot.save(file_path)
                    messagebox.showinfo("截图保存", f"药方截图已保存到:\n{file_path}")

            except ImportError:
                messagebox.showerror("错误", "截图功能需要Pillow库，请安装: pip install Pillow")
            except Exception as e:
                messagebox.showerror("截图错误", f"截图过程中发生错误:\n{str(e)}")

        def send_to_printer():
            """发送打印任务"""
            try:
                # 获取打印内容
                content = print_text.get("1.0", tk.END)

                # 创建临时文件
                with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False, encoding="utf-8") as tmpfile:
                    tmpfile.write(content)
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
                # 添加截图按钮
        tk.Button(button_frame, text="截图", command=capture_screenshot, bg="#4CAF50", fg="white", width=10).pack(
            side=tk.LEFT, padx=5)
        tk.Button(button_frame, text="打印", command=send_to_printer, bg="#2196F3", fg="white", width=10).pack(
            side=tk.LEFT, padx=10)
        tk.Button(button_frame, text="关闭", command=print_window.destroy, bg="#f44336", fg="white", width=10).pack(
            side=tk.RIGHT, padx=10)


if __name__ == "__main__":
    root = tk.Tk()
    app = MedicineManagementApp(root)
    root.mainloop()