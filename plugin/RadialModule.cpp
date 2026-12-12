#include <windows.h>
#include "host.hpp"

namespace { nui::HostConfig const kConfig {"radial", "1.0.0"}; }

BOOL WINAPI DllMain(HINSTANCE, DWORD reason, LPVOID) {
    if (reason == DLL_PROCESS_DETACH) nui::host_detach();
    return TRUE;
}

extern "C" __declspec(dllexport) int __cdecl luaopen__RadialMacros(lua_State* L) {
    return nui::host_open(L, kConfig);
}
