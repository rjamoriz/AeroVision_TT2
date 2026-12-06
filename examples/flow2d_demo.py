"""Offline demo: python -m examples.flow2d_demo (run from repository root).
Writes an SVG of computed cylinder flow; no camera or plotting dependency.
"""
from pathlib import Path
import numpy as np
from aerodynamics.flow2d import solve, trace

def main():
    ny,nx=100,200
    y,x=np.indices((ny,nx)); solid=(x-95)**2+(y-49.5)**2<=18**2
    f=solve(solid,.025,40/3.6)
    lines=[]
    for seed in np.linspace(5,ny-6,23):
        p=trace(f,(1,seed),step_px=.5)
        if len(p)>1:
            pts=' '.join(f'{a:.3f},{b:.3f}' for a,b in p)
            lines.append(f'<polyline points="{pts}" fill="none" stroke="#087e9a" stroke-width="0.45"/>')
    # Draw exact rasterized obstacle, not a different analytic geometry.
    rects=''.join(f'<rect x="{j-.5}" y="{i-.5}" width="1" height="1"/>' for i,j in zip(*np.where(solid)))
    svg=('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 116" width="1000" height="580">'
         '<rect width="200" height="116" fill="#f2f6f9"/>'+''.join(lines)+f'<g fill="#273847">{rects}</g>'
         '<text x="5" y="106" font-size="3.8" fill="#273847">Computed 2D ideal potential flow | synthetic cylinder | 40 km/h</text>'
         '<text x="5" y="112" font-size="3.4" fill="#273847">No wake or drag prediction. Lines stop before invalid interpolation cells.</text></svg>')
    out=Path('outputs'); out.mkdir(exist_ok=True); path=out/'flow2d_demo.svg'; path.write_text(svg)
    print(f'{path} | relative residual={f.relative_residual:.3g} | flux imbalance={f.max_cell_flux_imbalance:.3g}')
if __name__=='__main__': main()
