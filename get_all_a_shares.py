import akshare as ak
import pandas as pd
import os

# 获取 A 股所有股票代码和名称
def get_all_a_shares():
    """
    使用 akshare 获取 A 股所有股票代码和名称
    """
    try:
        print("正在获取 A 股所有股票信息，请稍候...")
        # 获取沪深A股列表
        stock_info_df = ak.stock_info_a_code_name()
        
        # 打印前几行查看数据
        print(f"成功获取 {len(stock_info_df)} 只 A 股股票信息！")
        print("-" * 40)
        print(stock_info_df.head(10))
        print("-" * 40)
        
        # 获取当前脚本所在目录
        current_dir = os.path.dirname(os.path.abspath(__file__))
        output_file_csv = os.path.join(current_dir, "a_share_list.csv")
        output_file_md = os.path.join(current_dir, "a_share_list.md")
        
        # 将数据保存到同目录下的 CSV 文件
        stock_info_df.to_csv(output_file_csv, index=False, encoding='utf-8-sig')
        print(f"\n数据已成功保存至纯文本 (CSV): {output_file_csv}")
        
        # 将数据保存到同目录下的 Markdown 文件
        try:
            stock_info_df.to_markdown(output_file_md, index=False)
            print(f"数据已成功保存至 Markdown: {output_file_md}")
        except ImportError:
            print("由于缺少 tabulate 库，正在使用原生方式生成 Markdown 文件...")
            with open(output_file_md, 'w', encoding='utf-8') as f:
                f.write("| 股票代码 | 股票简称 |\n")
                f.write("| :--- | :--- |\n")
                for _, row in stock_info_df.iterrows():
                    f.write(f"| {row['code']} | {row['name']} |\n")
            print(f"数据已成功保存至 Markdown: {output_file_md}")
        
        return stock_info_df
        
    except Exception as e:
        print(f"获取数据失败: {e}")

if __name__ == "__main__":
    get_all_a_shares()
