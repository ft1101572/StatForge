"""Shared, display-only graph settings for the eight analysis modules."""
import math
import numpy as np
from matplotlib.ticker import MultipleLocator, ScalarFormatter

PANELS={
'box':[('主图',False,True)], 'dot':[('主图',False,True)],
'cap':[('能力直方图',True,False)],
'spc':[('上图：单值 / 子组均值',True,True),('下图：移动极差 / 子组极差',True,True)],
'grr':[('变异分量',False,True),('操作员 R 控制图',False,True),('操作员 Xbar 控制图',False,True),('按零件的测量值',False,True),('按操作员的测量值',False,True),('零件 × 操作员交互',False,True)],
'pareto':[('不良次数（左轴）',False,True),('累计百分比（右轴）',False,True)],
'anova':[('各方案箱线图',False,True),('均值及置信区间',False,True),('正态概率图',True,True),('残差 vs 拟合值',True,True),('残差直方图',True,True),('残差 vs 顺序',True,True)],
'regression':[('拟合线图',True,True),('正态概率图',True,True),('残差 vs 拟合值',True,True),('残差直方图',True,True),('残差 vs 顺序',True,True)]}
LABELS={
'box':[('mean','均值'),('median','中位数'),('q1','Q1'),('q3','Q3'),('outliers','异常值')],
'dot':[('mean','均值'),('median','中位数'),('points','各测量值')],
'cap':[('mean','均值线及数值'),('median','中位数线及数值'),('counts','柱频数')],
'spc':[('points','各过程点数值'),('flag','超限点数值')],
'grr':[('counts','变异分量百分比'),('mean','各零件 / 操作员均值')],
'pareto':[('counts','不良数量'),('percent','各项占比 (%)'),('cumulative','累计占比 (%)')],
'anova':[('mean','各组均值'),('median','各组中位数')],
'regression':[('points','实测 Y 数值'),('fitted','拟合 Y 数值')]}
FIELDS=('xmin','xmax','xstep','ymin','ymax','ystep','xlabel','ylabel')
def validate(opt):
    for axis in ('x','y'):
        lo,hi,step=(opt.get(axis+k) for k in ('min','max','step'))
        if any(v is not None and not math.isfinite(v) for v in (lo,hi,step)): raise ValueError('坐标参数必须是有限数字。')
        if lo is not None and hi is not None and lo>=hi: raise ValueError('坐标最小值必须小于最大值。')
        if step is not None and step<=0: raise ValueError('刻度间隔必须大于零。')
        if lo is not None and hi is not None and step is not None and (hi-lo)/step>80: raise ValueError('刻度过密：最多约 80 个主刻度。')
def bounds(opt,axis,lo,hi):
    a=opt.get(axis+'min'); b=opt.get(axis+'max'); step=opt.get(axis+'step')
    lo=lo if a is None else a; hi=hi if b is None else b
    if not lo<hi or not math.isfinite(hi-lo): raise ValueError('坐标范围无效，请同时检查最小值与最大值。')
    if step is not None and (hi-lo)/step>80: raise ValueError('刻度过密：最多约 80 个主刻度。')
    return lo,hi
def mark_crop(ax):
    ax.text(.99,.97,'自定义范围：部分数据或参考线未显示',transform=ax.transAxes,ha='right',va='top',fontsize=8,color='#a34218',bbox={'facecolor':'white','alpha':.85,'edgecolor':'none'},zorder=20)
def apply_axes(ax,opt,x_numeric=True,y_numeric=True):
    opt=opt or {}; validate(opt)
    for axis,allowed in [('x',x_numeric),('y',y_numeric)]:
        if not allowed: continue
        get=getattr(ax,'get_'+axis+'lim'); setlim=getattr(ax,'set_'+axis+'lim')
        lo,hi=get(); a,b=bounds(opt,axis,lo,hi)
        if opt.get(axis+'min') is not None or opt.get(axis+'max') is not None:
            if a>lo or b<hi: mark_crop(ax)
            setlim(a,b)
        step=opt.get(axis+'step')
        if step is not None:
            obj=getattr(ax,axis+'axis'); obj.set_major_locator(MultipleLocator(step)); obj.set_major_formatter(ScalarFormatter(useOffset=False))
    for axis in ('x','y'):
        if opt.get(axis+'label'): getattr(ax,'set_'+axis+'label')(opt[axis+'label'])
def fmt(v,opt):
    return f"{v:.{int(opt.get('decimals',3))}f}"
def enabled(opt,key): return key in (opt or {}).get('labels',())
def annotate(ax,x,y,value,opt,offset=(4,5),color='#25384c',ha='left'):
    ax.annotate(value,(x,y),xytext=offset,textcoords='offset points',ha=ha,fontsize=8,color=color,annotation_clip=True,clip_on=True,zorder=12)
def group_labels(ax,positions,values,opt):
    opt=opt or {}
    for x,v in zip(positions,values):
        q1,med,q3=np.percentile(v,[25,50,75]); mean=np.mean(v)
        if enabled(opt,'mean'):
            ax.scatter([x],[mean],marker='D',s=22,color='#a24621',zorder=8)
            annotate(ax,x,mean,'均 '+fmt(mean,opt),opt,(-6,5),'#a24621','right')
        for key,tag,y,offset in [('median','中',med,(6,2)),('q1','Q1',q1,(6,-10)),('q3','Q3',q3,(6,5))]:
            if enabled(opt,key):
                if key=='median': ax.scatter([x],[y],marker='_',s=70,color='#1b536d',zorder=8)
                annotate(ax,x,y,tag+' '+fmt(y,opt),opt,offset)
        if enabled(opt,'outliers'):
            out=v[(v<q1-1.5*(q3-q1))|(v>q3+1.5*(q3-q1))]
            for y in np.unique(out): annotate(ax,x,y,fmt(y,opt),opt)
        if enabled(opt,'points'): point_labels(ax,np.full(len(v),x),v,opt)
def point_labels(ax,x,y,opt,mask=None,prefix='',color='#25384c',direction=1):
    if mask is not None: x=np.asarray(x)[mask]; y=np.asarray(y)[mask]
    if len(y)>60: raise ValueError('数值标签超过60点，图面可能拥挤；请取消逐点标签或缩小数据范围。')
    for i,(a,b) in enumerate(zip(x,y)): annotate(ax,a,b,prefix+fmt(b,opt),opt,(4,direction*(6 if i%2==0 else 12)),color)
def capability_bounds(ax,opt,lo,hi,data,lsl,usl):
    opt=opt or {}; validate(opt); a,b=bounds(opt,'x',lo,hi)
    required=[float(np.min(data)),float(np.max(data))]+[s for s in (lsl,usl) if s is not None]
    if a>min(required) or b<max(required): mark_crop(ax)
    return a,b
def capability_labels(ax,results,centers,counts,opt):
    opt=opt or {}
    for key,tag,v,c,ha in [('mean','均值',results['mean'],'#a24621','right'),('median','中位数',np.median(results['data']),'#216379','left')]:
        if enabled(opt,key):
            ax.axvline(v,color=c,ls=':',lw=1.2,zorder=7)
            ax.annotate(tag+' '+fmt(v,opt),(v,.94),xycoords=('data','axes fraction'),xytext=(-4 if ha=='right' else 4,0),textcoords='offset points',ha=ha,va='top',fontsize=8,color=c,annotation_clip=True,clip_on=True)
    if enabled(opt,'counts'):
        for x,y in zip(centers,counts):
            if y: annotate(ax,x,y,str(y),opt,(0,3),ha='center')
    if opt.get('xlabel'): ax.set_xlabel(opt['xlabel'],fontsize=9)
