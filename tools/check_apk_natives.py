#!/usr/bin/env python3
"""Confere, sem aparelho, se as bibliotecas nativas de um APK vão carregar.

Para cada lib/<abi>/*.so do APK, todo símbolo dinâmico indefinido (não fraco)
precisa existir em uma das bibliotecas que ela declara em NEEDED: outra .so do
próprio APK ou uma biblioteca do sistema Android no nível de API mínimo (stubs
do sysroot do NDK). É o mesmo trabalho que o dlopen faz no aparelho; um símbolo
que falta aqui é o "dlopen failed: cannot locate symbol" que fecha o app.

Uso: check_apk_natives.py app.apk [app2.apk ...] [--ndk DIR] [--api N]
Sai com 1 se algum APK tiver símbolo sem dono.
"""
import argparse
import os
import re
import subprocess
import sys
import tempfile
import zipfile

ABI_TRIPLE = {
    "arm64-v8a": "aarch64-linux-android",
    "armeabi-v7a": "arm-linux-androideabi",
    "x86_64": "x86_64-linux-android",
    "x86": "i686-linux-android",
}


def find_ndk(explicit):
    cands = [explicit] if explicit else []
    for var in ("PORTBRIDGE_NDK", "ANDROID_NDK_HOME", "ANDROID_NDK_ROOT", "ANDROID_NDK"):
        if os.environ.get(var):
            cands.append(os.environ[var])
    sdk = os.environ.get("ANDROID_HOME") or os.environ.get("ANDROID_SDK_ROOT")
    if sdk and os.path.isdir(os.path.join(sdk, "ndk")):
        cands += sorted((os.path.join(sdk, "ndk", d) for d in os.listdir(os.path.join(sdk, "ndk"))), reverse=True)
    for c in cands:
        tool = os.path.join(c or "", "toolchains/llvm/prebuilt/linux-x86_64/bin/llvm-readelf")
        if c and os.path.isfile(tool):
            return c, tool
    sys.exit("ERRO: NDK não encontrado (use --ndk ou ANDROID_NDK_HOME).")


def readelf(tool, path, *args):
    return subprocess.run([tool, *args, path], capture_output=True, text=True, check=True).stdout


def dyn_symbols(tool, path):
    """(definidos, indefinidos_fortes) da tabela dinâmica."""
    defined, undefined = set(), set()
    for line in readelf(tool, path, "--dyn-syms", "-W").splitlines():
        parts = line.split()
        # Num: Value Size Type Bind Vis Ndx Name
        if len(parts) < 8 or not parts[0].endswith(":"):
            continue
        bind, ndx, name = parts[4], parts[6], parts[7]
        name = name.split("@")[0]
        if not name:
            continue
        if ndx == "UND":
            if bind != "WEAK":
                undefined.add(name)
        else:
            defined.add(name)
    return defined, undefined


def needed(tool, path):
    return re.findall(r"\(NEEDED\)\s+Shared library: \[([^\]]+)\]", readelf(tool, path, "-d"))


def min_sdk(apk, ndk):
    sdk = os.environ.get("ANDROID_HOME") or os.environ.get("ANDROID_SDK_ROOT") or ""
    bt = os.path.join(sdk, "build-tools")
    if os.path.isdir(bt):
        for ver in sorted(os.listdir(bt), reverse=True):
            aapt2 = os.path.join(bt, ver, "aapt2")
            if os.path.isfile(aapt2):
                out = subprocess.run([aapt2, "dump", "badging", apk], capture_output=True, text=True).stdout
                m = re.search(r"sdkVersion:'(\d+)'", out)
                if m:
                    return int(m.group(1))
    return None


def check_apk(apk, ndk, tool, api_override):
    api = api_override or min_sdk(apk, ndk) or 21
    problems = []
    with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(apk) as z:
        libs = [n for n in z.namelist() if re.match(r"lib/[^/]+/[^/]+\.so$", n)]
        if not libs:
            print(f"{os.path.basename(apk)}: sem bibliotecas nativas")
            return True
        for n in libs:
            z.extract(n, tmp)
        for abi in sorted({n.split("/")[1] for n in libs}):
            triple = ABI_TRIPLE.get(abi)
            sysroot = os.path.join(ndk, "toolchains/llvm/prebuilt/linux-x86_64/sysroot/usr/lib", triple or "")
            levels = sorted(int(d) for d in os.listdir(sysroot) if d.isdigit()) if triple else []
            level = max([lv for lv in levels if lv <= api] or levels[:1] or [0])
            sysdir = os.path.join(sysroot, str(level))
            abidir = os.path.join(tmp, "lib", abi)
            cache = {}

            def symbols_of(libname):
                if libname in cache:
                    return cache[libname]
                for d in (abidir, sysdir, sysroot):
                    p = os.path.join(d, libname)
                    if os.path.isfile(p):
                        cache[libname] = dyn_symbols(tool, p)[0]
                        return cache[libname]
                cache[libname] = None
                return None

            for so in sorted(os.listdir(abidir)):
                path = os.path.join(abidir, so)
                _, undef = dyn_symbols(tool, path)
                provided, missing_libs = set(), []
                for lib in needed(tool, path):
                    syms = symbols_of(lib)
                    if syms is None:
                        missing_libs.append(lib)
                    else:
                        provided |= syms
                # o linker do Android também resolve a partir das libs que o executável
                # (app_process) já carregou: libc, libm, libdl e o próprio linker
                for lib in ("libc.so", "libm.so", "libdl.so"):
                    provided |= symbols_of(lib) or set()
                lost = sorted(undef - provided)
                for lib in missing_libs:
                    problems.append(f"{abi}/{so}: NEEDED {lib} não está no APK nem no Android API {level}")
                for sym in lost:
                    problems.append(f"{abi}/{so}: símbolo sem dono {sym}")
    name = os.path.basename(apk)
    if problems:
        print(f"FALHA {name} (minSdk {api}): {len(problems)} problema(s)")
        for p in problems[:40]:
            print("   ", p)
        if len(problems) > 40:
            print(f"    ... e mais {len(problems) - 40}")
        return False
    print(f"OK {name}: todas as bibliotecas nativas resolvem (minSdk {api})")
    return True


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("apks", nargs="+")
    ap.add_argument("--ndk")
    ap.add_argument("--api", type=int)
    a = ap.parse_args()
    ndk, tool = find_ndk(a.ndk)
    ok = all([check_apk(p, ndk, tool, a.api) for p in a.apks])
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
