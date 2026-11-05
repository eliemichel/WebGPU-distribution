"""Compile/run a native C++ API consumer from an extracted candidate (no Dawn build)."""
import argparse,json,subprocess,tarfile,tempfile
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--artifacts',type=Path,required=True);a=p.parse_args();root=Path(__file__).resolve().parents[1]
for entry in a.artifacts.glob('*.entry.json'):
 info=json.loads(entry.read_text())
 with tempfile.TemporaryDirectory(prefix='dawn-consumer-') as temp:
  work=Path(temp);package=work/'package';package.mkdir()
  with tarfile.open(a.artifacts/info['archive']) as tar:tar.extractall(package,filter='data')
  manifest=json.loads((package/'manifest.json').read_text());source=work/'src';source.mkdir()
  (source/'main.cpp').write_text('#include <dawn/native/DawnNative.h>\nint main(){ dawn::native::Instance instance; return instance.Get()?0:1; }\n')
  (source/'CMakeLists.txt').write_text('cmake_minimum_required(VERSION 3.24)\nproject(DawnConsumer LANGUAGES CXX)\nset(CMAKE_CXX_STANDARD 20)\ninclude("'+(root/'cmake/DwarfEngineDawn.cmake').as_posix()+'")\nadd_executable(consumer main.cpp)\ntarget_link_libraries(consumer PRIVATE webgpu)\ntarget_copy_webgpu_binaries(consumer)\n')
  build=work/'build';config=manifest['configuration'];command=['cmake','-S',str(source),'-B',str(build),'-DCMAKE_BUILD_TYPE='+config,'-DDWARFENGINE_DAWN_CONFIGURATION='+config,'-DDWARFENGINE_DAWN_PACKAGE_DIR='+str(package)]
  if manifest['system']=='Windows':command+=['-A','x64']
  subprocess.run(command,check=True);subprocess.run(['cmake','--build',str(build),'--config',config,'--parallel','2'],check=True)
  executable=build/config/'consumer.exe' if manifest['system']=='Windows' else build/'consumer'
  subprocess.run([str(executable)],check=True)
print('Native C++ package consumer passed; GPU/OS application qualification is separate')
