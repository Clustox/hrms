import sys, os, traceback, importlib
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))  # repo root (has hrms/ package)
# hrms/ dir on path so the pure logic module imports directly (the hrms package
# __init__ pulls in frappe, which isn't available for local unit tests).
sys.path[:0] = [HERE, os.path.join(ROOT, "hrms"), ROOT]
mod = importlib.import_module(sys.argv[1] if len(sys.argv) > 1 else "test_renewal_2027_logic")
tests = sorted(n for n in dir(mod) if n.startswith("test_"))
fails = 0
for n in tests:
    try:
        getattr(mod, n)()
        print(f"PASS {n}")
    except Exception as e:
        fails += 1
        print(f"FAIL {n}: {e.__class__.__name__}: {e}")
        traceback.print_exc()
print(f"\n{len(tests)-fails}/{len(tests)} passed")
sys.exit(1 if fails else 0)
