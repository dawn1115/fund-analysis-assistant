"""
基金分析系统 - 主程序入口
"""
from src.menu import (
    show_holdings, add_holdings, delete_holdings,
    refresh_holdings, analyze_single_fund, analyze_funds,
    clean_old_data
)

def main_menu():
    """主菜单"""
    while True:
        print("\n基金分析系统")
        print("1. 查看持仓")
        print("2. 添加持仓")
        print("3. 删除持仓")
        print("4. 刷新持仓")
        print("5. 分析单个基金")
        print("6. 分析所有基金")
        print("7. 清理旧数据")
        print("8. 退出")
        
        choice = input("请选择操作: ")
        
        if choice == "1":
            show_holdings()
        elif choice == "2":
            add_holdings()
        elif choice == "3":
            delete_holdings()
        elif choice == "4":
            refresh_holdings()
        elif choice == "5":
            analyze_single_fund()
        elif choice == "6":
            analyze_funds()
        elif choice == "7":
            clean_old_data()
        elif choice == "8":
            break
        else:
            print("无效选择，请重新输入")

if __name__ == "__main__":
    main_menu()
