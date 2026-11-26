# -*- coding: utf-8 -*-
r"""Plotstil fuer Hasenheide 2: ALLE Figuren mit paper_style() (seit 2026-10-11).

paper_style() (Kontextmanager): LaTeX wie das Paper (plot_preamble.tex, figsize_single = 150 mm), Texte
LaTeX-tauglich (kein \si, kein Unicode), Freitext ueber tex(), Serienstil ueber series_style(), keine Figurentitel.
apply_style() (mathtext, ohne LaTeX) ist nur noch der Rueckfall, wenn kein LaTeX installiert ist.
Alle Beschriftungen englisch.

Palette-Single-Source: Konstanten kommen aus dem Paper `plot_style.py` (import), damit
H2 und Paper nicht auseinanderdriften. H2-spezifische Ergaenzungen (Fuel-Kurznamen,
Deposition-Flaechen) sind hier konsistent zum Paper gewaehlt.
"""
import os
import sys
import matplotlib as mpl

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def _stable_subset_prefix(charset):
    """Ersatz fuer matplotlib PdfFile._get_subset_prefix (3.11.1): dort wird fuer usetex-Type1-Schriften
    hash(charmap.values()) gebildet -- der Hash eines dict_values-Objekts haengt von der Speicheradresse ab, jedes PDF
    bekam bei jedem Lauf ein anderes Subset-Praefix (z. B. NLGHQA+NewTXMI vs SHLMKY+NewTXMI) und damit Schein-Diffs.
    Hier: sha1 ueber die sortierten Zeichen -> reproduzierbar. Das Praefix ist laut PDF-Referenz 5.5.3 nur ein
    Kennzeichen (6 Grossbuchstaben + '+'), die Darstellung aendert sich nicht."""
    import hashlib
    import string
    n = int.from_bytes(hashlib.sha1(repr(sorted(map(repr, charset))).encode()).digest()[:8], "big")
    out = ""
    for _ in range(6):
        n, r = divmod(n, 26)
        out += string.ascii_uppercase[r]
    return out + "+"


try:
    from matplotlib.backends.backend_pdf import PdfFile as _PdfFile
    _PdfFile._get_subset_prefix = staticmethod(_stable_subset_prefix)
except Exception:                                   # pragma: no cover  (Backend nicht verfuegbar)
    pass
# plot_style-Import setzt SOURCE_DATE_EPOCH (deterministische PDFs) + liefert Palette/Helfer.
from plot_style import (figsize_single, save_pdf, FDS_COLOR, FDS_IDEAL_STYLE,   # noqa: F401
                        INSTRUMENT_STYLE, MS_REFERENCE)

# H2-Fuel (Kurzname) -> (Farbe, Marker), konsistent zu Paper FUEL_STYLE:
#   n-heptane C0 | C7-UVCB heptane mixture C1 | n-heptane/toluene blend C4.
#   (Paper-Schluessel fuer C1 heisst weiter "commercial heptane"; im Text "the C7 mixture".)
FUEL_STYLE = {
    "nhep": ("C0", "o"),   # neat n-Heptan   (Paper: n-heptane)
    "uvcb": ("C1", "D"),   # UVCB'22         (Paper-Schluessel: commercial heptane)
    "b30":  ("C4", "X"),   # 70/30-Blend     (Paper: n-heptane/toluene blend)
    "eth":  ("C7", "v"),   # Ethanol (nicht russend)
}
# Deposition-Flaechen (H2-spezifisch, hier single-sourced): Decke rot, Wand orange, Boden blau.
# Interne Keys bleiben deutsch (von _surf() abgeleitet); Anzeige via SURF_LABEL_EN.
SURF_COLOR = {"Decke": "#c0392b", "Wand": "#e08e0b", "Boden": "#2c6fbb"}
SURF_LABEL_EN = {"Decke": "Ceiling", "Wand": "Wall", "Boden": "Floor"}


def fuel_of(run_or_id: str):
    """Fuel-Kurzname aus einer Run-ID/String ableiten (fuer FUEL_STYLE-Lookup)."""
    s = run_or_id.lower()
    for k in ("nhep", "uvcb", "b30", "eth"):
        if k in s:
            return k
    return None


def apply_style(font_size: float = 10.0, dpi: int = 150) -> None:
    """Paper-rcParams OHNE usetex (mathtext, serif). Vor dem Figuren-Erstellen aufrufen."""
    mpl.rcParams.update({
        "text.usetex": False,
        "font.family": "serif",
        "mathtext.fontset": "dejavuserif",
        "font.size": font_size,
        "axes.labelsize": font_size,
        "axes.titlesize": font_size,
        "legend.fontsize": font_size - 1,
        "xtick.labelsize": font_size - 1,
        "ytick.labelsize": font_size - 1,
        "lines.linewidth": 1.2,
        "lines.markersize": 4.0,
        "axes.linewidth": 0.8,
        "xtick.direction": "in",
        "ytick.direction": "in",
        "xtick.minor.visible": True,
        "ytick.minor.visible": True,
        "xtick.major.size": 3.0,
        "ytick.major.size": 3.0,
        "xtick.minor.size": 1.5,
        "ytick.minor.size": 1.5,
        "figure.dpi": dpi,
        "savefig.dpi": dpi,
        "savefig.bbox": "tight",
        "savefig.pad_inches": 0.02,
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
    })


