"""Genera gli schemi SVG semplificati per la lezione stream-pipeline."""
W, H = 600, 200
T = {
 "it": dict(ing="ingresso (slave)", usc="uscita (master)", ffv="FF vuoto", en="enable", pieno="pieno?", sel="seleziona",
            slot="slot pieno", svuota="svuota", s2m="taglia ready, latenza 0", m2s="taglia valid+payload, latenza 1",
            fwd="dati in avanti: 1 ciclo di ritardo"),
 "en": dict(ing="input (slave)", usc="output (master)", ffv="FF empty", en="enable", pieno="full?", sel="select",
            slot="slot full", svuota="clear", s2m="cuts ready, latency 0", m2s="cuts valid+payload, latency 1",
            fwd="forward data: 1 cycle of delay"),
 "zh": dict(ing="输入端 (slave)", usc="输出端 (master)", ffv="FF 为空", en="使能", pieno="已满？", sel="选择",
            slot="槽已满", svuota="清空", s2m="切断 ready，延迟 0", m2s="切断 valid+payload，延迟 1",
            fwd="正向数据：延迟 1 个周期"),
}
LANG = "it"

def svg(uid, body, h=H):
    return (f'<svg class="sch" viewBox="0 0 {W} {h}" role="img" xmlns="http://www.w3.org/2000/svg">'
            f'<defs><marker id="ah{uid}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
            f'<path d="M0,0 L10,5 L0,10 z" fill="currentColor"/></marker></defs>'
            + body.replace("@", f"ah{uid}") + '</svg>')

def line(x1, y1, x2, y2, cls="w", arrow=False, pts=None):
    if pts:
        d = "M" + " L".join(f"{x},{y}" for x, y in pts)
        return f'<path class="{cls}" d="{d}"' + (' marker-end="url(#@)"' if arrow else '') + '/>'
    return f'<line class="{cls}" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}"' + (' marker-end="url(#@)"' if arrow else '') + '/>'

def text(x, y, s, anchor="start", cls=""):
    c = f' class="{cls}"' if cls else ""
    return f'<text x="{x}" y="{y}" text-anchor="{anchor}"{c}>{s}</text>'

def ff(x, y, w, h, label):
    return (f'<rect class="ff" x="{x}" y="{y}" width="{w}" height="{h}" rx="3"/>'
            f'<path class="w" d="M{x},{y+h-12} l8,-6 l-8,-6"/>'  # clock triangle
            + text(x + w/2 + 3, y + h/2 + 4, label, "middle"))

def gate(x, y, w, h, label):
    return f'<rect class="g" x="{x}" y="{y}" width="{w}" height="{h}" rx="4"/>' + text(x + w/2, y + h/2 + 4, label, "middle")

def mux(x, y, w, h):
    return (f'<path class="g" d="M{x},{y} L{x+w},{y+10} L{x+w},{y+h-10} L{x},{y+h} z"/>'
            + text(x + w/2, y + h/2 + 4, "mux", "middle"))

def frame():
    return (text(8, 14, T[LANG]["ing"]) + text(W - 8, 14, T[LANG]["usc"], "end"))

def m2s():
    b = frame()
    b += text(24, 38, "valid") + line(8, 46, 246, 46, arrow=True) + ff(250, 28, 60, 36, "FF")
    b += line(310, 46, 592, 46, arrow=True) + text(570, 38, "valid", "end")
    b += text(24, 98, "payload") + line(8, 106, 246, 106, arrow=True) + ff(250, 88, 60, 36, "FF")
    b += line(310, 106, 592, 106, arrow=True) + text(570, 98, "payload", "end")
    # ready path: OR gate
    b += gate(380, 150, 56, 28, "OR")
    b += line(0, 0, 0, 0, pts=[(592, 164), (436, 164)], arrow=True)
    b += line(0, 0, 0, 0, pts=[(380, 164), (8, 164)], arrow=True)
    b += text(24, 156, "ready") + text(570, 156, "ready", "end")
    b += line(0, 0, 0, 0, cls="d", pts=[(340, 46), (340, 140), (400, 140), (400, 150)], arrow=False)
    b += text(346, 134, T[LANG]["ffv"])
    b += line(0, 0, 0, 0, cls="d", pts=[(200, 164), (200, 126), (280, 126), (280, 124)], arrow=True)
    b += text(204, 120, T[LANG]["en"])
    return svg("m2s", b)

