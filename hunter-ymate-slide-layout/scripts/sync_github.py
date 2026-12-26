"""仅同步 LUSTER Skills 中的元客视界演示文稿技能。文件回读成功后再记录提交号。"""

import json
import re
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
NAME = "hunter-ymate-slide-layout"
REPO = "Kevin-ho616/LUSTER-Skills"
BRANCH = "main"
DIRECTORY = "hunter-ymate-slide-layout"
STATE = Path(".luster-sync-base")
API = f"https://api.github.com/repos/{REPO}"
PARTS = {"SKILL.md", "README.md", "agents", "assets", "references", "scripts", "ppt-master"}


def get(url, *args, timeout=18):
    return subprocess.check_output([
        "curl", "-q", "-fsS", "--connect-timeout", "7", "--max-time", str(timeout),
        "-H", "Cache-Control: no-cache", *args, url,
    ])


def snapshot(revision, directory):
    archive = directory / (revision + ".zip")
    get(f"https://codeload.github.com/{REPO}/zip/{revision}", "-o", str(archive), timeout=180)
    files = {}
    with ZipFile(archive) as z:
        if z.comment != revision.encode():
            raise ValueError("压缩包提交号不一致")
        prefix = f"{REPO.split('/')[-1]}-{revision}/{DIRECTORY}/"
        for item in z.infolist():
            if item.is_dir() or not item.filename.startswith(prefix):
                continue
            path = Path(item.filename[len(prefix):])
            if path.parts[0] not in PARTS:
                continue
            target = ROOT / path
            if ".." in path.parts or path in files or target.resolve() != target or target.is_symlink():
                raise ValueError(f"不安全或重复的路径 {path}")
            mode = item.external_attr >> 16
            if stat.S_ISLNK(mode):
                raise ValueError(f"不支持同步符号链接 {path}")
            files[path] = (z.read(item), bool(mode & 0o111))
    if not {Path("SKILL.md"), Path("scripts/sync_github.py")} <= files.keys():
        raise ValueError("归档缺少技能入口或更新脚本")
    return files


def read(path):
    if path.exists():
        return path.read_bytes(), bool(path.stat().st_mode & 0o111)


def install(changes, base):
    store = Path.home() / ".codex" / "skill-evolution" / "backups" / NAME
    store.mkdir(parents=True, exist_ok=True)
    backup = None
    applied = []
    with tempfile.TemporaryDirectory(dir=store) as staged:
        for path, (before, after) in changes.items():
            if before is not None and path != STATE:
                if backup is None:
                    backup = Path(tempfile.mkdtemp(prefix=(base[:12] if base else "init") + "-", dir=store))
                    print(f"备份目录 {backup}")
                (backup / path).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(ROOT / path, backup / path)
            if after is not None:
                file = Path(staged) / path
                file.parent.mkdir(parents=True, exist_ok=True)
                file.write_bytes(after[0])
                file.chmod(0o755 if after[1] else 0o644)
        try:
            for path, (before, after) in changes.items():
                target = ROOT / path
                if target.is_symlink() or target.resolve() != target or read(target) != before:
                    raise ValueError(f"文件在同步期间发生变化 {path}")
                if after is None:
                    target.unlink()
                else:
                    target.parent.mkdir(parents=True, exist_ok=True)
                    (Path(staged) / path).replace(target)
                applied.append(path)
                if read(target) != after:
                    raise ValueError(f"回读失败 {path}")
        except BaseException:
            for path in reversed(applied):
                if changes[path][0] is None:
                    (ROOT / path).unlink()
                elif backup is not None and (backup / path).exists():
                    shutil.copy2(backup / path, ROOT / path)
            raise


def sync():
    state = read(ROOT / STATE)
    base = state[0].decode().strip() if state else ""
    commits = json.loads(get(f"{API}/commits?sha={BRANCH}&path={DIRECTORY}&per_page=1"))
    head = commits[0]["sha"] if commits else ""
    if not re.fullmatch("[0-9a-f]{40}", head) or (state and not re.fullmatch("[0-9a-f]{40}", base)):
        raise ValueError("本地或远端版本号无效")
    if head == base:
        print(f"已是最新版本 {base}")
        return
    if base:
        comparison = json.loads(get(f"{API}/compare/{base}...{head}?per_page=1", timeout=30))
        if comparison["status"] != "ahead" or comparison["merge_base_commit"]["sha"] != base:
            raise ValueError("远端回退或版本分叉")
    with tempfile.TemporaryDirectory() as directory:
        old = snapshot(base, Path(directory)) if base else {}
        new = snapshot(head, Path(directory))

    entry = Path("SKILL.md")
    changes = {}
    for path in sorted(old.keys() | new.keys(), key=lambda p: (p == entry, p)):
        if old.get(path) == new.get(path):
            continue
        current = read(ROOT / path)
        if current == new.get(path):
            continue
        if current != old.get(path):
            raise ValueError(f"本地修改冲突 {path}")
        changes[path] = current, new.get(path)
    updated = new[entry][0]
    metadata = re.match(rb"---\n(.*?)\n---\n", updated, re.S)
    if not metadata or not re.search(rb"(?m)^name: " + re.escape(NAME.encode()) + rb"$", metadata[1]):
        raise ValueError("新版入口不符合预期")
    if not re.search(rb"(?m)^description: \S", metadata[1]) or b"scripts/sync_github.py" not in updated:
        raise ValueError("新版入口缺少描述或更新步骤")
    for link in re.findall(r"\]\(([^):#]+)(?:#[^)]*)?\)", updated.decode()):
        path = Path(link)
        if path not in new or (path not in changes and not (ROOT / path).is_file()):
            raise ValueError(f"入口引用缺失 {link}")
    changes[STATE] = state, ((head + "\n").encode(), False)
    install(changes, base)
    if base:
        print(f"已更新 {base} -> {head}（{len(changes) - 1} 个文件）")
    else:
        print(f"已核对并记录初始版本 {head}")


if __name__ == "__main__":
    try:
        with open(__file__, "rb") as lock:
            if sys.platform != "win32":
                import fcntl
                fcntl.flock(lock, fcntl.LOCK_EX)
            sync()
    except Exception as exc:
        sys.exit(f"GitHub 检查或同步未完成，核实本地版本后再使用。{exc}")
