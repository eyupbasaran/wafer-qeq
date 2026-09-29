"""Plot the validated uninstrumented buffer-fill ablation."""
import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--analysis',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    data=json.loads((args.analysis/'analysis.json').read_text())
    assert data['status']=='validated' and data['all_six_scientific_arrays_bitwise_equal']
    arms=('baseline','vector210','allbuffers')
    labels=('Original scalar clearing','Vectorized 210-lane clearing','Vectorized 210- and 16-lane clearing')
    cycles=[data['measurements'][arm]['whole_cycles'] for arm in arms]
    for arm,value in zip(arms,cycles):
        assert value>0 and data['measurements'][arm]['repeat_cycles']==[value,value]
    rows=[{'arm':arm,'label':label,'cycles':value,'speedup_over_original':cycles[0]/value,
           'cycle_reduction_percent':100*(cycles[0]-value)/cycles[0]}
          for arm,label,value in zip(arms,labels,cycles)]
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':11,'text.color':'#28313B',
                         'axes.labelcolor':'#28313B','xtick.color':'#56616C','ytick.color':'#28313B',
                         'axes.edgecolor':'#A9B4BF','svg.fonttype':'none'})
    fig=plt.figure(figsize=(12,6.2),facecolor='white')
    fig.text(.06,.947,'Whole-solver cycles by buffer-clear implementation',fontsize=19,weight='bold',va='top')
    fig.text(.06,.878,'CHO105 frame 0 · 105 PEs · Fabric Simulator · Phase profiler disabled · Two repeats per arm',fontsize=10)
    ax=fig.add_axes([.38,.28,.48,.47])
    ax.barh(range(3),cycles,color=['#ADB5BF','#91B5D1','#407EB0'],edgecolor='#4F6578',linewidth=.6)
    ax.set_yticks(range(3),labels)
    ax.invert_yaxis()
    ax.set_xlim(0,max(cycles)*1.18)
    ticks=[0,250000,500000,750000,1000000,1250000]
    ticks=[v for v in ticks if v<=max(cycles)*1.18]
    ax.set_xticks(ticks,[f'{v/1e6:g}' for v in ticks])
    ax.set_xlabel('Whole-solver cycles (millions) · lower is better',labelpad=11)
    ax.tick_params(axis='y',length=0,pad=10)
    ax.xaxis.grid(True,color='#E6EBEF',linewidth=.7)
    ax.set_axisbelow(True)
    for i,row in enumerate(rows):
        ax.text(row['cycles']+max(cycles)*.018,i,f"{row['cycles']:,}",va='center',fontsize=11)
    for name in ('top','right','left'):ax.spines[name].set_visible(False)
    fig.text(.06,.145,'Scientific arrays are bitwise identical across all six runs; iteration counts and original checks are preserved.',fontsize=10)
    fig.text(.06,.105,'Only synchronous local buffer clearing changes. Arithmetic, communication calls, safety checks and trace writes remain.',fontsize=10)
    fig.text(.06,.065,'Source: analysis.json and retrieved raw captures. This experiment does not establish larger-system or hardware performance.',fontsize=9,color='#56616C')
    args.output.mkdir(exist_ok=False)
    for ext in ('png','svg'):fig.savefig(args.output/f'solver_cycles.{ext}',dpi=180,facecolor='white')
    plt.close(fig)
    with (args.output/'chart_data.json').open('x') as f:json.dump({'source_analysis':str(args.analysis.absolute()),'rows':rows},f,indent=2)
    print(json.dumps({'status':'rendered','output':str(args.output)}))


if __name__=='__main__':main()
