"""Five independent statistical analyses for manufacturing, V0.2.

Input schemas intentionally match the Excel templates. No silent deletion of
partial rows, no automatic outlier removal, and no Minitab runtime dependency.
"""
from pathlib import Path
import math
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from scipy import stats
import spc_minitab_style as style

MODES = {'SPC控制图 (I-MR)':('01_SPC控制图.xlsx','单值数据'),
         'SPC控制图 (Xbar-R)':('01_SPC控制图.xlsx','子组数据'),
         '测量系统 Gage R&R':('02_测量系统GRR.xlsx','测量数据'),
         '柏拉图':('03_柏拉图.xlsx','不良数据'),
         '单因素方差分析':('04_单因素方差分析.xlsx','试验数据'),
         '线性回归':('05_线性回归.xlsx','配对数据')}

def clean(df, required):
    df=df.dropna(how='all').copy()
    missing=[x for x in required if x not in df.columns]
    if missing: raise ValueError('缺少必要列：'+ '、'.join(missing))
    if df.empty: raise ValueError('没有数据')
    df=df[required].copy()
    if df.isna().any().any(): raise ValueError('存在部分空白行（必要数据缺失），请补齐后重新导入')
    return df

def number(df,c):
    a=pd.to_numeric(df[c],errors='coerce').to_numpy(dtype=float)
    if not np.isfinite(a).all(): raise ValueError(f'{c}必须是有限数值')
    return a

def category(df,c):
    a=df[c].astype(str).str.strip()
    if (a=='').any(): raise ValueError(f'{c}不得为空')
    return a

def increasing(a):
    if len(a)<2 or not (np.diff(a)>0).all(): raise ValueError('顺序/子组必须按生产顺序严格递增且不重复，至少2行')

def limits(a,cl,lcl,ucl):
    return np.asarray((a<lcl)|(a>ucl))

def imr(df):
    df=clean(df,['顺序','测量值']); seq=number(df,'顺序'); x=number(df,'测量值'); increasing(seq)
    mr=np.abs(np.diff(x)); cl=x.mean(); m=mr.mean()
    if m<=0: raise ValueError('移动极差为0，无法估计有意义的控制限')
    hi=cl+3*m/1.128; lo=cl-3*m/1.128; mhi=3.267*m
    return dict(seq=seq,x=x,r=mr,cl=cl,lcl=lo,ucl=hi,rcl=m,rlcl=0.,rucl=mhi,
                flag=limits(x,cl,lo,hi),rflag=limits(mr,m,0.,mhi))

CONSTANTS={2:(1.880,0,3.267),3:(1.023,0,2.574),4:(.729,0,2.282),5:(.577,0,2.114),6:(.483,0,2.004),7:(.419,.076,1.924),8:(.373,.136,1.864),9:(.337,.184,1.816),10:(.308,.223,1.777)}
def subgroup_columns(df):
    import re
    indices=sorted(int(m.group(1)) for c in df.columns if (m:=re.fullmatch(r'测量([0-9]+)',str(c))))
    if indices!=list(range(1,len(indices)+1)) or len(indices) not in CONSTANTS:
        raise ValueError('Xbar-R 子组必须包含连续的测量1至测量n列（每组2~10个测量值）')
    return [f'测量{i}' for i in indices]

def detect_spc_mode(df):
    """Select by the actual table schema, never by worksheet name."""
    cols=set(df.columns)
    individuals={'顺序','测量值'} <= cols
    subgroup='子组' in cols
    if individuals and subgroup:
        raise ValueError('同时存在单值和子组字段，请将两种数据分别放在独立工作表。')
    if subgroup:
        subgroup_columns(df)
        return 'SPC控制图 (Xbar-R)'
    if individuals:
        return 'SPC控制图 (I-MR)'
    raise ValueError('无法识别 SPC 数据：单值需“顺序、测量值”；子组需“子组、测量1…测量n”（2~10列）。')

