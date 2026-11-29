# -*- coding: utf-8 -*-
"""
从 Excel 批量注册用户账号
支持自动识别表头：只要包含"姓名/用户名"和"密码"列就行
用法：py register_from_excel.py 登录信息.xlsx
"""
import sys
import os

def read_excel_raw(file_path: str) -> list[list]:
    """读取 Excel 全部原始行（不依赖表头）"""
    try:
        import openpyxl
    except ImportError:
        print("❌ 请先安装 openpyxl：py -m pip install openpyxl")
        sys.exit(1)

    wb = openpyxl.load_workbook(file_path, read_only=True, data_only=True)
    ws = wb.active
    rows = list(ws.iter_rows(values_only=True))
    wb.close()
    return rows

def is_valid_person_row(row: list) -> bool:
    """判断是不是一个有效的人员行（跳过分类行和空行）
    规则：列0（姓名）有值，且列1（工号）是6位以上数字
    """
    if not row or len(row) < 2:
        return False
    name = row[0]
    emp_id = row[1]
    # 姓名不能为空，且不能是"管理员"/"学生"这种分类词
    if not name or str(name).strip() == "":
        return False
    if str(name).strip() in ("管理员", "学生"):
        return False
    # 工号要像数字
    if emp_id is None or str(emp_id).strip() == "":
        return False
    try:
        int(str(emp_id).strip())
        return True
    except ValueError:
        return False

def main():
    if len(sys.argv) < 2:
        print("用法: py register_from_excel.py <excel文件路径>")
        print(f"示例: py register_from_excel.py 登录信息.xlsx")
        sys.exit(1)

    file_path = sys.argv[1]
    if not os.path.exists(file_path):
        print(f"❌ 文件不存在: {file_path}")
        sys.exit(1)

    print(f"📖 读取 Excel: {file_path}")
    print(f"📋 Excel 格式：列0=姓名, 列1=工号(当密码), 角色=user")
    print(f"   （前两行分类标识会自动跳过）")

    rows = read_excel_raw(file_path)
    import database
    database.init_db()  # 确保 SQLite 表已创建

    ok_count, fail_count = 0, 0
    for row in rows:
        if not is_valid_person_row(row):
            continue
        username = str(row[0]).strip()
        password = str(row[1]).strip()  # 工号当密码
        ok = database.create_user(username, password, "user")
        if ok:
            ok_count += 1
            print(f"  ✅ 创建: {username} / 密码: {password}")
        else:
            fail_count += 1
            print(f"  ❌ 重复或失败: {username}")

    print(f"\n📊 完成：成功 {ok_count} 条，失败 {fail_count} 条")
    print(f"💡 默认管理员仍为: admin / admin123")

if __name__ == "__main__":
    main()