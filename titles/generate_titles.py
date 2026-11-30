#!/usr/bin/env python3
"""
Erzeugt Fusion-Titel-Templates (.setting) fuer DaVinci Resolve (Edit-Seite).

Jeder Titel hat:
  * Text, Schrift, Groesse, Buchstabenabstand und Farbe pro Zeile
  * Animation AN/AUS (Checkbox), Ein-/Ausblenden, Intro-Dauer,
    Tracking-Drift (Buchstabenabstand zieht sich zusammen) und Zoom-Intro
  * Position und Gesamtgroesse

Aufruf:  python generate_titles.py        (schreibt nach ./out)
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")

# Ausrichtung (Text+): -1 links, 0 Mitte, 1 rechts
LEFT, CENTER, RIGHT = -1, 0, 1

T = "(time-comp.RenderStart)"
U = "iif(%s<T1.AnimLen,%s/T1.AnimLen,1)" % (T, T)  # 0..1 Intro-Fortschritt


def s(v):
    return '"' + str(v).replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'


def inp(name, val, expr=None):
    key = name if name.isidentifier() else '["%s"]' % name
    if expr:
        return '%s = Input { Value = %s, Expression = %s, },' % (key, val, s(expr))
    return '%s = Input { Value = %s, },' % (key, val)


def link(name, op, src="Output"):
    return '%s = Input { SourceOp = "%s", Source = "%s", },' % (name, op, src)


def ind(lines, n):
    pad = "\t" * n
    return "\n".join(pad + l if l else l for l in lines)


def tool(name, kind, inputs, pos, user=None):
    body = ["%s = %s {" % (name, kind), "\tInputs = {"]
    body += ["\t\t" + i for i in inputs]
    body.append("\t},")
    if user:
        body.append("\tUserControls = ordered() {")
        body += ["\t\t" + u for u in user]
        body.append("\t},")
    body.append("\tViewInfo = OperatorInfo { Pos = { %s, %s } }," % pos)
    body.append("},")
    return body


def slider(name, label, default, lo, hi, integer=False):
    return ('%s = { LINKS_Name = %s, LINKID_DataType = "Number", INPID_InputControl = "SliderControl", '
            'INP_Default = %s, INP_MinScale = %s, INP_MaxScale = %s, %sINP_External = false, ICS_ControlPage = "Controls", },'
            % (name, s(label), default, lo, hi, "INP_Integer = true, " if integer else ""))


def checkbox(name, label, default):
    return ('%s = { LINKS_Name = %s, LINKID_DataType = "Number", INPID_InputControl = "CheckboxControl", '
            'INP_Integer = true, INP_Default = %s, INP_MinScale = 0, INP_MaxScale = 1, CBC_TriState = false, '
            'INP_External = false, ICS_ControlPage = "Controls", },' % (name, s(label), default))


def text_node(l, idx, host, anim):
    k = l["key"]
    inputs = [
        inp("Width", 1920), inp("Height", 1080), inp("UseFrameFormatSettings", 1),
        '["Gamut.SLogVersion"] = Input { Value = FuID { "SLog2" }, },',
        inp("Center", "{ %s, %s }" % l["center"]),
        inp("LayoutRotation", 1), inp("TransformRotation", 1), inp("Softness1", 1),
        inp("Font", s(l["font"])), inp("Style", s(l["style"])),
        inp("Size", l["size"]),
        inp("VerticalJustificationNew", 3), inp("HorizontalJustificationNew", 3),
        inp("HorizontalLeftCenterRight", l.get("anchor", CENTER)),
        inp("VerticalTopCenterBottom", 0),
        inp("StyledText", s(l["text"])),
    ]
    r, g, b = l["color"]
    for sfx in ("1", "1Clone"):
        inputs += [inp("Red" + sfx, r), inp("Green" + sfx, g), inp("Blue" + sfx, b)]
    if "linespacing" in l:
        inputs.append(inp("LineSpacingClone", l["linespacing"]))
    spacing = l.get("spacing", 1.0)
    inputs.append(inp("Spacing", spacing))
    if host:
        inputs += [inp("AnimOn", 1 if anim else 0), inp("FadeIn", 20), inp("FadeOut", 20),
                   inp("AnimLen", 60), inp("Drift", 0.6), inp("ZoomAmt", 0.05)]
    if l.get("drift") and anim:
        e = "%s.Spacing+iif(T1.AnimOn==1,T1.Drift*(1-%s)^3,0)" % (k, U)
        inputs.append(inp("CharacterSpacingClone", spacing, e))
    else:
        inputs.append(inp("CharacterSpacingClone", spacing, "%s.Spacing" % k))
    user = [slider("Spacing", "Buchstabenabstand", spacing, 0, 6)]
    if host:
        user = [
            checkbox("AnimOn", "Animation", 1 if anim else 0),
            slider("FadeIn", "Einblenden (Frames)", 20, 1, 120, True),
            slider("FadeOut", "Ausblenden (Frames)", 20, 1, 120, True),
            slider("AnimLen", "Intro-Dauer (Frames)", 60, 1, 240, True),
            slider("Drift", "Tracking-Drift", 0.6, 0, 3),
            slider("ZoomAmt", "Zoom-Intro", 0.05, 0, 0.5),
        ] + user
    return tool(k, "TextPlus", inputs, (idx * 110, 0), user)


def build(t):
    layers = t["layers"]
    anim = True
    nodes, names = [], {}
    for i, l in enumerate(layers):
        nodes += text_node(l, i, i == 0, anim)
    last = "T1"
    y = 60

    def merge(name, bg, fg, extra=None):
        ins = [link("Background", bg), link("Foreground", fg), inp("PerformDepthMerge", 0)]
        if extra:
            ins += extra
        return tool(name, "Merge", ins, (330, y))

    if t.get("cutout"):
        nodes += tool("Black", "Background", [
            inp("Width", 1920), inp("Height", 1080), inp("UseFrameFormatSettings", 1),
            '["Gamut.SLogVersion"] = Input { Value = FuID { "SLog2" }, },',
            inp("TopLeftRed", 0), inp("TopLeftGreen", 0), inp("TopLeftBlue", 0), inp("TopLeftAlpha", 1),
        ], (0, 120))
        nodes += merge("Cut", "Black", "T1", [inp("Operator", s("Held Out"))])
        last = "Cut"
        rest = layers[1:]
    else:
        rest = layers[1:]
    prev = last
    for i, l in enumerate(rest, start=2):
        nm = "M%d" % i
        nodes += merge(nm, prev, l["key"])
        prev = nm
        y += 50
    stack = prev

    if t.get("glow"):
        nodes += tool("GlowBlur", "Blur", [
            inp("XBlurSize", t["glow"]), inp("Filter", s("Gaussian")), link("Input", stack)], (440, 120))
        nodes += merge("GlowMerge", "GlowBlur", stack)
        stack = "GlowMerge"

    line = t.get("line")
    if line:
        lx, ly, ln, lh, col = line
        nodes += tool("LineMask", "RectangleMask", [
            inp("MaskWidth", 1920), inp("MaskHeight", 1080),
            inp("Center", "{ %s, %s }" % (lx + ln / 2.0, ly)),
            inp("Width", ln), inp("Height", lh), inp("PixelAspect", "{ 1, 1 }"),
        ], (440, 200))
        nodes += tool("LineBG", "Background", [
            inp("Width", 1920), inp("Height", 1080), inp("UseFrameFormatSettings", 1),
            '["Gamut.SLogVersion"] = Input { Value = FuID { "SLog2" }, },',
            inp("TopLeftRed", col[0]), inp("TopLeftGreen", col[1]), inp("TopLeftBlue", col[2]),
            inp("TopLeftAlpha", 1), link("EffectMask", "LineMask", "Mask"),
        ], (440, 260))
        nodes += tool("LineGrow", "Transform", [
            link("Input", "LineBG"),
            inp("Center", "{ %s, %s }" % (lx, ly)), inp("Pivot", "{ %s, %s }" % (lx, ly)),
            inp("Size", 1, "iif(T1.AnimOn==1,0.001+0.999*%s,1)" % U),
        ], (540, 260))
        nodes += merge("LineMerge", stack, "LineGrow")
        stack = "LineMerge"

    nodes += tool("Zoom", "Transform", [
        link("Input", stack),
        inp("Size", 1, "1+iif(T1.AnimOn==1,T1.ZoomAmt*(1-%s)^3,0)" % U),
    ], (640, 120))
    nodes += tool("Place", "Transform", [link("Input", "Zoom")], (740, 120))
    fade = ("iif(T1.AnimOn==1,iif(%s<T1.FadeIn,%s/T1.FadeIn,"
            "iif(comp.RenderEnd-time<T1.FadeOut,(comp.RenderEnd-time)/T1.FadeOut,1)),1)" % (T, T))
    nodes += tool("Fade", "Merge", [link("Foreground", "Place"), inp("PerformDepthMerge", 0),
                                    inp("Blend", 1, fade)], (840, 120))

    # ---- veroeffentlichte Regler ----
    pub, n, grp = [], 0, 1

    def add(src_op, src, name, **kw):
        nonlocal n
        n += 1
        extra = "".join(", %s = %s" % (a, b) for a, b in kw.items())
        pub.append('Input%d = InstanceInput { SourceOp = "%s", Source = "%s", Name = %s%s, },'
                   % (n, src_op, src, s(name), extra))

    for l in layers:
        k, lab = l["key"], l["label"]
        add(k, "StyledText", lab + ": Text")
        grp += 1
        add(k, "Font", lab + ": Schrift", ControlGroup=grp)
        add(k, "Style", lab + ": Schnitt", ControlGroup=grp)
        add(k, "Size", lab + ": Groesse", Default=l["size"], MinScale=0, MaxScale=0.6)
        add(k, "Spacing", lab + ": Buchstabenabstand", Default=l.get("spacing", 1.0))
        add(k, "Center", lab + ": Position", DefaultX=l["center"][0], DefaultY=l["center"][1])
        if not l.get("nocolor"):
            grp += 1
            r, g, b = l["color"]
            add(k, "Red1Clone", lab + ": Farbe", ControlGroup=grp, Default=r)
            add(k, "Green1Clone", lab + ": Farbe", ControlGroup=grp, Default=g)
            add(k, "Blue1Clone", lab + ": Farbe", ControlGroup=grp, Default=b)
    if line:
        grp += 1
        add("LineBG", "TopLeftRed", "Linie: Farbe", ControlGroup=grp, Default=line[4][0])
        add("LineBG", "TopLeftGreen", "Linie: Farbe", ControlGroup=grp, Default=line[4][1])
        add("LineBG", "TopLeftBlue", "Linie: Farbe", ControlGroup=grp, Default=line[4][2])
        add("LineMask", "Width", "Linie: Laenge", Default=line[2], MinScale=0, MaxScale=1.5)
        add("LineMask", "Height", "Linie: Dicke", Default=line[3], MinScale=0.0005, MaxScale=0.05)
    add("T1", "AnimOn", "Animation AN/AUS", Default=1)
    for src, nm, d in (("FadeIn", "Einblenden (Frames)", 20), ("FadeOut", "Ausblenden (Frames)", 20),
                       ("AnimLen", "Intro-Dauer (Frames)", 60), ("Drift", "Tracking-Drift", 0.6),
                       ("ZoomAmt", "Zoom-Intro", 0.05)):
        add("T1", src, nm, Default=d)
    add("Place", "Center", "Gesamt: Position", DefaultX=0.5, DefaultY=0.5)
    add("Place", "Size", "Gesamt: Groesse", Default=1, MinScale=0.2, MaxScale=3)

    mac = t["id"]
    out = ["{", "\tTools = ordered() {", "\t\t%s = MacroOperator {" % mac,
           "\t\t\tCtrlWZoom = false,", "\t\t\tInputs = ordered() {"]
    out += ["\t\t\t\t" + p for p in pub]
    out += ["\t\t\t},", "\t\t\tOutputs = {",
            '\t\t\t\tMainOutput1 = InstanceOutput { SourceOp = "Fade", Source = "Output", },',
            "\t\t\t},", "\t\t\tViewInfo = GroupInfo { Pos = { 0, 0 } },", "\t\t\tTools = ordered() {"]
    out += ["\t\t\t\t" + x for x in nodes]
    out += ["\t\t\t},", "\t\t},", "\t},", '\tActiveTool = "%s"' % mac, "}", ""]
    return "\n".join(out)


def L(key, label, text, font, style, size, center, color, **kw):
    d = dict(key=key, label=label, text=text, font=font, style=style, size=size, center=center, color=color)
    d.update(kw)
    return d


CREAM = (0.98, 0.93, 0.82)
WHITE = (1.0, 1.0, 1.0)
ICE = (0.86, 0.93, 1.0)
RED = (0.79, 0.19, 0.15)
GOLD = (0.86, 0.70, 0.44)
PINK = (1.0, 0.20, 0.78)
CYAN = (0.35, 0.85, 1.0)

TEMPLATES = [
    dict(id="GD_Titel_01_Serif", file="GD Titel 01 Serif Sommer", layers=[
        L("T1", "Titel", "SOMMER", "Georgia", "Regular", 0.20, (0.5, 0.48), CREAM, spacing=1.05, drift=True),
        L("T2", "Oberzeile", "NACH DEM", "Georgia", "Regular", 0.045, (0.5, 0.70), CREAM, spacing=2.4, drift=True),
    ]),
    dict(id="GD_Titel_02_Signal", file="GD Titel 02 Duenn Signal", glow=14, layers=[
        L("T1", "Titel", "NULLSIGNAL", "Segoe UI", "Light", 0.085, (0.5, 0.5), ICE, spacing=3.2, drift=True),
    ]),
    dict(id="GD_Titel_03_Strasse", file="GD Titel 03 Strasse Fett", layers=[
        L("T1", "Zeile 1", "DIE STADT", "Impact", "Regular", 0.17, (0.07, 0.36), (0.96, 0.92, 0.86), anchor=LEFT),
        L("T2", "Zeile 2", "SCHLÄFT NIE", "Impact", "Regular", 0.17, (0.07, 0.19), RED, anchor=LEFT),
    ]),
    dict(id="GD_Titel_04_RotePhase", file="GD Titel 04 Rote Phase", layers=[
        L("T1", "Titel", "ROTE PHASE", "Georgia", "Regular", 0.06, (0.5, 0.56), WHITE, spacing=3.0, drift=True),
        L("T2", "Untertitel", "REGIE MIRA LENZ", "Segoe UI", "Light", 0.024, (0.5, 0.46), WHITE, spacing=2.8, drift=True),
    ]),
    dict(id="GD_Titel_05_Nachtschicht", file="GD Titel 05 Nachtschicht", layers=[
        L("T1", "Titel", "NACHTSCHICHT", "Segoe UI", "Regular", 0.05, (0.06, 0.45), WHITE, spacing=2.4, anchor=LEFT, drift=True),
        L("T2", "Untertitel", "KAMERA JAN FALK", "Segoe UI", "Light", 0.02, (0.06, 0.37), WHITE, spacing=2.6, anchor=LEFT, drift=True),
    ]),
    dict(id="GD_Titel_06_Gold", file="GD Titel 06 Durchlass Gold", layers=[
        L("T1", "Titel", "DURCHLASS", "Georgia", "Regular", 0.06, (0.09, 0.42), GOLD, spacing=3.2, anchor=LEFT, drift=True),
        L("T2", "Untertitel", "MUSIK VON INA BERG", "Segoe UI", "Light", 0.02, (0.09, 0.34), GOLD, spacing=2.6, anchor=LEFT, drift=True),
    ]),
    dict(id="GD_Titel_07_Lichtecho", file="GD Titel 07 Lichtecho", glow=10,
         line=(0.055, 0.50, 0.40, 0.003, CYAN), layers=[
        L("T1", "Titel", "LICHTECHO", "Segoe UI", "Light", 0.085, (0.055, 0.60), (0.95, 0.98, 1.0), spacing=3.4, anchor=LEFT, drift=True),
        L("T2", "Untertitel", "MUSIK VON NOAH FRANK", "Segoe UI", "Regular", 0.022, (0.055, 0.41), (0.9, 0.95, 1.0), spacing=2.8, anchor=LEFT, drift=True),
    ]),
    dict(id="GD_Titel_08_VideoImText", file="GD Titel 08 Kein Weg zurueck (Video im Text)", cutout=True, layers=[
        L("T1", "Titel", "KEIN WEG\nZURÜCK", "Impact", "Regular", 0.41, (0.5, 0.52), WHITE, nocolor=True, linespacing=0.80),
        L("T2", "Credit links", "REGIE IDA BERG", "Segoe UI", "Semibold", 0.03, (0.03, 0.06), CREAM, anchor=LEFT, spacing=1.4),
        L("T3", "Credit rechts", "KAMERA LEON VOSS", "Segoe UI", "Semibold", 0.03, (0.97, 0.06), CREAM, anchor=RIGHT, spacing=1.4),
    ]),
    dict(id="GD_Titel_09_LetzteFahrt", file="GD Titel 09 Letzte Fahrt", layers=[
        L("T1", "Titel fett", "FAHRT", "Impact", "Regular", 0.30, (0.40, 0.34), (1.0, 0.97, 0.88)),
        L("T2", "Titel Schreibschrift", "Letzte", "Segoe Script", "Bold", 0.20, (0.30, 0.52), PINK),
        L("T3", "Credit links", "REGIE  MARA KERN", "Impact", "Regular", 0.032, (0.04, 0.93), WHITE, anchor=LEFT, spacing=1.1),
        L("T4", "Credit rechts", "KAMERA  LEON VOSS", "Impact", "Regular", 0.032, (0.96, 0.93), WHITE, anchor=RIGHT, spacing=1.1),
    ]),
]


def main():
    os.makedirs(OUT, exist_ok=True)
    for t in TEMPLATES:
        path = os.path.join(OUT, t["file"] + ".setting")
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(build(t))
        print("geschrieben:", path)


if __name__ == "__main__":
    main()
