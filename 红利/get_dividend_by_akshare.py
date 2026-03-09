#!/usr/bin/env python3
"""
使用 AKShare 拉取中国神华(601088)近 10 年派息情况。

运行前请先安装依赖:
    pip install akshare pandas

运行示例:
    python akshare_dividend_601088.py
    python akshare_dividend_601088.py --code 601088 --years 5
    python akshare_dividend_601088.py --csv 601088_dividend_10y.csv
    python akshare_dividend_601088.py --md 601088_dividend_10y.md
"""

from __future__ import annotations

import argparse
from datetime import datetime
from pathlib import Path
from typing import Optional

import pandas as pd
import akshare as ak


# 获取分红数据
def _load_raw_dividend_df(code: str) -> pd.DataFrame:
    """
    使用 AKShare stock_fhps_detail_em 接口获取个股分红送配明细。
    东方财富网-数据中心-分红送配-分红送配详情，按股票代码查询。
    """

    if not hasattr(ak, "stock_fhps_detail_em"):
        raise RuntimeError(
            f"当前 AKShare 版本无 stock_fhps_detail_em 接口，"
            "请升级: pip install -U akshare"
        )

    # 使用 stock_fhps_detail_em 接口获取分红数据
    df = ak.stock_fhps_detail_em(symbol=code)
    if not isinstance(df, pd.DataFrame) or df.empty:
        raise RuntimeError(f"未能通过 AKShare 获取 {code} 分红数据。")
    return df.copy()


def _pick_date_column(df: pd.DataFrame) -> Optional[str]:
    """
    自动识别可用于时间筛选的列。
    """
    preferred = [
        "除权除息日",
        "股权登记日",
        "实施公告日",
        "公告日期",
        "报告期",
        "分红年度",
    ]
    for col in preferred:
        if col in df.columns:
            return col
    for col in df.columns:
        if "日" in col or "日期" in col or "年度" in col:
            return col
    return None

# 获取近 N 年派息数据
def get_dividend_last(code: str, years: int) -> pd.DataFrame:
    if not code:
        import sys
        sys.exit("股票代码为空，退出脚本")
    # 获取原始分红数据
    df = _load_raw_dividend_df(code=code)

    # 选择日期列
    date_col = _pick_date_column(df)
    if not date_col:
        raise RuntimeError(f"无法识别日期列，可用字段: {list(df.columns)}")

    work = df.copy()
    work[date_col] = pd.to_datetime(work[date_col], errors="coerce")
    work = work.dropna(subset=[date_col])

    cutoff = pd.Timestamp(datetime.today().date()) - pd.DateOffset(years=years)
    work = work[work[date_col] >= cutoff].sort_values(by=date_col, ascending=False)

    # 常见分红信息字段，按存在性选择展示
    # 兼容 stock_fhps_em / stock_fhps_detail_em 等不同接口的列名
    preferred_cols = [
        "代码",
        "名称",
        "分红年度",
        "报告期",
        "方案说明",
        "派息",
        "每股派息",
        "股息率",
        "税前分红率",
        "除权除息日",
        "股权登记日",
        "实施公告日",
        "公告日期",
        # stock_fhps_detail_em 实际返回的列名
        "现金分红-现金分红比例",
        "现金分红-现金分红比例描述",
        "现金分红-股息率",
        "送转股份-送转总比例",
        "送转股份-送股比例",
        "送转股份-转股比例",
        "每股收益",
        "每股净资产",
        "预案公告日",
        "最新公告日期",
        "业绩披露日期",
        "方案进度",
    ]
    keep = [c for c in preferred_cols if c in work.columns]
    if date_col not in keep:
        keep.append(date_col)

    out = work[keep].copy()
    out = out.reset_index(drop=True)

    # 股息率 用 % 表示，每股净资产 保留 2 位小数
    def _fmt_two_decimals(v):
        if pd.isna(v):
            return v
        try:
            return f"{float(v):.2f}"
        except (TypeError, ValueError):
            return v

    def _fmt_pct(v):
        if pd.isna(v):
            return v
        try:
            return f"{float(v):.2f}%"
        except (TypeError, ValueError):
            return v

    def _fmt_dividend_yield(v):
        """AKShare 股息率为小数形式(0.05=5%)，需乘100后显示"""
        if pd.isna(v):
            return v
        try:
            x = float(v)
            # 若值在 (0, 1] 区间，视为小数形式，乘100转为百分比
            if 0 < x <= 1:
                x = x * 100
            return f"{x:.2f}%"
        except (TypeError, ValueError):
            return v

    for col in ["股息率", "现金分红-股息率"]:
        if col in out.columns:
            out[col] = out[col].apply(_fmt_dividend_yield)
    for col in ["每股净资产"]:
        if col in out.columns:
            out[col] = out[col].apply(_fmt_two_decimals)

    return out


def _df_to_markdown(df: pd.DataFrame) -> str:
    """将 DataFrame 转为 Markdown 表格。"""
    headers = "| " + " | ".join(str(c) for c in df.columns) + " |"
    separator = "| " + " | ".join("---" for _ in df.columns) + " |"
    rows = []
    for _, row in df.iterrows():
        rows.append("| " + " | ".join(str(v) if pd.notna(v) else "" for v in row) + " |")
    return "\n".join([headers, separator] + rows)


# 默认输出目录：脚本所在目录下的 output 子目录
_DEFAULT_OUTPUT_DIR = Path(__file__).parent / "output"


def main() -> None:
    parser = argparse.ArgumentParser(description="拉取股票近 N 年派息数据")
    parser.add_argument("--code", default="", help="股票代码，不能为空")
    parser.add_argument("--years", type=int, default=10, help="获取近 N 年数据，默认 10")
    parser.add_argument(
        "--csv",
        default=None,
        nargs="?",
        const="",
        help="导出 CSV 路径；不指定路径时默认输出到 output/${股票代码}_分红配送.csv",
    )
    parser.add_argument(
        "--md",
        default=None,
        nargs="?",
        const="",
        help="导出 Markdown 路径；不指定路径时默认输出到 output/${股票代码}_分红配送.md",
    )
    args = parser.parse_args()

    result = get_dividend_last(code=args.code, years=args.years)

    md_content = _df_to_markdown(result)
    print(f"\n## {args.code} 近{args.years}年派息记录（共 {len(result)} 条）\n")
    print(md_content)

    if args.csv is not None:
        csv_path = Path(args.csv) if args.csv else _DEFAULT_OUTPUT_DIR / f"{args.code}_分红配送.csv"
        csv_path.parent.mkdir(parents=True, exist_ok=True)
        result.to_csv(csv_path, index=False, encoding="utf-8-sig")
        print(f"\n已导出 CSV 到: {csv_path}")

    if args.md is not None:
        md_path = Path(args.md) if args.md else _DEFAULT_OUTPUT_DIR / f"{args.code}_分红配送.md"
        md_path.parent.mkdir(parents=True, exist_ok=True)
        full_md = f"# {args.code} 近{args.years}年派息记录（共 {len(result)} 条）\n\n{md_content}\n"
        md_path.write_text(full_md, encoding="utf-8")
        print(f"已导出 Markdown 到: {md_path}")


if __name__ == "__main__":
    main()
