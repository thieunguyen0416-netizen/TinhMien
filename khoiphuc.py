#!/usr/bin/env python3
"""Khôi phục ngoại tuyến Tinh Miên bản 28 từ TXT. Đặt hai tệp cạnh nhau và chạy python3 khoiphuc.py."""
from pathlib import Path, PurePosixPath
import base64
import hashlib
import re
import sys
import tempfile

SOURCE = "TinhMien-ma-nguon-du-235-tep.txt"
DIGEST = "b2ab86bfcd238af5139992d7f2b23c394fc6350f7ecc90bd88d52af1657bf152"
BASE = Path(__file__).resolve().parent

def load_source():
    if len(sys.argv) > 2:
        raise ValueError("Dùng python3 khoiphuc.py hoặc python3 khoiphuc.py ten-tep.txt")
    if len(sys.argv) == 2:
        candidates = [Path(sys.argv[1])]
    else:
        candidates = [BASE / SOURCE] + sorted(BASE.glob("TinhMien-ma-nguon-du-235-tep*.txt"))
    found = False
    for p in candidates:
        if not p.is_file():
            continue
        found = True
        if p.stat().st_size > 5_000_000:
            continue
        data = p.read_bytes()
        if data.startswith(b"\xef\xbb\xbf"):
            data = data[3:]
        # Git hoặc ứng dụng văn bản có thể đổi cách xuống dòng khi sao chép.
        lf = data.replace(b"\r\n", b"\n")
        variants = [data, lf]
        br = b"\n\n[DOC-TRUOC.txt]\n"
        if br in lf:
            a, b = lf.split(br, 1)
            doc, sep, rest = b.partition(b"\n\n[")
            variants.append(a + br + doc.replace(b"\n", b"\r\n") + sep + rest)
        for v in variants:
            if hashlib.sha256(v).hexdigest() == DIGEST:
                return v
    if not found:
        raise ValueError("Đặt " + SOURCE + " cùng thư mục với khoiphuc.py rồi thử lại.")
    raise ValueError("Bản TXT chưa khớp với bản gốc. Hãy dùng bản đủ 235 tệp, chưa chỉnh sửa.")

def decode(text):
    parts = re.split(rb"(?:\A|\n\n)\[([\w./\[\]-]+)\]\n", text)
    if parts[0] or len(parts) != 471:
        raise ValueError("Không đọc được đủ 235 tệp.")
    result = {}
    for name, body in zip(parts[1::2], parts[2::2]):
        path = PurePosixPath(name.decode("ascii"))
        if path.is_absolute() or ".." in path.parts or path in result or ".git" in path.parts:
            raise ValueError("Đường dẫn không hợp lệ.")
        if path.suffix in {".woff2", ".webp", ".png"}:
            body = base64.b64decode(body.replace(b"\n", b""), validate=True)
        result[path] = body
    return result

def main():
    files = decode(load_source())
    target = BASE / "TinhMien"
    index = 1
    while target.exists() or target.is_symlink():
        index += 1
        target = BASE / ("TinhMien-" + str(index))
    with tempfile.TemporaryDirectory(dir=BASE, prefix="tm-") as tmp:
        work = Path(tmp) / "project"
        for relative, data in files.items():
            path = work / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
            if path.suffix == ".sh":
                path.chmod(0o755)
        if any((work / rel).read_bytes() != content for rel, content in files.items()):
            raise ValueError("Không thể kiểm tra đầy đủ tệp đã ghi.")
        if target.exists() or target.is_symlink():
            raise ValueError("Thư mục đích đã tồn tại. Hãy thử lại.")
        work.rename(target)
    print("Đã khôi phục và kiểm tra 235/235 tệp trong thư mục " + target.name + ".")
    print("Mở " + target.name + "/DEPLOY.md để đọc hướng dẫn triển khai.")

if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError) as error:
        sys.exit("Chưa khôi phục được. " + str(error))
