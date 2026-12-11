"""Build once or package an existing matching Dawn; never publishes or commits."""
import argparse, gzip, hashlib, json, os, platform, re, shutil, subprocess, tarfile, tempfile
from pathlib import Path
REVISION='874000768be3a2846d116820bd436e6fbce60bdc'
RELEASE='dwarfengine-dawn-87400076-v2'
ROOT=Path(__file__).resolve().parents[1]
def digest(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
 return h.hexdigest()
def archive(source, output):
 with output.open('wb') as raw, gzip.GzipFile(filename='',mode='wb',fileobj=raw,mtime=0) as compressed, tarfile.open(fileobj=compressed,mode='w') as tar:
  for p in sorted(source.rglob('*')):
   if p.is_symlink():raise RuntimeError('Package must contain real files: '+str(p))
   if p.is_file():
    info=tar.gettarinfo(str(p),str(p.relative_to(source)));info.uid=info.gid=0;info.uname=info.gname='';info.mtime=0;info.mode=0o644
    with p.open('rb') as f:tar.addfile(info,f)
def cache(path):
 result={}
 for line in path.read_text().splitlines():
  m=re.match(r'([^#/:][^:]*):[^=]+=(.*)',line)
  if m:result[m[1]]=m[2]
 return result
def run(args):
 print('COMMAND',*[str(x) for x in args],flush=True);subprocess.run([str(x) for x in args],check=True)
def compiler_info(build):
 matches=list((build/'CMakeFiles').glob('*/CMakeCXXCompiler.cmake'))
 if len(matches)!=1:raise RuntimeError('Expected one configured compiler description')
 text=matches[0].read_text();result={}
 for k in ['CMAKE_CXX_COMPILER_ID','CMAKE_CXX_COMPILER_VERSION','CMAKE_CXX_COMPILER_ARCHITECTURE_ID']:
  m=re.search(r'set\('+k+r' "?([^"\)]+)',text)
  result[k]=m[1] if m else ''
 return result
p=argparse.ArgumentParser();p.add_argument('--build',type=Path);p.add_argument('--source',type=Path);p.add_argument('--from-engine-build',type=Path);p.add_argument('--configuration',choices=['Release','Debug'],default='Release');p.add_argument('--output',type=Path,required=True);p.add_argument('--jobs',type=int,default=2);p.add_argument('--architecture',choices=['x86_64','arm64']);p.add_argument('--catalog',type=Path);p.add_argument('--distribution-only',action='store_true');a=p.parse_args()
out=a.output.resolve();out.mkdir(parents=True,exist_ok=True)
if a.distribution_only:
 with tempfile.TemporaryDirectory(prefix='dawn-wrapper-') as temp:
  stage=Path(temp)
  for name in ['CMakeLists.txt','LICENSE.txt','README.md','README-DwarfEngine.md','cmake','dawn','emdawnwebgpu','emscripten','wgpu-native','tools']:
   src=ROOT/name
   if src.is_dir():shutil.copytree(src,stage/name,ignore=shutil.ignore_patterns('__pycache__'))
   else:shutil.copyfile(src,stage/name)
  dest=out/'DwarfEngine-WebGPU-distribution-v2.tar.gz';archive(stage,dest)
 print(json.dumps({'archive':str(dest),'sha256':digest(dest)},indent=2));raise SystemExit(0)
if a.jobs<1:raise SystemExit('--jobs must be positive')
if a.from_engine_build:
 build=a.from_engine_build.resolve();c=cache(build/'CMakeCache.txt')
 if c.get('DWARFENGINE_CONFIGURED_DAWN_REVISION')!=REVISION:raise SystemExit('Existing engine build uses another Dawn revision')
 source=Path(c.get('FETCHCONTENT_SOURCE_DIR_DWARFENGINE_DAWN') or build/'_deps/dwarfengine_dawn-src')
 dawn_build=build/'_deps/dwarfengine_dawn-build';origin='existing engine build; no recompilation'
else:
 if not a.build:raise SystemExit('--build or --from-engine-build is required')
 build=a.build.resolve();args=['cmake','-S',ROOT/'tools/build','-B',build,'-DCMAKE_BUILD_TYPE='+a.configuration]
 if a.source:args+=['-DFETCHCONTENT_SOURCE_DIR_DAWN='+str(a.source.resolve()),'-DDAWN_FETCH_DEPENDENCIES=OFF']
 if platform.system()=='Windows':args+=['-A','x64']
 if platform.system()=='Darwin' and a.architecture:args+=['-DCMAKE_OSX_ARCHITECTURES='+a.architecture]
 run(args);run(['cmake','--build',build,'--config',a.configuration,'--target','webgpu_dawn','--parallel',a.jobs]);c=cache(build/'CMakeCache.txt');source=Path(c['DAWN_SRC_DIR']).parent;dawn_build=build/'_deps/dawn-build';origin='standalone pinned source build'
info=compiler_info(build);system=platform.system();arch=a.architecture or platform.machine();arch={'AMD64':'x86_64','aarch64':'arm64'}.get(arch,arch)
if system=='Linux' and arch!={'aarch64':'arm64'}.get(platform.machine(),platform.machine()):raise SystemExit('Linux package architecture must match the native host')
if system=='Windows' and arch!='x86_64':raise SystemExit('Only Windows x64 is described')
if system not in ['Linux','Windows','Darwin'] or arch not in ['x86_64','arm64']:raise SystemExit('Unsupported target')
config=c.get('CMAKE_BUILD_TYPE') or a.configuration
if config!=a.configuration:raise SystemExit('Build/configuration mismatch')
if c.get('DAWN_BUILD_MONOLITHIC_LIBRARY')!='SHARED':raise SystemExit('A monolithic SHARED Dawn build is required')
key=f'{system}-{arch}-{info["CMAKE_CXX_COMPILER_ID"]}-{info["CMAKE_CXX_COMPILER_VERSION"]}-{config}'
filename=f'Dawn-{REVISION[:8]}-{key}.tar.gz';dest=out/filename
if dest.exists():raise SystemExit('Refusing to overwrite an existing archive; use a new output directory')
libname={'Linux':'libwebgpu_dawn.so','Darwin':'libwebgpu_dawn.dylib','Windows':'webgpu_dawn.dll'}[system]
libs=[x for x in dawn_build.rglob(libname) if x.is_file()]
if len(libs)!=1:raise SystemExit('Expected exactly one '+libname+' in '+str(dawn_build))
with tempfile.TemporaryDirectory(prefix='dawn-package-',dir=out) as temp:
 stage=Path(temp);shutil.copytree(source/'include',stage/'include');shutil.copytree(dawn_build/'gen/include',stage/'include',dirs_exist_ok=True)
 library=('bin/' if system=='Windows' else 'lib/')+libname;(stage/library).parent.mkdir(parents=True);shutil.copyfile(libs[0],stage/library);import_library='';runtime=[]
 if system=='Windows':
  imports=list(dawn_build.rglob('webgpu_dawn.lib'))
  if len(imports)!=1:raise RuntimeError('Matching import library required')
  import_library='lib/webgpu_dawn.lib';(stage/'lib').mkdir(exist_ok=True);shutil.copyfile(imports[0],stage/import_library)
  for name in ['dxcompiler.dll','dxil.dll','d3dcompiler_47.dll']:
   candidates=list(build.rglob(name))
   if not candidates and name!='dxil.dll':raise RuntimeError('Missing Windows runtime closure: '+name)
   if candidates:
    hashes={digest(x) for x in candidates}
    if len(hashes)!=1:raise RuntimeError('Ambiguous Windows runtime: '+name)
    shutil.copyfile(candidates[0],stage/'bin'/name);runtime.append('bin/'+name)
 # Retain notices from the pinned source/dependency tree, including transitive components.
 notices=stage/'notices';notices.mkdir();shutil.copyfile(source/'LICENSE',stage/'DAWN-LICENSE')
 for file in sorted(source.rglob('*')):
  if file.is_file() and (file.name.upper().startswith(('LICENSE','COPYING','NOTICE','COPYRIGHT'))):
   rel=file.relative_to(source);target=notices/rel;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(file,target)
 generated=(dawn_build/'gen/include/dawn/dawn_version.h').read_text();byte_values=re.findall(r'0x([0-9a-fA-F]{2})',generated);version=''.join(byte_values)
 manifest={'schema':1,'revision':REVISION,'key':key,'system':system,'architecture':arch,'configuration':config,'compiler':info,'origin':origin,'generated_dawn_version':version,'library':library,'import_library':import_library,'runtime_files':runtime,'backends':{'x11':c.get('DAWN_USE_X11')=='ON','wayland':c.get('DAWN_USE_WAYLAND')=='ON','vulkan':c.get('DAWN_ENABLE_VULKAN')=='ON','metal':c.get('DAWN_ENABLE_METAL')=='ON','d3d12':c.get('DAWN_ENABLE_D3D12')=='ON'},'qualification':'Candidate dependency package; device capability and OS execution require actual tests','files':{str(x.relative_to(stage)).replace('\\','/'):digest(x) for x in sorted(stage.rglob('*')) if x.is_file()}}
 (stage/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');archive(stage,dest);shutil.copyfile(stage/'manifest.json',out/(filename+'.manifest.json'))
entry={'key':key,'archive':filename,'sha256':digest(dest)};(out/(filename+'.entry.json')).write_text(json.dumps(entry,indent=2)+'\n')
if a.catalog:
 catalog=json.loads(a.catalog.read_text());catalog['packages']=[x for x in catalog['packages'] if x['key']!=key]+[entry];catalog['packages'].sort(key=lambda x:x['key']);a.catalog.write_text(json.dumps(catalog,indent=2)+'\n')
print(json.dumps(entry,indent=2))
