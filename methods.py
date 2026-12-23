DEFAULT_METHOD = "全样本为单一子组（Cpk=Ppk）"
METHODS = {
    DEFAULT_METHOD: "subgroup_total",
    "移动极差 MR（按原始行顺序）": "moving_range",
    "连续差均方根 MSSD": "mssd",
    "单组 c4 修正标准差": "pooled",
}

def __getattr__(key):
    import engine
    return getattr(engine,key)
