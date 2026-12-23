import os
import sys
import shutil
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path
from datetime import datetime
from PIL import Image, ImageTk
import importlib
class LazyModule:
    def __init__(self,name): self.name=name
    def __getattr__(self,key): return getattr(importlib.import_module(self.name),key)
pd=LazyModule("pandas")
analysis=LazyModule("analysis_v02")
po=LazyModule("plot_options")
import methods as engine
ROOT=Path(sys.executable if getattr(sys,"frozen",False) else __file__).resolve().parent
NO_GROUP="（不分组：每列一组）"
NAV=[('box','箱线图'),('dot','单值图'),('cap','过程能力'),('spc','SPC控制图'),('grr','测量系统 GRR'),('pareto','柏拉图'),('anova','方差分析'),('regression','线性回归')]
TEMPLATES={'box': '1_箱线图_多列对比.csv', 'dot': '2_单值图_双层分组.csv', 'cap': '3_过程能力_带规格.csv', 'spc': '4A_SPC控制图_单值.csv', 'subgroup': '4B_SPC控制图_子组.csv', 'grr': '5_测量系统GRR.csv', 'pareto': '6_柏拉图.csv', 'anova': '7_单因素方差分析.csv', 'regression': '8_线性回归.csv'}
ADVANCED={'spc':'SPC控制图','grr':'测量系统 Gage R&R','pareto':'柏拉图','anova':'单因素方差分析','regression':'线性回归'}
HELP={'spc':'单值：顺序、测量值。\n子组：子组、测量1至测量n（2~10列）。\n软件按实际表头选择 I-MR 或 Xbar-R。', 'grr':'列名：零件、操作员、重复次数、测量值。\n采用平衡交叉型计量 GRR，固定保留交互项。','pareto':'列名：不良类型、数量。\n自动合并相同缺陷并按数量排序。','anova':'列名：方案、测量值。\n普通单因素 ANOVA，同时报告 Levene 检验。','regression':'列名：X、Y。\n一元线性回归与残差图。'}

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("StatForge 统计工坊 v0.3.0")
        self.geometry("1280x800")
        self.minsize(1000,680)
        self.configure(bg="#edf2f7")
        self.option_add("*Font",("Microsoft YaHei UI",10))
        style=ttk.Style(self); style.theme_use("clam")
        style.configure("TFrame",background="#edf2f7")
        style.configure("TLabelframe",background="#edf2f7",padding=9)
        style.configure("TLabelframe.Label",background="#edf2f7",foreground="#25384c",font=("Microsoft YaHei UI",10,"bold"))
        style.configure("TLabel",background="#edf2f7",foreground="#24364a")
        style.configure("TRadiobutton",background="#edf2f7")
        style.configure("Accent.TButton",background="#1769aa",foreground="white",font=("Microsoft YaHei UI",11,"bold"),padding=8)
        style.map("Accent.TButton",background=[("active","#12558e"),("disabled","#9caebd")])
        self.path=tk.StringVar(); self.sheet=tk.StringVar(); self.header=tk.StringVar(value="1")
        self.mode=tk.StringVar(value="box"); self.group=tk.StringVar(value=NO_GROUP); self.group2=tk.StringVar(value=NO_GROUP)
        self.lsl=tk.StringVar(); self.usl=tk.StringVar(); self.target=tk.StringVar(); self.auto_spec=tk.BooleanVar(value=False); self.column_specs={}; self.spec_message=tk.StringVar(value="手动输入规格限")
        self.method=tk.StringVar(value=engine.DEFAULT_METHOD); self.report=tk.StringVar(value="样式1 · 经典"); self.current_metric=tk.StringVar()
        self.title_text=tk.StringVar(); self.out=tk.StringVar(value=str(ROOT/"输出"))
        self.status=tk.StringVar(value="请选择 CSV 或 Excel 文件。")
        self.analysis_hint=tk.StringVar(); self.spc_description=tk.StringVar(value='导入数据后自动识别控制图类型')
        self.info=tk.StringVar(value="尚未导入数据")
        self.df=None; self.result_paths=[]; self.result_dir=None; self.image=None; self.rename={}
        self.graph_settings={}
        self.build(); self.mode_changed()
    def build(self):
        bar=tk.Frame(self,bg="#18344d",height=58); bar.pack(fill="x")
        tk.Label(bar,text="统计分析",font=("Microsoft YaHei UI",20,"bold"),fg="white",bg="#18344d").pack(side="left",padx=21,pady=10)
        tk.Label(bar,text="V0.3",font=("Microsoft YaHei UI",11),fg="#b8d5eb",bg="#18344d").pack(side="left")
        tk.Label(bar,text="深灰色入口：实验功能 · 需验证",fg="#dce5ec",bg="#18344d",font=("Microsoft YaHei UI",10)).pack(side="right",padx=18)
        nav=tk.Frame(self,bg="#e1e9f0"); nav.pack(fill="x",padx=14,pady=(10,0)); self.nav_buttons={}
        for index,(key,caption) in enumerate(NAV):
            button=tk.Button(nav,text=caption,command=lambda k=key:self.select_mode(k),font=('Microsoft YaHei UI',10,'bold'),relief='flat',borderwidth=0,cursor='hand2',padx=8,pady=8,activebackground='#d1e5f4',activeforeground='#18344d')
            nav.columnconfigure(index,weight=1,uniform='nav'); button.grid(row=0,column=index,sticky='ew',padx=(0,2)); self.nav_buttons[key]=button
        src=ttk.LabelFrame(self,text="数据源"); src.pack(fill="x",padx=14,pady=(8,6))
        src.columnconfigure(1,weight=1)
        ttk.Button(src,text="打开文件",command=self.open_file).grid(row=0,column=0,padx=(0,8),sticky="w")
        ttk.Button(src,text="CSV 模板目录",command=self.open_templates).grid(row=2,column=5,sticky="e",pady=(6,0))
        ttk.Button(src,text="载入当前模板",command=self.use_sample).grid(row=2,column=4,sticky="e",padx=8,pady=(6,0))
        ttk.Entry(src,textvariable=self.path,state="readonly").grid(row=0,column=1,columnspan=5,sticky="ew")
        ttk.Label(src,text="工作表").grid(row=1,column=0,sticky="w",pady=(8,0))
        self.sheet_combo=ttk.Combobox(src,textvariable=self.sheet,state="readonly"); self.sheet_combo.grid(row=1,column=1,sticky="ew",pady=(8,0)); self.sheet_combo.bind("<<ComboboxSelected>>",lambda e:self.reload())
        ttk.Label(src,text="表头所在行").grid(row=1,column=2,padx=(15,5),pady=(8,0))
        ttk.Entry(src,textvariable=self.header,width=5).grid(row=1,column=3,pady=(8,0))
        ttk.Button(src,text="重新读取",command=self.reload).grid(row=1,column=4,padx=8,pady=(8,0))
        ttk.Button(src,text="查看数据",command=self.preview_data).grid(row=1,column=5,pady=(8,0))
        ttk.Label(src,textvariable=self.info).grid(row=2,column=0,columnspan=4,sticky="w",pady=(6,0))
        actions=ttk.Frame(self)
        actions.pack(side="bottom",fill="x",padx=14,pady=(3,10))
        ttk.Button(actions,text="选择输出目录",command=self.pick_output).pack(side="left",padx=(0,8))
        ttk.Button(actions,text="打开输出目录",command=self.open_output).pack(side="left")
        self.generate_button=ttk.Button(actions,text="生成图表",style="Accent.TButton",command=self.generate)
        self.generate_button.pack(side="right")
        self.batch_button=ttk.Button(actions,text="一键全部出图",style="Accent.TButton",command=lambda:self.generate(all_styles=True))
        self.single_button=ttk.Button(actions,text="单项出图",command=lambda:self.generate(single=True))
        ttk.Label(self,textvariable=self.status,anchor="w").pack(side="bottom",fill="x",padx=15,pady=(2,4))
        body=ttk.Panedwindow(self,orient="horizontal"); body.pack(fill="both",expand=True,padx=14,pady=5)
        shell=ttk.Frame(body,width=410); right=ttk.Frame(body); body.add(shell,weight=0); body.add(right,weight=1)
        scroll=tk.Canvas(shell,bg="#edf2f7",highlightthickness=0,width=390)
        sb=ttk.Scrollbar(shell,orient="vertical",command=scroll.yview)
        scroll.configure(yscrollcommand=sb.set); sb.pack(side="right",fill="y"); scroll.pack(side="left",fill="both",expand=True)
        left=ttk.Frame(scroll)
        left_id=scroll.create_window(0,0,window=left,anchor="nw")
        left.bind("<Configure>",lambda e:scroll.configure(scrollregion=scroll.bbox("all")))
        scroll.bind("<Configure>",lambda e:scroll.itemconfigure(left_id,width=e.width))
        def wheel(e):
            scroll.yview_scroll(-int(e.delta/120),"units")
        scroll.bind("<MouseWheel>",wheel)
        left.bind("<MouseWheel>",wheel)
        opts=ttk.LabelFrame(left,text="分析设置"); opts.pack(fill="x")
        self.graph_hint=tk.StringVar(value="自动坐标 / 默认标签")
        ttk.Button(opts,text="坐标与数字标签…",command=self.graph_dialog).pack(anchor="w",fill="x",pady=(2,3))
        ttk.Label(opts,textvariable=self.graph_hint,wraplength=335).pack(anchor="w",pady=(0,5))
        self.mode_title=tk.StringVar(); ttk.Label(opts,textvariable=self.mode_title,font=('Microsoft YaHei UI',13,'bold')).pack(anchor='w',pady=(0,5))
        self.advanced_frame=ttk.Frame(opts)
        ttk.Label(self.advanced_frame,textvariable=self.analysis_hint,wraplength=340,justify='left').pack(anchor='w',fill='x',pady=(4,8))
        self.spc_frame=ttk.Frame(self.advanced_frame)
        ttk.Label(self.spc_frame,textvariable=self.spc_description,wraplength=330,justify='left',font=('Microsoft YaHei UI',10,'bold'),foreground='#1769aa').pack(anchor='w',pady=(2,8))
        ttk.Button(self.spc_frame,text='载入单值 I-MR 样例',command=lambda:self.use_sample('单值数据')).pack(fill='x',pady=3)
        ttk.Button(self.spc_frame,text='载入子组 Xbar-R 样例',command=lambda:self.use_sample('子组数据')).pack(fill='x',pady=3)
        self.group_frame=ttk.Frame(opts); self.group_frame.pack(fill="x",pady=(8,3))
        ttk.Label(self.group_frame,text="一级分组（外层，例如 SOC）").pack(anchor="w")
        self.group_combo=ttk.Combobox(self.group_frame,textvariable=self.group,state="readonly"); self.group_combo.pack(fill="x",pady=(2,4)); self.group_combo.bind("<<ComboboxSelected>>",self.group_changed)
        ttk.Label(self.group_frame,text="二级分组（内层，例如方案，可不选）").pack(anchor="w")
        self.group2_combo=ttk.Combobox(self.group_frame,textvariable=self.group2,state="readonly"); self.group2_combo.pack(fill="x",pady=(2,4)); self.group2_combo.bind("<<ComboboxSelected>>",self.group_changed)
        ttk.Button(self.group_frame,text="批次 / 组别显示名称…",command=self.edit_names).pack(anchor="w")
        self.cap_frame=ttk.Frame(opts)
        ttk.Label(self.cap_frame,text="组内标准差估计").pack(anchor="w",pady=(5,2))
        ttk.Combobox(self.cap_frame,textvariable=self.method,values=list(engine.METHODS),state="readonly").pack(fill="x")
        ttk.Label(self.cap_frame,text="当前指标（单项出图）").pack(anchor="w",pady=(5,2))
        self.metric_combo=ttk.Combobox(self.cap_frame,textvariable=self.current_metric,state="readonly")
        self.metric_combo.pack(fill="x"); self.metric_combo.bind("<<ComboboxSelected>>",lambda e:self.refresh_specs())
        ttk.Label(self.cap_frame,text="当前样式（单项出图）").pack(anchor="w",pady=(5,2))
        ttk.Combobox(self.cap_frame,textvariable=self.report,values=["样式1 · 经典","样式2 · 白底"],state="readonly").pack(fill="x")
        limits=ttk.LabelFrame(left,text="规格限与标题"); self.limits=limits; limits.pack(fill="x",pady=6)
        self.spec_entries=[]
        self.auto_box=ttk.Checkbutton(limits,text="自动使用 文件中的逐列规格",variable=self.auto_spec,command=self.refresh_specs,state="disabled")
        self.auto_box.grid(row=0,column=0,columnspan=2,sticky="w")
        ttk.Label(limits,textvariable=self.spec_message,wraplength=310).grid(row=1,column=0,columnspan=2,sticky="w",pady=(2,4))
        for i,(label,var) in enumerate([("LSL 下限",self.lsl),("USL 上限",self.usl),("Target 目标值",self.target),("自定义图名",self.title_text)],2):
            ttk.Label(limits,text=label).grid(row=i,column=0,sticky="w",pady=3)
            entry=ttk.Entry(limits,textvariable=var,width=22); entry.grid(row=i,column=1,sticky="ew",padx=(8,0),pady=3)
            if i<5:self.spec_entries.append(entry)
        limits.columnconfigure(1,weight=1)
        ttk.Label(limits,text="箱线图、单值图可不填规格；能力图至少填一项。",wraplength=310).grid(row=6,column=0,columnspan=2,sticky="w")
        resultbar=ttk.Frame(right); resultbar.pack(fill="x",pady=(0,5))
        ttk.Label(resultbar,text="图表预览",font=("Microsoft YaHei UI",12,"bold")).pack(side="left")
        ttk.Button(resultbar,text="保存当前图片",command=self.save_current).pack(side="right",padx=(8,0))
        self.result_var=tk.StringVar(); self.result_combo=ttk.Combobox(resultbar,textvariable=self.result_var,state="readonly",width=36); self.result_combo.pack(side="right",fill="x"); self.result_combo.bind("<<ComboboxSelected>>",lambda e:self.render())
        self.canvas=tk.Canvas(right,bg="white",highlightbackground="#cbd5df",highlightthickness=1)
        self.canvas.pack(fill="both",expand=True)
        self.canvas.bind("<Configure>",lambda e:self.render())
        self.summary=tk.Text(right,height=5,font=("Microsoft YaHei UI",10),bg="white",fg="#24364a",relief="flat",wrap="word")
        self.summary.pack(fill="x",pady=(5,0)); self.summary.insert("1.0","导入 CSV 或 Excel，选择分析类型，点击生成图表。"); self.summary.configure(state="disabled")
    def select_mode(self,key):
        if key!=self.mode.get(): self.mode.set(key); self.mode_changed()
    def clear_results(self):
        self.result_paths=[]; self.result_dir=None; self.result_combo['values']=[]; self.result_var.set(''); self.render()
        self.put_summary('请选择数据并生成图表。')
    def mode_changed(self):
        key=self.mode.get(); self.clear_results()
        self.mode_title.set(dict(NAV).get(key,key)+(' · 实验功能' if key in ADVANCED else ''))
        self.update_graph_hint()
        for k,b in self.nav_buttons.items():
            if k in ADVANCED: b.configure(bg='#293746' if k==key else '#515c68',fg='white',activebackground='#34475a',activeforeground='white')
            else: b.configure(bg='#1769aa' if k==key else '#e1e9f0',fg='white' if k==key else '#25384c')
        for frame in (self.group_frame,self.cap_frame,self.advanced_frame,self.spc_frame,self.limits): frame.pack_forget()
        if key in ADVANCED:
            self.analysis_hint.set(HELP[key]); self.advanced_frame.pack(fill='x')
            if key=='spc': self.spc_frame.pack(fill='x')
        else:
            self.group_frame.pack(fill='x',pady=(8,3)); self.limits.pack(fill='x',pady=6)
        if self.mode.get()=="cap":
            self.cap_frame.pack(fill="x")
            self.generate_button.pack_forget()
            self.batch_button.pack(side="right")
            self.single_button.pack(side="right",padx=8)
        else:
            self.cap_frame.pack_forget()
            self.single_button.pack_forget(); self.batch_button.pack_forget()
            self.generate_button.pack(side="right")
        self.refresh_specs(); self.update_data_hint()
    def graph_options(self):
        settings=self.graph_settings.get(self.mode.get(),{})
        if self.mode.get() in ADVANCED: return settings
        return dict(settings,**settings.get('panels',{}).get(0,{}))
    def update_graph_hint(self):
        s=self.graph_settings.get(self.mode.get(),{})
        self.graph_hint.set((f"自定义坐标：{len(s.get('panels',{}))} 个区域 · 标签：{len(s.get('labels',[]))} 项") if s else "自动坐标 / 默认标签")
    def graph_dialog(self):
        import copy
        key=self.mode.get(); defs=po.PANELS[key]
        stored=copy.deepcopy(self.graph_settings.get(key,{})); panels=stored.get('panels',{})
        win=tk.Toplevel(self); win.title("坐标与数字标签"); win.transient(self); win.resizable(False,False); win.grab_set()
        frame=ttk.Frame(win,padding=14); frame.pack(fill='both',expand=True)
        ttk.Label(frame,text=dict(NAV)[key]+" · 绘图设置",font=("Microsoft YaHei UI",13,"bold")).grid(row=0,column=0,columnspan=4,sticky='w',pady=(0,8))
        ttk.Label(frame,text="设置区域").grid(row=1,column=0,sticky='w')
        panel=ttk.Combobox(frame,values=[a[0] for a in defs],state='readonly',width=32); panel.grid(row=1,column=1,columnspan=3,sticky='ew');panel.current(0)
        ttk.Label(frame,text="留空 = 自动。仅修改显示，不改变任何统计计算。").grid(row=2,column=0,columnspan=4,sticky='w',pady=6)
        variables={k:tk.StringVar() for k in po.FIELDS}; entries={}
        for j,t in enumerate(['最小值','最大值','刻度间隔'],1): ttk.Label(frame,text=t).grid(row=3,column=j)
        for i,axis in enumerate(('x','y'),4):
            ttk.Label(frame,text='横坐标 X' if axis=='x' else '纵坐标 Y').grid(row=i,column=0,sticky='w',pady=4)
            for j,k in enumerate(('min','max','step'),1):
                name=axis+k; e=ttk.Entry(frame,textvariable=variables[name],width=12);e.grid(row=i,column=j,padx=3);entries[name]=e
        for i,axis in enumerate(('x','y'),6):
            ttk.Label(frame,text='横轴名称' if axis=='x' else '纵轴名称').grid(row=i,column=0,sticky='w',pady=4)
            e=ttk.Entry(frame,textvariable=variables[axis+'label']);e.grid(row=i,column=1,columnspan=3,sticky='ew');entries[axis+'label']=e
        hint=ttk.Label(frame,text='',wraplength=440);hint.grid(row=8,column=0,columnspan=4,sticky='w',pady=4)
        current=[0]
        def collect():
            idx=current[0]; vals={}
            for name,var in variables.items():
                if str(entries[name].cget('state'))=='disabled': continue
                raw=var.get().strip()
                if raw: vals[name]=raw if name.endswith('label') else float(raw)
            po.validate(vals)
            if vals: panels[idx]=vals
            else: panels.pop(idx,None)
        def load(idx):
            current[0]=idx; _,xn,yn=defs[idx]; p=panels.get(idx,{})
            for name,var in variables.items():
                allow=(xn if name[0]=='x' else yn) or (name.endswith('label') and not(key=='cap' and name=='ylabel'))
                entries[name].configure(state='normal' if allow else 'disabled');var.set(str(p.get(name,'')) if allow else '')
            hint.configure(text=("分类轴不能设置数值范围；可改轴名称。" if not xn else "")+(" 能力图纵轴默认隐藏，仅设置横轴。" if key=='cap' else ""))
        def switch(event=None):
            idx=panel.current()
            try: collect();load(idx)
            except ValueError as e: panel.current(current[0]);messagebox.showerror('设置有误',str(e),parent=win)
        panel.bind('<<ComboboxSelected>>',switch);load(0)
        lab=ttk.LabelFrame(frame,text="数字标签（可多选）");lab.grid(row=9,column=0,columnspan=4,sticky='ew',pady=8)
        checks={}
        for i,(name,label) in enumerate(po.LABELS[key]):
            var=tk.BooleanVar(value=name in stored.get('labels',[]));checks[name]=var;ttk.Checkbutton(lab,text=label,variable=var).grid(row=i//2,column=i%2,sticky='w',padx=5,pady=3)
        dec=tk.StringVar(value=str(stored.get('decimals',3)));ttk.Label(lab,text="小数位数").grid(row=4,column=0,sticky='w',padx=5);ttk.Spinbox(lab,from_=0,to=8,textvariable=dec,width=5).grid(row=4,column=1,sticky='w')
        ttk.Label(frame,text="逐点标签仅适用于小样本（每组或每图最多 60 点）。",wraplength=430).grid(row=10,column=0,columnspan=4,sticky='w')
        def reset():
            panels.clear();load(panel.current())
            for v in checks.values(): v.set(False)
            dec.set('3')
        def save():
            try:
                collect();d=int(dec.get())
                if not 0<=d<=8: raise ValueError('小数位数须为0至8。')
                labels=[k for k,v in checks.items() if v.get()]
                if panels or labels: self.graph_settings[key]={'panels':panels,'labels':labels,'decimals':d}
                else: self.graph_settings.pop(key,None)
                self.update_graph_hint();win.destroy()
                self.status.set('绘图设置已保存；点击出图按钮重新生成。')
            except ValueError as e: messagebox.showerror('设置有误',str(e),parent=win)
        ttk.Button(frame,text="恢复自动 / 默认",command=reset).grid(row=11,column=0,columnspan=2,sticky='w',pady=(10,0))
        ttk.Button(frame,text="取消",command=win.destroy).grid(row=11,column=2,pady=(10,0))
        ttk.Button(frame,text="应用设置",command=save,style='Accent.TButton').grid(row=11,column=3,pady=(10,0))
    def update_data_hint(self):
        if self.df is None:
            self.info.set('尚未导入数据'); self.spc_description.set('导入数据后自动识别控制图类型'); return
        if self.mode.get()=='spc':
            try:
                kind=analysis.detect_spc_mode(self.df)
                if 'Xbar-R' in kind:
                    n=len(analysis.subgroup_columns(self.df)); self.spc_description.set(f'已识别：Xbar-R 子组控制图\n{len(self.df)} 个子组 · 每组 {n} 个测量值')
                else: self.spc_description.set(f'已识别：I-MR 单值控制图\n{len(self.df)} 个测量值')
                self.info.set(f'{len(self.df):,} 行 · {len(self.df.columns)} 列 · {kind}'); self.status.set('已自动识别控制图类型，可直接生成图表。')
            except ValueError as e:
                self.spc_description.set(str(e)); self.info.set(f'{len(self.df):,} 行 · 表头与 SPC 格式不符'); self.status.set(str(e))
        elif self.mode.get() in ADVANCED: self.info.set(f'{len(self.df):,} 行 · {len(self.df.columns)} 列 · {dict(NAV)[self.mode.get()]}')
        else: self.info.set(f'{len(self.df):,} 行 · {len(self.df.columns)} 列 · 自动识别 {len(self.selected())} 个测量指标')
    def use_sample(self,sheet=None):
        key=self.mode.get()
        if key=="spc" and sheet=="子组数据": key="subgroup"
        self.set_input(ROOT/"CSV模板"/TEMPLATES[key],"CSV")
    def open_templates(self):
        folder=ROOT/"CSV模板"; folder.mkdir(exist_ok=True); os.startfile(folder)
    def open_file(self):
        p=filedialog.askopenfilename(initialdir=str(ROOT/"CSV模板") if (ROOT/"CSV模板").exists() else str(ROOT),filetypes=[("CSV 或 Excel","*.csv *.xlsx *.xls *.xlsm"),("CSV","*.csv"),("所有文件","*.*")])
        if not p:return
        self.set_input(p)
    def set_input(self,p,sheet=None):
        try:
            ss=[s for s in engine.sheets(p) if s not in ('填写说明','使用说明')]
            if not ss: raise ValueError('未找到数据工作表。')
            self.path.set(str(p)); self.sheet_combo["values"]=ss; self.sheet.set(sheet if sheet in ss else ss[0]); self.header.set("1"); self.reload(auto_select=True)
        except Exception as e: messagebox.showerror("导入失败",str(e))
    def reload(self,auto_select=False):
        if not self.path.get(): return
        self.clear_results()
        try:
            self.df=engine.load_table(self.path.get(),self.sheet.get(),int(self.header.get()))
            self.column_specs=self.df.attrs.get("column_specs",{})
            self.auto_spec.set(bool(self.column_specs))
            self.auto_box.configure(state="normal" if self.column_specs else "disabled")
            # Clear prior file settings to prevent accidental specification crossover.
            for var in (self.lsl,self.usl,self.target): var.set("")
            if self.column_specs: self.mode.set("cap"); self.mode_changed()
            elif auto_select:
                # Identify the dedicated template by file name without relying on sheet names.
                name=Path(self.path.get()).name
                named_mode=next(("spc" if k=="subgroup" else k for k,v in TEMPLATES.items() if name==v),None)
                if name.lower().endswith(".csv"): name=Path(name).stem.split("__")[0]+".xlsx"
                dedicated=named_mode or next((k for k,v in ADVANCED.items() if name==(analysis.MODES[v][0] if k!='spc' else '01_SPC控制图.xlsx')),None)
                if dedicated and self.mode.get()!=dedicated: self.mode.set(dedicated); self.mode_changed()
            choices=[NO_GROUP]+list(self.df.columns)
            self.group_combo["values"]=choices; self.group2_combo["values"]=choices
            self.group.set(NO_GROUP); self.group2.set(NO_GROUP); self.rename={}
            # Named template columns are recognized automatically.
            for candidate in ("分组1","SOC","批次"):
                if candidate in self.df.columns: self.group.set(candidate); break
            if self.group.get()!=NO_GROUP:
                for candidate in ("分组2","方案"):
                    if candidate in self.df.columns and candidate!=self.group.get(): self.group2.set(candidate); break
            self.group_changed()
            if self.column_specs:
                self.status.set("过程能力模板已识别：从实测区读取；规格按列自动应用。"+("请先在模板中填入实测数据。" if self.df.empty else ""))
            else: self.status.set("数据已读取，请生成图表。")
            self.update_data_hint()
        except Exception as e:
            self.df=None; self.info.set("读取失败"); self.spc_description.set('数据读取失败，请检查工作表')
            self.column_specs={}; self.auto_spec.set(False); self.auto_box.configure(state="disabled"); self.refresh_specs()
            messagebox.showerror("读取失败",str(e))
    def preview_data(self):
        if self.df is None: return
        w=tk.Toplevel(self); w.title("数据预览（前 100 行）"); w.geometry("960x450")
        cols=list(self.df.columns); ids=[str(i) for i in range(len(cols))]
        table=ttk.Treeview(w,columns=ids,show="headings")
        for i,col in zip(ids,cols): table.heading(i,text=col); table.column(i,width=130)
        y=ttk.Scrollbar(w,command=table.yview); x=ttk.Scrollbar(w,orient="horizontal",command=table.xview)
        table.configure(yscrollcommand=y.set,xscrollcommand=x.set)
        y.pack(side="right",fill="y"); x.pack(side="bottom",fill="x"); table.pack(fill="both",expand=True)
        for row in self.df.head(100).fillna("").itertuples(index=False,name=None): table.insert("","end",values=row)
    def selected(self):
        return engine.numeric_columns(self.df,self.group_name()) if self.df is not None else []
    def group_changed(self,event=None):
        if self.group.get()!=NO_GROUP and self.group.get()==self.group2.get():
            self.group2.set(NO_GROUP)
        self.rename={}
        if self.df is not None:
            cols=self.selected()
            self.info.set(f"{len(self.df):,} 行 · {len(self.df.columns)} 列 · 自动识别 {len(cols)} 个测量指标")
            self.metric_combo["values"]=cols
            if self.current_metric.get() not in cols: self.current_metric.set(cols[0] if cols else "")
        else:
            self.metric_combo["values"]=[]; self.current_metric.set("")
        self.refresh_specs()
    def refresh_specs(self):
        if self.auto_spec.get() and self.column_specs:
            cols=self.selected()
            current=self.current_metric.get() if self.mode.get()=="cap" and self.current_metric.get() in cols else (cols[0] if len(cols)==1 else None)
            values=self.column_specs.get(current,(None,None,None))
            for var,value in zip((self.lsl,self.usl,self.target),values): var.set("" if value is None else f"{value:g}")
            for entry in self.spec_entries: entry.configure(state="readonly")
            self.spec_message.set("模板规格：显示当前指标；批量分别应用每列规格" if current else "模板规格：自动分别应用每列规格")
        else:
            for entry in self.spec_entries: entry.configure(state="normal")
            self.spec_message.set("手动输入规格限（本次所有指标共用）")
    def specs_for(self,col=None):
        if self.auto_spec.get():
            if col not in self.column_specs: return (None,None,None)
            return self.column_specs[col]
        return tuple(float(v.get().strip()) if v.get().strip() else None for v in (self.lsl,self.usl,self.target))
    def group_name(self):
        return [g for g in (self.group.get(),self.group2.get()) if g!=NO_GROUP]
    def edit_names(self):
        try:
            if self.df is None: raise ValueError("请先导入数据。")
            cols=self.selected()
            if not cols: raise ValueError("未识别到有效测量数据。")
            keys=self.group_name()
            groups={}
            if keys:
                for col in cols: groups.update(engine.box_groups(self.df,[col],keys))
            else: groups=engine.box_groups(self.df,cols)

        except Exception as e: messagebox.showwarning("无法设置",str(e)); return
        w=tk.Toplevel(self); w.title("设置组别显示名称"); w.geometry("500x360"); w.transient(self)
        ttk.Label(w,text="每行：原组名=显示名称（如 A01=隔膜A）").pack(anchor="w",padx=10,pady=8)
        t=tk.Text(w,height=12); t.pack(fill="both",expand=True,padx=10)
        t.insert("1.0","\n".join(f"{k}={self.rename.get(k,k)}" for k in groups))
        def save():
            try:
                pairs=dict(line.split("=",1) for line in t.get("1.0","end").splitlines() if line.strip())
                self.rename={k.strip():v.strip() for k,v in pairs.items() if v.strip()}
                w.destroy()
            except ValueError: messagebox.showerror("格式错误","每一行需要包含等号。",parent=w)
        ttk.Button(w,text="保存",command=save).pack(pady=8)
    def pick_output(self):
        p=filedialog.askdirectory(initialdir=str(ROOT))
        if p: self.out.set(p); self.status.set("输出目录："+p)
    def open_output(self):
        p=self.result_dir or Path(self.out.get()); p.mkdir(parents=True,exist_ok=True); os.startfile(p)
    def put_summary(self,s):
        self.summary.configure(state="normal"); self.summary.delete("1.0","end"); self.summary.insert("1.0",s); self.summary.configure(state="disabled")
    def save_current(self):
        idx=self.result_combo.current()
        if not 0<=idx<len(self.result_paths):
            messagebox.showinfo("保存图片","请先生成图表。"); return
        src=self.result_paths[idx]
        dest=filedialog.asksaveasfilename(initialfile=src.name,initialdir=str(self.result_dir or ROOT),defaultextension=".png",filetypes=[("PNG图片","*.png"),("PDF文档","*.pdf"),("SVG矢量图","*.svg")])
        if not dest:return
        try:
            to=Path(dest); src=src.with_suffix(to.suffix.lower())
            if src.resolve()!=to.resolve(): shutil.copy2(src,to)
            self.status.set(f"当前图片已保存：{to}")
        except Exception as e: messagebox.showerror("保存失败",str(e))
    def generate(self,single=False,all_styles=False):
        self.clear_results()
        try:
            if self.df is None: raise ValueError("请先导入 CSV 或 Excel。")
            if self.mode.get() in ADVANCED:
                mode=ADVANCED[self.mode.get()]
                if self.mode.get()=='spc': mode=analysis.detect_spc_mode(self.df)
                dest=Path(self.out.get())/datetime.now().strftime('%Y%m%d_%H%M%S_%f')
                self.status.set('正在计算及导出…'); self.update_idletasks()
                png,summary=analysis.analyze_frame(mode,self.df,dest,self.graph_options())
                self.result_paths=[png]; self.result_dir=dest; self.result_combo['values']=[png.name]; self.result_combo.current(0)
                self.put_summary(summary); self.render(); self.status.set(f'完成：{mode}，已导出 PNG / PDF / SVG 及 CSV 至 {dest}'); return
            cols=self.selected()
            if single and self.mode.get()=="cap":
                current=self.current_metric.get()
                if current not in cols: raise ValueError("请选择一个当前指标。")
                cols=[current]
            if self.df.empty: raise ValueError("模板实测区为空，请从第7行填写实际测量值后重新读取。")
            if not cols: raise ValueError("未识别到有效测量数据，请检查文件表头和数值。")
            lsl,usl,target=self.specs_for(cols[0] if len(cols)==1 else None)
            if not self.auto_spec.get() or len(cols)==1: engine.validate_specs(lsl,usl,target)
            dest=Path(self.out.get())/datetime.now().strftime("%Y%m%d_%H%M%S_%f")
            dest.mkdir(parents=True,exist_ok=False)
            self.status.set("正在计算及导出…"); self.update_idletasks()
            paths=[]; summaries=[]
            title=self.title_text.get().strip()
            if self.mode.get() in ("box","dot"):
                group=self.group_name()
                kind=self.mode.get(); chart_name="箱线图" if kind=="box" else "单值图"
                # Wide format compares columns; grouped data and dedicated SPC templates
                # render each metric separately rather than mixing different measurements.
                batches=[[col] for col in cols] if group or self.column_specs else [cols]
                failed=[]
                for idx,batch in enumerate(batches,1):
                    try:
                        groups=engine.box_groups(self.df,batch,group)
                        ylabel=batch[0] if len(batch)==1 else (title or "测量值")
                        lo,hi,tgt=self.specs_for(batch[0] if len(batch)==1 else None)
                        base=dest/(chart_name if len(batches)==1 else f"{idx:02d}_{engine.safe_name(ylabel)}_{chart_name}")
                        caption=f"{ylabel} {chart_name}" if not title else (title if len(batches)==1 else f"{title} / {ylabel}")
                        summary=engine.grouped_report(groups,caption,ylabel," / ".join(group) or "组别",lo,hi,base,self.rename,kind,self.graph_options())
                        paths.append(Path(str(base)+".png"))
                        summaries.append(f"{ylabel}："+"  |  ".join(f"{r.显示名称}: N={r.N}, 中位数={r.中位数:.5g}" for r in summary.itertuples()))
                        if any(summary.N<32): summaries.append("提示：部分组样本量低于 32，统计结果需谨慎解释。")
                    except Exception as e: failed.append(f"{batch[0]}：{e}")
                if not paths: raise ValueError("\n".join(failed))
                summaries.extend(failed)
            else:
                styles=[1,2] if all_styles or self.report.get()=="两种样式" else [1 if self.report.get().startswith("样式1") else 2]
                failures=[]
                for col in cols:
                    try:
                        groups=engine.box_groups(self.df,[col],self.group_name())
                    except Exception as e:
                        failures.append(f"{col}：{e}"); continue
                    for key,numeric in groups.items():
                        label=self.rename.get(key,key)
                        if self.group_name(): label=f"{col} / {label}"
                        if title: label=f"{title} · {label}"
                        try:
                            lo,hi,tgt=self.specs_for(col)
                            result,files=engine.capability_report(numeric,label,lo,hi,tgt,engine.METHODS[self.method.get()],styles,dest/f"{len(paths)+1:02d}_{engine.safe_name(label)}",self.graph_options())
                            paths.extend(files)
                            fmt=lambda v:"不可计算" if v is None else f"{v:.3f}"
                            summaries.append(f"{label}：N={result['n']}  LSL={lo if lo is not None else '—'}  USL={hi if hi is not None else '—'}  Cpk={fmt(result['Cpk'])}  Ppk={fmt(result['Ppk'])}"+("（样本量<32）" if result["n"]<32 else ""))
                        except Exception as e: failures.append(f"{label}：{e}")
                if not paths: raise ValueError("\n".join(failures))
                summaries.extend(failures)
                method=engine.METHODS[self.method.get()]
                summaries.append("正态能力指数需基于稳定过程及合理分布。"+(" 全样本单一子组：组内与总体标准差相同，Cpk=Ppk。" if method=="subgroup_total" else " 移动极差按原数据顺序。" if method=="moving_range" else ""))
            self.result_paths=paths; self.result_dir=dest
            self.result_combo["values"]=[p.name for p in paths]; self.result_combo.current(0)
            self.put_summary("\n".join(summaries)); self.render()
            self.status.set(f"完成：{len(paths)} 张图，已导出 PNG / PDF / SVG 及 CSV 至 {dest}")
        except Exception as e:
            self.status.set("生成失败，请检查数据或参数。"); messagebox.showerror("生成失败",str(e))
    def render(self):
        self.canvas.delete("all")
        idx=self.result_combo.current()
        if idx<0 or idx>=len(self.result_paths):
            self.canvas.create_text(self.canvas.winfo_width()/2,self.canvas.winfo_height()/2,text="图表将在此显示",fill="#7790a6",font=("Microsoft YaHei UI",14)); return
        with Image.open(self.result_paths[idx]) as im:
            im.thumbnail((max(1,self.canvas.winfo_width()-16),max(1,self.canvas.winfo_height()-16)),Image.Resampling.LANCZOS)
            self.image=ImageTk.PhotoImage(im.copy())
        self.canvas.create_image(self.canvas.winfo_width()/2,self.canvas.winfo_height()/2,image=self.image)

def ensure_templates():
    if not getattr(sys,"frozen",False): return
    folder=ROOT/"CSV模板"
    folder.mkdir(exist_ok=True)
    for source in (Path(sys._MEIPASS)/"CSV模板").glob("*.csv"):
        try:
            with (folder/source.name).open("xb") as out:
                out.write(source.read_bytes())
        except FileExistsError:
            pass

if __name__=="__main__":
    try:
        ensure_templates()
    except OSError as exc:
        messagebox.showwarning("模板未能释放",f"请将程序放到可写目录。{exc}")
    if "--smoke-test" in sys.argv:
        app=App()
        app.update()
        assert app.title()=="StatForge 统计工坊 v0.3.0"
        assert app.method.get()==engine.DEFAULT_METHOD
        assert not hasattr(app,"cols")
        app.destroy()
        import tempfile
        with tempfile.TemporaryDirectory() as work:
            source=ROOT
            ROOT=Path(work)
            shutil.copytree(Path(getattr(sys,"_MEIPASS",source))/"CSV模板",ROOT/"CSV模板")
            sample=ROOT/"CSV模板"/TEMPLATES["dot"]
            data=engine.load_table(sample,"CSV")
            groups=engine.box_groups(data,["DCIR(mΩ)"],["分组1","分组2"])
            assert len(groups)==9
            result,files=engine.capability_report(list(groups.values())[0],"能力自检",30,50,None,engine.METHODS[engine.DEFAULT_METHOD],[1,2],ROOT/"cap")
            assert abs(result["Cpk"]-result["Ppk"])<1e-12 and len(files)==2
            # Exercise the actual unified UI, including the customer's sheet switch.
            def fail_dialog(title,detail,**kw): raise RuntimeError(f'{title}: {detail}')
            messagebox.showerror=fail_dialog
            gui=App();gui.withdraw()
            with tempfile.TemporaryDirectory() as tmp:
                gui.out.set(tmp);assert gui.nav_buttons['spc'].cget('bg')=='#515c68';gui.graph_settings['spc']={'panels':{0:{'xlabel':'顺序'}},'labels':['flag'],'decimals':3};gui.nav_buttons['spc'].invoke();gui.use_sample();gui.generate();assert 'I-MR' in gui.summary.get('1.0','end')
                gui.set_input(ROOT/'CSV模板'/TEMPLATES['subgroup'],'CSV');gui.update()
                assert 'Xbar-R' in gui.spc_description.get();gui.generate();assert 'Xbar-R' in gui.summary.get('1.0','end') and gui.result_paths[0].is_file()
                assert pd.read_csv(gui.result_dir/'控制限.csv')['图'].tolist()==['Xbar','R']
                for key in ('grr','pareto','anova','regression'):
                    gui.nav_buttons[key].invoke();gui.use_sample();gui.generate();assert gui.result_paths and gui.result_paths[0].is_file()
            with tempfile.TemporaryDirectory() as tmp:
                gui.out.set(tmp)
                for key in ("box","dot","cap"):
                    gui.nav_buttons[key].invoke()
                    gui.use_sample()
                    assert gui.mode.get()==key and not gui.df.empty
                    gui.generate()
                    assert gui.result_paths and all(f.is_file() for f in gui.result_paths)
                    if key=="cap": assert len(gui.df)==100 and len(gui.result_paths)>=8
            gui.destroy()
            (source/"启动自检.txt").write_text("PASS: 8 modes, 9 CSV templates, both SPC variants and capability styles",encoding="utf-8")
    else:
        App().mainloop()
