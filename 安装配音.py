"""ZXTM 配音规范一键安装脚本（自包含版，目标机为零基础白纸机）。

把 zip 解压到任意目录后，在本目录运行：
    python 安装配音.py                     # 默认安装到用户目录 ZXTM配音环境
    python 安装配音.py --root D:/ZXTM配音   # 指定安装根目录

脚本自动完成：音色指纹校验 → 安装技能与音色 → 摆放引擎目录（权重已含在包内）→
检查/安装 Python 3.10 与 FFmpeg → 创建 venv 并联网安装依赖 →
改写全部路径配置（无需手工改任何文件）→ 输出验证命令。
仅要求：Windows 系统、可联网（pip 下载依赖约 3–4GB）、磁盘剩余空间 20GB 以上。
"""
import argparse
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

REF_SHA256 = 'c512d36b16b3583ec19b7ebccb843d72deca3b6d692710f573e9ea844b96ca73'
PACKAGE = Path(__file__).resolve().parent
SKILL_SRC = PACKAGE / '技能lxgjainji'
VOICE_SRC = PACKAGE / '常用音色' / 'cea2efe5-98ae-5a04-bb8a-9d44f7e54d46'
ENGINE_SRC = PACKAGE / '引擎'
PYTORCH_INDEX = 'https://download.pytorch.org/whl/cu128'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(cmd, **kw):
    print('  $', ' '.join(str(c) for c in cmd))
    return subprocess.run([str(c) for c in cmd], **kw)


