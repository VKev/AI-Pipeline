"""Optional local coordinate viewer. Saves screenshots to a scratch directory."""
from pathlib import Path
import argparse,base64
from playwright.sync_api import sync_playwright

def main():
    p=argparse.ArgumentParser()
    p.add_argument('scratch',type=Path)
    p.add_argument('files',type=Path,nargs='+')
    p.add_argument('--rect',nargs=4,type=int,required=True,metavar=('X','Y','W','H'))
    p.add_argument('--scale',type=float,default=2)
    p.add_argument('--step',type=int,default=25)
    p.add_argument('--channel',default=None)
    a=p.parse_args()
    x,y,w,h=a.rect
    s=a.scale
    if min(w,h,s,a.step)<=0: p.error('Use positive dimensions, scale and step')
    a.scratch.mkdir(exist_ok=True,parents=True)
    with sync_playwright() as driver:
        browser=driver.chromium.launch(channel=a.channel)
        page=browser.new_page(viewport={'width':round(w*s),'height':round(h*s)})
        grid=''
        for i in range(x,x+w,a.step):
            grid+=f'<path d="M{(i-x)*s} 0V{h*s}"/><text x="{(i-x)*s+2}" y="15">{i}</text><text x="{(i-x)*s+2}" y="{h*s-5}">{i}</text>'
        for j in range(y,y+h,a.step):
            grid+=f'<path d="M0 {(j-y)*s}H{w*s}"/><text x="1" y="{(j-y)*s-2}">{j}</text><text x="{w*s-30}" y="{(j-y)*s-2}">{j}</text>'
        for path in a.files:
            data=base64.b64encode(path.read_bytes()).decode()
            page.set_content(f'''<style>body{{background:#222;margin:0;overflow:hidden}}img{{position:absolute;transform-origin:0 0;transform:scale({s});left:{-x*s}px;top:{-y*s}px}}svg{{position:absolute}}path{{stroke:#88ffff50;stroke-width:1}}text{{font:bold 13px monospace;paint-order:stroke;stroke:black;stroke-width:3;fill:#adffff}}</style>
            <img src="data:image/{path.suffix[1:]};base64,{data}"><svg width="100%" height="100%">{grid}</svg>''')
            page.evaluate('document.images[0].decode()')
            page.screenshot(path=str(a.scratch/(path.name+'.grid.png')))
        browser.close()

if __name__=='__main__':
    import sys
    try:  # the command, its output and its pictures appear on the shared page (journal.py of vfx-pipeline-visualization)
        sys.path.append(str(Path(__file__).resolve().parents[2] / "vfx-pipeline-visualization" / "scripts"))
        import journal
        journal.start(__file__)
    except ImportError:
        pass
    main()