def xbar_r(df):
    cols=subgroup_columns(df)
    df=clean(df,['子组']+cols); seq=number(df,'子组'); increasing(seq)
    mat=np.column_stack([number(df,c) for c in cols]); x=mat.mean(axis=1); rr=np.ptp(mat,axis=1); cl=x.mean(); m=rr.mean()
    if m<=0: raise ValueError('平均子组极差为0，无法估计控制限')
    a,d3,d4=CONSTANTS[len(cols)]; lo=cl-a*m; hi=cl+a*m; rlo=d3*m; rhi=d4*m
    return dict(seq=seq,x=x,r=rr,cl=cl,lcl=lo,ucl=hi,rcl=m,rlcl=rlo,rucl=rhi,
                flag=limits(x,cl,lo,hi),rflag=limits(rr,m,rlo,rhi),n=len(cols))

def f_test(ms,den,df1,df2):
    if den==0: return (math.inf,0.) if ms>0 else (math.nan,math.nan)
    f=ms/den; return f,float(stats.f.sf(f,df1,df2))

def grr(df):
    df=clean(df,['零件','操作员','重复次数','测量值']); df['零件']=category(df,'零件'); df['操作员']=category(df,'操作员'); df['重复次数']=number(df,'重复次数'); df['测量值']=number(df,'测量值')
    if (df['重复次数']<1).any() or (df['重复次数']%1!=0).any() or df.duplicated(['零件','操作员','重复次数']).any(): raise ValueError('重复次数必须为正整数，同一零件-操作员-重复次数不可重复')
    parts=sorted(df['零件'].unique()); ops=sorted(df['操作员'].unique()); repeats=sorted(df['重复次数'].unique()); p,o,r=len(parts),len(ops),len(repeats)
    if min(p,o,r)<2 or len(df)!=p*o*r: raise ValueError('仅支持完整平衡交叉设计：至少2个零件、2位操作员、2次重复，每个组合必须完整')
    z=df.set_index(['零件','操作员','重复次数'])['测量值'].reindex(pd.MultiIndex.from_product([parts,ops,repeats])).to_numpy().reshape(p,o,r)
    if not np.isfinite(z).all(): raise ValueError('交叉型测量数据不完整')
    grand=z.mean(); pm=z.mean(axis=(1,2)); om=z.mean(axis=(0,2)); cm=z.mean(axis=2)
    ss=np.array([o*r*np.sum((pm-grand)**2),p*r*np.sum((om-grand)**2),r*np.sum((cm-pm[:,None]-om[None,:]+grand)**2),np.sum((z-cm[:,:,None])**2)])
    dfs=np.array([p-1,o-1,(p-1)*(o-1),p*o*(r-1)]); ms=ss/dfs
    fa,pa=f_test(ms[0],ms[2],dfs[0],dfs[2]); fb,pb=f_test(ms[1],ms[2],dfs[1],dfs[2]); fi,pi=f_test(ms[2],ms[3],dfs[2],dfs[3])
    raw={'重复性':ms[3],'操作员':(ms[1]-ms[2])/(p*r),'零件×操作员':(ms[2]-ms[3])/r,'零件间':(ms[0]-ms[2])/(o*r)}
    v={k:max(0.,float(x)) for k,x in raw.items()}; v['再现性']=v['操作员']+v['零件×操作员']; v['总GRR']=v['重复性']+v['再现性']; v['总变异']=v['总GRR']+v['零件间']
    if v['总变异']<=0: raise ValueError('总变异为0，GRR不可估计')
    order=['总GRR','重复性','再现性','操作员','零件×操作员','零件间','总变异']
    components=pd.DataFrame([{'来源':k,'方差分量':v[k],'标准差':math.sqrt(v[k]),'6σ':6*math.sqrt(v[k]),'贡献率(%)':100*v[k]/v['总变异'],'研究变异(%)':100*math.sqrt(v[k]/v['总变异'])} for k in order]);
    an=pd.DataFrame({'来源':['零件','操作员','零件×操作员','重复误差','总计'],'DF':[*dfs,int(dfs.sum())],'SS':[*ss,float(ss.sum())],'MS':[*ms,np.nan],'F':[fa,fb,fi,np.nan,np.nan],'p':[pa,pb,pi,np.nan,np.nan]})
    ndc=max(1,int(1.41*math.sqrt(v['零件间']/v['总GRR']))) if v['总GRR']>0 else None
    return dict(components=components,anova=an,ndc=ndc,raw=raw,parts=parts,ops=ops,means=cm,cube=z,total_ss=float(np.sum((z-grand)**2)))

