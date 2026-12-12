"""Ma'lumotlarni qayta ishlash moduli (pandas asosida)."""
import pandas as pd


def read_table(path):
    """CSV yoki Excel faylni o'qiydi."""
    if str(path).lower().endswith((".xlsx", ".xls")):
        df = pd.read_excel(path)
    else:
        try:
            df = pd.read_csv(path, sep=None, engine="python", encoding="utf-8-sig")
        except UnicodeDecodeError:
            df = pd.read_csv(path, sep=None, engine="python", encoding="cp1251")
    df.columns = [str(c).strip() for c in df.columns]
    return df


def numeric_columns(df):
    return df.select_dtypes(include="number").columns.tolist()


def summary(df):
    """Jadval bo'yicha umumiy statistika."""
    cols = []
    for c in df.columns:
        s = df[c]
        info = {
            "name": c,
            "dtype": str(s.dtype),
            "missing": int(s.isna().sum()),
            "unique": int(s.nunique()),
            "min": None, "max": None, "mean": None, "median": None, "std": None,
        }
        if pd.api.types.is_numeric_dtype(s) and s.notna().any():
            info.update(
                min=round(float(s.min()), 2), max=round(float(s.max()), 2),
                mean=round(float(s.mean()), 2), median=round(float(s.median()), 2),
                std=round(float(s.std()), 2) if len(s.dropna()) > 1 else 0,
            )
        cols.append(info)
    return {
        "rows": int(len(df)),
        "cols": int(df.shape[1]),
        "missing": int(df.isna().sum().sum()),
        "duplicates": int(df.duplicated().sum()),
        "columns": cols,
    }


def clean(df, drop_duplicates=False, drop_na=False, fill_method="", strip_text=False):
    """Ma'lumotlarni tozalash amallari."""
    df = df.copy()
    if strip_text:
        for c in df.select_dtypes(include="object").columns:
            df[c] = df[c].astype("string").str.strip()
    if fill_method:
        for c in numeric_columns(df):
            if fill_method == "mean":
                df[c] = df[c].fillna(df[c].mean())
            elif fill_method == "median":
                df[c] = df[c].fillna(df[c].median())
            elif fill_method == "zero":
                df[c] = df[c].fillna(0)
    if drop_na:
        df = df.dropna()
    if drop_duplicates:
        df = df.drop_duplicates()
    return df.reset_index(drop=True)


def search_sort(df, q="", sort="", order="asc"):
    """Qidiruv va saralash."""
    if q:
        mask = df.astype(str).apply(
            lambda col: col.str.contains(q, case=False, regex=False)
        ).any(axis=1)
        df = df[mask]
    if sort in df.columns:
        df = df.sort_values(sort, ascending=(order != "desc"), na_position="last")
    return df


FUNCS = {"sum": "Yig'indi", "mean": "O'rtacha", "count": "Soni", "min": "Minimum", "max": "Maksimum"}


def group_agg(df, by, col, func):
    """Guruhlash va agregatsiya (diagramma uchun)."""
    if func not in FUNCS or by not in df.columns:
        raise ValueError("Noto'g'ri parametr")
    if func == "count":
        res = df.groupby(by, dropna=True).size()
    else:
        if col not in numeric_columns(df):
            raise ValueError("Raqamli ustun tanlang")
        res = df.groupby(by, dropna=True)[col].agg(func)
    res = res.round(2).sort_values(ascending=False).head(30)
    return {"labels": [str(i) for i in res.index], "values": [float(v) for v in res.values]}
