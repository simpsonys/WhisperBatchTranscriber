import os
import sys
import sysconfig
from pathlib import Path

from ui.main_window import App


def _setup_cuda_path():
    """Finds CUDA DLLs bundled with Python packages and adds them to the PATH."""
    if sys.platform != "win32":
        return

    # Find site-packages directory
    site_packages = Path(sysconfig.get_paths()["purelib"])
    
    # Define paths to CUDA-related DLLs based on user feedback
    dll_paths = [
        site_packages / "nvidia" / "cublas" / "bin",
        site_packages / "ctranslate2",
        site_packages / "nvidia" / "cuda_runtime" / "bin",
    ]

    print("✅ Checking for bundled CUDA DLLs...")
    paths_to_add = []
    for path in dll_paths:
        if path.exists():
            print(f"  - Found: {path}")
            paths_to_add.append(str(path))
        else:
            print(f"  - Not found: {path}")
    
    if paths_to_add:
        # Prepend the found paths to the system's PATH environment variable
        current_path = os.environ.get("PATH", "")
        new_path = ";".join(paths_to_add) + ";" + current_path
        os.environ["PATH"] = new_path
        print(f"✅ Updated PATH to include CUDA DLLs.")
    else:
        print("ℹ️ No bundled CUDA DLLs found. GPU support may not work.")


if __name__ == "__main__":
    _setup_cuda_path()
    app = App()
    app.mainloop()