def pareto(df):
    df=clean(df,['不良类型','数量']); df['不良类型']=category(df,'不良类型'); df['数量']=number(df,'数量')
    if (df['数量']<0).any() or (df['数量']%1!=0).any(): raise ValueError('数量必须为非负整数')
    counts=df.groupby('不良类型',sort=False)['数量'].sum().sort_values(ascending=False,kind='stable'); total=counts.sum()
    if total<=0: raise ValueError('不良数量合计必须大于0')
    return pd.DataFrame({'不良类型':counts.index,'数量':counts.astype('int64').values,'占比(%)':100*counts.values/total,'累计(%)':100*counts.cumsum().values/total})

def anova_one(df):
    df=clean(df,['方案','测量值']); df['方案']=category(df,'方案'); df['测量值']=number(df,'测量值'); groups={k:v['测量值'].to_numpy() for k,v in df.groupby('方案',sort=False)}
    if len(groups)<2 or min(map(len,groups.values()))<2: raise ValueError('至少2个方案，每组至少2条独立测量')
    a=list(groups.values()); n=sum(map(len,a)); k=len(a); grand=np.concatenate(a).mean(); ssb=sum(len(x)*(x.mean()-grand)**2 for x in a); sse=sum(np.sum((x-x.mean())**2) for x in a)
    if sse<=0: raise ValueError('组内变异为0，无法进行普通方差分析')
    f,p=f_test(ssb/(k-1),sse/(n-k),k-1,n-k); lv=stats.levene(*a,center='median');
    summaries=[]
    for name,x in groups.items():
        sd=x.std(ddof=1); m=x.mean(); h=stats.t.ppf(.975,len(x)-1)*sd/math.sqrt(len(x)); summaries.append([name,len(x),m,sd,m-h,m+h])
    return dict(groups=groups,summary=pd.DataFrame(summaries,columns=['方案','N','均值','标准差','95%CI下限','95%CI上限']),anova=pd.DataFrame({'来源':['组间','组内','总计'],'DF':[k-1,n-k,n-1],'SS':[ssb,sse,ssb+sse],'MS':[ssb/(k-1),sse/(n-k),np.nan],'F':[f,np.nan,np.nan],'p':[p,np.nan,np.nan]}),f=f,p=p,levene_p=float(lv.pvalue))

def regression(df):
    df=clean(df,['X','Y']); x=number(df,'X'); y=number(df,'Y'); n=len(x)
    if n<3 or np.ptp(x)==0 or np.ptp(y)==0: raise ValueError('至少3对数据，且X与Y均须存在变异')
    s=stats.linregress(x,y); fitted=s.intercept+s.slope*x; resid=y-fitted; ss=np.sum(resid**2); r2=1-ss/np.sum((y-y.mean())**2); rmse=math.sqrt(ss/(n-2)); t=stats.t.ppf(.975,n-2)
    return dict(x=x,y=y,fitted=fitted,resid=resid,n=n,slope=s.slope,intercept=s.intercept,r=s.rvalue,r2=r2,p=s.pvalue,rmse=rmse,slope_se=s.stderr,slope_low=s.slope-t*s.stderr,slope_high=s.slope+t*s.stderr)

BLUE='#315f82'; PALE='#adc8dc'; RED='#bd3935'; LINE='#657c8d'
def panel(ax):
    ax.set_facecolor('white'); ax.grid(axis='y',color='#e1e7eb',lw=.65); ax.set_axisbelow(True)
    for s in ax.spines.values(): s.set_linewidth(.8); s.set_color('#768894')
def limits_lines(ax,cl,lo,hi,right_labels=True):
    for y,name,c,ls in ((lo,'LCL',RED,'--'),(cl,'CL','#517c68','-'),(hi,'UCL',RED,'--')):
        ax.axhline(y,color=c,ls=ls,lw=1)
        if right_labels: ax.annotate(f'{name}={y:.5g}',xy=(1,y),xycoords=('axes fraction','data'),xytext=(5,0),textcoords='offset points',ha='left',va='center',color=c,fontsize=8,annotation_clip=False)
