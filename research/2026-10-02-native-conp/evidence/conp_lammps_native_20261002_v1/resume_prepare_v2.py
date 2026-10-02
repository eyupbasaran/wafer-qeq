"""Recover after safe extraction refusal; reuse verified download, no blind retry."""
import datetime as dt
import json
from prepare_sources import ROOT,download,untar,unzip,digest,save

def main():
    lmp=ROOT/'downloads/lammps-6fd8b2b.tar.gz'
    assert digest(lmp)=='a59af310217197724e39137f27c71cc21691015e1720f47d95ffd4c65d4e149d'
    # KISS, core and MOLECULE code are under src. No optional external lib package is enabled.
    # The old partial extraction is preserved; none of its files are used in this build.
    lrecords=untar(lmp,ROOT/'lammps-pristine-v2',lambda p:p.startswith(('src/','cmake/')) or p in ('LICENSE','README'))
    plugin=download('conp-551b0a9c.tar.gz','https://codeload.github.com/kylincaster/LAMMPS_conp-ME/tar.gz/551b0a9c96a9fbd529795da3b2c82b4c7cbe103a')
    precords=untar(plugin,ROOT/'conp-pristine',lambda p:p.startswith(('src_mod/','src_orig/','tests/')) or p in ('LICENSE','README.md','makefile'))
    assert digest(ROOT/'conp-pristine/src_mod/fix_conp_ME.cpp')=='9093a36c03e7c034f6b2badf66ca23c89572f12b3e18029f581788f4b258e66d'
    cm=download('cmake.whl','https://files.pythonhosted.org/packages/b2/92/3071f00aa91afacddcef3ab2a55c68e27b6aa80ff891a66295aac19d4340/cmake-3.29.6-py3-none-win_amd64.whl','915f9ccaa89a4578170f2f7096a90fe44e3f2c84e80e1b9e1172f8de796f75b8',36211760)
    nj=download('ninja.whl','https://files.pythonhosted.org/packages/b6/2f/a3bc50fa63fc4fe9348e15b53dc8c87febfd4e0c660fcf250c4b19a3aa3b/ninja-1.11.1.1-py2.py3-none-win_amd64.whl','95da904130bfa02ea74ff9c0116b4ad266174fafb1c707aa50212bc7859aebf1',312958)
    unzip(cm,ROOT/'cmake-tool');unzip(nj,ROOT/'ninja-tool')
    save(ROOT/'SOURCE_MANIFEST.json',{'created_utc':dt.datetime.now(dt.timezone.utc).isoformat(),
         'preparation_recovery':'First extractor safely refused an optional lib/atc symlink. Archive hash retained; fresh v2 selects only src, cmake, license and README, with no archive symlinks executed or followed.',
         'lammps':lrecords,'conp':precords})
    print(json.dumps({'lammps_files':len(lrecords),'conp_files':len(precords),'status':'SOURCES_AND_BUILD_TOOLS_READY'}),flush=True)

if __name__=='__main__':main()