# ---------------------------------------------------------------------------------------------------------------
# Paper-Stil fuer Figuren, die in Paper/Vortrag gehen koennen (Pruefung 2026-10-11). Wie die Paper-Figuren der H2-Auswertung:
# plot_style.set_plot_style (LaTeX, newtx, siunitx) + figsize_single; Farbe = Brennstoff (Paper-FUEL_STYLE), Marker =
# Menge (H2_CHARGE_MARKER der H2-Auswertung), Linienstil = Menge, Label "B30 600 g / 220 mm", keine Figurentitel
# (das macht die Bildunterschrift), Achsen "Groesse / Einheit". Achsentexte so schreiben, dass sie auch ohne LaTeX
# rendern ($...$ + schlichte Einheiten, kein \si, kein Unicode); Freitext mit Unterstrichen ueber tex().
# Seit 2026-10-11 gilt das fuer ALLE Figuren (auch Diagnose/QC); apply_style() nur als LaTeX-loser Rueckfall.
# ---------------------------------------------------------------------------------------------------------------
CHARGE_MARKER = {"075": "o", "300": "^", "600": "s", "1000": "v"}
CHARGE_LS = {"075": ":", "300": "-", "600": "--", "1000": "-."}
FUEL_LABEL = {"uvcb": "C7-UVCB", "nhep": "n-heptane", "b30": "B30", "eth": "ethanol"}
ROOM_COLOR = {"F1": "C3", "F2": "C0", "F3": "C2"}       # Raeume (wie die Paper-Temperaturmatrix: F1 rot, F2 blau, F3 gruen)
_USETEX = False


def apply_paper_style(font_size: float = 10.0) -> bool:
    """Paper-rcParams (plot_style.set_plot_style mit plot_preamble.tex). Ohne LaTeX-Installation Rueckfall auf eine
    newtx-aehnliche Optik ohne usetex (STIX, Warnung). Rueckgabe: True, wenn LaTeX rendert."""
    global _USETEX
    import shutil
    import plot_style as PS
    if shutil.which("latex") and shutil.which("dvipng"):
        PS.set_plot_style(preamble_path=os.path.join(os.path.dirname(os.path.abspath(__file__)), "plot_preamble.tex"),
                          font_size=font_size)
        _USETEX = True
    else:
        print("[h2_plotstyle] WARNUNG: kein LaTeX gefunden -> Paper-Stil ohne usetex (STIX)")
        apply_style(font_size=font_size, dpi=300)
        mpl.rcParams.update({"font.family": "STIXGeneral", "mathtext.fontset": "stix"})
        _USETEX = False
    return _USETEX


def tex(s: str) -> str:
    """Freitext fuer Beschriftungen: unter LaTeX Sonderzeichen (_ % & #) maskieren, sonst unveraendert."""
    if not _USETEX:
        return s
    for a, b in (("\\", r"\textbackslash{}"), ("_", r"\_"), ("%", r"\%"), ("&", r"\&"), ("#", r"\#")):
        s = s.replace(a, b)
    return s


def series_style(cfg_or_run: str):
    """(Farbe, Linienstil, Marker, Label) einer Serie, z. B. 'b30_220_600' oder 'H2_b30_220_600_R1'."""
    m = __import__("re").search(r"(uvcb|nhep|b30|eth)_(\d{3})_(\d{3,4})", cfg_or_run)
    fuel, pan, charge = m.group(1), m.group(2), m.group(3)
    col = FUEL_STYLE[fuel][0]
    return col, CHARGE_LS.get(charge, "-"), CHARGE_MARKER.get(charge, "o"), f"{FUEL_LABEL[fuel]} {int(charge)} g / {pan} mm"


def stacked_key(artists):
    """Legenden-Schluessel fuer eine Linienart/Flaeche in mehreren Farben: die Farben uebereinander gestapelt (Linien
    bzw. Streifen ueber die volle Breite). HandlerTuple teilt die Breite auf -- eine durchgezogene Linie in drei Farben
    sieht dann gestrichelt aus. Aufruf: fig.legend(handles, labels, handler_map=STACKED_MAP) mit
    handles = [..., stacked_key([Line2D([], [], color=c, ls="-") for c in farben]), ...]."""
    return _StackedKey(artists)


class _StackedKey(tuple):
    pass


def _stacked_handler():
    from matplotlib.legend_handler import HandlerBase
    from matplotlib.lines import Line2D
    from matplotlib.patches import Rectangle

    class _H(HandlerBase):
        def create_artists(self, legend, orig, xd, yd, width, height, fontsize, trans):
            n, out = len(orig), []
            for i, a in enumerate(orig):
                if isinstance(a, Line2D):
                    y = height * (n - i) / (n + 1) - yd
                    out.append(Line2D([-xd, width - xd], [y, y], color=a.get_color(), ls=a.get_linestyle(),
                                      lw=a.get_linewidth(), transform=trans))
                else:
                    h = height / n
                    out.append(Rectangle((-xd, height - (i + 1) * h - yd), width, h, facecolor=a.get_facecolor(),
                                         edgecolor="none", transform=trans))
            return out
    return {_StackedKey: _H()}


STACKED_MAP = _stacked_handler()


from contextlib import contextmanager


@contextmanager
def paper_style(font_size: float = 10.0):
    """Paper-Stil nur innerhalb des with-Blocks (Figur erzeugen UND speichern darin). update_all importiert viele
    Plot-Skripte in einen Prozess; global gesetztes usetex wuerde sonst die Arbeitsstil-Figuren danach brechen."""
    global _USETEX
    old = _USETEX
    with mpl.rc_context():
        try:
            yield apply_paper_style(font_size)
        finally:
            _USETEX = old
