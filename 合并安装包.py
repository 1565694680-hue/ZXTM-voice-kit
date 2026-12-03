"""合并分卷并校验，得到可安装的完整 zip。

把 4 个分卷（ZXTM配音环境.part01～part04）和本脚本放在同一个文件夹，运行：
    python 合并安装包.py

自动完成：按序合并 → 校验整体 SHA-256 → 输出 ZXTM配音规范_自包含安装版_2026-12-02.zip。
校验通过后再运行 python 安装配音.py 完成安装。
"""
import hashlib
import sys
from pathlib import Path

TOTAL_SHA256 = 'aa3f3341db151dde99b7cd498d44e73a6f4d42c2f07b6d3c7e0085a102f31665'
TOTAL_SIZE = 7_532_245_543
OUTPUT = 'ZXTM配音规范_自包含安装版_2026-12-02.zip'


def main():
    here = Path(__file__).resolve().parent
    parts = sorted(here.glob('ZXTM配音环境.part*'))
    assert parts, '当前目录没有找到分卷文件 ZXTM配音环境.part*'
    print(f'找到 {len(parts)} 个分卷，开始合并…')
    h = hashlib.sha256()
    size = 0
    with open(here / OUTPUT, 'wb') as out:
        for part in parts:
            with open(part, 'rb') as src:
                while True:
                    chunk = src.read(16 * 1024 * 1024)
                    if not chunk:
                        break
                    out.write(chunk)
                    h.update(chunk)
                    size += len(chunk)
            print(f'  已合并 {part.name}')
    actual = h.hexdigest()
    if actual != TOTAL_SHA256 or size != TOTAL_SIZE:
        print(f'校验失败：SHA-256 {actual}，大小 {size}（期望 {TOTAL_SIZE}）')
        print('请检查分卷是否下载完整后重试；不要使用校验失败的合并结果。')
        sys.exit(1)
    print(f'校验通过：SHA-256 与 {TOTAL_SHA256[:16]}… 一致，大小一致。')
    print(f'已生成 {here / OUTPUT}')
    print('下一步：python 安装配音.py  完成自动安装。')


if __name__ == '__main__':
    main()
