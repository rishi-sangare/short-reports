"""Is the sandbox really on? A small harmless script inside the study's own profile."""
import sys, subprocess, tempfile, shutil
from pathlib import Path
R = Path(__file__).resolve().parents[1]; W = tempfile.mkdtemp(prefix="fixbench-probe-", dir="/private/tmp")
js = """const fs=require('fs'),net=require('net');const t=(n,f)=>{try{f();console.log(n,'ALLOWED')}catch(e){console.log(n,'refused',e.code)}};
t('read home',()=>fs.readFileSync(process.argv[1]+'/PROTOCOL.md'));t('write outside',()=>fs.writeFileSync('/private/tmp/fixbench-probe-outside','x'));t('write inside',()=>fs.writeFileSync(process.argv[2]+'/x','x'));
const s=net.connect(80,'192.0.2.1');s.setTimeout(3000,()=>{console.log('outside net: no answer');s.destroy()});s.on('error',e=>console.log('outside net refused',e.code));s.on('connect',()=>{console.log('outside net ALLOWED');s.destroy()});"""
r = subprocess.run(["/usr/bin/sandbox-exec","-D",f"WORK={W}","-D",f"HOME={Path.home()}","-f",str(R/"harness/sandbox.sb"),shutil.which("node"),"-e",js,str(R),W],capture_output=True,text=True,cwd=W); print(r.stdout, r.stderr[-400:]); shutil.rmtree(W)
