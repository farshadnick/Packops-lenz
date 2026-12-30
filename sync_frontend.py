"""Install immutable approved course files only; keep auth layer, sessions and old source."""
import argparse
import hashlib
import shutil
import tempfile
import time
from pathlib import Path
parser=argparse.ArgumentParser()
parser.add_argument("source",type=Path)
parser.add_argument("--version",default="approved-course-build")
args=parser.parse_args()
src=args.source.resolve()
dst=Path(__file__).parent.resolve()
mapping={"app.py":"course_app.py","bank.json":"bank.json","lessons.json":"lessons.json","static":"static"}
if src==dst or dst in src.parents or src in dst.parents:
    raise SystemExit("Source must be a separate approved course project")
for original in mapping:
    source=src/original
    if not source.exists() or source.is_symlink():
        raise SystemExit(f"Missing/invalid {original}")
for filename in ("learn.html","learn.js","learn.css","learn-scenes.json"):
    if not (src/"static"/filename).is_file():
        raise SystemExit(f"Missing static/{filename}")
if any(p.is_symlink() for p in (src/"static").rglob("*")):
    raise SystemExit("Static tree must not contain symlinks")
backup=dst/f"frontend-backup-{time.strftime('%Y%m%d-%H%M%S')}"
if backup.exists():
    raise SystemExit("Backup already exists; retry after verifying it")
with tempfile.TemporaryDirectory(prefix=".frontend-stage-",dir=dst) as temp:
    stage=Path(temp)
    for original,target in mapping.items():
        source=src/original
        if source.is_dir():shutil.copytree(source,stage/target)
        elif target=="course_app.py":
            # Never package a runnable unauthenticated entrypoint.
            code=source.read_text()
            guard='if __name__=="__main__":\n'
            if guard not in code:
                raise SystemExit("Course server entrypoint changed; audit before importing")
            code=code.rsplit(guard,1)[0]+guard+'    raise SystemExit("Protected deployment: run auth_app.py or Docker Compose, not course_app.py.")\n'
            (stage/target).write_text(code)
        else:shutil.copy2(source,stage/target)
    files=[stage/v for v in ("course_app.py","bank.json","lessons.json")]+sorted((stage/"static").rglob("*"))
    lines=[]
    for f in files:
        if f.is_file():
            lines.append(f"{hashlib.sha256(f.read_bytes()).hexdigest()}  {f.relative_to(stage).as_posix()}")
    (stage/"FRONTEND_SHA256SUMS.txt").write_text("\n".join(lines)+"\n")
    (stage/"FRONTEND_VERSION.txt").write_text(args.version+"\n")
    targets=list(mapping.values())+["FRONTEND_SHA256SUMS.txt","FRONTEND_VERSION.txt"]
    backup.mkdir(mode=0o700)
    moved=[];installed=[]
    try:
        for target in targets:
            old=dst/target
            if old.exists():old.rename(backup/target);moved.append(target)
        for target in targets:
            (stage/target).rename(dst/target);installed.append(target)
    except BaseException:
        for target in reversed(installed):
            (dst/target).rename(stage/target)
        for target in reversed(moved):
            (backup/target).rename(dst/target)
        raise
print(f"Installed {args.version} with {len(lines)} hashed files. Backup: {backup.name}")
print("Run tests and build before release. auth_app.py, plugin and SQLite volume unchanged.")
