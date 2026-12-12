"""Run UAutomizer once with ONE settings file and no fallback.

usage: python3 ua_single_pass.py <bitvector|default> <Ultimate.py args...>
       (the same args src/full_grader.py passes: --spec P --architecture 32bit --file F ...)

It imports the shipped Ultimate.py as a module and repeats its main() step by step (same
toolchain search, same CLI settings, same output parsing in run_ultimate), except that the
settings file is chosen by the first argument and there is no second run. With "bitvector" this
is exactly the call Ultimate.py makes on its retry ("Retrying with bit-precise analysis").
"""
import os as _os  # repository root, relative to this file (was an absolute path on the authors' machine)
_REPO = _os.path.normpath(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "../../.."))
import importlib.util
import os
import sys

UA = _REPO + "/third_party/uautomizer/UAutomizer-linux/Ultimate.py"
spec = importlib.util.spec_from_file_location("ultimate_wrapper", UA)
U = importlib.util.module_from_spec(spec)
spec.loader.exec_module(U)

mode = sys.argv[1]
assert mode in ("bitvector", "default")
sys.argv = [UA] + sys.argv[2:]
(property_file, architecture, input_files, verbose, validate_witness, witness_type, extras) = U.parse_args()
prop = U._PropParser(property_file)
toolchain_file = U.get_toolchain_path(prop, validate_witness)
sss = U.create_settings_search_string(prop, architecture)
settings_file = U.get_settings_path(mode == "bitvector", sss)
print("SETTINGS_FILE " + settings_file)
print("TOOLCHAIN_FILE " + toolchain_file)
cli = U.create_cli_settings(prop, validate_witness, witness_type, architecture, input_files)
call = U.create_callargs(U.create_ultimate_base_call(),
                         ["-tc", toolchain_file, "-i", input_files, "-s", settings_file, cli])
if extras:
    call = call + extras
result, result_msg, overapprox, out, error_path = U.run_ultimate(call, prop, verbose)
open("Ultimate.log", "w").write(out)
if result.startswith("FALSE"):
    open("UltimateCounterExample.errorpath", "w").write(error_path)
print("OVERAPPROX " + str(overapprox))
print("Result:")
print(result)
