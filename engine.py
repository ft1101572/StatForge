from pathlib import Path
import re
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import spc_minitab_style as ms
from spc_capability import full_analysis
from spc_plot_style1 import generate_report
from spc_plot_style2 import generate_report_style2

from methods import DEFAULT_METHOD,METHODS
def sheets(path):
    if Path(path).suffix.lower() == ".csv": return ["CSV"]
    with pd.ExcelFile(path) as x: return x.sheet_names

def load_table(path, sheet, header=1):
    if header < 1: raise ValueError("表头行必须大于等于 1。")
    if Path(path).suffix.lower() == ".csv":
        try: df = pd.read_csv(path, header=header-1, encoding="utf-8-sig")
        except UnicodeDecodeError: df = pd.read_csv(path, header=header-1, encoding="gb18030")
    else: df = pd.read_excel(path, sheet_name=sheet, header=header-1)
    df.columns = df.columns.map(str)
    if len(df.columns) and not df.empty:
        df=extract_capability_template(df)
    if df.empty and not df.attrs.get("capability_template"):
        raise ValueError("所选工作表没有数据。")
    return df

def extract_capability_template(df):
    """Recognize the original SPC horizontal template after its named header."""
    mapping={"规格值":"display","规格上限":"usl","规格下限":"lsl","目标值":"target","单位":"unit",
             "USL":"usl","LSL":"lsl","Target":"target"}
    meta={}
    end=0
    for i,value in enumerate(df.iloc[:12,0]):
        key=mapping.get(str(value).strip())
        if key is None: break
        if key in meta: raise ValueError("过程能力模板规格行重复："+str(value))
        meta[key]=i; end=i+1
    if "lsl" not in meta or "usl" not in meta: return df
    # Never treat units, display spec text, sequence IDs or barcodes as measurement values.
    ids={df.columns[0],"码号","电池编号","电池编码","条码","序号"}
    cols=[c for c in df.columns[1:] if c not in ids]
    specs={}
    for col in cols:
        limits=[]
        for key in ("lsl","usl","target"):
            value=df.iloc[meta[key]][col] if key in meta else None
            if pd.isna(value) or str(value).strip()=="": limits.append(None); continue
            try: value=float(value)
            except (ValueError,TypeError): raise ValueError(f"{col} 的 {key.upper()} 需要是数值或空白。")
            limits.append(value)
        validate_specs(*limits)
        specs[col]=tuple(limits)
    data=df.iloc[end:].copy().reset_index(drop=True)
    if cols:
        has_value=pd.DataFrame({col:numeric(data[col]) for col in cols}).notna().any(axis=1)
        data=data.loc[has_value].reset_index(drop=True)
    data.attrs["capability_template"]=True
    data.attrs["column_specs"]=specs
    data.attrs["measurement_columns"]=cols
    return data

def numeric(series):
    return pd.to_numeric(series, errors="coerce").replace([np.inf, -np.inf], np.nan)

def numeric_columns(df, group=None):
    excluded=set(group or [])
    ids={"序号","编号","码号","条码","电池编号","电池编码","测试编号","样品编号","电芯编号",
         "测试项目","id","sampleid","barcode","index","no","serialno","分组1","分组2","批次","批号","方案"}
    cols=df.attrs.get("measurement_columns",list(df.columns))
    candidates=[c for c in cols if c not in excluded
        and re.sub(r"[\s_\-\.]+","",str(c)).lower() not in ids
        and not pd.api.types.is_datetime64_any_dtype(df[c])
        and not pd.api.types.is_bool_dtype(df[c])]
    return [c for c in candidates if numeric(df[c]).notna().any()]

