import gc
import vfs
from flashbdev import bdev

try:
    if bdev:
        vfs.mount(bdev, "/")
except OSError:
    import inisetup

    inisetup.setup()

# A hardware fault must not stop the board from reaching the REPL.
try:
    import _board_setup
except Exception as e:
    print("Board setup failed:", e)

gc.collect()
