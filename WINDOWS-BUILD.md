# Windows build — Arena Pairing v1.0.0

Build on a disposable 64-bit Windows 10/11 or Windows Server development machine without Arena Pairing installed; the script tests installation and uninstallation. Install Git, Python 3.13.17 x64, PowerShell and Inno Setup (ISCC.exe). Clone this repository and check out the release tag. The source can also be run directly after installing `requirements.txt` in a virtual environment.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
.\build_windows.ps1
```

The script installs the pinned build dependencies, creates the PyInstaller payload and Inno Setup installer, checks the DLL dependency policy, collects notices and runs packaging smoke tests. The installer is written to `installer/ArenaPairing-v1.0.0-Windows-x64-Setup.exe`. The script requires the Microsoft Visual C++ runtime for its smoke tests; the user installer obtains that runtime separately from Microsoft if needed. No Windows runtime DLL redistribution is performed by Arena Pairing. The script also generates local audit files for inspecting the build; they are not required release downloads.

## Modified shared libraries

Close Arena Pairing and back up the installation. Replace compatible Qt or binding DLL/PYD files in `_internal/PySide6` and `_internal/shiboken6`, retaining file names, architecture, ABI and matching plugin versions. Rebuild the application using compatible custom wheels if bindings change. See [SOURCE-CODE.md](SOURCE-CODE.md) for upstream sources and notices.
