"""Durable local job ledger, paged catalog and safe project snapshots."""
import json,sqlite3,zipfile,tempfile,shutil,hashlib,uuid
from pathlib import Path
from datetime import datetime,timezone
from contextlib import closing

def now():return datetime.now(timezone.utc).isoformat(timespec="seconds")

class Queue:
    def __init__(self,reg):
        self.reg=reg;self.db=reg.db
        with self.db:
            self.db.execute("CREATE TABLE IF NOT EXISTS batches(id TEXT PRIMARY KEY, provider TEXT NOT NULL, created TEXT NOT NULL)")
            self.db.execute("CREATE TABLE IF NOT EXISTS jobs(batch TEXT NOT NULL, ordinal INTEGER NOT NULL, sheet TEXT NOT NULL, state TEXT NOT NULL, attempts INTEGER NOT NULL DEFAULT 0, error TEXT, updated TEXT NOT NULL, PRIMARY KEY(batch,ordinal))")
    def create(self,ids,provider):
        if provider not in ("Muse","ComfyUI"):raise ValueError("Invalid provider")
        ids=list(dict.fromkeys(ids))
        if not ids:raise ValueError("Empty batch")
        if any(self.reg.get(i)[0]["status"]!="pending" for i in ids):raise ValueError("Only pending sheets")
        batch=uuid.uuid4().hex
        with self.db:
            self.db.execute("INSERT INTO batches VALUES(?,?,?)",(batch,provider,now()))
            self.db.executemany("INSERT INTO jobs VALUES(?,?,?,'pending',0,NULL,?)",[(batch,n,i,now()) for n,i in enumerate(ids)])
        return batch
    def latest(self):
        return self.db.execute("SELECT * FROM batches ORDER BY rowid DESC LIMIT 1").fetchone()
    def jobs(self,batch):
        return self.db.execute("SELECT * FROM jobs WHERE batch=? ORDER BY ordinal",(batch,)).fetchall()
    def remaining(self,batch):
        return [r["sheet"] for r in self.jobs(batch) if self.reg.get(r["sheet"])[0]["status"]=="pending"]
    def begin(self,batch,sheet):
        if self.reg.get(sheet)[0]["status"]!="pending":return False
        with self.db:
            cur=self.db.execute("UPDATE jobs SET state='running',attempts=attempts+1,error=NULL,updated=? WHERE batch=? AND sheet=? AND state IN ('pending','uncertain','error')",(now(),batch,sheet))
        return bool(cur.rowcount)
    def finish(self,batch,sheet,error=None):
        with self.db:self.db.execute("UPDATE jobs SET state=?,error=?,updated=? WHERE batch=? AND sheet=?",("error" if error else "done",str(error)[:400] if error else None,now(),batch,sheet))
    def reconcile(self):
        # A crash may leave remote generation uncertain. Never send automatically.
        with self.db:
            self.db.execute("UPDATE jobs SET state='done',error=NULL WHERE sheet IN (SELECT id FROM sheets WHERE status!='pending')")
            self.db.execute("UPDATE jobs SET state='uncertain',error='Interrupted; check provider before manual retry' WHERE state='running'")

def catalog_page(reg,query="",status=None,page=0,size=100):
    query=query.strip().lower()
    rows=[]
    for r in reg.rows():
        if status and r["status"]!=status:continue
        spec=json.loads(r["spec"])
        if query not in (r["id"]+" "+r["status"]+" "+" ".join(c["name"] for c in spec["cells"])).lower():continue
        rows.append((r,len(spec["cells"])))
    pages=max(1,(len(rows)+size-1)//size);page=max(0,min(page,pages-1))
    return rows[page*size:(page+1)*size],page,pages,len(rows)

def snapshot(reg,dest):
    """SQLite consistent snapshot plus known local asset files; no credentials or workflow."""
    dest=Path(dest)
    if dest.exists():raise FileExistsError(str(dest))
    if dest.resolve().is_relative_to(reg.root):raise ValueError("Save backup outside workspace")
    with tempfile.TemporaryDirectory() as temp:
        temp=Path(temp);db=temp/"registry.sqlite"
        with closing(sqlite3.connect(db)) as conn:reg.db.backup(conn)
        files={"registry.sqlite":db}
        for name in ("palette.json","items.json","prompt_library.json","game-bible.json","game-bible-draft.json"):
            p=reg.root/name
            if p.is_file() and not p.is_symlink():files[name]=p
        for folder in ("review","characters","references"):
            for p in (reg.root/folder).rglob("*"):
                if p.is_file() and not p.is_symlink() and p.resolve().is_relative_to(reg.root) and p.suffix.lower() in (".png",".json"):
                    files[p.relative_to(reg.root).as_posix()]=p
        manifest={}
        with zipfile.ZipFile(temp/"backup.zip","w",zipfile.ZIP_DEFLATED) as z:
            for name,p in files.items():
                data=p.read_bytes();manifest[name]=hashlib.sha256(data).hexdigest();z.writestr(name,data)
            z.writestr("backup-manifest.json",json.dumps(manifest))
        with dest.open("xb") as out, (temp/"backup.zip").open("rb") as src:shutil.copyfileobj(src,out)
    return len(files)

def restore_snapshot(source,dest):
    """Restore only into a new workspace, checking names, sizes and hashes."""
    dest=Path(dest)
    if dest.exists():raise FileExistsError(str(dest))
    dest.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as temp:
        staged=Path(temp)/"restored";staged.mkdir()
        with zipfile.ZipFile(source) as z:
            names=z.namelist()
            if len(names)!=len(set(names)) or sum(i.file_size for i in z.infolist())>4*1024**3:raise ValueError("Invalid or oversized backup")
            manifest=json.loads(z.read("backup-manifest.json"))
            if set(names)!=set(manifest)|{"backup-manifest.json"} or "registry.sqlite" not in manifest:raise ValueError("Invalid manifest")
            for name,digest in manifest.items():
                parts=name.split("/")
                if any(p in ("",".","..") or "\\" in p or ":" in p for p in parts):raise ValueError("Unsafe backup path")
                if not (name in ("registry.sqlite","palette.json","items.json","prompt_library.json","game-bible.json","game-bible-draft.json") or len(parts)>1 and parts[0] in ("review","characters","references") and Path(name).suffix.lower() in (".png",".json")):raise ValueError("Unexpected backup file")
                data=z.read(name)
                if hashlib.sha256(data).hexdigest()!=digest:raise ValueError("Checksum mismatch")
                target=staged.joinpath(*parts);target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(data)
        with closing(sqlite3.connect(staged/"registry.sqlite")) as conn:
            if conn.execute("PRAGMA integrity_check").fetchone()[0]!="ok":raise ValueError("Corrupt registry")
            conn.execute("SELECT id,spec,status FROM sheets LIMIT 1")
        staged.rename(dest)

from contextlib import contextmanager
@contextmanager
def instance_lock(path):
    """OS releases lock automatically when process exits or crashes."""
    import os
    with open(path,"a+b") as f:
        f.seek(0,2)
        if f.tell()==0:f.write(b"0");f.flush()
        f.seek(0)
        if os.name=="nt":
            import msvcrt
            try:msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
            except OSError as e:raise BlockingIOError("Already open") from e
            try:yield
            finally:f.seek(0);msvcrt.locking(f.fileno(),msvcrt.LK_UNLCK,1)
        else:
            import fcntl
            fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
            try:yield
            finally:fcntl.flock(f,fcntl.LOCK_UN)
