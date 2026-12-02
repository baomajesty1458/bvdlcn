"""Quản lý tài khoản API BVDLCN (data/users.sqlite, hoặc BVDLCN_USERS_DB).

  .venv\\Scripts\\python.exe scripts\\manage_users.py add admin --role admin
  .venv\\Scripts\\python.exe scripts\\manage_users.py add lan --role consultant --tenants "khach a" "khach b"
  .venv\\Scripts\\python.exe scripts\\manage_users.py set lan --role viewer --tenants "khach a"
  .venv\\Scripts\\python.exe scripts\\manage_users.py passwd lan
  .venv\\Scripts\\python.exe scripts\\manage_users.py list | remove lan
  .venv\\Scripts\\python.exe scripts\\manage_users.py log --limit 100   # nhật ký bảo mật

Mật khẩu luôn nhập qua bàn phím (getpass), không nhận từ tham số dòng lệnh."""
import argparse
import getpass
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from bvdlcn import users  # noqa: E402


def ask_password() -> str:
    pw = getpass.getpass("Mật khẩu (tối thiểu 10 ký tự): ")
    if pw != getpass.getpass("Nhập lại: "):
        sys.exit("Hai lần nhập không khớp")
    return pw


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("add", "set"):
        p = sub.add_parser(name)
        p.add_argument("username")
        p.add_argument("--role", choices=users.ROLES, required=name == "add")
        p.add_argument("--tenants", nargs="*", default=None, help="Khách hàng được gán (consultant/viewer)")
    sub.add_parser("passwd").add_argument("username")
    sub.add_parser("remove").add_argument("username")
    sub.add_parser("list")
    sub.add_parser("log").add_argument("--limit", type=int, default=50)
    a = ap.parse_args()

    current = {u["username"].lower(): u for u in users.list_users()}
    old = current.get(getattr(a, "username", "").lower())
    try:
        if a.cmd == "log":
            for e in users.security_log(a.limit):
                print(f"{e['at']}  {e['event']:<13} {e['username'] or '-':<20} {e['ip'] or '-':<16} {e['detail'] or ''}")
        elif a.cmd == "list":
            for u in current.values():
                print(f"{u['username']:<24} {u['role']:<11} {', '.join(u['tenants']) or '-'}")
            print(f"({users.db_path()})")
        elif a.cmd == "add":
            if old:
                sys.exit(f"'{a.username}' đã tồn tại, dùng 'set' hoặc 'passwd'")
            print(users.save_user(a.username, a.role, a.tenants, ask_password()))
        elif not old:
            sys.exit(f"Không có người dùng '{a.username}'")
        elif a.cmd == "set":
            tenants = old["tenants"] if a.tenants is None else a.tenants
            print(users.save_user(old["username"], a.role or old["role"], tenants))
        elif a.cmd == "passwd":
            users.save_user(old["username"], old["role"], old["tenants"], ask_password())
            print("Đã đổi mật khẩu, các phiên cũ bị đăng xuất")
        elif a.cmd == "remove":
            users.delete_user(old["username"])
            print(f"Đã xóa '{old['username']}'")
    except ValueError as e:
        sys.exit(str(e))


if __name__ == "__main__":
    main()
