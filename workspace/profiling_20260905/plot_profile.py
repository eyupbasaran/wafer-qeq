"""Render standalone diagnostic figures from a validated profile analysis."""
import argparse
import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
import numpy as np

GROUPS = {
    'Scalar collectives': (7,),
    'Full-vector gathers': (3, 5),
    'Gather buffer / audit preparation': (2, 4),
    'Sparse matrix arithmetic': (6,),
    'Vector, Jacobi and residual work': (8, 9, 10, 11, 12, 13),
    'Control, setup and charge validation': (0, 1, 14),
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--analysis', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    data = json.loads((args.analysis/'analysis.json').read_text())
    assert data['status'] == 'validated'
    cats = {row['category']: row for row in data['instrumented_profile']['categories']}
    assert sorted(c for ids in GROUPS.values() for c in ids) == list(range(15))
    rows = [{'name': name, 'categories': list(ids),
             'percent': sum(cats[c]['percent_of_summed_pe_duration'] for c in ids)}
            for name, ids in GROUPS.items()]
    assert abs(sum(r['percent'] for r in rows)-100) < 1e-9
    rows.sort(key=lambda r: r['percent'], reverse=True)
    with (args.analysis/'per_pe.csv').open(newline='') as f:
        per_pe = list(csv.DictReader(f))
    share = np.zeros(105)
    for row in per_pe:
        if int(row['category']) in (3, 5, 7):
            share[int(row['rank'])] += float(row['local_percent'])
    assert np.all((share >= 0) & (share <= 100))
    overhead = data['overhead']['on_versus_off']['percent']
    off_drift = data['overhead']['off_versus_original']['percent']
    original = data['replications']['original']['cycles'][0]
    on = data['replications']['on']['cycles'][0]
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 11,
                         'axes.labelcolor': '#28313B', 'text.color': '#28313B',
                         'xtick.color': '#56616C', 'ytick.color': '#28313B',
                         'axes.edgecolor': '#B8C0C8', 'svg.fonttype': 'none'})
    fig = plt.figure(figsize=(13.8, 10.5), facecolor='white')
    fig.text(.07,.963,'CHO105 solver phase profile',fontsize=22,weight='bold',va='top')
    fig.text(.07,.925,'Frame 0 · 105 PEs (15 × 7) · Fabric Simulator · 43 PCG updates',fontsize=11)
    fig.text(.07,.897,f'Original: {original:,} cycles   |   Profile enabled: {on:,} cycles   |   ON/OFF: {overhead:+.2f}%   |   OFF/original: {off_drift:+.2f}%',fontsize=11)
    ax = fig.add_axes([.33,.49,.56,.34])
    y = np.arange(len(rows))
    ax.barh(y,[r['percent'] for r in rows],color='#407EB0',edgecolor='#245679',linewidth=.65)
    ax.set_yticks(y,[r['name'] for r in rows])
    ax.invert_yaxis()
    ax.set_xlim(0,max(r['percent'] for r in rows)*1.2)
    ax.set_xlabel('Share of summed instrumented PE-local duration (%)',labelpad=10)
    ax.xaxis.grid(True,color='#E8EBEE',linewidth=.7)
    ax.set_axisbelow(True)
    ax.tick_params(axis='y',length=0,pad=12)
    for i,r in enumerate(rows):
        ax.text(r['percent']+.6,i,f"{r['percent']:.2f}%",va='center',fontsize=11)
    for spine in ('top','right','left'):
        ax.spines[spine].set_visible(False)
    ax.set_title('Exclusive phase groups',loc='left',pad=16,fontsize=13)
    ax2 = fig.add_axes([.33,.17,.49,.22])
    cmap = LinearSegmentedColormap.from_list('profile_blue',['#EFF5FA','#407EB0','#173D5D'])
    lo,hi = float(share.min()),float(share.max())
    if hi-lo < .1:
        lo,hi = max(0,lo-.1),min(100,hi+.1)
    im=ax2.imshow(share.reshape(7,15),cmap=cmap,vmin=lo,vmax=hi,aspect='equal',origin='lower')
    ax2.set_xticks(range(15))
    ax2.set_yticks(range(7))
    ax2.set_xlabel('PE x coordinate')
    ax2.set_ylabel('PE y')
    ax2.set_title('Collective interval share across PEs',loc='left',pad=13,fontsize=13)
    cax=fig.add_axes([.855,.17,.018,.22])
    cb=fig.colorbar(im,cax=cax)
    cb.set_label('% of each PE’s local duration',labelpad=10)
    fig.text(.07,.083,'Collectives include launch, scheduling, waiting and completion. The heatmap uses a focused color range.',fontsize=10)
    fig.text(.07,.060,'Phase shares describe the instrumented validation-enabled solver. They do not isolate pure network or production-PCG cost.',fontsize=10)
    fig.text(.07,.037,'Source: six same-case captures; original/off/on repeated twice. See analysis.json for validation and exact category definitions.',fontsize=9,color='#56616C')
    args.output.mkdir(exist_ok=False)
    for ext in ('png','svg'):
        fig.savefig(args.output/f'phase_profile.{ext}',dpi=170,facecolor='white')
    plt.close(fig)
    with (args.output/'chart_data.json').open('x') as f:
        json.dump({'source_analysis': str(args.analysis.absolute()), 'groups':rows,
                   'per_pe_collective_local_percent': share.tolist(),
                   'color_range_percent':[lo,hi], 'overhead_percent':overhead,
                   'off_versus_original_percent':off_drift},f,indent=2)
    print(json.dumps({'status':'rendered','output':str(args.output)}))


if __name__ == '__main__':
    main()