def draw_control(ax,seq,a,cl,lo,hi,flag,title):
    panel(ax); ax.plot(seq,a,'o-',color=BLUE,ms=4,lw=1); ax.scatter(seq[flag],a[flag],c=RED,marker='s',s=30,zorder=5)
    for x,y in zip(seq[flag],a[flag]): ax.annotate('1',(x,y),xytext=(0,7),textcoords='offset points',ha='center',fontsize=8,color=RED)
    limits_lines(ax,cl,lo,hi); ax.set_ylabel(title); ax.margins(y=.17)

def box_style(ax,values):
    ax.boxplot(values,patch_artist=True,boxprops={'facecolor':PALE,'color':BLUE},medianprops={'color':'#233d53','linewidth':1.4},whiskerprops={'color':LINE},capprops={'color':LINE},flierprops={'marker':'*','markerfacecolor':BLUE,'markeredgecolor':BLUE,'markersize':6});panel(ax)

def diagnostic(axes,fitted,resid):
    a,b,c,d=axes; (q,ordered),(slope,intercept,_)=stats.probplot(resid,dist='norm'); a.scatter(q,ordered,s=16,color=BLUE);a.plot(q,intercept+slope*q,color=RED,lw=1);a.set_title('正态概率图');a.set_xlabel('理论正态分位数');a.set_ylabel('残差')
    b.scatter(fitted,resid,s=16,color=BLUE);b.axhline(0,color=LINE,ls='--',lw=.9);b.set_title('残差 vs 拟合值');b.set_xlabel('拟合值');b.set_ylabel('残差')
    c.hist(resid,bins='auto',facecolor=PALE,edgecolor=BLUE);c.set_title('残差直方图');c.set_xlabel('残差');c.set_ylabel('频数')
    d.plot(np.arange(1,len(resid)+1),resid,'o-',color=BLUE,ms=3,lw=.8);d.axhline(0,color=LINE,ls='--',lw=.9);d.set_title('残差 vs 观测顺序');d.set_xlabel('观测顺序');d.set_ylabel('残差')
    for ax in axes:panel(ax)

def grr_figure(z):
    fig,axes=plt.subplots(3,2,figsize=(12,10),layout='constrained'); (a,b,c,d,e,f)=axes.ravel(); cube=z['cube']; p,o,r=cube.shape; parts=z['parts']; ops=z['ops']; comp=z['components'].set_index('来源').loc[['总GRR','重复性','再现性','零件间']]; px=np.arange(4)
    a.bar(px-.19,comp['贡献率(%)'],.38,label='贡献率',color=BLUE);a.bar(px+.19,comp['研究变异(%)'],.38,label='研究变异',color=PALE,edgecolor=BLUE);a.set_xticks(px,comp.index);a.set_ylabel('%');a.set_title('变异分量');a.legend(fontsize=8)
    means=cube.mean(axis=2);ranges=np.ptp(cube,axis=2); rb=ranges.mean(); grand=cube.mean()
    for ax,mat,title in ((b,ranges,'操作员 R 控制图'),(c,means,'操作员 Xbar 控制图')):
        for i,op in enumerate(ops):
            seq=np.arange(p)+i*p;ax.plot(seq,mat[:,i],'o-',color=BLUE,lw=.8,ms=3);ax.axvline(i*p-.5,color='#dbe2e6',lw=.8)
        ax.set_xticks([i*p+(p-1)/2 for i in range(o)],ops);ax.set_title(title);ax.set_ylabel('极差' if ax is b else '均值')
        if r in CONSTANTS:
            a2,d3,d4=CONSTANTS[r];cl,lo,hi=(rb,d3*rb,d4*rb) if ax is b else (grand,grand-a2*rb,grand+a2*rb)
            limits_lines(ax,cl,lo,hi,right_labels=False)
            ax.set_title(f'{title}\nUCL={hi:.5g}   CL={cl:.5g}   LCL={lo:.5g}',fontsize=9)
            for i in range(o):
                seq=np.arange(p)+i*p; mask=(mat[:,i]<lo)|(mat[:,i]>hi);ax.scatter(seq[mask],mat[:,i][mask],color=RED,s=18,zorder=5)
        else: ax.text(.02,.98,'重复数超出控制图常数范围，仅显示观测值',transform=ax.transAxes,va='top',fontsize=8)
    for i in range(p):d.scatter(np.full(o*r,i),cube[i].ravel(),s=13,color=BLUE,alpha=.65)
    d.plot(np.arange(p),cube.mean(axis=(1,2)),'o-',color=RED,ms=3,lw=.8);d.set_xticks(np.arange(p),parts,rotation=30);d.set_title('按零件的测量值');d.set_ylabel('测量值')
    box_style(e,[cube[:,i,:].ravel() for i in range(o)]);e.set_xticks(np.arange(1,o+1),ops);e.plot(np.arange(1,o+1),cube.mean(axis=(0,2)),'o-',color=RED,ms=4,lw=.8);e.set_title('按操作员的测量值');e.set_ylabel('测量值')
    for i,op in enumerate(ops):f.plot(parts,means[:,i],marker='o',lw=1,ms=3,label=op)
    f.tick_params(axis='x',rotation=30);f.legend(fontsize=8);f.set_title('零件 × 操作员交互');f.set_ylabel('平均测量值')
    for ax in axes.ravel():panel(ax)
    fig.suptitle(f'交叉型量具 R&R 分析  |  {p} 零件 × {o} 操作员 × {r} 重复',fontsize=15,fontweight='semibold');return fig

