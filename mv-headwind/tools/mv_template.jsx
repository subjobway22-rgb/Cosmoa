/*
 * MV_HeadwindSensation.jsx
 * After Effects 뮤직비디오 자동 생성 스크립트 (AE CC 2019 이상, 한국어/영어판 모두 동작)
 *
 * 사용법: AE > 파일(File) > 스크립트(Scripts) > 스크립트 파일 실행(Run Script File...) 에서 이 파일 선택.
 *        이 파일 옆에 assets/ 폴더(song.mp3, chars/*.png)가 있어야 합니다.
 *
 * 이 파일은 tools/build_jsx.py 가 tools/timeline.py 의 데이터를 넣어 생성합니다.
 * 타이밍/컷 구성을 바꾸려면 timeline.py 를 고치고 build_jsx.py 를 다시 실행하세요.
 */
(function () {
    var D = /*__TIMELINE__*/;

    // ------------------------------------------------------------------ setup
    var ROOT = File($.fileName).parent;
    var ASSETS = new Folder(ROOT.fsName + "/assets");
    if (!ASSETS.exists) {
        ASSETS = Folder.selectDialog("assets 폴더(song.mp3, chars 폴더가 있는 곳)를 선택하세요");
        if (!ASSETS) { return; }
    }
    var W = D.width, H = D.height, FPS = D.fps, DUR = D.duration;
    var FR = 1 / FPS;

    if (!app.project) { app.newProject(); }
    var proj = app.project;
    app.beginUndoGroup("Build MV - " + D.title);

    var bin = proj.items.addFolder("MV_" + D.title.replace(/ /g, "_"));

    function imp(path) {
        var f = new File(path);
        if (!f.exists) { throw new Error("파일이 없습니다: " + path); }
        var it = proj.importFile(new ImportOptions(f));
        it.parentFolder = bin;
        return it;
    }

    // ---------------------------------------------------------------- helpers
    function rgba(c) { return [c[0], c[1], c[2], 1]; }

    // locale independent: find the n-th parameter of an effect by value type
    function nthParam(fx, kind, n) {
        var want;
        if (kind === "color") { want = [PropertyValueType.COLOR]; }
        else if (kind === "1d") { want = [PropertyValueType.OneD]; }
        else { want = [PropertyValueType.TwoD, PropertyValueType.TwoD_SPATIAL]; }
        var hit = 0;
        for (var i = 1; i <= fx.numProperties; i++) {
            var p = fx.property(i);
            var t;
            try { t = p.propertyValueType; } catch (e) { continue; }
            for (var j = 0; j < want.length; j++) {
                if (t === want[j]) {
                    if (hit === n) { return p; }
                    hit++;
                }
            }
        }
        return null;
    }
    function setParam(fx, kind, n, v) {
        var p = nthParam(fx, kind, n);
        if (!p) { return null; }
        try { p.setValue(v); } catch (e) { }
        return p;
    }

    function dims(prop) {
        var t = prop.propertyValueType;
        if (t === PropertyValueType.TwoD_SPATIAL || t === PropertyValueType.ThreeD_SPATIAL) { return 1; }
        if (t === PropertyValueType.TwoD) { return 2; }
        if (t === PropertyValueType.ThreeD) { return 3; }
        if (t === PropertyValueType.COLOR) { return 4; }
        return 1;
    }
    function easeAll(prop, infl) {
        // try the expected dimension count first, then the others (2D-layer scale differs by version)
        var tries = [dims(prop), 1, 2, 3];
        for (var k = 1; k <= prop.numKeys; k++) {
            for (var t = 0; t < tries.length; t++) {
                var a = [];
                for (var i = 0; i < tries[t]; i++) { a.push(new KeyframeEase(0, infl || 70)); }
                try { prop.setTemporalEaseAtKey(k, a, a); break; } catch (e) { }
            }
        }
    }
    function keys(prop, times, values, ease) {
        prop.setValuesAtTimes(times, values);
        if (ease) { easeAll(prop, ease); }
    }
    function tr(layer, name) {
        return layer.property("ADBE Transform Group").property(name);
    }
    function marker(layer, t, text) {
        layer.property("ADBE Marker").setValueAtTime(t, new MarkerValue(text));
    }
    function shapeLayer(comp, name) {
        var l = comp.layers.addShape();
        l.name = name;
        return l;
    }
    function shapeGroup(l) {
        var g = l.property("ADBE Root Vectors Group").addProperty("ADBE Vector Group");
        return g.property("ADBE Vectors Group");
    }
    function addFill(contents, c) {
        var f = contents.addProperty("ADBE Vector Graphic - Fill");
        f.property("ADBE Vector Fill Color").setValue(rgba(c));
        return f;
    }
    function blur(layer, amount) {
        var fx = layer.property("ADBE Effect Parade").addProperty("ADBE Gaussian Blur 2");
        setParam(fx, "1d", 0, amount);
        return fx;
    }
    // outline: stroke width in px -> stroke-only text in `color`
    function textLayer(comp, str, size, color, tracking, just, outline) {
        var l = comp.layers.addText(str);
        var sp = l.property("ADBE Text Properties").property("ADBE Text Document");
        var td = sp.value;
        try { td.resetCharStyle(); } catch (e) { }
        td.fontSize = size;
        if (outline) {
            td.applyFill = false;
            td.applyStroke = true;
            td.strokeColor = [color[0], color[1], color[2]];
            td.strokeWidth = outline;
        } else {
            td.applyFill = true;
            td.fillColor = [color[0], color[1], color[2]];
            td.applyStroke = false;
        }
        td.tracking = tracking || 0;
        try { td.font = "Arial-BoldMT"; } catch (e2) { }
        td.justification = just || ParagraphJustification.CENTER_JUSTIFY;
        sp.setValue(td);
        return l;
    }

    // ------------------------------------------------------------- lyrics: helpers
    // Bold Mincho for the lyrics. The first installed one is used; install Noto Serif JP (free) for the intended look.
    var JP_FONTS = ["NotoSerifJP-Bold", "NotoSerifCJKjp-Bold", "SourceHanSerif-Bold", "SourceHanSerifJP-Bold",
                    "YuMin-Demibold", "HiraMinProN-W6", "KozMinPr6N-Bold", "MS-PMincho", "MS-Mincho"];
    var jpFont = null;
    function fontInstalled(name) {
        try {
            if (app.fonts && app.fonts.getFontsByPostScriptName) { return app.fonts.getFontsByPostScriptName(name).length > 0; }
        } catch (e) { }
        return null;   // unknown (AE before 24.0): check by reading the text document back
    }
    function applyJpFont(sp, td) {
        if (jpFont === null) {
            jpFont = "";
            for (var i = 0; i < JP_FONTS.length && !jpFont; i++) {
                var ok = fontInstalled(JP_FONTS[i]);
                if (ok === false) { continue; }
                try {
                    td.font = JP_FONTS[i];
                    sp.setValue(td);
                    if (ok || sp.value.font === JP_FONTS[i]) { jpFont = JP_FONTS[i]; }
                } catch (e) { }
            }
            td = sp.value;
        }
        if (jpFont) { try { td.font = jpFont; } catch (e2) { } }
        return td;
    }
    // text layer in the lyric font; lineGap > 0 stacks one character per line (vertical writing)
    function jpText(str, size, color, tracking, lineGap) {
        var l = comp.layers.addText(str);
        var sp = l.property("ADBE Text Properties").property("ADBE Text Document");
        var td = sp.value;
        try { td.resetCharStyle(); td.resetParagraphStyle(); } catch (e) { }
        td.fontSize = size;
        td.applyFill = true;
        td.fillColor = [color[0], color[1], color[2]];
        td.applyStroke = false;
        td.tracking = tracking || 0;
        td.justification = ParagraphJustification.CENTER_JUSTIFY;
        if (lineGap) {
            try { td.autoLeading = false; td.leading = lineGap; } catch (e3) { }
        }
        td = applyJpFont(sp, td);
        sp.setValue(td);
        l.quality = LayerQuality.BEST;
        return l;
    }
    function vertical(str) {
        var out = [];
        for (var i = 0; i < str.length; i++) {
            var ch = str.charAt(i);
            out.push(D.verticalForms[ch] || ch);
        }
        return out.join("\r");
    }
    // text animator: `props` = list of [matchName, value]; returns the range selector
    function textAnimator(L, props) {
        var tp = L.property("ADBE Text Properties");
        var an = tp.property("ADBE Text Animators").addProperty("ADBE Text Animator");
        var idx = an.propertyIndex, i;
        for (i = 0; i < props.length; i++) {
            tp.property("ADBE Text Animators").property(idx).property("ADBE Text Animator Properties").addProperty(props[i][0]);
        }
        tp.property("ADBE Text Animators").property(idx).property("ADBE Text Selectors").addProperty("ADBE Text Selector");
        an = tp.property("ADBE Text Animators").property(idx);
        for (i = 0; i < props.length; i++) {
            an.property("ADBE Text Animator Properties").property(props[i][0]).setValue(props[i][1]);
        }
        return an.property("ADBE Text Selectors").property(1);
    }
    // ---- kinetic type: every character lands within LY.enter s from a tumble / flip / scatter / zoom.
    // Expression selectors drive each character from its index (Based On: characters excluding spaces;
    // amounts stay within ±100 %, so the position animators hold 1000 px and the amount is the offset / 10),
    // so the per-character timing below is the same as in tools/render_preview.py.
    var LYP = D.lyric;
    function exprAnimator(L, props, expr) {
        var tp = L.property("ADBE Text Properties");
        var an = tp.property("ADBE Text Animators").addProperty("ADBE Text Animator");
        var idx = an.propertyIndex, i;
        for (i = 0; i < props.length; i++) {
            tp.property("ADBE Text Animators").property(idx).property("ADBE Text Animator Properties").addProperty(props[i][0]);
        }
        var sel = tp.property("ADBE Text Animators").property(idx).property("ADBE Text Selectors").addProperty("ADBE Text Expressible Selector");
        an = tp.property("ADBE Text Animators").property(idx);
        for (i = 0; i < props.length; i++) {
            an.property("ADBE Text Animator Properties").property(props[i][0]).setValue(props[i][1]);
        }
        sel = an.property("ADBE Text Selectors").property(1);
        try { sel.property("ADBE Text Range Type2").setValue(2); } catch (eB) { }   // characters excluding spaces
        sel.property("ADBE Text Expressible Amount").expression = expr;
        return sel;
    }
    // common head of the selector expressions: k (index in the piece), u (landing progress), e / q (eased / left)
    function kinHead(P, k0, n, lag) {
        // P.ct: when each character is sung (tools/align_lyrics.py); it lands just before
        return "var k=" + k0 + "+textIndex-1;var T=[" + P.ct.join(",") + "];" +
            "var ti=T[Math.min(k,T.length-1)]-" + LYP.lead + ";" +
            (P.first ? "" : "ti=Math.max(ti," + P.inT + "+k*" + LYP.reenter + ");") +
            "var u=(time-" + lag + "-ti)/" + LYP.enter + ";" +
            "var e=u<=0?0:(u>=1?1:1-Math.pow(2,-10*u)),q=1-e;" +
            "seedRandom(k+" + (P.seed * 31) + ",true);var r1=random(-1,1),r2=random(-1,1),r3=random();";
    }
    // one text layer of a piece (a column, or the whole horizontal line): landing, particles small, exit flicker.
    // echo: a copy in the accent colour that trails 0.04 s behind and is only visible while landing.
    function kineticText(L, P, k0, n, lag) {
        var echo = lag > 0;
        var H0 = kinHead(P, k0, n, lag), st = P.style;
        var vis = echo ? "(u>0&&u<1)?100*(1-Math.min(1,u*5)):100" : "100*(1-Math.min(1,Math.max(0,u*" + (st === "zoom" ? 3 : 5) + ")))";
        exprAnimator(L, [["ADBE Text Opacity", 0]], H0 + vis);
        if (st === "flip") {
            exprAnimator(L, [["ADBE Text Scale 3D", [0, 125, 100]]], H0 +
                "var b=u<=0?0:(u>=1?1:1+2.9*Math.pow(u-1,3)+1.9*Math.pow(u-1,2));100*(1-Math.sin(b*Math.PI/2));");
            exprAnimator(L, [["ADBE Text Position 3D", [1000, 1000, 0]]], H0 + "[0,3*q,0];");
            exprAnimator(L, [["ADBE Text Rotation", 100]], H0 + "10*r1*q;");
        } else if (st === "zoom") {
            exprAnimator(L, [["ADBE Text Scale 3D", [340, 340, 100]]], H0 + "100*q;");
        } else if (st === "scatter") {
            exprAnimator(L, [["ADBE Text Scale 3D", [55, 55, 100]]], H0 + "100*q;");
            exprAnimator(L, [["ADBE Text Position 3D", [1000, 1000, 0]]], H0 + "[28*r1*q,20*r2*q,0];");
            exprAnimator(L, [["ADBE Text Rotation", 100]], H0 + "60*r1*q;");
        } else {   // tumble
            exprAnimator(L, [["ADBE Text Scale 3D", [190, 190, 100]]], H0 + "100*q;");
            exprAnimator(L, [["ADBE Text Position 3D", [1000, 1000, 0]]], H0 + "[4*r1*q,(r2>0?-9:9)*q,0];");
            exprAnimator(L, [["ADBE Text Rotation", 100]], H0 + "(35+45*r3)*(r1>0?1:-1)*q;");
        }
        // particles (の が に …) set smaller than kanji
        if (P.flags.indexOf("1") >= 0) {
            exprAnimator(L, [["ADBE Text Scale 3D", [LYP.kana * 100, LYP.kana * 100, 100]]],
                "var k=" + k0 + "+textIndex-1;\"" + P.flags + "\".charAt(k)==\"1\"?100:0;");
        }
        if (P.last && !echo) {
            exprAnimator(L, [["ADBE Text Opacity", 0]], "var k=" + k0 + "+textIndex-1;seedRandom(k+" + (P.seed * 31 + 500) + ",true);" +
                "var tx=" + (P.t1 - LYP.exit) + "+random()*" + (LYP.exit - 0.1) + ";var v=(time-tx)/0.12;" +
                "v<0?0:(v>=1?100:100*(1-[1,0.15,0.9,0.3,0.6][Math.floor(v*5)]));");
        }
    }
    // 「 」 corner lines that shoot out around a vertical piece (Trim Paths)
    function brackets(P, li) {
        var b = P.box, l = shapeLayer(comp, "LYRIC_Brackets_" + li);
        lyricSpan(l, P);
        var g = shapeGroup(l);
        shapePath(g, [[b[2] - 90, b[1]], [b[2], b[1]], [b[2], b[1] + 130]], false);
        var g2 = shapeGroup(l);
        shapePath(g2, [[b[0] + 90, b[3]], [b[0], b[3]], [b[0], b[3] - 130]], false);
        addStroke(g, P.color, 3); addStroke(g2, P.color, 3);
        var tm = l.property("ADBE Root Vectors Group").addProperty("ADBE Vector Filter - Trim");
        var ti = P.first ? P.t0 - 0.1 : P.inT;
        keys(tm.property("ADBE Vector Trim End"), [ti, ti + 0.3], [0, 100], 85);
        tr(l, "ADBE Anchor Point").setValue([0, 0]);
        tr(l, "ADBE Position").setValue([0, 0]);
        if (P.last) { keys(tr(l, "ADBE Opacity"), [P.t1 - 0.25, P.t1 - 0.05], [86, 0], 0); } else { tr(l, "ADBE Opacity").setValue(86); }
    }
    function pieceFade(L, P, aIn, aOut, mx) {
        var t = [], v = [];
        if (P.first) { t.push(P.t0 - 0.1, P.t0 - 0.1 + aIn); v.push(0, mx); }
        if (P.last) { t.push(P.t1 - aOut, P.t1); v.push(mx, 0); }
        if (t.length) { keys(tr(L, "ADBE Opacity"), t, v, 0); } else { tr(L, "ADBE Opacity").setValue(mx); }
    }
    function lyricLook(L, light) {
        var ds = L.property("ADBE Effect Parade").addProperty("ADBE Drop Shadow");
        setParam(ds, "color", 0, light ? [0.04, 0, 0.08, 1] : [1, 1, 1, 1]);
        setParam(ds, "1d", 2, 0);
        setParam(ds, "1d", 3, 24);
        if (light) {
            var gl = L.property("ADBE Effect Parade").addProperty("ADBE Glo2");
            setParam(gl, "1d", 1, 60);
            setParam(gl, "1d", 2, 20);
            setParam(gl, "1d", 3, 0.6);
        }
    }
    function lyricSpan(L, P) { L.inPoint = P.inT; L.outPoint = P.outT; }
    function strokeOnly(L, col, w) {
        var sp = L.property("ADBE Text Properties").property("ADBE Text Document");
        var td = sp.value;
        td.applyFill = false; td.applyStroke = true;
        td.strokeColor = [col[0], col[1], col[2]]; td.strokeWidth = w;
        sp.setValue(td);
    }
    // behind the characters: the key word huge (each character tumbling in), an outlined accent copy,
    // and the whole line in giant outlined type drifting across
    function lyricGhost(P) {
        var out = [], ti = P.first ? P.t0 - 0.1 : P.inT;
        var tumble = "var k=textIndex-1;var u=(time-" + ti + "-k*0.05)/0.4;var e=u<=0?0:(u>=1?1:1-Math.pow(2,-10*u)),q=1-e;" +
            "seedRandom(k+" + (P.seed * 17) + ",true);";
        for (var c = 0; c < 2; c++) {
            var g = jpText(P.key, P.ghostSize, [1, 1, 1], 0);
            if (c) { strokeOnly(g, P.accent, 2); }
            g.name = "LYRIC_Ghost_" + P.key + (c ? "_outline" : "");
            lyricSpan(g, P);
            tr(g, "ADBE Position").setValue([P.ghost[0] + (c ? 18 : 0), P.ghost[1] + P.ghostSize * 0.36 + (c ? 12 : 0)]);
            keys(tr(g, "ADBE Scale"), [ti, P.t1], [[100, 100], [100 + 4 * (P.t1 - ti), 100 + 4 * (P.t1 - ti)]], 0);
            try {
                exprAnimator(g, [["ADBE Text Opacity", 0]], tumble + "100*(1-Math.min(1,Math.max(0,u*3)));");
                exprAnimator(g, [["ADBE Text Scale 3D", [150, 150, 100]]], tumble + "100*q;");
                exprAnimator(g, [["ADBE Text Rotation", 40]], tumble + "random(-100,100)*q;");
            } catch (eG) { }
            pieceFade(g, P, 0.15, 0.3, c ? 55 : D.lyric.ghost * 100);
            out.push(g);
        }
        var txt = P.text.replace(/　/g, " "), bs = LYP.bgSize;
        var bg = jpText(txt, bs, [1, 1, 1], 0);
        strokeOnly(bg, [1, 1, 1], 2);
        bg.name = "LYRIC_Ghost_line";
        lyricSpan(bg, P);
        var span = txt.length * bs + W, y = (P.seed % 2) ? 300 : 790;
        // left edge drifts right to left at 260 px/s (the layer is centred, so add half the line width)
        tr(bg, "ADBE Position").expression = "var x=" + W + "-((time-" + (P.t0 - 0.3) + ")*260)%" + span + "+" +
            ((P.seed % 3 === 0) ? W * 0.2 : 0) + "+" + (txt.length * bs / 2) + ";[x," + (y + bs * 0.36) + "];";
        tr(bg, "ADBE Rotation").setValue(-4.6);
        pieceFade(bg, P, 0.15, 0.3, LYP.bgAlpha * 100);
        out.push(bg);
        return out;
    }
    // shot index -> lyric pieces that start in it (their ghost goes under that shot's characters)
    var ghostsOf = {};
    (function () {
        for (var i = 0; i < D.lyrics.length; i++) {
            var P = D.lyrics[i];
            if (P.mode === "hit") { continue; }
            for (var j = 0; j < D.shots.length; j++) {
                if (D.shots[j].t0 <= P.inT + 0.02 && P.inT + 0.02 < D.shots[j].t1) {
                    (ghostsOf[j] = ghostsOf[j] || []).push(P);
                    break;
                }
            }
        }
    })();

    // ------------------------------------------------------------- footage
    var song = imp(ASSETS.fsName + "/song.mp3");
    // full-body image and close-up bust per character (same file is imported once)
    var foot = [], faceFoot = [], byFile = {};
    function impChar(name) {
        if (!byFile[name]) { byFile[name] = imp(ASSETS.fsName + "/chars/" + name); }
        return byFile[name];
    }
    for (var ci = 0; ci < D.chars.length; ci++) {
        foot.push(impChar(D.chars[ci].file));
        faceFoot.push(impChar(D.chars[ci].faceFile));
    }

    // ---------------------------------------------------------------- comp
    var compName = "MV_Main";
    var comp = proj.items.addComp(compName, W, H, 1, DUR, FPS);
    try { comp.motionBlur = true; comp.shutterAngle = 270; } catch (eMB) { }   // fly-ins in the group shots smear
    comp.parentFolder = bin;
    comp.bgColor = [0, 0, 0];

    // NOTE: new layers are added on top, so build from the bottom of the stack up.

    // audio
    var audio = comp.layers.add(song);
    audio.name = "AUDIO";
    for (var bi = 0; D.offset + bi * D.bar < DUR; bi++) {
        marker(audio, D.offset + bi * D.bar, "" + (bi + 1));
    }

    // control null: BeatPulse (per beat decay) + Intensity (per section)
    var ctrl = comp.layers.addNull(DUR);
    ctrl.name = "CTRL";
    ctrl.enabled = false;
    var fxp = ctrl.property("ADBE Effect Parade");
    var sBeat = fxp.addProperty("ADBE Slider Control");
    sBeat.name = "BeatPulse";
    sBeat.property(1).expression =
        "var bpm=" + D.bpm + ", off=" + D.offset + ";\n" +
        "var b=(time-off)*bpm/60;\n" +
        "b<0 ? 0 : Math.exp(-(b-Math.floor(b))*5);";
    var sInt = fxp.addProperty("ADBE Slider Control");
    sInt.name = "Intensity";
    var it = [], iv = [];
    for (var si = 0; si < D.sections.length; si++) {
        it.push(D.sections[si].t0);
        iv.push(D.sections[si].intensity);
        marker(ctrl, D.sections[si].t0, D.sections[si].name);
    }
    var ip = sInt.property(1);
    ip.setValuesAtTimes(it, iv);
    for (var k = 1; k <= ip.numKeys; k++) { ip.setInterpolationTypeAtKey(k, KeyframeInterpolationType.HOLD); }

    var CTRL = 'thisComp.layer("CTRL")';
    // gentle beat pulse, only in the loud sections (no position shake)
    var EXP_PULSE_SCALE =
        "var c=" + CTRL + "; var p=c.effect(\"BeatPulse\")(1)*Math.max(0,(c.effect(\"Intensity\")(1)-0.5)/0.5);\n" +
        "mul(value, 1+0.012*p);";

    // background gradient
    var bg = comp.layers.addSolid([0, 0, 0], "BG_Gradient", W, H, 1, DUR);
    var ramp = bg.property("ADBE Effect Parade").addProperty("ADBE Ramp");
    setParam(ramp, "2d", 0, [W / 2, 0]);
    setParam(ramp, "2d", 1, [W / 2, H]);
    var cTop = nthParam(ramp, "color", 0), cBot = nthParam(ramp, "color", 1);
    var tt = [], vt = [], vb = [];
    for (si = 0; si < D.sections.length; si++) {
        var S = D.sections[si];
        if (si > 0) {
            var P = D.sections[si - 1];
            tt.push(S.t0 - 0.15); vt.push(rgba(P.top)); vb.push(rgba(P.bottom));
            tt.push(S.t0 + 0.45); vt.push(rgba(S.top)); vb.push(rgba(S.bottom));
        } else {
            tt.push(0); vt.push(rgba(S.top)); vb.push(rgba(S.bottom));
        }
    }
    if (cTop && cBot) { cTop.setValuesAtTimes(tt, vt); cBot.setValuesAtTimes(tt, vb); }

    // light leaks (soft coloured blobs, screen blend)
    var leakCols = [[1, 0.48, 0.71], [1, 0.81, 0.44], [0.48, 0.66, 1]];
    for (var li = 0; li < leakCols.length; li++) {
        var lk = shapeLayer(comp, "FX_LightLeak_" + (li + 1));
        var lc = shapeGroup(lk);
        lc.addProperty("ADBE Vector Shape - Ellipse").property("ADBE Vector Ellipse Size").setValue([1100, 900]);
        addFill(lc, leakCols[li]);
        blur(lk, 260);
        lk.blendingMode = BlendingMode.SCREEN;
        tr(lk, "ADBE Position").expression =
            "[" + W / 2 + "+Math.sin(time*0.11+" + li * 2.1 + ")*700, " + H / 2 + "+Math.cos(time*0.09+" + li * 1.3 + ")*380];";
        tr(lk, "ADBE Opacity").expression =
            "var I=" + CTRL + ".effect(\"Intensity\")(1); 20+50*I;";
    }

    // light rays (chorus only)
    var rays = shapeLayer(comp, "FX_LightRays");
    var rc = shapeGroup(rays);
    var rect = rc.addProperty("ADBE Vector Shape - Rect");
    rect.property("ADBE Vector Rect Size").setValue([110, 1700]);
    rect.property("ADBE Vector Rect Position").setValue([0, -850]);
    addFill(rc, [1, 1, 1]);
    var rep = rc.addProperty("ADBE Vector Filter - Repeater");
    rep.property("ADBE Vector Repeater Copies").setValue(16);
    var rept = rep.property("ADBE Vector Repeater Transform");
    try { rept.property("ADBE Vector Repeater Position").setValue([0, 0]); } catch (e3) { }
    rept.property("ADBE Vector Repeater Rotation").setValue(22.5);
    blur(rays, 45);
    rays.blendingMode = BlendingMode.ADD;
    tr(rays, "ADBE Position").setValue([W / 2, H * 0.36]);
    tr(rays, "ADBE Rotate Z").expression = "time*6;";
    tr(rays, "ADBE Opacity").expression =
        "var I=" + CTRL + ".effect(\"Intensity\")(1); Math.max(0,(I-0.5)/0.5)*16;";

    // particles (precomp, used twice: behind and in front of the characters)
    var pc = proj.items.addComp("FX_Particles", W, H, 1, DUR + 60, FPS);
    pc.parentFolder = bin;
    var pcols = [[1, 1, 1], [1, 0.75, 0.88], [1, 0.9, 0.65]];
    for (var pi = 0; pi < 70; pi++) {
        var dot = shapeLayer(pc, "dot_" + (pi + 1));
        var dc = shapeGroup(dot);
        dc.addProperty("ADBE Vector Shape - Ellipse").property("ADBE Vector Ellipse Size").setValue([12, 12]);
        addFill(dc, pcols[pi % 3]);
        tr(dot, "ADBE Position").expression =
            "seedRandom(index,true);\n" +
            "var x0=random(0,thisComp.width), sp=random(25,110), ph=random(0,2000), amp=random(10,70), fr=random(0.2,0.8);\n" +
            "var span=thisComp.height+200;\n" +
            "var y=thisComp.height+100-((time*sp+ph)%span);\n" +
            "[x0+Math.sin(time*fr+index)*amp, y];";
        tr(dot, "ADBE Scale").expression = "seedRandom(index,true); var s=random(25,160); [s,s];";
        tr(dot, "ADBE Opacity").expression =
            "seedRandom(index,true); var b=random(35,100), f=random(1,4); b*(0.55+0.45*Math.sin(time*f+index));";
    }
    var pBack = comp.layers.add(pc);
    pBack.name = "FX_Particles_Back";
    pBack.blendingMode = BlendingMode.ADD;
    tr(pBack, "ADBE Opacity").expression = "var I=" + CTRL + ".effect(\"Intensity\")(1); 35+65*I;";

    // headwind streaks (precomp): thin white lines flying right -> left, used in profile / close-up shots
    var wc = proj.items.addComp("FX_Wind", W, H, 1, DUR + 60, FPS);
    wc.parentFolder = bin;
    for (var wi = 0; wi < D.wind.length; wi++) {
        var wv = D.wind[wi];   // y, length, thickness, speed, phase, opacity
        var wl = shapeLayer(wc, "streak_" + (wi + 1));
        var wg = shapeGroup(wl);
        var wr = wg.addProperty("ADBE Vector Shape - Rect");
        wr.property("ADBE Vector Rect Size").setValue([wv[1], wv[2]]);
        wr.property("ADBE Vector Rect Roundness").setValue(wv[2] / 2);
        addFill(wg, [1, 1, 1]);
        tr(wl, "ADBE Opacity").setValue(wv[5] * 100);
        tr(wl, "ADBE Position").expression =
            "var L=" + wv[1] + ", span=thisComp.width+L+400;\n" +
            "[thisComp.width+200-((time*" + wv[3] + "+" + wv[4] + ")%span)+L/2, " + wv[0] + "];";
    }
    // back: behind the characters; front: same streaks 19 s later, fainter
    function windLayer(t0, t1, opacity, front) {
        var l = comp.layers.add(wc);
        l.name = front ? "FX_Wind_Front" : "FX_Wind";
        l.startTime = front ? -19 : 0;
        l.inPoint = t0; l.outPoint = t1;
        l.blendingMode = BlendingMode.ADD;
        tr(l, "ADBE Opacity").setValue(opacity);
        return l;
    }

    // ---------------------------------------------------------- characters
    // opts: plain (no beat pulse: used for masked panels), face (bust image), glow (rim glow factor), noShadow
    function charLayer(ci, t0, t1, opts) {
        opts = opts || {};
        var c = D.chars[ci];
        var L = comp.layers.add(opts.face ? faceFoot[ci] : foot[ci]);
        L.name = c.no + "_" + c.label + (opts.face ? "_face" : "");
        L.inPoint = t0;
        L.outPoint = t1;
        // the art is 4x upscaled and mostly shown smaller: resample it with the best filter
        try { L.quality = LayerQuality.BEST; } catch (eq) { }
        try { L.samplingQuality = LayerSamplingQuality.BICUBIC; } catch (es) { }
        // soft coloured rim glow (Drop Shadow with distance 0)
        if (!opts.noShadow) {
            var g = (opts.glow === undefined ? 1 : opts.glow) * c.glow;
            var ds = L.property("ADBE Effect Parade").addProperty("ADBE Drop Shadow");
            setParam(ds, "color", 0, rgba(c.accent));
            var op = nthParam(ds, "1d", 0);
            if (op) { try { op.setValue(190 * g); } catch (e) { try { op.setValue(75 * g); } catch (e2) { } } }
            setParam(ds, "1d", 2, 0);     // distance
            setParam(ds, "1d", 3, 70);    // softness
        }
        // no beat pulse on the characters (it read as twitching): they move with their own keys and the camera
        return L;
    }
    function place(L, anchor, t0, t1, p0, p1, s0, s1) {
        tr(L, "ADBE Anchor Point").setValue(anchor);
        keys(tr(L, "ADBE Position"), [t0, t1], [p0, p1], 40);
        keys(tr(L, "ADBE Scale"), [t0, t1], [[s0, s0], [s1, s1]], 40);
    }
    function fadeIn(L, t0, dur) {
        keys(tr(L, "ADBE Opacity"), [t0, t0 + dur], [0, 100], 0);
    }
    function silhouette(L, col, glitter) {
        var f = L.property("ADBE Effect Parade").addProperty("ADBE Fill");
        setParam(f, "color", 0, rgba(col));
        try { f.moveTo(1); } catch (e) { }   // fill first, rim glow after
        if (glitter) {
            var nz = L.property("ADBE Effect Parade").addProperty("ADBE Noise");
            setParam(nz, "1d", 0, 45);
            try { nz.moveTo(2); } catch (e2) { }
        }
    }
    function solid(col, name, t0, t1, w, h) {
        var s = comp.layers.addSolid([col[0], col[1], col[2]], name, w || W, h || H, 1, DUR);
        s.inPoint = t0; s.outPoint = t1;
        return s;
    }
    function adjustment(name, t0, t1, h) {
        var a = solid([1, 1, 1], name, t0, t1, W, h || H);
        a.adjustmentLayer = true;
        return a;
    }
    // screen point -> layer point for a layer at pos/scale%/anchor (no rotation)
    function toLayer(pt, anchor, pos, sc) {
        return [(pt[0] - pos[0]) / (sc / 100) + anchor[0], (pt[1] - pos[1]) / (sc / 100) + anchor[1]];
    }
    function maskPoly(L, pts) {
        var m = L.property("ADBE Mask Parade").addProperty("ADBE Mask Atom");
        var sh = new Shape();
        sh.vertices = pts; sh.closed = true;
        m.property("ADBE Mask Shape").setValue(sh);
        return m;
    }
    function maskEllipse(L, c, r) {
        var kk = 0.5523, m = L.property("ADBE Mask Parade").addProperty("ADBE Mask Atom");
        var sh = new Shape();
        sh.vertices = [[c[0], c[1] - r], [c[0] + r, c[1]], [c[0], c[1] + r], [c[0] - r, c[1]]];
        sh.inTangents = [[-kk * r, 0], [0, -kk * r], [kk * r, 0], [0, kk * r]];
        sh.outTangents = [[kk * r, 0], [0, kk * r], [-kk * r, 0], [0, -kk * r]];
        sh.closed = true;
        m.property("ADBE Mask Shape").setValue(sh);
        return m;
    }
    function shapePath(contents, pts, closed) {
        var g = contents.addProperty("ADBE Vector Shape - Group");
        var sh = new Shape();
        sh.vertices = pts; sh.closed = !!closed;
        g.property("ADBE Vector Shape").setValue(sh);
        return g;
    }
    function addStroke(contents, col, width) {
        var s = contents.addProperty("ADBE Vector Graphic - Stroke");
        s.property("ADBE Vector Stroke Color").setValue(rgba(col));
        s.property("ADBE Vector Stroke Width").setValue(width);
        return s;
    }
    // face width in pixels of the bust image
    function facePx(ci) { return D.chars[ci].faceW * faceFoot[ci].width; }
    // face centre in the bust image; lift moves it up by that many face widths (eye shot)
    function faceAnchor(ci, lift) {
        var f = D.chars[ci].face, w = faceFoot[ci].width, h = faceFoot[ci].height;
        return [f[0] * w, f[1] * h - (lift || 0) * facePx(ci)];
    }
    function tintLayers(s) {
        var a = adjustment("TINT_" + s.section, s.t0, s.t1);
        var tf = a.property("ADBE Effect Parade").addProperty("ADBE Tint");
        setParam(tf, "color", 0, rgba(s.tint[0]));
        setParam(tf, "color", 1, rgba(s.tint[1]));
        var sl = shapeLayer(comp, "SCANLINES");
        sl.inPoint = s.t0; sl.outPoint = s.t1;
        var sc = shapeGroup(sl);
        sc.addProperty("ADBE Vector Shape - Rect").property("ADBE Vector Rect Size").setValue([W + 40, 2]);
        addFill(sc, [0, 0, 0]);
        var rp = sc.addProperty("ADBE Vector Filter - Repeater");
        rp.property("ADBE Vector Repeater Copies").setValue(Math.ceil(H / 6) + 2);
        rp.property("ADBE Vector Repeater Transform").property("ADBE Vector Repeater Position").setValue([0, 6]);
        tr(sl, "ADBE Position").setValue([W / 2, 0]);
        tr(sl, "ADBE Opacity").setValue(22);
    }

    // pattern precomps (one per character, built on first use)
    var patternComps = {};
    function patternComp(ci, col) {
        if (patternComps[ci]) { return patternComps[ci]; }
        var P = D.frame.pattern, c = D.chars[ci];
        var pcmp = proj.items.addComp("PAT_" + c.label, W, H, 1, DUR, FPS);
        pcmp.parentFolder = bin;
        pcmp.layers.addSolid([col[0], col[1], col[2]], "PAT_BG", W, H, 1, DUR);
        var nl = pcmp.layers.addNull(DUR);
        nl.name = "SCROLL";
        var na = tr(nl, "ADBE Anchor Point").value;
        tr(nl, "ADBE Position").setValue([0, 0]);
        tr(nl, "ADBE Position").expression =
            "var c=" + P.cell + ", v=" + P.speed + "; [(time*v)%c, (time*v)%(2*c)];";
        var r = P.ring * facePx(ci);
        var anc = faceAnchor(ci), sc = P.icon / (2 * r) * 100;
        for (var row = -2; row <= Math.ceil(H / P.cell); row++) {
            for (var col2 = -1; col2 <= Math.ceil(W / P.cell); col2++) {
                var L = pcmp.layers.add(faceFoot[ci]);
                L.parent = nl;
                maskEllipse(L, anc, r);
                tr(L, "ADBE Anchor Point").setValue(anc);
                var x = col2 * P.cell + (Math.abs(row) % 2) * P.cell / 2 + P.cell / 2;
                var y = row * P.cell + P.cell / 2;
                tr(L, "ADBE Position").setValue([x + na[0], y + na[1]]);
                tr(L, "ADBE Scale").setValue([sc, sc]);
            }
        }
        patternComps[ci] = pcmp;
        return pcmp;
    }

    // ------------------------------------------------------- profile shot
    // gradient in the character's colours, light, sliding band, huge outlined name, headwind streaks,
    // a motion echo and the character large (cut at the thighs) sliding in against the wind.
    function profileX(s) { return s.card ? D.frame.flat.xcard : W / 2 - s.dir * D.frame.flat.x; }
    // close-up panel: side (1 = right) and its slanted edge x (given for the right side)
    function panelSide(s) { return s.card ? [1, D.frame.flat.panelCard] : [s.dir, D.frame.flat.panel]; }
    function mirror(sd, x) { return sd > 0 ? x : W - x; }
    function profilePanel(s) {
        var F = D.frame.flat, c = s.chars[0], ch = D.chars[c], t0 = s.t0, t1 = s.t1;
        var ps = panelSide(s), sd = ps[0], px = ps[1];
        var poly = [[px + F.slant, 80], [W + 60, 80], [W + 60, H - 80], [px - F.slant, H - 80]];
        for (var q = 0; q < 4; q++) { poly[q] = [mirror(sd, poly[q][0]), poly[q][1]]; }
        var slide = [[sd * 700, 0], [0, 0]];
        // fill (shape layer at the comp origin, slid in with its position)
        var pf = shapeLayer(comp, "PROFILE_Panel_" + ch.label);
        pf.inPoint = t0; pf.outPoint = t1;
        var pg = shapeGroup(pf);
        shapePath(pg, poly, true);
        var pc = [s.pal[1][0] * 0.75 + ch.accent[0] * 0.25, s.pal[1][1] * 0.75 + ch.accent[1] * 0.25, s.pal[1][2] * 0.75 + ch.accent[2] * 0.25];
        addFill(pg, pc);
        tr(pf, "ADBE Anchor Point").setValue([0, 0]);
        keys(tr(pf, "ADBE Position"), [t0, t0 + 0.45], slide, 80);
        // the close-up, masked to the panel
        var B = charLayer(c, t0, t1, { face: true, plain: true, noShadow: true });
        B.name = ch.no + "_" + ch.label + "_panel";
        var fa = faceAnchor(c), sc = F.faceW / facePx(c) * 100;
        var fin = [mirror(sd, (px + W) / 2 + 40), F.faceY];
        var lp = [];
        for (q = 0; q < 4; q++) { lp.push(toLayer(poly[q], fa, fin, sc)); }
        maskPoly(B, lp);
        tr(B, "ADBE Anchor Point").setValue(fa);
        tr(B, "ADBE Scale").setValue([sc, sc]);
        keys(tr(B, "ADBE Position"), [t0, t0 + 0.45], [[fin[0] + sd * 700, fin[1]], fin], 80);
        // glowing accent edge + thin inner rule
        var pe = shapeLayer(comp, "PROFILE_PanelEdge_" + ch.label);
        pe.inPoint = t0; pe.outPoint = t1;
        var e1 = shapeGroup(pe);
        shapePath(e1, [poly[0], poly[3]], false);
        addStroke(e1, [ch.accent[0] * 0.5 + 0.5, ch.accent[1] * 0.5 + 0.5, ch.accent[2] * 0.5 + 0.5], 6);
        var e2 = shapeGroup(pe);
        shapePath(e2, [[poly[0][0] - sd * 22, poly[0][1]], [poly[3][0] - sd * 22, poly[3][1]]], false);
        addStroke(e2, ch.accent, 2).property("ADBE Vector Stroke Opacity").setValue(45);
        tr(pe, "ADBE Anchor Point").setValue([0, 0]);
        keys(tr(pe, "ADBE Position"), [t0, t0 + 0.45], slide, 80);
        var gl = pe.property("ADBE Effect Parade").addProperty("ADBE Glo2");
        // Glow params by type: 0 based-on (popup), 1 threshold %, 2 radius, 3 intensity
        setParam(gl, "1d", 1, 40);
        setParam(gl, "1d", 2, 30);
        setParam(gl, "1d", 3, 2.0);
    }
    function profileShot(s) {
        var F = D.frame.flat, c = s.chars[0], ch = D.chars[c], acc = ch.accent;
        var t0 = s.t0, t1 = s.t1, xc = profileX(s);
        var bgL = solid([0, 0, 0], "PROFILE_BG_" + ch.label, t0, t1);
        var rp = bgL.property("ADBE Effect Parade").addProperty("ADBE Ramp");
        setParam(rp, "2d", 0, [0, 0]);
        setParam(rp, "color", 0, rgba(s.pal[0]));
        setParam(rp, "2d", 1, [W, H]);
        setParam(rp, "color", 1, rgba(s.pal[1]));

        var lt = shapeLayer(comp, "PROFILE_Light");
        lt.inPoint = t0; lt.outPoint = t1;
        var lg = shapeGroup(lt);
        lg.addProperty("ADBE Vector Shape - Ellipse").property("ADBE Vector Ellipse Size").setValue([900, 820]);
        addFill(lg, acc);
        blur(lt, 230);
        lt.blendingMode = BlendingMode.SCREEN;
        tr(lt, "ADBE Position").setValue([xc, 430]);
        tr(lt, "ADBE Opacity").setValue(38);

        var bd = shapeLayer(comp, "PROFILE_Band");
        bd.inPoint = t0; bd.outPoint = t1;
        var hw = F.band / 2, sl = 260;
        var bg1 = shapeGroup(bd);
        shapePath(bg1, [[-hw + sl, -H / 2], [hw + sl, -H / 2], [hw - sl, H / 2], [-hw - sl, H / 2]], true);
        addFill(bg1, acc).property("ADBE Vector Fill Opacity").setValue(16);
        var bg2 = shapeGroup(bd);
        shapePath(bg2, [[-hw + sl, -H / 2], [-hw - sl, H / 2]], false);
        addStroke(bg2, acc, 5).property("ADBE Vector Stroke Opacity").setValue(55);
        keys(tr(bd, "ADBE Position"), [t0, t0 + 0.45, t1], [[xc + 900, H / 2], [xc + 10, H / 2], [xc - 30, H / 2]], 70);

        var big = textLayer(comp, ch.label, F.bigName, acc, 0, ParagraphJustification.CENTER_JUSTIFY, 3);
        big.name = "PROFILE_BigName_" + ch.label;
        big.inPoint = t0; big.outPoint = t1;
        tr(big, "ADBE Opacity").setValue(30);
        // hidden while a lyric is on screen (its ghost key word takes this place)
        var bt = [], bv = [];
        for (var bi = 0; bi < D.lyrics.length; bi++) {
            var BP = D.lyrics[bi];
            if (BP.mode === "hit" || BP.outT <= t0 || BP.inT >= t1) { continue; }
            var u0 = Math.max(t0, BP.inT), u1 = Math.min(t1, BP.outT);
            if (bt.length && u0 <= bt[bt.length - 1] + 0.01) {   // overlapping lines: merge
                bt[bt.length - 1] = Math.max(bt[bt.length - 1], u1);
            } else { bt.push(u0, u1); bv.push(0, 30); }
        }
        if (bt.length && bt[bt.length - 1] >= t1 - 0.01) { bt.pop(); bv.pop(); }
        if (bt.length) {
            if (bt[0] > t0 + 0.01) { bt.unshift(t0); bv.unshift(30); }
            keys(tr(big, "ADBE Opacity"), bt, bv, 0);
            var bo = tr(big, "ADBE Opacity");
            for (bi = 1; bi <= bo.numKeys; bi++) {
                try { bo.setInterpolationTypeAtKey(bi, KeyframeInterpolationType.HOLD); } catch (eK) { }
            }
        }
        tr(big, "ADBE Position").expression = "[" + (W / 2 + 260) + "-(time-" + t0 + ")*70, " + (650 + F.bigName * 0.36) + "];";

        windLayer(t0, t1, 75, false);
        profilePanel(s);

        var bw = foot[c].width, bh = foot[c].height, bsc = F.height / bh * 100;
        var pk = [t0, t0 + 0.55, t1], pv = [[xc + F.slide, F.top], [xc + 25, F.top], [xc - 25, F.top]];
        var echo = charLayer(c, t0, t1, { noShadow: true });
        echo.name = "ECHO_" + ch.label;
        silhouette(echo, acc, false);
        tr(echo, "ADBE Anchor Point").setValue([bw / 2, 0]);
        var ev = [];
        for (var q = 0; q < pv.length; q++) { ev.push([pv[q][0] + F.echo, pv[q][1]]); }
        keys(tr(echo, "ADBE Position"), [t0 + 0.1, t0 + 0.65, t1 + 0.1], ev, 80);
        keys(tr(echo, "ADBE Scale"), [t0, t1], [[bsc, bsc], [bsc * F.push, bsc * F.push]], 40);
        tr(echo, "ADBE Opacity").setValue(35);

        var L = charLayer(c, t0, t1, { glow: 0.6 });
        tr(L, "ADBE Anchor Point").setValue([bw / 2, 0]);
        keys(tr(L, "ADBE Position"), pk, pv, 80);
        keys(tr(L, "ADBE Scale"), [t0, t1], [[bsc, bsc], [bsc * F.push, bsc * F.push]], 40);

        windLayer(t0, t1, 30, true);
    }

    // ---------------------------------------------------------- group shots
    // duo / lineup / sil: members overlap in depth rows (front = s.chars[0]) instead of standing in a line.
    // Back rows are darker and blurred; each row pans at its own speed; members rise in, back row first.
    function formation(s) {
        var F = s.type === "duo" ? D.frame.duo : D.frame.lineup;
        var t0 = s.t0, t1 = s.t1, d = s.dir, n = F.slots.length;
        var order = [];
        for (var k = 0; k < n; k++) { order.push(k); }
        order.sort(function (a, b) { return F.slots[a][2] - F.slots[b][2]; });   // smallest (back) first
        for (var rank = 0; rank < n; rank++) {
            k = order[rank];
            var sl = F.slots[k], c = s.chars[k];
            var L = charLayer(c, t0, t1, { glow: 1 - sl[3] });
            var bw = foot[c].width, bh = foot[c].height, sc = sl[2] / bh * 100;
            var x = W / 2 + sl[0] * (s.type === "duo" ? d : 1), dr = F.drift[k];
            var d1 = t0 + rank * 0.06, dur = Math.max(0.6, t1 - d1);
            var xa = x + d * dr / 2, xb = x - d * dr / 2;
            tr(L, "ADBE Anchor Point").setValue([bw / 2, 0]);
            keys(tr(L, "ADBE Position"), [d1, d1 + 0.5, t1],
                 [[xa, sl[1] + F.rise], [xa + (xb - xa) * 0.5 / dur, sl[1]], [xb, sl[1]]], 60);
            var sEnd = s.fadeout ? sc * F.outro : sc * F.push;
            keys(tr(L, "ADBE Scale"), [t0, t1], [[sc, sc], [sEnd, sEnd]], 30);
            var op = tr(L, "ADBE Opacity");
            if (s.type === "sil") {
                silhouette(L, SILCOL[s.mode] || SILCOL.dark, s.mode === "glitter");
                L.name = "SIL_" + L.name;
            } else if (sl[3] > 0) {
                var bc = L.property("ADBE Effect Parade").addProperty("ADBE Brightness & Contrast 2");
                setParam(bc, "1d", 0, -sl[3] * 100);
            }
            if (sl[4] > 0) { blur(L, sl[4] / (sc / 100)); }
            if (s.fadeout) {
                keys(op, [d1, d1 + 0.6, t0 + 2.4, t0 + 3.2], [0, 100, 100, 0], 30);
            } else {
                keys(op, [d1, d1 + 0.3], [0, 100], 0);
            }
        }
    }


    // ------------------------------------------------------ anime group shots (lineup / duo)
    // Members smash in on the beat with accent after-images and motion blur (back row first, the front
    // member last), a camera null (CAM_<shot>: Zoom / PanX / PanY / Roll) moves every member with its
    // depth parallax, and each landing fires a shockwave ring, a star burst, focus lines and a flash.
    var GR = D.group;
    function slider(L, name, ks) {
        var fx = L.property("ADBE Effect Parade").addProperty("ADBE Slider Control");
        fx.name = name;
        var t = [], v = [];
        for (var i = 0; i < ks.length; i++) { t.push(ks[i][0]); v.push(ks[i][1]); }
        keys(fx.property(1), t, v, 60);
        return fx;
    }
    function camExpr(cam, par, what) {
        var h = "var c=thisComp.layer(\"" + cam + "\");var z=c.effect(\"Zoom\")(1)/100,px=c.effect(\"PanX\")(1)," +
            "py=c.effect(\"PanY\")(1),rd=c.effect(\"Roll\")(1),k=" + par + ";var ze=1+(z-1)*k;";
        if (what === "pos") {
            return h + "var r=degreesToRadians(rd),vx=(value[0]-" + W / 2 + ")*ze-px*k,vy=(value[1]-" + H / 2 + ")*ze-py*k;" +
                "[" + W / 2 + "+vx*Math.cos(r)-vy*Math.sin(r)," + H / 2 + "+vx*Math.sin(r)+vy*Math.cos(r)];";
        }
        if (what === "scale") { return h + "[value[0]*ze,value[1]*ze];"; }
        return h + "value+rd;";
    }
    // overshooting landing (back-out ease): start, 110 % past the target, target
    function landKeys(prop, ti, from, to) {
        var over;
        if (from instanceof Array) {
            over = [];
            for (var i = 0; i < from.length; i++) { over.push(to[i] + (to[i] - from[i]) * 0.1); }
        } else { over = to + (to - from) * 0.1; }
        keys(prop, [ti, ti + GR.enter * 0.55, ti + GR.enter], [from, over, to], 70);
    }
    var rngState = 1;
    function rng() { rngState = (rngState * 1103515245 + 12345) % 2147483648; return rngState / 2147483648; }
    function groupShot(s, sh) {
        var duo = s.type === "duo", F = duo ? D.frame.duo : D.frame.lineup, C = s.cho;
        var t0 = s.t0, t1 = s.t1, d = s.dir, n = F.slots.length, i, k, q;
        // accent slash bands (behind everything of the shot)
        var bl = shapeLayer(comp, "GROUP_BG_Bands");
        bl.inPoint = t0; bl.outPoint = t1;
        bl.blendingMode = BlendingMode.SCREEN;
        var sl2 = GR.bandSlant / 2;
        for (i = 0; i < C.bands.length; i++) {
            var bd = C.bands[i], g = shapeGroup(bl), hw = bd[1] / 2;
            shapePath(g, [[-hw + sl2, -H / 2 - 60], [hw + sl2, -H / 2 - 60], [hw - sl2, H / 2 + 60], [-hw - sl2, H / 2 + 60]], true);
            addFill(g, bd[0]);
            var gx = W / 2 + bd[2];
            keys(g.property("ADBE Vector Transform Group").property("ADBE Vector Position"), [t0, t0 + 0.35 + 0.07 * i, t1],
                [[gx + 1400, H / 2], [gx, H / 2], [gx - d * 160, H / 2]], 80);
        }
        tr(bl, "ADBE Anchor Point").setValue([0, 0]);
        tr(bl, "ADBE Position").setValue([0, 0]);
        tr(bl, "ADBE Opacity").setValue(GR.bandAlpha * 100);
        windLayer(t0, t1, 45, false);
        // camera
        var camName = "CAM_" + sh, cam = comp.layers.addNull(t1 - t0);
        cam.name = camName; cam.startTime = 0; cam.inPoint = t0; cam.outPoint = t1;
        var ck = [[], [], [], []];
        for (i = 0; i < C.cam.length; i++) {
            ck[0].push([C.cam[i][0], C.cam[i][1] * 100]); ck[1].push([C.cam[i][0], C.cam[i][2]]);
            ck[2].push([C.cam[i][0], C.cam[i][3]]); ck[3].push([C.cam[i][0], C.cam[i][4]]);
        }
        slider(cam, "Zoom", ck[0]); slider(cam, "PanX", ck[1]); slider(cam, "PanY", ck[2]); slider(cam, "Roll", ck[3]);
        // members, back row first
        var order = [];
        for (k = 0; k < n; k++) { order.push(k); }
        order.sort(function (a, b) { return F.slots[a][2] - F.slots[b][2]; });
        for (var r = 0; r < n; r++) {
            k = order[r];
            var slt = F.slots[k], c = s.chars[k], ch = D.chars[c], e = C.ent[k], ti = e[0];
            var bw = foot[c].width, bh = foot[c].height, sc = slt[2] / bh * 100, par = slt[2] / F.slots[0][2];
            var x = W / 2 + slt[0] * (duo ? d : 1), top = slt[1];
            var mainName = "GRP" + sh + "_" + ch.no + "_" + ch.label;
            for (q = GR.echo.length; q >= 1; q--) {
                var E = charLayer(c, ti, Math.min(t1, ti + GR.enter * 1.3 + GR.echo[q - 1]), { plain: true, noShadow: true });
                E.name = mainName + "_echo" + q;
                silhouette(E, ch.accent, false);
                tr(E, "ADBE Anchor Point").setValue([bw / 2, 0]);
                var ref = "thisComp.layer(\"" + mainName + "\").transform.";
                tr(E, "ADBE Position").expression = ref + "position.valueAtTime(time-" + GR.echo[q - 1] + ");";
                tr(E, "ADBE Scale").expression = ref + "scale.valueAtTime(time-" + GR.echo[q - 1] + ");";
                tr(E, "ADBE Rotate Z").expression = ref + "rotation.valueAtTime(time-" + GR.echo[q - 1] + ");";
                keys(tr(E, "ADBE Opacity"), [ti, ti + GR.enter * 1.3], [q === 1 ? 55 : 30, 0], 0);
                if (slt[4] + 6 > 0) { blur(E, (slt[4] + 6) / (sc / 100)); }
            }
            var L = charLayer(c, ti, t1, { glow: 1 - slt[3], plain: true });
            L.name = mainName;
            tr(L, "ADBE Anchor Point").setValue([bw / 2, 0]);
            landKeys(tr(L, "ADBE Position"), ti, [x + e[1], top + e[2]], [x, top]);
            landKeys(tr(L, "ADBE Scale"), ti, [sc * e[3], sc * e[3]], [sc, sc]);
            landKeys(tr(L, "ADBE Rotate Z"), ti, e[4], 0);
            keys(tr(L, "ADBE Opacity"), [ti, ti + GR.enter / 4], [0, 100], 0);
            tr(L, "ADBE Position").expression = camExpr(camName, par, "pos");
            tr(L, "ADBE Scale").expression = camExpr(camName, par, "scale");
            tr(L, "ADBE Rotate Z").expression = camExpr(camName, par, "rot");
            try { L.motionBlur = true; } catch (eM) { }
            if (slt[3] > 0) {
                var bc = L.property("ADBE Effect Parade").addProperty("ADBE Brightness & Contrast 2");
                setParam(bc, "1d", 0, -slt[3] * 100);
            }
            if (slt[4] > 0) { blur(L, slt[4] / (sc / 100)); }
        }
        windLayer(t0, t1, 30, true);
        // 集中線: wedges pointing at the centre, re-drawn 12 times a second
        var fl = shapeLayer(comp, "GROUP_FocusLines");
        fl.inPoint = t0; fl.outPoint = t1;
        var fg = shapeGroup(fl);
        rngState = 1000 + sh;
        for (i = 0; i < GR.lineCount; i++) {
            var a = rng() * Math.PI * 2, rin = GR.lineIn[0] + rng() * (GR.lineIn[1] - GR.lineIn[0]), wd = 4 + rng() * 14;
            var ca = Math.cos(a), sa = Math.sin(a);
            shapePath(fg, [[ca * rin, sa * rin], [ca * 1500 - sa * wd, sa * 1500 + ca * wd], [ca * 1500 + sa * wd, sa * 1500 - ca * wd]], true);
        }
        addFill(fg, [1, 1, 1]);
        tr(fl, "ADBE Anchor Point").setValue([0, 0]);
        tr(fl, "ADBE Position").setValue([W / 2, H * 0.45]);
        tr(fl, "ADBE Rotate Z").expression = "posterizeTime(12);seedRandom(" + sh + ",false);random(0,360);";
        var ft = [], fv = [];
        for (i = 0; i < C.focus.length; i++) { ft.push(C.focus[i][0]); fv.push(C.focus[i][1] * 100); }
        keys(tr(fl, "ADBE Opacity"), ft, fv, 0);
        // impacts
        for (i = 0; i < C.imp.length; i++) {
            var im = C.imp[i], it = im[0], st = im[4], col = im[3];
            var rl = shapeLayer(comp, "GROUP_Shockwave_" + (i + 1));
            rl.inPoint = it; rl.outPoint = Math.min(t1, it + 0.45);
            tr(rl, "ADBE Position").setValue([im[1], im[2]]);
            var rings = [[0, 1, col], [0.06, 0.5, [1, 1, 1]]];
            for (q = 0; q < 2; q++) {
                var rg = shapeGroup(rl), rad = 60 + 480 + 420 * st, t2 = it + rings[q][0];
                var el = rg.addProperty("ADBE Vector Shape - Ellipse");
                keys(el.property("ADBE Vector Ellipse Size"), [t2, t2 + 0.36], [[120, 96], [2 * rad, 1.6 * rad]], 90);
                var sk = addStroke(rg, rings[q][2], (30 * st + 8) * rings[q][1]);
                keys(sk.property("ADBE Vector Stroke Width"), [t2, t2 + 0.36], [(30 * st + 8) * rings[q][1], 0], 0);
                keys(sk.property("ADBE Vector Stroke Opacity"), [t2, t2 + 0.36], [100, 0], 0);
            }
            var sb = shapeLayer(comp, "GROUP_Stars_" + (i + 1));
            sb.inPoint = it; sb.outPoint = Math.min(t1, it + 0.5);
            tr(sb, "ADBE Position").setValue([im[1], im[2]]);
            rngState = 77 + i * 31 + sh * 7;
            for (q = 0; q < GR.stars; q++) {
                var sg = shapeGroup(sb), ang = rng() * Math.PI * 2, dist = 120 + 380 * st * (0.6 + rng() * 0.5);
                var sz = (30 * st + 12) * (0.6 + rng() * 0.6);
                var star = sg.addProperty("ADBE Vector Shape - Star");
                star.property("ADBE Vector Star Type").setValue(1);
                star.property("ADBE Vector Star Points").setValue(4);
                star.property("ADBE Vector Star Outer Radius").setValue(sz);
                star.property("ADBE Vector Star Inner Radius").setValue(sz * 0.28);
                addFill(sg, q % 3 ? [1, 1, 1] : col);
                var gt = sg.property("ADBE Vector Transform Group");
                keys(gt.property("ADBE Vector Position"), [it, it + 0.5], [[0, 0], [Math.cos(ang) * dist, Math.sin(ang) * dist * 0.85]], 90);
                keys(gt.property("ADBE Vector Scale"), [it, it + 0.5], [[100, 100], [20, 20]], 0);
                keys(gt.property("ADBE Vector Rotation"), [it, it + 0.5], [q * 20, q * 20 + 120], 0);
            }
            keys(tr(sb, "ADBE Opacity"), [it, it + 0.5], [100, 0], 0);
            if (st * st * 55 > 5) {
                var fsol = solid([1, 1, 1], "GROUP_ImpactFlash_" + (i + 1), it, Math.min(t1, it + 0.13));
                fsol.blendingMode = BlendingMode.ADD;
                keys(tr(fsol, "ADBE Opacity"), [it, it + 0.12], [55 * st * st, 0], 0);
            }
        }
        // whip pan into the next shot: directional blur over everything of this shot
        if (C.whip) {
            var wa = adjustment("GROUP_WhipBlur", C.whip[0], C.whip[1]);
            var db = wa.property("ADBE Effect Parade").addProperty("ADBE Motion Blur");
            setParam(db, "1d", 0, 90);
            var bp = nthParam(db, "1d", 1);
            if (bp) { keys(bp, [C.whip[0], C.whip[0] + (C.whip[1] - C.whip[0]) * 0.5, C.whip[1]], [0, GR.whipBlur * 0.25, GR.whipBlur], 0); }
        }
    }

    // ------------------------------------------------- library shots (react / pose / closeup / collage)
    // Expressions, back views, side views and illustration panels cut from every sheet the user gave
    // (assets/lib, built by tools/extract_sheets.py ... library), each used where the lyric fits.
    var libFoot = {}, cardComps = {};
    function libItem(name) {
        if (!libFoot[name]) { libFoot[name] = imp(ASSETS.fsName + "/lib/" + name + ".png"); }
        return libFoot[name];
    }
    function libLayer(item, name, t0, t1) {
        var L = comp.layers.add(item);
        L.name = name; L.inPoint = t0; L.outPoint = t1;
        try { L.quality = LayerQuality.BEST; } catch (eq) { }
        try { L.samplingQuality = LayerSamplingQuality.BICUBIC; } catch (es) { }
        return L;
    }
    function rimGlow(L, col, g) {
        var ds = L.property("ADBE Effect Parade").addProperty("ADBE Drop Shadow");
        setParam(ds, "color", 0, rgba(col));
        var op = nthParam(ds, "1d", 0);
        if (op) { try { op.setValue(190 * g); } catch (e) { try { op.setValue(75 * g); } catch (e2) { } } }
        setParam(ds, "1d", 2, 0);
        setParam(ds, "1d", 3, 70);
    }
    // a panel as a card: white border, then a soft dark shadow on the layer that uses it
    function cardBorder(name) { return Math.max(6, Math.round(D.libSize[name][0] * 0.018)); }
    function cardComp(name) {
        if (cardComps[name]) { return cardComps[name]; }
        var sz = D.libSize[name], b = cardBorder(name);
        var cc = proj.items.addComp("CARD_" + name, sz[0] + 2 * b, sz[1] + 2 * b, 1, DUR, FPS);
        cc.parentFolder = bin;
        cc.layers.addSolid([1, 1, 1], "CARD_Border", sz[0] + 2 * b, sz[1] + 2 * b, 1, DUR);
        var im = cc.layers.add(libItem(name));
        try { im.quality = LayerQuality.BEST; } catch (eq) { }
        cardComps[name] = cc;
        return cc;
    }
    function cardLayer(name, t0, t1) {
        var L = libLayer(cardComp(name), "CARD_" + name, t0, t1), b = cardBorder(name);
        var ds = L.property("ADBE Effect Parade").addProperty("ADBE Drop Shadow");
        setParam(ds, "color", 0, [0.04, 0, 0.08, 1]);
        setParam(ds, "1d", 2, b);
        setParam(ds, "1d", 3, b * 3);
        var sz = D.libSize[name];
        tr(L, "ADBE Anchor Point").setValue([sz[0] / 2 + b, sz[1] / 2 + b]);
        return L;
    }
    // the member's diagonal gradient, a light behind her and the headwind streaks
    function libBg(s) {
        var ch = D.chars[s.chars[0]], bgL = solid([0, 0, 0], "LIB_BG_" + ch.label, s.t0, s.t1);
        var rp = bgL.property("ADBE Effect Parade").addProperty("ADBE Ramp");
        setParam(rp, "2d", 0, [0, 0]);
        setParam(rp, "color", 0, rgba(s.pal[0]));
        setParam(rp, "2d", 1, [W, H]);
        setParam(rp, "color", 1, rgba(s.pal[1]));
        var lt = shapeLayer(comp, "LIB_Light");
        lt.inPoint = s.t0; lt.outPoint = s.t1;
        var lg = shapeGroup(lt);
        lg.addProperty("ADBE Vector Shape - Ellipse").property("ADBE Vector Ellipse Size").setValue([1200, 1040]);
        addFill(lg, ch.accent);
        blur(lt, 260);
        lt.blendingMode = BlendingMode.SCREEN;
        tr(lt, "ADBE Position").setValue([W / 2 + s.dir * 300, 460]);
        tr(lt, "ADBE Opacity").setValue(42);
        windLayer(s.t0, s.t1, 60, false);
    }
    function libShot(s) {
        var t0 = s.t0, t1 = s.t1, d = s.dir, dur = Math.max(0.1, t1 - t0), F, L, E, sz, sc, ch, tm, i;
        if (s.type !== "collage") { libBg(s); }
        if (s.type === "react") {
            // big expression sliding in from the side over an accent-coloured echo of itself
            F = D.frame.react; sz = D.libSize[s.piece]; ch = D.chars[s.chars[0]];
            sc = F.height / sz[1] * 100; tm = Math.min(t0 + 0.4, t1 - 0.05);
            var xr = W / 2 + d * F.x, pr = (tm - t0) / dur;
            var xs = [xr + d * F.slide, xr - d * 25 * pr, xr - d * 25];
            E = libLayer(libItem(s.piece), "REACT_" + s.piece + "_echo", t0, t1);
            silhouette(E, ch.accent, false);
            tr(E, "ADBE Anchor Point").setValue([sz[0] / 2, 0]);
            keys(tr(E, "ADBE Position"), [t0, tm, t1], [[xs[0] + d * F.echo * 0.4, F.top + 10], [xs[1] + d * F.echo * 1.4, F.top + 10],
                [xs[2] + d * F.echo * 1.4, F.top + 10]], 85);
            L = libLayer(libItem(s.piece), "REACT_" + s.piece, t0, t1);
            rimGlow(L, ch.accent, 0.8 * ch.glow);
            tr(L, "ADBE Anchor Point").setValue([sz[0] / 2, 0]);
            keys(tr(L, "ADBE Position"), [t0, tm, t1], [[xs[0], F.top], [xs[1], F.top], [xs[2], F.top]], 85);
            var sk = [sc * 1.06, sc * (1 + (F.push - 1) * pr), sc * F.push];
            keys(tr(L, "ADBE Scale"), [t0, tm, t1], [[sk[0], sk[0]], [sk[1], sk[1]], [sk[2], sk[2]]], 85);
            keys(tr(E, "ADBE Scale"), [t0, tm, t1], [[sk[0], sk[0]], [sk[1], sk[1]], [sk[2], sk[2]]], 85);
            keys(tr(E, "ADBE Opacity"), [t0, t0 + 0.12], [0, 32], 0);
            fadeIn(L, t0, 0.12);
        } else if (s.type === "pose") {
            // back views slowly shrink away, side views drift against the wind
            F = D.frame.pose; sz = D.libSize[s.piece]; ch = D.chars[s.chars[0]];
            var back = /_back$/.test(s.piece);
            sc = F.height / sz[1] * 100; tm = Math.min(t0 + 0.45, t1 - 0.05);
            var xp = W / 2 + d * F.x, pp = (tm - t0) / dur, ts = [t0, tm, t1];
            var px = back ? [xp + d * 140, xp, xp] : [xp + d * 140, xp - d * F.drift * pp, xp - d * F.drift];
            var py = back ? [F.top, F.top + 30 * pp, F.top + 30] : [F.top, F.top, F.top];
            var ps = back ? [sc, sc * (1 - (1 - F.back) * pp), sc * F.back] : [sc, sc, sc];
            L = libLayer(libItem(s.piece), "POSE_" + s.piece, t0, t1);
            rimGlow(L, ch.accent, 0.7 * ch.glow);
            tr(L, "ADBE Anchor Point").setValue([sz[0] / 2, 0]);
            keys(tr(L, "ADBE Position"), ts, [[px[0], py[0]], [px[1], py[1]], [px[2], py[2]]], 80);
            keys(tr(L, "ADBE Scale"), ts, [[ps[0], ps[0]], [ps[1], ps[1]], [ps[2], ps[2]]], 40);
            fadeIn(L, t0, 0.2);
        } else if (s.type === "closeup") {
            // an illustration panel popped in as a tilted card
            F = D.frame.closeup; sz = D.libSize[s.piece];
            var b = cardBorder(s.piece), fit = Math.min(F.maxW / (sz[0] + 10 * b), F.maxH / (sz[1] + 10 * b)) * 100;
            tm = Math.min(t0 + 0.32, t1 - 0.05);
            L = cardLayer(s.piece, t0, t1);
            tr(L, "ADBE Position").setValue([W / 2 + d * F.x, F.y]);
            var cs = [fit * F.pop, fit * (1 + 0.04 * (tm - t0) / dur), fit * 1.04];
            keys(tr(L, "ADBE Scale"), [t0, tm, t1], [[cs[0], cs[0]], [cs[1], cs[1]], [cs[2], cs[2]]], 85);
            keys(tr(L, "ADBE Rotate Z"), [t0, tm], [d * (F.tilt + 9), d * F.tilt], 85);
            fadeIn(L, t0, 0.08);
        } else {   // collage: cards dealt onto the frame one after another
            F = D.frame.collage;
            for (i = 0; i < s.pieces.length && i < F.slots.length; i++) {
                var nm = s.pieces[i], sl = F.slots[i], ti = t0 + i * F.stagger, cz = D.libSize[nm];
                var c0 = F.w / (cz[0] + 10 * cardBorder(nm)) * 100, te = Math.min(ti + 0.3, t1 - 0.05);
                L = cardLayer(nm, ti, t1);
                keys(tr(L, "ADBE Position"), [ti, te], [[W / 2 + sl[0] * 0.6, F.y + sl[1] * 0.6], [W / 2 + sl[0], F.y + sl[1]]], 85);
                var cc1 = c0 * (1 + 0.03 * (te - t0) / dur);
                keys(tr(L, "ADBE Scale"), [ti, te, t1], [[c0 * 1.35, c0 * 1.35], [cc1, cc1], [c0 * 1.03, c0 * 1.03]], 85);
                keys(tr(L, "ADBE Rotate Z"), [ti, te], [sl[2] + (i % 2 ? 25 : -25), sl[2]], 85);
                fadeIn(L, ti, 0.06);
            }
        }
    }

    var SILCOL = { dark: [0.1, 0.08, 0.25], glitter: [0.48, 0.36, 1] };
    var RED = [1, 0.19, 0.28];

    for (var sh = 0; sh < D.shots.length; sh++) {
        var s = D.shots[sh], t0 = s.t0, t1 = s.t1, dir = s.dir;
        var i, c, L, w, h, sc, F;
        var layersBefore = comp.numLayers;
        if (s.type === "eye") {
            F = D.frame.eye; c = s.chars[0];
            L = charLayer(c, t0, t1, { face: true });
            sc = F.faceW / facePx(c) * 100;
            place(L, faceAnchor(c, F.lift), t0, t1, [W / 2, H / 2], [W / 2, H / 2 - 10], sc, sc * F.push);
            keys(tr(L, "ADBE Rotate Z"), [t0, t1], [-3 * dir, 2 * dir], 40);
        } else if (s.type === "hud") {
            var mid = t0 + (t1 - t0) / 2;
            solid([0.08, 0.015, 0.03], "HUD_BG", t0, t1);
            var rings = [[520, 4, 0, 14], [700, 3, 1, -9], [900, 6, 0, 5], [1240, 2, 1, -4]];
            for (i = 0; i < rings.length; i++) {
                var rl = shapeLayer(comp, "HUD_Ring_" + (i + 1));
                rl.inPoint = t0; rl.outPoint = t1;
                var rcn = shapeGroup(rl);
                rcn.addProperty("ADBE Vector Shape - Ellipse").property("ADBE Vector Ellipse Size").setValue([rings[i][0], rings[i][0]]);
                var st = addStroke(rcn, RED, rings[i][1]);
                if (rings[i][2]) {
                    try {
                        var dsh = st.property("ADBE Vector Stroke Dashes");
                        dsh.addProperty("ADBE Vector Stroke Dash 1").setValue(60);
                        dsh.addProperty("ADBE Vector Stroke Gap 1").setValue(24);
                    } catch (eD) { }
                }
                tr(rl, "ADBE Position").setValue([W / 2, H / 2]);
                tr(rl, "ADBE Rotate Z").expression = "time*" + rings[i][3] + ";";
                keys(tr(rl, "ADBE Scale"), [t0 + i * 0.1, t0 + i * 0.1 + 0.8], [[60, 60], [100, 100]], 70);
                keys(tr(rl, "ADBE Opacity"), [t0 + i * 0.1, t0 + i * 0.1 + 0.3], [0, 90], 0);
                rl.property("ADBE Effect Parade").addProperty("ADBE Glo2");
            }
            var ht = textLayer(comp, D.title, 96, [1, 0.85, 0.87], 220);
            ht.name = "HUD_TITLE"; ht.inPoint = t0 + 0.5; ht.outPoint = mid;
            tr(ht, "ADBE Position").setValue([W / 2, H / 2 + 30]);
            keys(tr(ht, "ADBE Opacity"), [t0 + 0.5, t0 + 0.5 + 2 * FR, t0 + 0.5 + 4 * FR, t0 + 0.5 + 6 * FR], [0, 100, 25, 100], 0);
            ht.property("ADBE Effect Parade").addProperty("ADBE Glo2");
            var names = [];
            for (i = 0; i < D.chars.length; i++) { names.push(D.chars[i].label); }
            var nt = textLayer(comp, "STARRING\r" + names.join("\r"), 34, [1, 0.8, 0.82], 320);
            nt.name = "HUD_NAMES"; nt.inPoint = mid; nt.outPoint = t1;
            tr(nt, "ADBE Position").setValue([W / 2, 420]);
            keys(tr(nt, "ADBE Opacity"), [mid, mid + 2 * FR, mid + 4 * FR, mid + 6 * FR], [0, 100, 25, 100], 0);
            var icons = [[W / 2, 215], [560, 430], [560, 790], [1360, 430], [1360, 790]];
            for (i = 0; i < 5; i++) {
                c = s.chars[i];
                L = charLayer(c, mid + i * 0.08, t1, { plain: true, face: true });
                var fa = faceAnchor(c), half = D.frame.hud.box * facePx(c);
                maskPoly(L, [[fa[0] - half, fa[1] - half], [fa[0] + half, fa[1] - half], [fa[0] + half, fa[1] + half], [fa[0] - half, fa[1] + half]]);
                var tfx = L.property("ADBE Effect Parade").addProperty("ADBE Tint");
                setParam(tfx, "color", 0, [0.12, 0, 0.02, 1]);
                setParam(tfx, "color", 1, [1, 0.42, 0.46, 1]);
                sc = D.frame.hud.icon / (2 * half) * 100;
                tr(L, "ADBE Anchor Point").setValue(fa);
                tr(L, "ADBE Position").setValue(icons[i]);
                tr(L, "ADBE Scale").setValue([sc, sc]);
                fadeIn(L, mid + i * 0.08, 3 * FR);
                var fr = shapeLayer(comp, "HUD_Frame_" + (i + 1));
                fr.inPoint = mid + i * 0.08; fr.outPoint = t1;
                var fc = shapeGroup(fr);
                fc.addProperty("ADBE Vector Shape - Rect").property("ADBE Vector Rect Size").setValue([206, 206]);
                addStroke(fc, RED, 4);
                tr(fr, "ADBE Position").setValue(icons[i]);
            }
        } else if (s.type === "flat") {
            profileShot(s);
        } else if (s.type === "face") {
            F = D.frame.face; c = s.chars[0];
            if (s.wind) { windLayer(t0, t1, 45, false); }
            L = charLayer(c, t0, t1, { face: true });
            sc = F.faceW / facePx(c) * 100;
            place(L, faceAnchor(c), t0, t1, [W / 2 + dir * F.offx, F.y0], [W / 2 + dir * (F.offx - 40), F.y1], sc, sc * F.push);
            keys(tr(L, "ADBE Rotate Z"), [t0, t1], [dir * F.tilt, dir * (F.tilt - 3)], 40);
            fadeIn(L, t0, 2 * FR);
            if (s.wind) { windLayer(t0, t1, 30, true); }
        } else if (s.type === "split") {
            F = D.frame.split;
            var pw = W / F.panels;
            var bx = function (k, top) {
                if (k === 0) { return -300; }
                if (k === F.panels) { return W + 300; }
                return k * pw + (top ? F.slant / 2 : -F.slant / 2);
            };
            for (i = 0; i < F.panels; i++) {
                c = s.chars[i % s.chars.length];
                L = charLayer(c, t0, t1, { plain: true, face: true });
                sc = F.faceW / facePx(c) * 100;
                var fa2 = faceAnchor(c), fin = [(i + 0.5) * pw, H * 0.48], d0 = t0 + i * 0.05;
                var poly = [[bx(i, 1), -10], [bx(i + 1, 1), -10], [bx(i + 1, 0), H + 10], [bx(i, 0), H + 10]];
                var lp = [];
                for (var q = 0; q < 4; q++) { lp.push(toLayer(poly[q], fa2, fin, sc)); }
                maskPoly(L, lp);
                tr(L, "ADBE Anchor Point").setValue(fa2);
                tr(L, "ADBE Scale").setValue([sc, sc]);
                keys(tr(L, "ADBE Position"), [d0, d0 + 0.35], [[fin[0], fin[1] + (i % 2 ? -H : H)], fin], 75);
            }
            var dv = shapeLayer(comp, "SPLIT_Dividers");
            dv.inPoint = t0 + 0.35; dv.outPoint = t1;
            for (i = 1; i < F.panels; i++) {
                var dcn = shapeGroup(dv);
                shapePath(dcn, [[bx(i, 1), -20], [bx(i, 0), H + 20]], false);
                addStroke(dcn, [1, 1, 1], 10);
            }
            tr(dv, "ADBE Anchor Point").setValue([0, 0]);
            tr(dv, "ADBE Position").setValue([0, 0]);
        } else if (s.type === "pattern") {
            c = s.chars[0];
            var pl = comp.layers.add(patternComp(c, s.flat));
            pl.name = "PATTERN_" + D.chars[c].label;
            pl.inPoint = t0; pl.outPoint = t1;
            tr(pl, "ADBE Rotate Z").setValue(-8 * dir);
            tr(pl, "ADBE Scale").setValue([118, 118]);
        } else if (s.type === "word") {
            solid([0, 0, 0], "WORD_BG", t0, t1);
            var wt = textLayer(comp, s.word, D.frame.word.size, [1, 1, 1], D.frame.word.tracking);
            wt.name = "WORD_" + s.word; wt.inPoint = t0; wt.outPoint = t1;
            tr(wt, "ADBE Position").setValue([W / 2, H / 2 + D.frame.word.size * 0.35]);
            keys(tr(wt, "ADBE Scale"), [t0, t1], [[110, 110], [100, 100]], 30);
            keys(tr(wt, "ADBE Opacity"), [t0, t0 + 2 * FR, t0 + 4 * FR, t0 + 6 * FR, t1 - 0.3, t1], [0, 100, 25, 100, 100, 0], 0);
            wt.property("ADBE Effect Parade").addProperty("ADBE Glo2");
            var wds = wt.property("ADBE Effect Parade").addProperty("ADBE Drop Shadow");
            setParam(wds, "color", 0, [1, 1, 1, 1]);
            setParam(wds, "1d", 2, 0);
            setParam(wds, "1d", 3, 40);
        } else if (/^(react|pose|closeup|collage)$/.test(s.type)) {
            libShot(s);
        } else if (s.cho) {   // lineup / duo
            groupShot(s, sh);
        } else { // sil
            formation(s);
        }
        if (s.tint) { tintLayers(s); }
        // lyric ghosts: above the shot's own background, below its characters
        var ghosts = ghostsOf[sh] || [], added = comp.numLayers - layersBefore;
        var bottom = added > 0 ? comp.layer(added) : null;   // new layers go on top, so the shot is layers 1..added
        for (i = 0; i < ghosts.length; i++) {
            var ghl = lyricGhost(ghosts[i]);
            for (var gi = 0; gi < ghl.length; gi++) {
                if (!bottom) { continue; }
                if (/BG|^PATTERN_/.test(bottom.name)) { ghl[gi].moveBefore(bottom); } else { ghl[gi].moveAfter(bottom); }
            }
        }
    }

    // front particles: same precomp, bigger, blurred, time offset
    var pFront = comp.layers.add(pc);
    pFront.name = "FX_Particles_Front";
    pFront.startTime = -37;
    pFront.inPoint = 0;
    pFront.outPoint = DUR;
    pFront.blendingMode = BlendingMode.ADD;
    tr(pFront, "ADBE Scale").setValue([170, 170]);
    blur(pFront, 7);
    tr(pFront, "ADBE Opacity").expression = "var I=" + CTRL + ".effect(\"Intensity\")(1); 15+55*I;";

    // ------------------------------------------------------------- flashes
    var fl = comp.layers.addSolid([1, 1, 1], "FX_Flash", W, H, 1, DUR);
    fl.blendingMode = BlendingMode.ADD;
    var ft = [0], fv = [0];
    for (sh = 0; sh < D.shots.length; sh++) {
        var fs = D.shots[sh];
        if (fs.flash > 0 && fs.t0 > 0.2) {
            ft.push(fs.t0 - FR); fv.push(0);
            ft.push(fs.t0); fv.push(fs.flash * 100);
            ft.push(fs.t0 + 0.3); fv.push(0);
        }
    }
    keys(tr(fl, "ADBE Opacity"), ft, fv, 0);

    // ---------------------------------------------------------- name cards
    // left side of the first profile shot of each member: header + rule, name (letters on 16ths),
    // role, big outlined number. Everything slides out to the left at the end.
    function cardKeys(L, t0, a1, pos, from, mx) {
        keys(tr(L, "ADBE Position"), [t0, t0 + 0.5, a1 - 0.3, a1],
             [[pos[0] + from[0], pos[1] + from[1]], pos, pos, [pos[0] - 70, pos[1]]], 80);
        keys(tr(L, "ADBE Opacity"), [t0, t0 + 0.3, a1 - 0.3, a1], [0, mx, mx, 0], 0);
    }
    function revealLetters(L, t0, n) {
        try {
            var tp = L.property("ADBE Text Properties");
            var an = tp.property("ADBE Text Animators").addProperty("ADBE Text Animator");
            var idx = an.propertyIndex;
            tp.property("ADBE Text Animators").property(idx).property("ADBE Text Animator Properties").addProperty("ADBE Text Opacity");
            tp.property("ADBE Text Animators").property(idx).property("ADBE Text Animator Properties").addProperty("ADBE Text Position 3D");
            tp.property("ADBE Text Animators").property(idx).property("ADBE Text Selectors").addProperty("ADBE Text Selector");
            an = tp.property("ADBE Text Animators").property(idx);
            an.property("ADBE Text Animator Properties").property("ADBE Text Opacity").setValue(0);
            an.property("ADBE Text Animator Properties").property("ADBE Text Position 3D").setValue([0, 80, 0]);
            var st = an.property("ADBE Text Selectors").property(1).property("ADBE Text Percent Start");
            st.setValuesAtTimes([t0, t0 + 0.12 * n], [0, 100]);
        } catch (eA) { }
    }
    for (sh = 0; sh < D.shots.length; sh++) {
        var cs = D.shots[sh];
        if (!cs.card) { continue; }
        var ch = D.chars[cs.chars[0]], CF = D.frame.flat;
        var a0 = cs.t0 + 0.3, a1 = cs.t1 - 0.3;
        var hd = textLayer(comp, "MEMBER  " + ch.no + " / 05", 30, ch.accent, 400, ParagraphJustification.LEFT_JUSTIFY);
        hd.name = "CARD_" + ch.label + "_header";
        cardKeys(hd, a0, a1, [150, CF.header], [-60, 0], 100);
        var rl2 = shapeLayer(comp, "CARD_" + ch.label + "_rule");
        shapePath(shapeGroup(rl2), [[0, 0], [560, 0]], false);
        addStroke(rl2.property("ADBE Root Vectors Group").property(1).property("ADBE Vectors Group"), ch.accent, 3);
        tr(rl2, "ADBE Anchor Point").setValue([0, 0]);
        keys(tr(rl2, "ADBE Scale"), [a0 + 0.1, a0 + 0.6], [[0, 100], [100, 100]], 80);
        cardKeys(rl2, a0 + 0.1, a1, [150, CF.header + 27.5], [0, 0], 100);
        var nm = textLayer(comp, ch.label, CF.nameSize, [1, 1, 1], 60, ParagraphJustification.LEFT_JUSTIFY);
        nm.name = "CARD_" + ch.label + "_name";
        cardKeys(nm, a0 - 0.05, a1, [140, CF.name], [0, 0], 100);
        revealLetters(nm, a0 + 0.25, ch.label.length);
        nm.property("ADBE Effect Parade").addProperty("ADBE Glo2");
        hd.property("ADBE Effect Parade").addProperty("ADBE Glo2");
        var sb = textLayer(comp, ch.sub.toUpperCase(), 32, [1, 1, 1], 250, ParagraphJustification.LEFT_JUSTIFY);
        sb.name = "CARD_" + ch.label + "_role";
        cardKeys(sb, a0 + 0.8, a1, [150, CF.sub], [-40, 0], 85);
        var no = textLayer(comp, ch.no, CF.noSize, ch.accent, 0, ParagraphJustification.LEFT_JUSTIFY, 3);
        no.name = "CARD_" + ch.label + "_number";
        cardKeys(no, a0 + 0.4, a1, [120, CF.no - CF.noSize * 0.06], [0, 80], 60);
        var cards = [hd, rl2, nm, sb, no];
        for (var cj = 0; cj < cards.length; cj++) { cards[cj].inPoint = cs.t0; cards[cj].outPoint = cs.t1; }
    }

    // --------------------------------------------------------------- title
    function title(t0, t1) {
        var a = textLayer(comp, D.title.replace(" ", "\r"), 120, [1, 1, 1], 380);
        a.name = "TITLE";
        a.inPoint = t0; a.outPoint = t1;
        tr(a, "ADBE Position").setValue([W / 2, H / 2 - 40]);
        keys(tr(a, "ADBE Scale"), [t0, t1], [[112, 112], [100, 100]], 30);
        keys(tr(a, "ADBE Opacity"), [t0, t0 + 1.2, t1 - 1.0, t1], [0, 100, 100, 0], 0);
        var bl = blur(a, 0);
        var bp = nthParam(bl, "1d", 0);
        if (bp) { keys(bp, [t0, t0 + 1.2], [40, 0], 50); }
        var sub = textLayer(comp, D.titleSub.toUpperCase(), 30, [1, 0.8, 0.9], 600);
        sub.name = "TITLE_SUB";
        sub.inPoint = t0 + 0.6; sub.outPoint = t1;
        tr(sub, "ADBE Position").setValue([W / 2, H / 2 + 175]);
        keys(tr(sub, "ADBE Opacity"), [t0 + 0.6, t0 + 1.8, t1 - 1.0, t1], [0, 100, 100, 0], 0);
    }
    title(D.sections[D.sections.length - 1].t0 + 3.0, DUR - 0.3);

    // -------------------------------------------------------------- lyrics
    // Motion typography after the 『はじめての』 trailer: vertical Mincho columns on manuscript-paper cells beside
    // close-ups, horizontal lines over a dark band elsewhere, and 逆風 slammed huge on the chorus hits.
    // Every line is split at the shot cuts (D.lyrics pieces) so it moves to the new shot's layout.
    var LY = D.lyric;
    // one kinetic text layer plus its accent echoes (drawn first so they sit underneath)
    function kineticPart(str, P, k0, n, size, pos, cell, tracking, name, light) {
        var made = [];
        for (var e = LY.echo.length; e >= 0; e--) {
            var lag = e ? LY.echo[e - 1] : 0;
            var L = jpText(str, size, e ? P.accent : P.color, tracking || 0, cell);
            L.name = name + (e ? "_echo" + e : "");
            lyricSpan(L, P);
            tr(L, "ADBE Position").setValue(pos);
            try { kineticText(L, P, k0, n, lag); } catch (eK) { }
            if (e) { tr(L, "ADBE Opacity").setValue(e === 1 ? 55 : 28); } else { lyricLook(L, light); }
            made.push(L);
        }
        return made;
    }
    for (var li = 0; li < D.lyrics.length; li++) {
        var P = D.lyrics[li], light = P.color[0] > 0.5, n, k0, j, part;
        if (P.mode === "v") {
            n = P.flags.length;
            var cell = P.size * 1.08;
            if (P.box) { brackets(P, li); }
            k0 = 0;
            for (j = 0; j < P.parts.length; j++) {
                part = P.parts[j];
                kineticPart(vertical(part), P, k0, n, P.size,
                    [P.x - j * P.size * LY.vGap, P.y + cell * 0.5 + P.size * 0.36], cell, 0, "LYRIC_" + li + "_" + part, light);
                k0 += part.replace(/[\s　]/g, "").length;
            }
        } else if (P.mode === "h") {
            if (light) {
                var band = solid([0, 0, 0], "LYRIC_Band_" + li, P.inT, P.outT);
                var bm = maskPoly(band, [[-200, 860], [W + 200, 860], [W + 200, H + 200], [-200, H + 200]]);
                try { bm.property("ADBE Mask Feather").setValue([0, 120]); } catch (eB) { }
                pieceFade(band, P, 0.3, 0.2, 45);
            }
            kineticPart(P.text, P, 0, P.flags.length, P.size, [P.x, P.y], 0, 0, "LYRIC_" + li + "_" + P.text, light);
        } else {   // hit: key word assembled from horizontal slices with an accent misregistration copy
            var big = P.key, sub = P.text.substring(P.key.length), sz = LY.hitBig, S = 7, out = [P.t1 - 0.3, P.t1];
            for (var c = 0; c < big.length; c++) {
                var cx = W / 2 + (c - (big.length - 1) / 2) * sz, ti = P.ct[c] - 0.06, cy = 470 + sz * 0.36;
                var A = jpText(big.charAt(c), sz, P.accent, 0);
                A.name = "LYRIC_Hit_" + big.charAt(c) + "_accent";
                lyricSpan(A, P);
                keys(tr(A, "ADBE Position"), [ti + 0.08, ti + 0.38], [[cx + 326, cy + 16], [cx + 26, cy + 16]], 90);
                keys(tr(A, "ADBE Opacity"), [ti + 0.08, ti + 0.18, out[0], out[1]], [0, 75, 75, 0], 0);
                for (var i = 0; i < S; i++) {
                    var T = jpText(big.charAt(c), sz, [1, 1, 1], 0);
                    T.name = "LYRIC_Hit_" + big.charAt(c) + "_slice" + (i + 1);
                    lyricSpan(T, P);
                    var y0 = -0.86 * sz + i * sz / S, y1 = y0 + sz / S;
                    if (i === 0) { y0 -= sz; }
                    if (i === S - 1) { y1 += sz; }
                    maskPoly(T, [[-sz, y0], [sz, y0], [sz, y1], [-sz, y1]]);
                    var dx = ((i + c) % 2 ? 1 : -1) * (260 + 200 * ((P.seed * 7 + c * 10 + i) * 0.618 % 1)), tt = ti + i * 0.016;
                    keys(tr(T, "ADBE Position"), [tt, tt + 0.26], [[cx + dx, cy], [cx, cy]], 90);
                    keys(tr(T, "ADBE Opacity"), [tt, tt + 0.065, out[0], out[1]], [0, 100, 100, 0], 0);
                    lyricLook(T, true);
                }
            }
            // the rest spaced out below, each character tumbling in
            var SP = {}, key;
            for (key in P) { if (P.hasOwnProperty(key)) { SP[key] = P[key]; } }
            SP.ct = P.ct.slice(big.length); SP.style = "tumble";
            SP.flags = ""; SP.first = true; SP.last = true; SP.color = [1, 1, 1];
            kineticPart(sub, SP, 0, sub.length, LY.hitSub, [W / 2, 860], 0, 350, "LYRIC_Hit_" + sub, true);
        }
    }

    // ---------------------------------------------------------- lens flares
    // AE's built-in Lens Flare (50-300mm zoom) on black, added on top. One pass per entry of D.flares:
    // profile shots (along the top of the panel edge), chorus openings, and a sweep over the title.
    // With Video Copilot Optical Flares installed you can swap the effect on this layer and keep the keys.
    var lf = comp.layers.addSolid([0, 0, 0], "FX_LensFlare", W, H, 1, DUR);
    lf.blendingMode = BlendingMode.ADD;
    var lfx = lf.property("ADBE Effect Parade").addProperty("ADBE Lens Flare");
    var lfc = nthParam(lfx, "2d", 0), lfb = nthParam(lfx, "1d", 0);
    var ct = [], cv = [], bt = [0], bv = [0];
    for (var fi = 0; fi < D.flares.length; fi++) {
        var fe = D.flares[fi];
        ct.push(fe[0]); cv.push(fe[2]);
        ct.push(fe[1]); cv.push(fe[3]);
        if (fe[0] > bt[bt.length - 1]) { bt.push(fe[0]); bv.push(0); }
        bt.push(fe[0] + 0.25); bv.push(fe[4]);
        bt.push(fe[1] - 0.35); bv.push(fe[4] * 0.55);
        bt.push(fe[1]); bv.push(0);
    }
    if (lfc) { lfc.setValuesAtTimes(ct, cv); }
    if (lfb) { keys(lfb, bt, bv, 30); }

    // -------------------------------------------------------------- glitch
    var sGl = ctrl.property("ADBE Effect Parade").addProperty("ADBE Slider Control");
    sGl.name = "Glitch";
    var gt = [0], gv = [0];
    for (var gi = 0; gi < D.glitch.length; gi++) {
        var ge = D.glitch[gi];
        if (ge[0] - FR <= gt[gt.length - 1]) { continue; }
        gt.push(ge[0] - FR); gv.push(0);
        gt.push(ge[0]); gv.push(ge[1]);
        gt.push(ge[0] + ge[2]); gv.push(ge[1] * 0.3);
        gt.push(ge[0] + ge[2] + 2 * FR); gv.push(0);
    }
    sGl.property(1).setValuesAtTimes(gt, gv);
    var bands = [24, 40, 70, 110, 16, 55, 90, 30];
    for (var bnd = 0; bnd < bands.length; bnd++) {
        var gb = adjustment("FX_GlitchBand_" + (bnd + 1), 0, DUR, bands[bnd]);
        tr(gb, "ADBE Position").expression =
            "posterizeTime(15); seedRandom(index*7+Math.floor(time*15),true); [thisComp.width/2, random(0,thisComp.height)];";
        var gx = gb.property("ADBE Effect Parade").addProperty("ADBE Geometry2");
        var gpos = nthParam(gx, "2d", 1);
        if (gpos) {
            gpos.expression =
                "posterizeTime(15); var g=" + CTRL + ".effect(\"Glitch\")(1);\n" +
                "seedRandom(index*13+Math.floor(time*15),true);\n" +
                "var on = random() < g ? 1 : 0;\n" +
                "add(value, [on*random(-90,90), 0]);";
        }
    }
    var inv = adjustment("FX_Invert", 0, DUR);
    inv.property("ADBE Effect Parade").addProperty("ADBE Invert");
    var vt2 = [0], vv2 = [0];
    for (var vi = 0; vi < D.invert.length; vi++) {
        vt2.push(D.invert[vi]); vv2.push(100);
        vt2.push(D.invert[vi] + 2 * FR); vv2.push(0);
    }
    var invOp = tr(inv, "ADBE Opacity");
    invOp.setValuesAtTimes(vt2, vv2);
    for (var vk = 1; vk <= invOp.numKeys; vk++) { invOp.setInterpolationTypeAtKey(vk, KeyframeInterpolationType.HOLD); }

    // --------------------------------------------------------------- grade
    var glow = comp.layers.addSolid([1, 1, 1], "GRADE_Glow", W, H, 1, DUR);
    glow.adjustmentLayer = true;
    glow.property("ADBE Effect Parade").addProperty("ADBE Glo2");
    tr(glow, "ADBE Opacity").setValue(45);

    var vig = comp.layers.addSolid([0, 0, 0], "GRADE_Vignette", W, H, 1, DUR);
    var m = vig.property("ADBE Mask Parade").addProperty("ADBE Mask Atom");
    var cx = W / 2, cy = H / 2, rx = W * 0.6, ry = H * 0.65, kk = 0.5523;
    var shp = new Shape();
    shp.vertices = [[cx, cy - ry], [cx + rx, cy], [cx, cy + ry], [cx - rx, cy]];
    shp.inTangents = [[-kk * rx, 0], [0, -kk * ry], [kk * rx, 0], [0, kk * ry]];
    shp.outTangents = [[kk * rx, 0], [0, kk * ry], [-kk * rx, 0], [0, -kk * ry]];
    shp.closed = true;
    m.property("ADBE Mask Shape").setValue(shp);
    m.inverted = true;
    m.property("ADBE Mask Feather").setValue([450, 450]);
    tr(vig, "ADBE Opacity").setValue(55);

    var lbT = comp.layers.addSolid([0, 0, 0], "LETTERBOX_Top", W, 90, 1, DUR);
    tr(lbT, "ADBE Position").setValue([W / 2, 45]);
    var lbB = comp.layers.addSolid([0, 0, 0], "LETTERBOX_Bottom", W, 90, 1, DUR);
    tr(lbB, "ADBE Position").setValue([W / 2, H - 45]);

    // -------------------------------------------------------- render/save
    try {
        var rq = proj.renderQueue.items.add(comp);
        var om = rq.outputModule(1);
        try { om.applyTemplate("H.264 - Match Render Settings - 15 Mbps"); } catch (e4) { }
        om.file = new File(ROOT.fsName + "/MV_HeadwindSensation.mp4");
    } catch (e5) { }

    app.endUndoGroup();
    comp.openInViewer();
    if (!proj.file) {
        try { proj.save(new File(ROOT.fsName + "/MV_HeadwindSensation.aep")); } catch (e6) { }
    }
    alert("뮤직비디오 컴프 생성 완료!\n\n컴프: " + compName + " (" + W + "x" + H + ", " + FPS + "fps, " + DUR.toFixed(1) + "s)\n" +
          "컷 " + D.shots.length + "개, 섹션 마커는 CTRL 레이어에 있습니다.\n렌더 큐에 추가해 두었습니다.");
})();
