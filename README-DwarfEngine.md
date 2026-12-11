# DwarfEngine pinned Dawn packages

This fork retains upstream history and MIT notices. The DwarfEngine entry point is
`cmake/DwarfEngineDawn.cmake`; it imports only checksum-verified, matching-profile
packages described by `dawn/packages.json`. It never silently rebuilds Dawn or
substitutes a different compiler/configuration. The legacy upstream entry points
are retained separately and are not DwarfEngine's qualified path.

Pinned revision: `874000768be3a2846d116820bd436e6fbce60bdc`.
Release: `dwarfengine-dawn-87400076-v2` (immutable once published).

Authors build once using Python3/CMake and the native platform toolchain:

```
python3 tools/BuildDwarfDawn.py --build build-dawn --configuration Release --output artifacts --catalog dawn/packages.json --jobs 4
```

Linux needs Vulkan, X11 and Wayland development packages; both window surfaces are
built into one binary. Windows requires Visual Studio's x64 C++ tools, Windows SDK
and DXC dependencies. macOS requires Xcode and a supported deployment target; use
`--architecture x86_64` on an Intel host or `--architecture arm64` on Apple Silicon.
Build each architecture/configuration separately. Debug and Release are not mixed.
The native C++ API requires the exact compiler version in the package key.

An already-qualified DwarfEngine Linux build can be packaged without recompilation:

```
python3 tools/BuildDwarfDawn.py --from-engine-build ../DwarfEngine/build-physics-p4-native --output artifacts --catalog dawn/packages.json
```

This preserves its exact generated headers and library. Older engine builds may
embed the parent engine Git HEAD in Dawn's generated internal cache version; that
value is recorded honestly as `generated_dawn_version`, independently of the pinned
source revision and library checksum. It is not rewritten after compilation.

The archive contains public/generated/native headers, the monolithic runtime,
Windows import/runtime dependencies when applicable, all collected source/dependency
notices and a file-hash manifest. It contains no engine sources or gameplay assets.
Retain all notices; package production does not replace legal or platform review.

After testing and collecting package entries, create the small wrapper release asset:

```
python3 tools/BuildDwarfDawn.py --distribution-only --output artifacts
```

Publish the wrapper tar.gz and Dawn tar.gz files as **GitHub Release assets** under
this fork. Commit the recipes/catalog, not the binaries or build trees. Keep archives
immutable; use a new release/version for changes. The engine pins the wrapper SHA256,
which in turn pins each binary archive. Offline mirrors must contain identical bytes.
A local package override is for explicit developer qualification only.

The prepared platform families are Linux x86_64/Vulkan/X11/Wayland, Windows x64/D3D12,
macOS x86_64/Metal and macOS arm64/Metal. Preparing a recipe is not OS/device support.
Windows10 and11 must be exercised separately; macOS minimum versions must be tested.
Apple M-series chips share the arm64 architecture but do not all expose the optional
atomic min/max feature. Hardware-first VG must retain its existing device checks and
fallback. No M1-M6, Intel-Mac, Windows or universal platform qualification is implied.

The manually triggered `DwarfEngine pinned Dawn candidates` workflow builds Linux,
Windows x64 and both Mac architectures, then runs a small native C++ API consumer.
It uploads temporary candidate artifacts; it does not publish a release or assert
Windows10/11, GPU, VG, or oldest-OS qualification. The inherited upstream matrix is
manual-only to avoid hundreds of unrelated source/backend jobs on every push.

For additional platform packages, download/unzip candidate artifacts into one
folder, retain their matching compiler versions, validate on the target OS/device,
then run `tools/CollectDwarfDawn.py --artifacts artifacts --catalog dawn/packages.json`.
Only qualified entries should be advertised by a release. Use a new immutable
release name and update the matching engine wrapper hash for a changed catalog.

## v2 Linux Debug addition

The v2 catalog adds Linux x86_64 GNU 15.2.0 Debug alongside the byte-identical
v1 Release archive. The Debug package records the pinned Dawn revision in its
generated version header using an explicit upstream generator version-file input;
the earlier Release package retains its original recorded generated version.
Both archives are checksum-pinned independently. Debug and Release remain separate
profiles and must not be substituted for each other.

The Debug candidate passed archive/file-integrity checks and a native C++ consumer
compile, link and execution. This does not qualify DwarfEngine Debug runtime/plugin
packaging, GPU/VG behavior, Windows/macOS, or wgpu-native parity. The existing legacy
wgpu-native files remain in the wrapper; this release adds no newly qualified
wgpu-native package. Build outputs remain release assets, never Git source files.