def analyze(mode,path,sheet,out):
    """Read Excel and export PNG/PDF/SVG and machine-readable CSVs."""
    return analyze_frame(mode,pd.read_excel(path,sheet_name=sheet),out)

def analyze_frame(mode,df,out,options=None):
    import plot_options as po
    options=options or {}
    """Analyze the data already loaded by the shared import panel."""
    if mode.startswith('SPC'):
        mode=detect_spc_mode(df)
    if mode not in MODES: raise ValueError('未知分析功能')
    out=Path(out); out.mkdir(parents=True,exist_ok=True); style.apply_global_font()
    tables={}; summary=''
    if mode.startswith('SPC'):
        single='I-MR' in mode; z=imr(df) if single else xbar_r(df); fig,(a,b)=plt.subplots(2,1,figsize=(10,7),layout='constrained');
        fig.suptitle('I-MR 单值控制图' if single else 'Xbar-R 子组控制图（每组 %s 个测量值）'%z['n'],fontsize=15,fontweight='semibold');draw_control(a,z['seq'],z['x'],z['cl'],z['lcl'],z['ucl'],z['flag'],'单值' if single else '子组均值'); seq=z['seq'][1:] if single else z['seq']; draw_control(b,seq,z['r'],z['rcl'],z['rlcl'],z['rucl'],z['rflag'],'移动极差' if single else '子组极差'); b.set_xlabel('生产顺序' if single else '子组');
        tables['过程点']=pd.DataFrame({'顺序' if single else '子组':z['seq'],'数值':z['x'],'超控制限':z['flag']});tables['极差点']=pd.DataFrame({'顺序' if single else '子组':seq,'极差':z['r'],'超控制限':z['rflag']}); tables['控制限']=pd.DataFrame([['I' if single else 'Xbar',z['lcl'],z['cl'],z['ucl'],int(z['flag'].sum())],['MR' if single else 'R',z['rlcl'],z['rcl'],z['rucl'],int(z['rflag'].sum())]],columns=['图','LCL','CL','UCL','超限点数']);label="I-MR 单值控制图" if single else "Xbar-R 子组控制图（每组 %d 个测量值）" % z['n'];summary=f"{label}：上图超限 {z['flag'].sum()} 点，下图超限 {z['rflag'].sum()} 点。仅判定3σ超限；控制限不是规格限。"
    elif mode.startswith('测量'):
        z=grr(df);fig=grr_figure(z);c=z['components'];tables['方差分量']=c;tables['ANOVA']=z['anova'];tables['指标']=pd.DataFrame([{'ndc':z['ndc'],'模型':'平衡交叉ANOVA，始终保留交互项，负方差分量截为0'}]); summary=f"总GRR研究变异 {c.iloc[0]['研究变异(%)']:.2f}%；ndc={z['ndc'] if z['ndc'] is not None else '不可定义'}。保留交互项，不自动简化模型。"
    elif mode=='柏拉图':
        z=pareto(df);fig,(a,tab)=plt.subplots(2,1,figsize=(max(9,min(24,len(z)*1.1)),6.4),gridspec_kw={'height_ratios':[5,1]},layout='constrained');xx=np.arange(len(z));a.bar(xx,z['数量'],width=.82,color=PALE,edgecolor=BLUE);a.set_ylabel('不良次数');a.set_ylim(0,1.05*z['数量'].sum());a.set_xticks(xx,z['不良类型'],rotation=20 if len(z)>8 else 0,ha='center');b=a.twinx();b.plot(xx,z['累计(%)'],'o-',color=BLUE,lw=1.3,ms=4);b.axhline(80,color=LINE,ls=':',lw=.9);b.set_ylim(0,105);b.set_ylabel('累计百分比 (%)');panel(a);a.set_title('不良类型柏拉图',fontsize=14);tab.axis('off');t=tab.table(cellText=[z['数量'].tolist(),[f'{v:.1f}' for v in z['占比(%)']],[f'{v:.1f}' for v in z['累计(%)']]],rowLabels=['数量','百分比','累计 %'],colLabels=z['不良类型'].tolist(),loc='center',cellLoc='center');t.auto_set_font_size(False);t.set_fontsize(8);t.scale(1,1.25)
        for (row,col),cell in t.get_celld().items():cell.set_edgecolor('#c1ced6');cell.set_linewidth(.5);cell.set_facecolor('#e2ebf1' if row==0 or col==-1 else 'white')
        tables['统计']=z;summary=f"不良记录合计 {z['数量'].sum()}；首项 {z.iloc[0]['不良类型']}，占 {z.iloc[0]['占比(%)']:.1f}%。"
    elif mode=='单因素方差分析':
        z=anova_one(df);fig,axes=plt.subplots(3,2,figsize=(11,10),layout='constrained');a,b,*diag=axes.ravel();g=z['groups'];box_style(a,list(g.values()));a.set_xticks(range(1,len(g)+1),list(g));a.set_title('各方案箱线图');a.set_ylabel('测量值');s=z['summary'];m=s['均值'];b.errorbar(range(len(s)),m,yerr=[m-s['95%CI下限'],s['95%CI上限']-m],fmt='o',capsize=5,color=BLUE);b.set_xticks(range(len(s)),s['方案']);b.set_title('各组均值及独立 t 95% 置信区间');panel(b)
        source=clean(df,['方案','测量值']);fit=category(source,'方案').map(dict(zip(s['方案'],s['均值']))).to_numpy();resid=number(source,'测量值')-fit;diagnostic(diag,fit,resid);fig.suptitle(f"单因素方差分析  |  F={z['f']:.4g}  p={z['p']:.3g}",fontsize=15,fontweight='semibold');tables['分组统计']=s;tables['ANOVA']=z['anova'];tables['检验']=pd.DataFrame([{'F':z['f'],'p':z['p'],'Levene p':z['levene_p'],'alpha':.05}]); summary=f"F={z['f']:.5g}，p={z['p']:.5g}，Levene p={z['levene_p']:.5g}。"+('方差齐性存疑，普通ANOVA结论谨慎使用。' if z['levene_p']<.05 else '未发现显著方差不齐（不等于证明齐性）。')+' 仅作总体差异检验，未做事后两两比较。'
    else:
        z=regression(df);fig=plt.figure(figsize=(11,11),layout='constrained');gs=fig.add_gridspec(3,2,height_ratios=[1.5,1,1]);a=fig.add_subplot(gs[0,:]);diag=[fig.add_subplot(gs[i,j]) for i in (1,2) for j in (0,1)];x=z['x'];n=z['n'];xx=np.linspace(x.min(),x.max(),120);yy=z['intercept']+z['slope']*xx;h=1/n+(xx-x.mean())**2/np.sum((x-x.mean())**2);t=stats.t.ppf(.975,n-2);ci=t*z['rmse']*np.sqrt(h);pi=t*z['rmse']*np.sqrt(1+h);a.scatter(x,z['y'],color=BLUE,s=23);a.plot(xx,yy,color=BLUE,label='拟合线');a.fill_between(xx,yy-ci,yy+ci,color=PALE,alpha=.55,label='95% 均值置信区间');a.plot(xx,yy-pi,'--',color=LINE,lw=.9,label='95% 预测区间');a.plot(xx,yy+pi,'--',color=LINE,lw=.9);a.set_title(f"拟合线图  Y = {z['intercept']:.5g} + ({z['slope']:.5g})X   |   S={z['rmse']:.4g}   R²={100*z['r2']:.2f}%");a.set_xlabel('X');a.set_ylabel('Y');a.legend(fontsize=8);panel(a);diagnostic(diag,z['fitted'],z['resid']);tables['拟合统计']=pd.DataFrame([{k:v for k,v in z.items() if np.isscalar(v)}]);tables['拟合数据']=pd.DataFrame({'X':z['x'],'Y':z['y'],'拟合值':z['fitted'],'残差':z['resid']});summary=f"Y = {z['intercept']:.5g} + ({z['slope']:.5g}) X；R²={z['r2']:.5g}；斜率 p={z['p']:.5g}。相关性不代表因果。"
    try:
        if mode.startswith('SPC'):
            key='spc'; panels=[a,b]
            if po.enabled(options,'points') or po.enabled(options,'flag'):
                for ax,s,v,flag in [(a,z['seq'],z['x'],z['flag']),(b,seq,z['r'],z['rflag'])]:
                    po.point_labels(ax,s,v,options,None if po.enabled(options,'points') else flag)
        elif mode.startswith('测量'):
            key='grr'; panels=fig.axes
            if po.enabled(options,'counts'):
                for container in panels[0].containers:
                    panels[0].bar_label(container,fmt=lambda v:po.fmt(v,options)+'%',fontsize=8,padding=2)
            if po.enabled(options,'mean'):
                cube=z['cube']; p,o,_=cube.shape
                po.group_labels(panels[3],range(p),[cube[i].ravel() for i in range(p)],options)
                po.group_labels(panels[4],range(1,o+1),[cube[:,i,:].ravel() for i in range(o)],options)
        elif mode=='柏拉图':
            key='pareto'; panels=[a,b]
            for i,(n,p,cum) in enumerate(zip(z['数量'],z['占比(%)'],z['累计(%)'])):
                tags=[]
                if po.enabled(options,'counts'): tags.append(str(n))
                if po.enabled(options,'percent'): tags.append(po.fmt(p,options)+'%')
                if tags: po.annotate(a,i,n,' / '.join(tags),options,(0,4),ha='center')
                if po.enabled(options,'cumulative'): po.annotate(b,i,cum,po.fmt(cum,options)+'%',options,(0,5),ha='center')
        elif mode=='单因素方差分析':
            key='anova'; panels=[a,b,*diag]
            po.group_labels(a,range(1,len(g)+1),list(g.values()),options)
            if po.enabled(options,'mean'): po.point_labels(b,range(len(s)),m,options)
        else:
            key='regression'; panels=[a,*diag]
            if po.enabled(options,'points'): po.point_labels(a,z['x'],z['y'],options,prefix='实 ',color='#25384c')
            if po.enabled(options,'fitted'): po.point_labels(a,z['x'],z['fitted'],options,prefix='拟 ',color='#a24621',direction=-1)
        # Each panel keeps independent scale settings; categorical x axes cannot be numeric.
        for i,opts in options.get('panels',{}).items():
            i=int(i); _,xn,yn=po.PANELS[key][i]
            po.apply_axes(panels[i],opts,xn,yn)
        fig.patch.set_facecolor('#f4f6f8')
        for ext in ('png','pdf','svg'): fig.savefig(out/f'分析图.{ext}',dpi=170,bbox_inches='tight')
        for name,table in tables.items(): table.to_csv(out/f'{name}.csv',index=False,encoding='utf-8-sig')
        (out/'分析说明.txt').write_text(summary,encoding='utf-8')
    finally: plt.close(fig)
    return out/'分析图.png',summary