def find_python310():
    """找本机可用的 Python 3.10：py 启动器 → python3.10 → PATH 上的 python。"""
    for candidate in (['py', '-3.10'], ['python3.10'], ['python']):
        try:
            probe = run(candidate + ['-c', 'import sys;print(sys.version_info[:2])'],
                        capture_output=True, text=True)
            if probe.returncode == 0 and '(3, 10)' in probe.stdout:
                return candidate
        except FileNotFoundError:
            continue
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', default=str(Path.home() / 'ZXTM配音环境'), help='安装根目录（引擎与音色都放这里）')
    parser.add_argument('--workspace', default=None, help='常用音色所属工作区目录；默认 <root>/工作区')
    parser.add_argument('--skip-deps', action='store_true', help='跳过 venv 创建与依赖安装（已装好重跑时用）')
    args = parser.parse_args()

    for folder in (SKILL_SRC, VOICE_SRC, ENGINE_SRC):
        assert folder.is_dir(), f'包内缺少目录：{folder}（请完整解压 zip 后再运行）'
    ref = VOICE_SRC / 'reference.wav'
    actual = digest(ref)
    assert actual == REF_SHA256, f'reference.wav 指纹不符，音色可能损坏：{actual}'
    print(f'[1/6] 音色指纹校验通过：{actual[:16]}…')

    root = Path(args.root).resolve()
    workspace = Path(args.workspace).resolve() if args.workspace else root / '工作区'
    engine = root / '引擎运行时'
    venv_dir = engine / '.venv'
    skill_dst = Path.home() / '.codex' / 'skills' / 'lxgjainji'

    if skill_dst.exists():
        backup = skill_dst.with_name('lxgjainji_backup_原已有')
        shutil.copytree(skill_dst, backup, dirs_exist_ok=True)
        print(f'[2/6] 检测到旧技能目录，已备份到 {backup}')
    shutil.copytree(SKILL_SRC, skill_dst, dirs_exist_ok=True)
    print(f'[2/6] 技能已安装：{skill_dst}')

    voice_dst = workspace / '.常用音色' / 'cea2efe5-98ae-5a04-bb8a-9d44f7e54d46'
    shutil.copytree(VOICE_SRC, voice_dst, dirs_exist_ok=True)
    print(f'[3/6] 音色档案已安装：{voice_dst}')

    # 引擎目录结构与原机一致：ENGINE=<engine>，内含 index-tts-2.5.0/ deps/ checkpoints-2.5/，
    # 语音前端依赖按工作脚本约定放在 <engine>同级/gpt-sovits-voice-compare/deps。
    shutil.copytree(ENGINE_SRC / 'index-tts-2.5.0', engine / 'index-tts-2.5.0', dirs_exist_ok=True)
    shutil.copytree(ENGINE_SRC / 'deps', engine / 'deps', dirs_exist_ok=True)
    shutil.copytree(ENGINE_SRC / 'gpt-sovits-voice-compare' / 'deps',
                    engine.parent / 'gpt-sovits-voice-compare' / 'deps', dirs_exist_ok=True)
    shutil.copytree(ENGINE_SRC / 'checkpoints-2.5', engine / 'checkpoints-2.5', dirs_exist_ok=True)
    print(f'[4/6] 引擎已就位：{engine}（约7GB，首次安装此处需数分钟）')

    if not args.skip_deps:
        print('[5/6] 检查 Python 3.10 …')
        py = find_python310()
        if py is None:
            print('  未找到 Python 3.10，尝试用 winget 安装（需要网络）…')
            run(['winget', 'install', '-e', '--id', 'Python.Python.3.10', '--accept-package-agreements',
                 '--accept-source-agreements'])
            py = find_python310()
            assert py, '请手动安装 Python 3.10 后重新运行本脚本（安装时勾选加入 PATH）'
        print('  使用 Python 3.10')
        run(py + ['-m', 'venv', str(venv_dir)], check=True)
        venv_py = venv_dir / 'Scripts' / 'python.exe'
        print('  联网安装依赖（torch CUDA 版约 3–4GB 下载，请耐心等待）…')
        run([str(venv_py), '-m', 'pip', 'install', '--upgrade', 'pip'], check=True)
        run([str(venv_py), '-m', 'pip', 'install', '-r', str(ENGINE_SRC / 'requirements-frozen.txt'),
             '--extra-index-url', PYTORCH_INDEX], check=True)
        wheel = ENGINE_SRC / 'wheels' / 'deepspeed-0.17.1+2ce55057-cp310-cp310-win_amd64.whl'
        if wheel.exists():
            run([str(venv_py), '-m', 'pip', 'install', str(wheel)], check=True)
        print('  依赖安装完成')
    else:
        print('[5/6] 按参数跳过依赖安装')

    # 自动改写全部路径——目标机零手工配置。
    render = skill_dst / 'scripts' / 'voice_render.py'
    text = render.read_text(encoding='utf-8')

    def swap(old, new, label):
        nonlocal text
        assert old in text, f'{label} 原路径串未找到，请手工检查 voice_render.py'
        text = text.replace(old, new)
        print(f'  已改写 {label}')

    swap('LIBRARY = Path("E:/CodexWorkspace/剪辑工作台项目/.常用音色")',
         f'LIBRARY = Path("{(workspace / ".常用音色").as_posix()}")', 'LIBRARY(音色库)')
    swap('ENGINE = Path("E:/CodexWorkspace/视频动效网/.runtime/三版克隆对比")',
         f'ENGINE = Path("{engine.as_posix()}")', 'ENGINE(引擎运行时)')
    swap('PORTABLE = Path("E:/BaiduNetdiskDownload/IndexTTS2/index-tts-windows/index-tts-windows")',
         f'PORTABLE = Path("{engine.as_posix()}")', 'PORTABLE(venv位置)')
    render.write_text(text, encoding='utf-8')

    profile_file = voice_dst / '音色配置.json'
    profile = json.loads(profile_file.read_text(encoding='utf-8'))
    profile['localCheckpoint'] = str(engine / 'checkpoints-2.5')
    profile_file.write_text(json.dumps(profile, ensure_ascii=False, indent=2), encoding='utf-8')
    print('  已改写 音色配置.json localCheckpoint')
    print('[6/6] 路径配置完成')

    print('\n—— 最后检查 FFmpeg ——')
    if shutil.which('ffmpeg') is None:
        print('  本机未安装 FFmpeg，尝试 winget 自动安装…')
        code = run(['winget', 'install', '-e', '--id', 'Gyan.FFmpeg', '--accept-package-agreements',
                    '--accept-source-agreements']).returncode
        if code != 0 or shutil.which('ffmpeg') is None:
            print('  请安装 FFmpeg 并重开终端：winget install Gyan.FFmpeg')
    else:
        print('  FFmpeg 已就绪')

    print('\n—— 验证（逐条运行，全部通过即迁移成功）——')
    vr = skill_dst / 'scripts' / 'voice_render.py'
    print(f'1. python -X utf8 "{vr}" voices')
    print(f'2. python -X utf8 "{vr}" doctor --voice 01')
    print(f'3. python -X utf8 "{vr}" render --project "{workspace}" --voice 01 --text "标准一主四从，即开即用。"')
    print('4. 试听上一步生成的候选，与音色目录里的 定版试听.wav 比对，音色一致即成功。')
    print('\n正式项目必须先读取包内 配音规范_已采用_V1.md，其参数优先于任何默认设置。')


if __name__ == '__main__':
    try:
        main()
    except AssertionError as error:
        print(f'安装中止：{error}')
        sys.exit(1)
