"""Assemble only after all 2000-step batches pass completeness checks."""
from pathlib import Path
import csv, gzip, json, hashlib, shutil, sys
import numpy as np

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'experiment_2000'))
import run_horizon as sim

def seal():
    from prepare_archive import main as archive
    results=sim.DATA
    for phase,n in [('fixed',900),('random',600),('cal',400)]:
        files=list(results.glob(f'{phase}_Z*.npz'))
        assert len(files)==n,(phase,len(files))
        for f in files:
            with np.load(f) as a:
                assert len(a['scores'])==100 if phase=='cal' else int(a['count'])==(40 if phase=='fixed' else 20)
    sim.summarize()
    archive()
    for name in ('per_trial.csv.gz','calibration.csv.gz','thresholds.json','summary.json','timing.json','representative.npz','representative.json','mean_Z2.csv','mean_Z4.csv','prefix_checks.json','RUN_ID.json'):
        shutil.copyfile(results/name,ROOT/'data'/name)
    from refine_submission import read_rows,build_statistics,edit_manuscript
    rows=read_rows()
    for z in (2,4):
        selected=[r for r in rows if int(r['Z'])==z and r['method']=='SIBC']
        for kind,n in [('fixed0',10000),('fixed1',2000),('fixed2',2000),('fixed3',2000),('fixed4',2000)]+[(f'random{i}',1000) for i in range(6)]:
            assert sorted(int(r['index']) for r in selected if r['group']==kind)==list(range(n))
    report=build_statistics(rows)
    edit_manuscript(report,rows)
    from final_polish import run
    run()
    from post_onset_text import apply
    apply()

if __name__=='__main__':
    seal()
