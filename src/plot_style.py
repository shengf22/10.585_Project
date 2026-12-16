"""User-requested Arial/32 pt figure style, shared by all active plotting paths.

Old explicit small-font overrides are normalized at save time. Canvas enlargement
keeps those labels usable. SVG companions preserve editable text. Pure equation
images (figures without axes) are excluded from plotting-format changes.
"""
from pathlib import Path
import os,textwrap
os.environ.setdefault('MPLCONFIGDIR',str(Path(__file__).resolve().parent/'.cache/matplotlib'))
import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.figure import Figure
from matplotlib.text import Text

FONT_SIZE=32
CANVAS_SCALE=2.8
_saved_figure_savefig=Figure.savefig
_legacy_targets={}
_saved_paths=set()

def load_plt_setting():
    plt.style.use('seaborn-v0_8-white')
    mpl.rcParams['font.sans-serif']=['Arial']
    mpl.rcParams['font.family']='sans-serif'
    mpl.rcParams['axes.linewidth']=2
    mpl.rc('font',size=FONT_SIZE)
    mpl.rcParams['xtick.major.pad']=8
    mpl.rcParams['ytick.major.pad']=8
    mpl.rcParams['font.weight']='normal'
    mpl.rcParams['axes.labelweight']='normal'
    mpl.rcParams['svg.fonttype']='none'
    # Remove the old per-plot 6–10 pt font exceptions consistently.
    mpl.rcParams.update({'axes.labelsize':FONT_SIZE,'axes.titlesize':FONT_SIZE,
        'axes.titleweight':'normal','xtick.labelsize':FONT_SIZE,'ytick.labelsize':FONT_SIZE,
        'legend.fontsize':FONT_SIZE,'legend.title_fontsize':FONT_SIZE,
        'figure.titlesize':FONT_SIZE,'figure.titleweight':'normal'})
    if Figure.savefig is not _styled_savefig:Figure.savefig=_styled_savefig


def format_figure(fig):
    if not fig.axes:return
    if not getattr(fig,'_project_canvas_enlarged',False):
        fig.set_size_inches(fig.get_size_inches()*CANVAS_SCALE,forward=True)
        fig._project_canvas_enlarged=True
    for ax in fig.axes:
        ax.tick_params(axis='both',which='major',labelsize=FONT_SIZE,pad=8)
        for spine in ax.spines.values():spine.set_linewidth(2)
        # Wrap long axis titles/labels; preserve their wording and all plotted data.
        width=max(24,int(fig.get_figwidth()*ax.get_position().width*72/(FONT_SIZE*.53)))
        for label in [ax.xaxis.label,ax.title]:
            value=label.get_text()
            if '\n' not in value and '$' not in value and len(value)>width:
                label.set_text(textwrap.fill(value,width=width,break_long_words=False,break_on_hyphens=False))
        # y-labels are rotated and can use the height of the enlarged panel.
        limit=max(26,int(fig.get_figheight()*ax.get_position().height*72/(FONT_SIZE*.53)))
        y=ax.yaxis.label;value=y.get_text()
        if '\n' not in value and '$' not in value and len(value)>limit:
            y.set_text(textwrap.fill(value,width=limit,break_long_words=False,break_on_hyphens=False))
    for text in fig.findobj(match=Text):
        text.set_fontfamily('sans-serif');text.set_fontsize(FONT_SIZE);text.set_fontweight('normal')
    # Constrained layout already used by the project; keep its panel relationships.
    # bbox_inches=tight below includes labels positioned outside axes.


def _styled_savefig(fig,fname,*args,**kwargs):
    if not fig.axes:return _saved_figure_savefig(fig,fname,*args,**kwargs)
    format_figure(fig)
    path=None
    if isinstance(fname,(str,os.PathLike)):
        path=Path(fname)
        path=_legacy_targets.get(path.as_posix(),path)
        path.parent.mkdir(parents=True,exist_ok=True)
        fname=path
    kwargs.setdefault('bbox_inches','tight')
    kwargs.setdefault('pad_inches',.2)
    result=_saved_figure_savefig(fig,fname,*args,**kwargs)
    if path is not None:
        _saved_paths.add(path.resolve())
        if path.suffix.lower()=='.png':
            svg=path.with_suffix('.svg')
            svgkwargs={k:v for k,v in kwargs.items() if k not in ['format','metadata','pil_kwargs']}
            _saved_figure_savefig(fig,svg,*args,**svgkwargs)
    return result
