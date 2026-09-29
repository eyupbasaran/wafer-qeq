from pathlib import Path
import importlib.util
p=Path(__file__).resolve().parents[2]/"rx_ut4_runtime_tools_v1/derive.py"
s=importlib.util.spec_from_file_location("rx_runtime_deriver",p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
if __name__=="__main__":m.main()
