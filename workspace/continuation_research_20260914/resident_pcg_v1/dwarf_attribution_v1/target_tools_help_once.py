"""Help-only discovery of the two target utilities observed in SDK inventory."""
from pathlib import Path
import sdk_tools_once as base
from cs_readelf_help_once import SUPPORT,replace_once

PROBE=replace_once(base.PROBE,base.SUPPORT,SUPPORT)
PROBE=replace_once(PROBE,"('llvm-readelf','llvm-objdump','llvm-dwarfdump')","('elf2jsondebug','elf2lst')")
PROBE=replace_once(PROBE,"('--version','--help')","('--help',)")
REMOTE=replace_once(base.REMOTE,base.SUPPORT,SUPPORT)
REMOTE=replace_once(REMOTE,'\nPROBE='+repr(base.PROBE),'\nPROBE='+repr(PROBE))
REMOTE=replace_once(REMOTE,'qeq-resident-pcg-20260914-sdk-elf-tools-v1','qeq-resident-pcg-20260914-target-tools-help-v1')

def main():
    compile(PROBE,'target-tool-help','exec'); compile(REMOTE,'remote','exec')
    base.HERE=Path(__file__).resolve().parent/'target-tools-help-v1'
    base.HERE.mkdir(exist_ok=False)
    base.PROBE=PROBE; base.REMOTE=REMOTE
    return base.main()

if __name__=='__main__': raise SystemExit(main())