def s2m():
    b = frame()
    # valid: OR gate
    b += gate(380, 34, 56, 28, "OR")
    b += text(24, 40, "valid") + line(8, 48, 380, 48, arrow=True)
    b += line(0, 0, 0, 0, pts=[(436, 48), (592, 48)], arrow=True) + text(570, 40, "valid", "end")
    # payload through mux, FF rData in parallel
    b += text(24, 86, "payload") + line(8, 94, 100, 94)
    b += line(0, 0, 0, 0, pts=[(100, 94), (330, 94)], arrow=True)
    b += line(0, 0, 0, 0, pts=[(150, 94), (150, 124), (170, 124)], arrow=True)
    b += ff(170, 108, 60, 32, "FF")
    b += line(0, 0, 0, 0, pts=[(230, 124), (330, 124)], arrow=True)
    b += mux(330, 76, 40, 62)
    b += line(370, 106, 592, 106, arrow=True) + text(570, 98, "payload", "end")
    # ready path with FF
    b += ff(250, 156, 60, 34, "FF")
    b += line(0, 0, 0, 0, pts=[(592, 173), (312, 173)], arrow=True)
    b += text(570, 166, "ready", "end")
    b += line(0, 0, 0, 0, pts=[(250, 173), (8, 173)], arrow=True) + text(24, 166, "ready")
    # FF -> mux select, -> OR (via inversione)
    b += line(0, 0, 0, 0, cls="d", pts=[(280, 156), (280, 150), (350, 150), (350, 138)], arrow=True)
    b += text(356, 152, T[LANG]["sel"])
    b += line(0, 0, 0, 0, cls="d", pts=[(300, 156), (300, 72), (400, 72), (400, 62)], arrow=True)
    b += text(306, 66, T[LANG]["pieno"])
    return svg("s2m", b, 200)

def half():
    b = frame()
    b += text(24, 38, "valid") + line(8, 46, 246, 46, arrow=True) + ff(250, 28, 60, 36, "FF")
    b += line(310, 46, 592, 46, arrow=True) + text(570, 38, "valid", "end")
    b += text(24, 98, "payload") + line(8, 106, 246, 106, arrow=True) + ff(250, 88, 60, 36, "FF")
    b += line(310, 106, 592, 106, arrow=True) + text(570, 98, "payload", "end")
    # ready: from valid FF through NOT
    b += gate(200, 150, 50, 28, "NOT")
    b += line(0, 0, 0, 0, cls="d", pts=[(360, 46), (360, 164), (252, 164)], arrow=True)
    b += text(366, 134, T[LANG]["slot"])
    b += line(0, 0, 0, 0, pts=[(200, 164), (8, 164)], arrow=True) + text(24, 156, "ready")
    b += text(592, 164, "ready (non usato dallo stadio verso l'ingresso)", "end", "n") if False else ""
    b += line(0, 0, 0, 0, cls="d", pts=[(592, 156), (325, 156), (325, 56), (312, 56)], arrow=True)
    b += text(570, 148, "ready", "end") + text(331, 80, T[LANG]["svuota"])
    return svg("half", b)

def combo():
    b = frame()
    def block(x, label, sub):
        s = f'<rect class="g" x="{x}" y="40" width="200" height="110" rx="6"/>'
        s += text(x + 100, 64, label, "middle", "b") + text(x + 100, 84, sub, "middle", "n")
        return s
    b += block(70, "s2mPipe", T[LANG]["s2m"])
    b += block(330, "m2sPipe", T[LANG]["m2s"])
    b += line(8, 100, 70, 100, arrow=True) + line(270, 100, 330, 100, arrow=True) + line(530, 100, 592, 100, arrow=True)
    b += text(14, 92, "valid") + text(14, 118, "payload")
    b += line(70, 134, 8, 134, arrow=True) + line(330, 134, 270, 134, arrow=True) + line(592, 134, 530, 134, arrow=True)
    b += text(14, 148, "ready")
    b += text(300, 176, T[LANG]["fwd"], "middle", "n")
    return svg("combo", b, 190)

def schemes(lang):
    global LANG
    LANG = lang
    return {"m2s": m2s(), "s2m": s2m(), "half": half(), "combo": combo()}

SCHEMES = None

if __name__ == "__main__":
    import sys
    for i, (k, s) in enumerate(schemes(sys.argv[1] if len(sys.argv) > 1 else "it").items()):
        open(f"/tmp/sch{i}.svg", "w").write(s)