def safe_name(name):
    return (re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", str(name)).strip(" .") or "chart")[:90]

def validate_specs(lsl, usl, target=None):
    for value in (lsl, usl, target):
        if value is not None and not np.isfinite(value): raise ValueError("规格值必须是有限数值。")
    if lsl is not None and usl is not None and lsl >= usl: raise ValueError("LSL 必须小于 USL。")
    if target is not None and ((lsl is not None and target < lsl) or (usl is not None and target > usl)):
        raise ValueError("目标值应在规格范围之内。")

class GroupedValues(dict):
    def __init__(self):
        super().__init__()
        self.parts={}

def box_groups(df, columns, group=None):
    groups=GroupedValues()
    keys=[group] if isinstance(group,str) else list(group or [])
    if keys:
        if len(set(keys))!=len(keys): raise ValueError("分组列不能重复。")
        if len(columns)!=1 or columns[0] in keys: raise ValueError("分组绘图请选择一个不属于分组列的测量列。")
        col=columns[0]
        clean=df.dropna(subset=keys)
        for key in keys:
            clean=clean[clean[key].astype(str).str.strip().ne("")]
        records=[]
        for label,frame in clean.groupby(keys[0] if len(keys)==1 else keys,sort=False,observed=True):
            parts=(str(label),) if len(keys)==1 else tuple(map(str,label))
            vals=numeric(frame[col]).dropna().to_numpy(float)
            if len(vals): records.append((parts,vals))
        # Keep each outer group together, preserving workbook first-appearance order.
        ordered={}
        for parts,vals in records: ordered.setdefault(parts[0],[]).append((parts,vals))
        for entries in ordered.values():
            for parts,vals in entries:
                label=" / ".join(parts)
                if label in groups: raise ValueError("分组名称冲突，请修改源数据中的组名。")
                groups[label]=vals; groups.parts[label]=parts
    else:
        for col in columns:
            vals=numeric(df[col]).dropna().to_numpy(float)
            if len(vals): groups[col]=vals; groups.parts[col]=(col,)
    if not groups: raise ValueError("没有有效数值数据。")
    return groups

def grouped_report(groups,title,ylabel,xlabel,lsl,usl,out,rename=None,kind="box",options=None):
    import plot_options as po
    validate_specs(lsl,usl)
    ms.apply_global_font()
    rename=rename or {}
    labels=[rename.get(k,k) for k in groups]
    if len(set(labels))!=len(labels): raise ValueError("显示名称不能重复。")
    vals=list(groups.values())
    parts=[getattr(groups,"parts",{}).get(k,(k,)) for k in groups]
    nested=any(len(p)>1 for p in parts)
    positions=[]; bands=[]; pos=1
    for i,p in enumerate(parts):
        if nested and (i==0 or parts[i-1][0]!=p[0]):
            if i: pos+=0.75
            bands.append([p[0],pos,pos])
        positions.append(pos)
        if nested: bands[-1][2]=pos
        pos+=1
    fig,ax=plt.subplots(figsize=(max(7.8,min(30,len(vals)*0.85+2)),5.6))
    fig.patch.set_facecolor('#f4f6f8'); ax.set_facecolor('white')
    if kind=="box":
        ax.boxplot(vals,positions=positions,widths=.55,patch_artist=True,
            boxprops=dict(facecolor="#a9c7db",edgecolor="#365d79",linewidth=1.1),capprops=dict(color="#526b7c",linewidth=1),
            whiskerprops=dict(color="#526b7c",linewidth=1),flierprops=dict(marker="*",markerfacecolor="#334e63",markeredgecolor="#334e63",markersize=7,alpha=.9),
            medianprops=dict(color="#233d53",linewidth=1.5),showmeans=False,whis=1.5)
    else:
        # Each observation is a dot; deterministic horizontal spreading keeps ties visible.
        for x,v in zip(positions,vals):
            v=np.asarray(v)
            jitter=np.zeros(len(v))
            for value in np.unique(v):
                idx=np.flatnonzero(v==value)
                if len(idx)>1: jitter[idx]=np.linspace(-.13,.13,len(idx))
            ax.scatter(x+jitter,v,s=24 if len(v)<50 else 13,c="#285f8a",alpha=.92 if len(v)<50 else .62,edgecolors="none",zorder=3)
    ax.set_xlim(positions[0]-.65,positions[-1]+.65)
    bottom=[rename.get(k,p[-1]) if nested else rename.get(k,k) for k,p in zip(groups,parts)]
    ax.set_xticks(positions)
    ax.set_xticklabels(bottom,fontsize=10,rotation=30 if len(vals)>12 else 0)
    for outer,a,b in bands:
        ax.text((a+b)/2,-.10,outer,ha="center",va="top",transform=ax.get_xaxis_transform(),fontsize=10,fontweight="bold")
    for i in range(1,len(bands)):
        ax.axvline((bands[i-1][2]+bands[i][1])/2,color="#cbd5e1",linewidth=.9)
    ax.set_title(title,fontsize=15,pad=15); ax.set_ylabel(ylabel,fontsize=11)
    if not nested: ax.set_xlabel(xlabel,fontsize=11)
    ax.grid(axis="y",linestyle="-",color='#e2e7eb',linewidth=.65); ax.set_axisbelow(True)
    for spine in ax.spines.values(): spine.set_color('#687c8b'); spine.set_linewidth(.8)
    for label,value in [("LSL",lsl),("USL",usl)]:
        if value is not None: ax.axhline(value,color="#b91c1c",linestyle="--",label=f"{label}: {value:g}")
    if lsl is not None or usl is not None: ax.legend()
    po.group_labels(ax,positions,[np.asarray(v) for v in vals],options or {})
    po.apply_axes(ax,options,False,True)
    if nested and (options or {}).get("xlabel"): ax.xaxis.labelpad=28
    fig.tight_layout(rect=(0,.06 if nested else 0,1,1))
    for ext in (".png",".pdf",".svg"): fig.savefig(str(out)+ext,dpi=150,bbox_inches="tight")
    plt.close(fig)
    rows=[]
    for key,v in groups.items():
        q1,med,q3=np.percentile(v,[25,50,75]); iqr=q3-q1
        row=dict(原始组=key,显示名称=rename.get(key,key),N=len(v),均值=np.mean(v),标准差=np.std(v,ddof=1) if len(v)>1 else np.nan,
                 最小值=np.min(v),Q1=q1,中位数=med,Q3=q3,最大值=np.max(v),异常值数=int(np.sum((v<q1-1.5*iqr)|(v>q3+1.5*iqr))))
        for i,part in enumerate(getattr(groups,"parts",{}).get(key,(key,)),1): row[f"分组{i}"]=part
        rows.append(row)
    summary=pd.DataFrame(rows)
    summary.to_csv(str(out)+"_统计.csv",index=False,encoding="utf-8-sig")
    return summary

def box_report(groups,title,ylabel,xlabel,lsl,usl,out,rename=None):
    return grouped_report(groups,title,ylabel,xlabel,lsl,usl,out,rename,"box")

def capability_report(values, name, lsl, usl, target, method, styles, out, options=None):
    validate_specs(lsl,usl,target)
    if lsl is None and usl is None: raise ValueError("过程能力分析至少需要一个规格限。")
    values=np.asarray(values,dtype=float)
    values=values[np.isfinite(values)]
    if len(values)<2: raise ValueError("过程能力至少需要 2 个有效数值，建议 32 个以上。")
    if np.ptp(values)==0: raise ValueError("数据完全相同，无法可靠估计过程能力。")
    result=full_analysis(values,lsl,usl,target,within_method=method)
    if result["sigma_within"]<=0 or result["sigma_overall"]<=0: raise ValueError("标准差为零，无法可靠估计过程能力。")
    paths=[]
    for style in styles:
        base=str(out)+f"_样式{style}"
        # Existing report generators output PNG/PDF/SVG.
        files=(generate_report if style==1 else generate_report_style2)(result,column_name=name,output_basename=base,output_dpi=150,options=options)
        if len(files)!=3: raise RuntimeError("部分图片导出失败。")
        paths.append(Path(base+".png"))
    flat={k:v for k,v in result.items() if not isinstance(v,(dict,np.ndarray))}
    flat["指标"]=name
    pd.DataFrame([flat]).to_csv(str(out)+"_统计.csv",index=False,encoding="utf-8-sig")
    return result, paths
